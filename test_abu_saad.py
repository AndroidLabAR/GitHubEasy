import tempfile
import unittest
import zipfile
from pathlib import Path

import abu_saad


class ParseRepoTests(unittest.TestCase):
    def test_https_url(self):
        self.assertEqual(
            abu_saad.parse_repo("https://github.com/psf/requests"),
            ("psf", "requests"),
        )

    def test_ssh_and_subpath_urls(self):
        self.assertEqual(
            abu_saad.parse_repo("git@github.com:psf/requests.git"),
            ("psf", "requests"),
        )
        self.assertEqual(
            abu_saad.parse_repo("https://www.github.com/psf/requests/tree/main"),
            ("psf", "requests"),
        )

    def test_rejects_traversal_names(self):
        for url in (
            "https://github.com/../requests",
            "https://github.com/psf/..",
            "https://github.com/psf/.hidden",
        ):
            with self.assertRaises(ValueError):
                abu_saad.parse_repo(url)


class SafetyTests(unittest.TestCase):
    def test_clean_strips_terminal_escapes(self):
        self.assertEqual(abu_saad.clean("\x1b[31mred\x1b[0m"), "red")

    def test_safe_asset_name_uses_basename(self):
        self.assertEqual(abu_saad.safe_asset_name("../../evil.apk"), "evil.apk")
        with self.assertRaises(RuntimeError):
            abu_saad.safe_asset_name("..")

    def test_safe_extract_blocks_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "bad.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("../escape.txt", "nope")
            with self.assertRaises(RuntimeError):
                abu_saad.safe_extract(archive, Path(tmp) / "out")

    def test_safe_extract_skips_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "link.zip"
            info = zipfile.ZipInfo("link")
            info.external_attr = 0o120777 << 16
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr(info, "/etc/passwd")
            skipped = abu_saad.safe_extract(archive, Path(tmp) / "out")
            self.assertEqual(skipped, ["link"])
            self.assertFalse((Path(tmp) / "out" / "link").exists())


if __name__ == "__main__":
    unittest.main()


class FakeResponse:
    def __init__(self, chunks, status=200, headers=None):
        self.chunks = list(chunks)
        self.status = status
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, _size=-1):
        return self.chunks.pop(0) if self.chunks else b""


