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
