# ABU SAAD Universal Installer v1.6

A safe-by-default GitHub source downloader and dependency helper for Termux / Android.

## Termux setup
```bash
pkg update
pkg install python ca-certificates git curl unzip
python -m pip install --upgrade pip certifi
```

Optional Arabic terminal shaping (the pinned bidi version avoids the newer Rust/maturin build path):
```bash
python abu_saad.py --setup-arabic
```
Approve the command only if you want to install these optional display libraries. If Arabic shaping cannot be installed, use `--lang en` or keep the default English fallback.

## Run
```bash
python abu_saad.py
python abu_saad.py --lang ar
python abu_saad.py --lang en
python abu_saad.py --check
python abu_saad.py https://github.com/psf/requests
python abu_saad.py https://github.com/psf/requests --release
python abu_saad.py --search "termux tools"
python abu_saad.py https://github.com/psf/requests --inspect
python abu_saad.py https://github.com/psf/requests/tree/v2.32.0
python abu_saad.py https://github.com/psf/requests --ref v2.32.0 --venv
python abu_saad.py https://github.com/owner/repo --release --release-tag v1.2.3 --sha256 <expected-sha256>
python abu_saad.py --list
python abu_saad.py --update requests
python abu_saad.py --remove requests
python abu_saad.py --lang ar --remember
python abu_saad.py --auto https://github.com/psf/requests
python abu_saad.py --auto --venv --run https://github.com/owner/tool
python abu_saad.py --auto --yes https://github.com/owner/tool
```

## Auto mode: install + the bottom line
`--auto` is the heart of the installer: instead of reading a README and asking an AI how to install,
it downloads the project, prints **the bottom line** (what it is, its type, where it lives, how it
installs, how it runs, and the install/usage commands extracted from its README), saves that summary
as `ABU-SAAD-SUMMARY.md` inside the project, then installs every detected ecosystem after a single
`YES`. `--yes` skips that prompt because typing it is the approval. `--run` offers to run the
detected entry point after installing. In the interactive menu, the first action after a download
is the same: "Install everything + give me the bottom line".

Private repositories: set a GitHub token in the environment only (never paste it into the installer):
```bash
export GITHUB_TOKEN=github_pat_...
python abu_saad.py https://github.com/owner/private-repo
```
The token is sent only to github.com/api.github.com and is stripped on redirects to other hosts.

If the unauthenticated GitHub API quota is exhausted (or the API is unavailable), public
repositories still download: the installer falls back automatically to the direct archive at
codeload.github.com (the requested ref, or `main` then `master` when the default branch is
unknown), with the same size limit, SHA-256 check, and extraction safety. No token is ever
sent to codeload.github.com.

## Supported project detection / dependency actions
- Python: `requirements.txt`, `pyproject.toml`, `setup.py`
- Node.js: `package.json` (npm may run lifecycle scripts)
- Go: `go.mod` (`go mod download`)
- Rust: `Cargo.toml` (`cargo fetch`)
- PHP: `composer.json` (Composer plugins/scripts may run)
- Ruby: `Gemfile` (Bundler; Gemfile code may run)
- Dart/Flutter: `pubspec.yaml` (`dart pub get`)
- Elixir: `mix.exs` (`mix deps.get`)
- Java/Maven: `pom.xml` (`mvn dependency:resolve`; plugins may run)
- .NET: `.csproj`/`.fsproj`/`.sln` (`dotnet restore`)
- Python dependencies can go into an isolated `.venv` with `--venv`.
- APK files are downloaded only and are never installed automatically.

## Safety
- Downloads source but never runs a project's main program automatically.
- Dependency actions require typing `YES` at the prompt.
- Review project manifests before approving installation; pip, npm and Composer can execute build/lifecycle code. The installer shows npm/Composer scripts before approval.
- Repository owner/name and release asset names are validated against path traversal.
- ZIP extraction blocks path traversal, skips symlinks (reporting them), and enforces entry-count and extracted-size limits.
- Source and release downloads are streamed with size limits and display a SHA-256 checksum.
- Release files download to a `.part` file first and never overwrite an existing file without approval.
- Remote text (descriptions, README previews, asset names) is stripped of terminal escape sequences before printing.
- APK files are downloaded only and are never installed automatically.

## Tests
```bash
python -m unittest -v
```

## Changelog
### v1.6
- Node run command reads `bin` from package.json (string or object); runs `node <bin-file>`
  when the project's own bin is not in node_modules/.bin. Node installs use `--omit=dev`.
- Entry-point detection catches root scripts named after the project (microblog.py) and
  root scripts with a `__main__` guard; such projects are no longer called "likely a library".
- Missing build tool: no more false "All done" — the ending names what is missing, and
  `pkg install` is suggested/run only inside real Termux.
- Bottom-line "What" strips HTML tags/entities from README text.
- Projects with no build system say "no build system detected" instead of "likely a library".
- 39 unit tests.

### v1.5
- GitHub API rate-limit/outage fallback: public repositories download directly from
  codeload.github.com (requested ref as branch/tag/SHA, else main then master) with the same
  safety checks; the API path is unchanged when it works. 30 unit tests.

### v1.4
- Auto mode is now the default: just give a URL and it downloads, prints the short bottom line,
  installs everything (including missing Termux tools via `pkg install`) after one YES, verifies,
  offers to run, and says "All done". `--manual` restores the old pick-each-action flow.
- Printed bottom line is compact; the full summary with README commands stays in ABU-SAAD-SUMMARY.md.
- 18 unit tests.

### v1.2
- `--auto` mode: bottom-line summary (what/type/folder/install/run/README commands) saved as
  `ABU-SAAD-SUMMARY.md`, then one-approval install of every detected ecosystem.
- Entry-point detection: project scripts, main.py/app.py/manage.py, npm start/dev, cargo run,
  go run, flutter/dart, bundle exec, dotnet run, mix run. `--run` offers to run after install.
- Node uses `npm ci` when package-lock.json exists. 16 unit tests.

### v1.1
- Search GitHub repositories from the menu or `--search`, then download a result.
- Inspect a repository (`--inspect`) without downloading: metadata, detected types, root files.
- Choose a branch/tag/commit with `--ref` or a `/tree/<ref>` / `/releases/tag/<tag>` URL.
- Download a specific release with `--release-tag`; verify downloads against `--sha256`.
- Downloads show progress, retry transient failures, and resume partial release files.
- Private repositories via `GITHUB_TOKEN` environment variable; Authorization is stripped on cross-host redirects.
- Each downloaded project gets `.abu-saad.json` metadata; `--list`, `--update` and `--remove` manage them.
- More ecosystems: Ruby, Dart/Flutter, Elixir, Java/Maven and .NET; Python `--venv` isolation.
- Language/folder defaults can be remembered in `~/.config/abu-saad/config.json`.
- 12 unit tests.

### v1.0
- Hardened URL, archive, asset-name and destination handling.
- Added streaming downloads with size limits and checksums for source archives too.
- Added terminal-escape sanitization for remote text.
- Fixed automatic language detection and Arabic setup guidance.
- Menu errors no longer exit the program; `--check` no longer creates the projects folder.
- Environment check now also reports unzip, npm, Go, Cargo and Composer.
- Added unit tests for URL parsing and archive safety.

### v1.4
- Python projects with `pyproject.toml`/`setup.py` now install the project itself (plus `requirements.txt` in the same approved pip run), so console entry points like `pirate` actually exist after install. With `--venv`, the shown run command points into `.venv/bin/`.
- Bottom-line summary and README preview read only the primary `README.md`, never translated `README.en.md`/`README.zh.md` variants.