class V11Tests(unittest.TestCase):
    def test_parse_ref_from_tree_and_tag_urls(self):
        self.assertEqual(
            abu_saad.parse_repo_with_ref("https://github.com/psf/requests/tree/v2.32.0"),
            ("psf", "requests", "v2.32.0"),
        )
        self.assertEqual(
            abu_saad.parse_repo_with_ref("https://github.com/psf/requests/releases/tag/v2.32.0"),
            ("psf", "requests", "v2.32.0"),
        )
        with self.assertRaises(ValueError):
            abu_saad.validate_ref("../main")

    def test_detect_more_ecosystems(self):
        kinds = abu_saad.detect_names(["pubspec.yaml", "Gemfile", "app.csproj", "mix.exs", "pom.xml"])
        for expected in ("Dart/Flutter", "Ruby", ".NET", "Elixir", "Java/Maven"):
            self.assertIn(expected, kinds)

    def test_download_checksum_and_mismatch(self):
        import hashlib
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "file.bin"
            with patch.object(abu_saad, "fetch", return_value=FakeResponse([b"hello"])):
                checksum, total = abu_saad.download_to_file(
                    "https://example.invalid/file", target, 1024,
                    expected_sha256=hashlib.sha256(b"hello").hexdigest(),
                )
            self.assertEqual(total, 5)
            self.assertEqual(checksum, hashlib.sha256(b"hello").hexdigest())
            with patch.object(abu_saad, "fetch", return_value=FakeResponse([b"hello"])):
                with self.assertRaises(ValueError):
                    abu_saad.download_to_file(
                        "https://example.invalid/file", target, 1024,
                        expected_sha256="0" * 64,
                    )

    def test_download_resume_appends_on_206(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "file.bin.part"
            target.write_bytes(b"hel")
            seen = {}

            def fake_fetch(url, timeout=45, headers=None):
                seen.update(headers or {})
                return FakeResponse([b"lo"], status=206)

            with patch.object(abu_saad, "fetch", side_effect=fake_fetch):
                _checksum, total = abu_saad.download_to_file(
                    "https://example.invalid/file", target, 1024, resume=True)
            self.assertEqual(seen.get("Range"), "bytes=3-")
            self.assertEqual(total, 5)
            self.assertEqual(target.read_bytes(), b"hello")

    def test_project_list_and_remove(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            project = out / "demo"
            project.mkdir()
            (project / ".abu-saad.json").write_text(
                '{"owner": "psf", "repo": "requests", "ref": "main"}', encoding="utf-8")
            (project / "README.md").write_text("hi", encoding="utf-8")
            self.assertEqual([p.name for p in abu_saad.list_projects(out)], ["demo"])
            with patch.object(abu_saad, "ask", return_value="YES"):
                self.assertTrue(abu_saad.remove_project(out, "demo"))
            self.assertFalse(project.exists())
            with self.assertRaises(ValueError):
                abu_saad.remove_project(out, "../demo")


class V12Tests(unittest.TestCase):
    def _project(self, tmp):
        project = Path(tmp) / "demo"
        project.mkdir()
        (project / "README.md").write_text(
            "# Demo\n\nA tiny demo tool that does useful things.\n\n"
            "## Installation\n\n```bash\npip install demo\n```\n\n"
            "## Usage\n\n```bash\ndemo --help\n```\n", encoding="utf-8")
        (project / "pyproject.toml").write_text(
            '[project]\nname = "demo"\n\n[project.scripts]\ndemo = "demo.cli:main"\n', encoding="utf-8")
        (project / "main.py").write_text("print('hi')\n", encoding="utf-8")
        return project

    def test_readme_commands_prefers_install_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(tmp)
            commands = abu_saad.readme_commands(abu_saad.read_readme(project))
            self.assertIn("pip install demo", commands)
            self.assertIn("demo --help", commands)

    def test_find_run_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(tmp)
            runs = abu_saad.find_run_commands(project, ["Python"])
            self.assertIn("demo", runs)
            self.assertIn("python main.py", runs)

    def test_bottom_line_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(tmp)
            abu_saad.LANG = "ar"
            summary = abu_saad.bottom_line(project, {"full_name": "me/demo", "description": "Demo tool"}, ["Python"])
            self.assertIn("الزبدة", summary)
            self.assertIn("Demo tool", summary)
            self.assertIn("demo", summary)

    def test_install_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(tmp)
            plan = abu_saad.install_plan(project, ["Python", "Unknown"])
            self.assertEqual([p[0] for p in plan], ["py"])


class V13Tests(unittest.TestCase):
    def test_compact_bottom_line_is_short(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = V12Tests()._project(tmp)
            abu_saad.LANG = "ar"
            compact = abu_saad.bottom_line(project, {"full_name": "me/demo"}, ["Python"], compact=True)
            full = abu_saad.bottom_line(project, {"full_name": "me/demo"}, ["Python"])
            self.assertLess(len(compact.splitlines()), len(full.splitlines()))
            self.assertNotIn("pip install demo", compact)
            self.assertIn("pip install demo", full)

    def test_verify_install_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "node_modules").mkdir()
            self.assertEqual(abu_saad.verify_install(project, ["Node.js"]), [("Node.js", True)])
            self.assertEqual(abu_saad.verify_install(project, ["Python"]), [])


class V14Tests(unittest.TestCase):
    def _pirate_like(self, tmp):
        project = Path(tmp) / "pirate-recon"
        project.mkdir()
        (project / "pyproject.toml").write_text(
            '[project]\nname = "pirate-recon"\n\n[project.scripts]\npirate = "pirate_recon.cli:main"\n',
            encoding="utf-8")
        (project / "requirements.txt").write_text("# no dependencies\n", encoding="utf-8")
        (project / "README.md").write_text(
            "# PirateRecon\n\n## Usage\n\n```bash\npython3 pirate.py plan\n```\n", encoding="utf-8")
        (project / "README.zh.md").write_text(
            "# PirateRecon\n\n## 用法\n\n```bash\n中文命令示例\n```\n", encoding="utf-8")
        (project / "README.en.md").write_text(
            "# PirateRecon\n\n## Usage\n\n```bash\nenglish-only-command\n```\n", encoding="utf-8")
        return project

    def test_pyproject_installs_project_itself_not_only_requirements(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._pirate_like(tmp)
            cmd = abu_saad.python_install_command(project)
            self.assertIn(str(project), cmd)
            self.assertIn("-r", cmd)

    def test_requirements_only_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "requirements.txt").write_text("requests\n", encoding="utf-8")
            cmd = abu_saad.python_install_command(project)
            self.assertEqual(cmd[-2:], ["-r", str(project / "requirements.txt")])

    def test_readme_summary_uses_main_readme_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._pirate_like(tmp)
            commands = abu_saad.readme_commands(abu_saad.read_readme(project))
            self.assertIn("python3 pirate.py plan", commands)
            self.assertNotIn("english-only-command", commands)
            self.assertFalse(any("中文" in c for c in commands))

    def test_venv_run_command_points_into_venv(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._pirate_like(tmp)
            runs = abu_saad.find_run_commands(project, ["Python"], use_venv=True)
            self.assertTrue(any(r.endswith("/pirate") and ".venv" in r for r in runs))


class V15Tests(unittest.TestCase):
    def _fake_download(self, seen, fail_first=0):
        import io
        import urllib.error

        def fake(url, target, max_bytes, timeout=180, expected_sha256=None,
                 resume=False, headers=None):
            seen.append(url)
            if len(seen) <= fail_first:
                raise urllib.error.HTTPError(url, 404, "not found", hdrs=None, fp=None)
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as z:
                z.writestr("demo-main/README.txt", "demo\n")
            Path(target).write_bytes(buffer.getvalue())
            return "a" * 64, len(buffer.getvalue())

        return fake

    def test_codeload_candidates_main_then_master(self):
        urls = [url for _branch, url in abu_saad.codeload_candidates("AndroidLabAR", "pirate-recon")]
        self.assertEqual(urls, [
            "https://codeload.github.com/AndroidLabAR/pirate-recon/zip/refs/heads/main",
            "https://codeload.github.com/AndroidLabAR/pirate-recon/zip/refs/heads/master",
        ])

    def test_codeload_candidates_for_named_ref(self):
        urls = [url for _branch, url in abu_saad.codeload_candidates("o", "r", "v1.1.0")]
        self.assertIn("https://codeload.github.com/o/r/zip/refs/heads/v1.1.0", urls)
        self.assertIn("https://codeload.github.com/o/r/zip/refs/tags/v1.1.0", urls)
        self.assertIn("https://codeload.github.com/o/r/zip/v1.1.0", urls)

    def test_rate_limit_falls_back_to_codeload(self):
        import json
        from unittest.mock import patch

        seen = []
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch.object(abu_saad, "api",
                              side_effect=abu_saad.GitHubRateLimitError("rate limit")), \
                 patch.object(abu_saad, "download_to_file",
                              side_effect=self._fake_download(seen)):
                abu_saad.download_repo("AndroidLabAR", "pirate-recon", out,
                                       auto=True, assume_yes=True)
            self.assertEqual(seen, [
                "https://codeload.github.com/AndroidLabAR/pirate-recon/zip/refs/heads/main"])
            meta = json.loads((out / "pirate-recon" / ".abu-saad.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["download_method"], "codeload-fallback")
            self.assertEqual(meta["ref"], "main")

    def test_fallback_tries_master_when_main_missing(self):
        from unittest.mock import patch

        seen = []
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch.object(abu_saad, "api",
                              side_effect=abu_saad.GitHubRateLimitError("rate limit")), \
                 patch.object(abu_saad, "download_to_file",
                              side_effect=self._fake_download(seen, fail_first=1)):
                abu_saad.download_repo("o", "demo", out, auto=True, assume_yes=True)
            self.assertTrue(seen[0].endswith("/refs/heads/main"))
            self.assertTrue(seen[1].endswith("/refs/heads/master"))

    def test_api_path_unchanged_when_api_works(self):
        from unittest.mock import patch

        seen = []
        meta = {"full_name": "o/demo", "default_branch": "main",
                "stargazers_count": 3, "language": "Python", "description": "Demo"}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch.object(abu_saad, "api", return_value=meta), \
                 patch.object(abu_saad, "download_to_file",
                              side_effect=self._fake_download(seen)):
                abu_saad.download_repo("o", "demo", out, auto=True, assume_yes=True)
            self.assertEqual(seen, ["https://api.github.com/repos/o/demo/zipball/main"])

    def test_zipball_rate_limit_also_falls_back(self):
        from unittest.mock import patch

        seen = []
        meta = {"full_name": "o/demo", "default_branch": "main",
                "stargazers_count": 3, "language": "Python", "description": "Demo"}
        fake = self._fake_download(seen)

        def flaky(url, target, max_bytes, **kwargs):
            if "api.github.com" in url:
                seen.append(url)
                raise abu_saad.GitHubRateLimitError("rate limit")
            return fake(url, target, max_bytes, **kwargs)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch.object(abu_saad, "api", return_value=meta), \
                 patch.object(abu_saad, "download_to_file", side_effect=flaky):
                abu_saad.download_repo("o", "demo", out, auto=True, assume_yes=True)
            self.assertIn("api.github.com", seen[0])
            self.assertIn("codeload.github.com", seen[1])

    def test_checksum_mismatch_never_falls_back(self):
        from unittest.mock import patch

        calls = []

        def mismatch(url, target, max_bytes, **kwargs):
            calls.append(url)
            raise ValueError("SHA-256 mismatch")

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch.object(abu_saad, "api",
                              side_effect=abu_saad.GitHubRateLimitError("rate limit")), \
                 patch.object(abu_saad, "download_to_file", side_effect=mismatch):
                with self.assertRaises(ValueError):
                    abu_saad.download_repo("o", "demo", out, auto=True,
                                           assume_yes=True, expected_sha256="0" * 64)
            self.assertEqual(len(calls), 1)

    def test_token_never_sent_to_codeload(self):
        import os
        from unittest.mock import patch

        captured = {}

        def fake_open(request, timeout=45):
            captured[request.full_url] = dict(request.headers)
            return FakeResponse([b"{}"])

        with patch.dict(os.environ, {"GITHUB_TOKEN": "secret-token"}), \
             patch.object(abu_saad._OPENER, "open", side_effect=fake_open):
            abu_saad.fetch("https://codeload.github.com/o/r/zip/refs/heads/main")
            abu_saad.fetch("https://github.com/o/r")
        codeload_headers = {k.lower() for k in captured[
            "https://codeload.github.com/o/r/zip/refs/heads/main"]}
        github_headers = {k.lower() for k in captured["https://github.com/o/r"]}
        self.assertNotIn("authorization", codeload_headers)
        self.assertIn("authorization", github_headers)


class V16Tests(unittest.TestCase):
    def test_node_bin_object_name_and_path(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "is-online-cli"
            project.mkdir()
            (project / "package.json").write_text(json.dumps(
                {"name": "is-online-cli", "bin": {"is-online": "cli.js"}}), encoding="utf-8")
            runs = abu_saad.find_run_commands(project, ["Node.js"])
            self.assertIn("node cli.js", runs)
            self.assertNotIn("npx is-online-cli", runs)

    def test_node_bin_string_uses_package_name_and_linked_bin(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "whatever"
            (project / "node_modules" / ".bin").mkdir(parents=True)
            (project / "node_modules" / ".bin" / "mytool").write_text("#!/bin/sh\n", encoding="utf-8")
            (project / "package.json").write_text(json.dumps(
                {"name": "@scope/mytool", "bin": "./bin/cli.js"}), encoding="utf-8")
            runs = abu_saad.find_run_commands(project, ["Node.js"])
            self.assertIn("./node_modules/.bin/mytool", runs)

    def test_node_install_omits_dev(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertEqual(abu_saad.node_install_command(project),
                             ["npm", "install", "--omit=dev"])
            (project / "package-lock.json").write_text("{}", encoding="utf-8")
            self.assertEqual(abu_saad.node_install_command(project),
                             ["npm", "ci", "--omit=dev"])

    def test_root_script_named_after_project_is_entry_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "microblog"
            project.mkdir()
            (project / "requirements.txt").write_text("flask\n", encoding="utf-8")
            (project / "microblog.py").write_text("from app import create_app\napp = create_app()\n",
                                                  encoding="utf-8")
            runs = abu_saad.find_run_commands(project, ["Python"])
            self.assertIn("python microblog.py", runs)
            abu_saad.LANG = "en"
            summary = abu_saad.bottom_line(project, {"full_name": "x/microblog"}, ["Python"])
            self.assertNotIn("likely a library", summary)

    def test_root_main_guard_script_is_entry_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "demo"
            project.mkdir()
            (project / "requirements.txt").write_text("requests\n", encoding="utf-8")
            (project / "tool.py").write_text('if __name__ == "__main__":\n    pass\n', encoding="utf-8")
            self.assertIn("python tool.py", abu_saad.find_run_commands(project, ["Python"]))

    def test_missing_tool_never_claims_all_done_and_no_pkg_off_termux(self):
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "anyhow"
            project.mkdir()
            (project / "Cargo.toml").write_text("[package]\nname='anyhow'\n", encoding="utf-8")
            (project / "README.md").write_text("# anyhow\n\nError library.\n", encoding="utf-8")
            abu_saad.LANG = "en"
            out = io.StringIO()
            with patch.object(abu_saad.shutil, "which", return_value=None), \
                 patch.object(abu_saad, "is_termux", return_value=False), \
                 redirect_stdout(out):
                abu_saad.auto_install(project, {"full_name": "dtolnay/anyhow"},
                                      ["Rust"], assume_yes=True)
            text = out.getvalue()
            self.assertNotIn("All done", text)
            self.assertNotIn("pkg install", text)
            self.assertIn("cargo", text)
            self.assertIn("rustup", text)

    def test_pkg_hint_only_on_termux(self):
        from unittest.mock import patch
        with patch.object(abu_saad, "is_termux", return_value=True):
            self.assertIn("pkg install rust", abu_saad.tool_install_hint("cargo"))
        with patch.object(abu_saad, "is_termux", return_value=False):
            self.assertNotIn("pkg install", abu_saad.tool_install_hint("cargo"))

    def test_readme_what_strips_html(self):
        text = ('# anyhow\n\n<a href="https://crates.io"><img src="badge.svg"></a>\n\n'
                'This library provides <b>flexible</b> error handling &amp; context &lt;T&gt;.\n')
        para = abu_saad.readme_first_paragraph(text)
        self.assertNotIn("<", para)
        self.assertNotIn("&amp;", para)
        self.assertIn("flexible", para)
        self.assertIn("& context", para)

    def test_no_build_system_wording(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gitignore"
            project.mkdir()
            (project / "README.md").write_text("# gitignore\n\nTemplates.\n", encoding="utf-8")
            abu_saad.LANG = "en"
            summary = abu_saad.bottom_line(project, {"full_name": "github/gitignore"}, ["Unknown"])
            self.assertIn("no build system detected", summary)
            self.assertNotIn("likely a library", summary)
            abu_saad.LANG = "ar"
            summary_ar = abu_saad.bottom_line(project, {"full_name": "github/gitignore"}, ["Unknown"])
            self.assertIn("لا نظام بناء مكتشف", summary_ar)
