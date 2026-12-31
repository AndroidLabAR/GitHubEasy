#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ABU SAAD Universal Installer v1.3. Safe-by-default GitHub project helper."""
import argparse, json, locale, os, re, shutil, ssl, stat, subprocess, sys, tempfile, time, urllib.request, urllib.error, urllib.parse, zipfile, hashlib
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.3"
MAX_SOURCE_BYTES = 500 * 1024 * 1024
MAX_RELEASE_BYTES = 1024 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 20000
MAX_ARCHIVE_BYTES = 1024 * 1024 * 1024
UA = f"AbuSaadInstaller/{VERSION}"
try:
    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except Exception:
    SSL_CONTEXT = ssl.create_default_context()

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_READY = True
except Exception:
    ARABIC_READY = False

LANG = "en"
S = {
"en": {
"title":"ABU SAAD — Universal Installer", "menu":"Main menu",
"m1":"Download and inspect a GitHub project", "m2":"Download an asset from latest release",
"m3":"Change language", "m4":"Check Termux environment", "m5":"Set up Arabic terminal text", "m6":"Search GitHub repositories", "m7":"My downloaded projects", "m8":"Inspect a repository without downloading", "m0":"Exit",
"pick":"Selection number: ", "url":"GitHub repository URL: ", "bad_url":"Invalid GitHub repository URL.",
"checking":"Checking repository", "repo":"Repository", "desc":"Description", "types":"Detected project types",
"saved":"Project source saved to", "exists":"Destination already exists", "replace":"Replace existing folder? Type YES: ",
"cancel":"Cancelled; existing files were kept.", "actions":"Available actions",
"python":"Install Python requirements", "node":"Install Node.js dependencies",
"go":"Download Go modules (go mod download)", "rust":"Fetch Rust crates (cargo fetch)", "php":"Install PHP dependencies (Composer)", "ruby":"Install Ruby gems (Bundler)", "dart":"Get Dart/Flutter packages", "dotnet":"Restore .NET packages", "elixir":"Get Elixir dependencies", "java":"Resolve Maven dependencies",
"skip":"Finish without installing dependencies", "approve":"Type YES to approve this command: ",
"no_python":"No Python dependency manifest was found.", "no_nodefile":"package.json was not found.",
"need_node":"Node.js/npm is missing. In Termux install it with: pkg install nodejs",
"npmwarn":"npm may execute package lifecycle scripts. Review package.json first.", "pythonwarn":"pip may execute build code from this project or its requirements. Review them first.", "exists_file":"Destination already exists",
"no_assets":"No assets found in the latest GitHub release.", "assets":"Latest release assets",
"asset_pick":"Asset number (blank to cancel): ", "downloaded":"Downloaded",
"apk":"APK saved only. Open it in Android's package installer manually:",
"zip":"ZIP saved only; inspect its contents before using it.",
"release_none":"No published release was found for this repository.",
"done":"Finished — Abu Saad.", "error":"Error", "invalid":"Invalid selection.",
"lang_prompt":"Language: 1) Arabic  2) English  3) Auto: ",
"lang_set":"Language updated.", "env":"Environment check", "python_ver":"Python version",
"pip":"pip", "git":"git", "curl":"curl", "storage":"Termux shared storage",
"yes":"available", "no":"not found", "hint":"Tip: use `termux-setup-storage` if shared storage is unavailable.",
"review":"Review the downloaded source and dependency files before approving installation.",
"no_readme":"No README found.", "readme":"README preview",
"security":"Safety: source code is downloaded but never executed automatically.",
"installing":"Running approved dependency installation…", "checksum":"SHA-256",
"need_tool":"Required tool is missing", "composerwarn":"Composer plugins/scripts may run code. Review composer.json first.",
"arabic_setup":"Installing optional Arabic terminal support…", "arabic_ok":"Arabic support installed. Restart the installer.",
"help":"Run with --help to see command-line options.", "search_q":"Search query: ", "projects":"Downloaded projects", "no_projects":"No downloaded projects yet.", "project_pick":"Project name for update/remove (blank to return): ", "project_action":"1) Update  2) Remove  3) Return: ", "remove_confirm":"Remove this project permanently? Type YES: ", "removed":"Removed", "inspect_only":"Inspect only; nothing was downloaded.", "auto":"Install everything + give me the bottom line", "bottom_line":"THE BOTTOM LINE", "auto_plan":"Install plan", "auto_approve":"Type YES to install everything above: ", "run_now":"Run it now? Type YES: ", "summary_saved":"Bottom line saved to"
},
"ar": {
"title":"أبو سعد — المثبّت الشامل", "menu":"القائمة الرئيسية",
"m1":"تنزيل وفحص مشروع من GitHub", "m2":"تنزيل ملف من آخر إصدار",
"m3":"تغيير اللغة", "m4":"فحص بيئة Termux", "m5":"إعداد عرض العربية في الطرفية", "m6":"بحث في مستودعات GitHub", "m7":"مشاريعي المنزلة", "m8":"فحص مستودع بدون تنزيل", "m0":"خروج",
"pick":"رقم الاختيار: ", "url":"رابط مستودع GitHub: ", "bad_url":"رابط مستودع GitHub غير صحيح.",
"checking":"جارٍ فحص المستودع", "repo":"المستودع", "desc":"الوصف", "types":"أنواع المشروع المكتشفة",
"saved":"تم حفظ مصدر المشروع في", "exists":"مجلد الوجهة موجود مسبقاً", "replace":"استبدال المجلد؟ اكتب YES: ",
"cancel":"تم الإلغاء؛ لم تتغير الملفات الموجودة.", "actions":"العمليات المتاحة",
"python":"تثبيت متطلبات Python", "node":"تثبيت اعتماديات Node.js",
"go":"تنزيل وحدات Go (go mod download)", "rust":"جلب مكتبات Rust (cargo fetch)", "php":"تثبيت اعتماديات PHP عبر Composer", "ruby":"تثبيت حزم Ruby عبر Bundler", "dart":"جلب حزم Dart/Flutter", "dotnet":"استعادة حزم .NET", "elixir":"جلب اعتماديات Elixir", "java":"حل اعتماديات Maven",
"skip":"إنهاء دون تثبيت الاعتماديات", "approve":"اكتب YES للموافقة على هذا الأمر: ",
"no_python":"لم يتم العثور على ملف اعتماديات Python.", "no_nodefile":"لم يتم العثور على package.json.",
"need_node":"Node.js/npm غير مثبت. ثبّته في Termux بالأمر: pkg install nodejs",
"npmwarn":"قد يشغّل npm نصوصاً تابعة للحزم. راجع package.json أولاً.", "pythonwarn":"قد يشغّل pip كود بناء من هذا المشروع أو متطلباته. راجعها أولاً.", "exists_file":"الوجهة موجودة مسبقاً",
"no_assets":"لا توجد ملفات في آخر إصدار على GitHub.", "assets":"ملفات آخر إصدار",
"asset_pick":"رقم الملف (اتركه فارغاً للإلغاء): ", "downloaded":"تم التنزيل",
"apk":"تم حفظ APK فقط. افتحه يدوياً عبر مثبت تطبيقات Android:",
"zip":"تم حفظ ZIP فقط؛ افحص محتوياته قبل الاستخدام.",
"release_none":"لم يتم العثور على إصدار منشور لهذا المستودع.",
"done":"انتهى العمل — أبو سعد.", "error":"خطأ", "invalid":"اختيار غير صحيح.",
"lang_prompt":"اللغة: 1) العربية  2) English  3) تلقائي: ",
"lang_set":"تم تحديث اللغة.", "env":"فحص البيئة", "python_ver":"إصدار Python",
"pip":"pip", "git":"git", "curl":"curl", "storage":"تخزين Termux المشترك",
"yes":"متوفر", "no":"غير موجود", "hint":"ملاحظة: استخدم termux-setup-storage إذا لم يظهر التخزين المشترك.",
"review":"راجع ملفات المصدر والاعتماديات قبل الموافقة على التثبيت.",
"no_readme":"لم يتم العثور على README.", "readme":"معاينة README",
"security":"الأمان: يتم تنزيل المصدر فقط ولا يتم تشغيله تلقائياً.",
"installing":"جارٍ تثبيت الاعتماديات بعد الموافقة…", "checksum":"بصمة SHA-256",
"need_tool":"الأداة المطلوبة غير مثبتة", "composerwarn":"قد تشغّل إضافات Composer أوامراً برمجية. راجع composer.json أولاً.",
"arabic_setup":"جارٍ تثبيت دعم العربية الاختياري…", "arabic_ok":"تم تثبيت دعم العربية. أعد تشغيل المثبّت.",
"help":"استخدم --help لعرض خيارات سطر الأوامر.", "search_q":"عبارة البحث: ", "projects":"المشاريع المنزلة", "no_projects":"لا توجد مشاريع منزلة بعد.", "project_pick":"اسم المشروع للتحديث/الحذف (فارغ للعودة): ", "project_action":"1) تحديث  2) حذف  3) عودة: ", "remove_confirm":"حذف هذا المشروع نهائيًا؟ اكتب YES: ", "removed":"تم الحذف", "inspect_only":"فحص فقط؛ لم يتم تنزيل شيء.", "auto":"ثبّت الكل واعطني الزبدة", "bottom_line":"الزبدة", "auto_plan":"خطة التثبيت", "auto_approve":"اكتب YES لتثبيت كل ما سبق: ", "run_now":"تشغّله الحين؟ اكتب YES: ", "summary_saved":"انحفظت الزبدة في"
}}
def t(k):
    value = S[LANG].get(k,k)
    if LANG == "ar" and ARABIC_READY:
        try: return get_display(arabic_reshaper.reshape(value))
        except Exception: return value
    return value

def say(k, extra=""):
    print(t(k) + ((" " + str(extra)) if extra else ""))

def ask(k):
    return input(t(k)).strip()

ANSI_RE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")
def clean(value):
    """Strip terminal escape/control characters from untrusted remote text."""
    text = ANSI_RE.sub("", str(value))
    return "".join(ch if ch in "\n\t" or ord(ch) >= 32 else "�" for ch in text)

def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk: break
            digest.update(chunk)
    return digest

def download_to_file(url, target, max_bytes, timeout=180, expected_sha256=None, resume=False, headers=None):
    if expected_sha256 and not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256.strip()):
        raise ValueError("Expected SHA-256 must be 64 hex characters")
    last_error = None
    for attempt in range(3):
        existing = target.stat().st_size if resume and target.is_file() else 0
        if existing > max_bytes:
            raise RuntimeError(f"Download exceeds the {max_bytes // (1024*1024)} MB safety limit")
        req_headers = dict(headers or {})
        if existing:
            req_headers["Range"] = f"bytes={existing}-"
        try:
            with fetch(url, timeout=timeout, headers=req_headers) as r:
                status = getattr(r, "status", 200)
                append = bool(existing and status == 206)
                digest = hash_file(target) if append else hashlib.sha256()
                total = existing if append else 0
                length = r.headers.get("Content-Length") if getattr(r, "headers", None) else None
                expected_total = total + int(length) if length and str(length).isdigit() else None
                last_shown = -1
                with target.open("ab" if append else "wb") as f:
                    while True:
                        chunk = r.read(1024 * 1024)
                        if not chunk: break
                        total += len(chunk)
                        if total > max_bytes:
                            raise RuntimeError(f"Download exceeds the {max_bytes // (1024*1024)} MB safety limit")
                        f.write(chunk); digest.update(chunk)
                        if expected_total and sys.stdout.isatty():
                            pct = int(total * 100 / expected_total)
                            if pct >= last_shown + 5 or pct == 100:
                                last_shown = pct
                                print(f"\r  {total//(1024*1024)} MB / {expected_total//(1024*1024)} MB ({pct}%)", end="", flush=True)
                if expected_total and sys.stdout.isatty(): print()
            checksum = digest.hexdigest()
            if expected_sha256 and checksum.lower() != expected_sha256.strip().lower():
                raise ValueError(f"SHA-256 mismatch: got {checksum}, expected {expected_sha256.strip().lower()}")
            return checksum, total
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_error = e
            if attempt < 2: time.sleep(2 ** attempt)
    raise RuntimeError(f"Download failed after 3 attempts: {last_error}")

def safe_asset_name(name):
    name = str(name).replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not name or name in (".", "..") or "\x00" in name:
        raise RuntimeError("Unsafe release asset name blocked")
    return name

def show_json_scripts(path, keys):
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        print(clean(path.read_text(encoding="utf-8", errors="replace")[:5000])); return
    shown = False
    for key in keys:
        if key in data:
            print(f"{key}: {clean(json.dumps(data[key], ensure_ascii=False, indent=2)[:5000])}")
            shown = True
    if not shown:
        print("(no scripts/plugins section found)")

class _StripAuthRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            old_host = urllib.parse.urlparse(req.full_url).hostname
            new_host = urllib.parse.urlparse(newurl).hostname
            if old_host != new_host:
                new.headers = {k: v for k, v in new.headers.items() if k.lower() != "authorization"}
                new.unredirected_hdrs = {k: v for k, v in new.unredirected_hdrs.items() if k.lower() != "authorization"}
        return new

_OPENER = urllib.request.build_opener(_StripAuthRedirectHandler(), urllib.request.HTTPSHandler(context=SSL_CONTEXT))

def fetch(url, timeout=45, headers=None):
    h = {"User-Agent": UA, "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    host = urllib.parse.urlparse(url).hostname or ""
    if token and host in ("api.github.com", "github.com"):
        h["Authorization"] = f"Bearer {token}"
    h.update(headers or {})
    return _OPENER.open(urllib.request.Request(url, headers=h), timeout=timeout)

def api(url):
    last_error = None
    for attempt in range(3):
        try:
            with fetch(url, headers={"Accept": "application/vnd.github+json"}) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                wait = e.headers.get("Retry-After") if e.headers else None
                time.sleep(min(int(wait), 10) if wait and str(wait).isdigit() else 2 ** attempt)
                last_error = e; continue
            if e.code == 403 and e.headers and e.headers.get("X-RateLimit-Remaining") == "0":
                raise RuntimeError("GitHub API rate limit reached. Set GITHUB_TOKEN or wait and retry.") from e
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last_error = e
            if attempt < 2: time.sleep(2 ** attempt)
    raise RuntimeError(f"GitHub API request failed: {last_error}")

def validate_ref(ref):
    if ref is None: return None
    ref = str(ref).strip()
    if not ref or len(ref) > 200 or ref.startswith("-") or ".." in ref or any(ord(c) < 32 for c in ref):
        raise ValueError(t("bad_url"))
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", ref):
        raise ValueError(t("bad_url"))
    return ref

def parse_repo_with_ref(url):
    value = url.strip()
    m = re.fullmatch(r"(?:https?://)?(?:www\.)?github\.com/([^/\s]+)/([^/\s#?]+?)(?:\.git)?(?:/(.*))?(?:[?#].*)?", value)
    rest = ""
    if m:
        owner, repo, rest = m.group(1), m.group(2), (m.group(3) or "")
    else:
        m = re.fullmatch(r"git@github\.com:([^/\s]+)/([^/\s]+?)(?:\.git)?", value)
        if not m: raise ValueError(t("bad_url"))
        owner, repo = m.group(1), m.group(2)
    if repo.endswith(".git"): repo = repo[:-4]
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", owner):
        raise ValueError(t("bad_url"))
    if repo in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", repo) or repo.startswith("."):
        raise ValueError(t("bad_url"))
    ref = None
    rest = rest.split("?")[0].split("#")[0].strip("/")
    if rest.startswith("tree/"):
        ref = validate_ref(urllib.parse.unquote(rest[5:]))
    elif rest.startswith("releases/tag/"):
        ref = validate_ref(urllib.parse.unquote(rest[len("releases/tag/"):]))
    return owner, repo, ref

def parse_repo(url):
    owner, repo, _ = parse_repo_with_ref(url)
    return owner, repo

def safe_extract(archive,dest):
    dest=dest.resolve()
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist()
        if len(infos) > MAX_ARCHIVE_ENTRIES:
            raise RuntimeError("Archive has too many entries")
        if sum(i.file_size for i in infos) > MAX_ARCHIVE_BYTES:
            raise RuntimeError("Archive is too large when extracted")
        skipped = []
        for info in infos:
            mode = (info.external_attr >> 16) & 0xFFFF
            target=(dest/info.filename).resolve()
            if target != dest and dest not in target.parents: raise RuntimeError("Unsafe archive path blocked")
            if stat.S_ISLNK(mode):
                skipped.append(info.filename)
                continue
            z.extract(info, dest)
        return skipped

def detect_names(names, has_apk=False):
    names = {str(n).lower() for n in names}
    found = []
    if names & {"requirements.txt", "pyproject.toml", "setup.py", "pipfile", "poetry.lock"}: found.append("Python")
    if "package.json" in names: found.append("Node.js")
    if "composer.json" in names: found.append("PHP")
    if "go.mod" in names: found.append("Go")
    if "cargo.toml" in names: found.append("Rust")
    if "gemfile" in names: found.append("Ruby")
    if "pubspec.yaml" in names: found.append("Dart/Flutter")
    if "mix.exs" in names: found.append("Elixir")
    if "pom.xml" in names: found.append("Java/Maven")
    if names & {"build.gradle", "build.gradle.kts"}: found.append("Java/Gradle")
    if any(n.endswith((".csproj", ".fsproj", ".sln")) for n in names): found.append(".NET")
    if has_apk: found.append("APK")
    return found or ["Unknown"]

def detect(project):
    names = {p.name for p in project.iterdir() if p.is_file()}
    has_apk = any(p.suffix.lower() == ".apk" for p in project.rglob("*") if p.is_file())
    return detect_names(names, has_apk)

def preview(project):
    readme=next((p for p in project.iterdir() if p.is_file() and p.name.lower().startswith("readme")),None)
    if not readme: say("no_readme"); return
    try:
        lines=readme.read_text(encoding="utf-8",errors="replace").splitlines()[:18]
        say("readme")
        for line in lines: print(clean(line)[:180])
    except OSError: pass

def install_python(project, use_venv=False, approve=True):
    req=project/"requirements.txt"
    if req.is_file(): cmd=[sys.executable,"-m","pip","install","-r",str(req)]
    elif (project/"pyproject.toml").is_file() or (project/"setup.py").is_file():
        cmd=[sys.executable,"-m","pip","install",str(project)]
    elif (project/"Pipfile").is_file():
        print("Pipfile detected; install pipenv separately and review the file.")
        return
    else: say("no_python"); return
    say("pythonwarn"); print("\n"+t("review"))
    if use_venv:
        venv = project / ".venv"
        pip = venv / ("Scripts/pip.exe" if os.name == "nt" else "bin/pip")
        print(" ".join([sys.executable, "-m", "venv", str(venv)]))
        cmd = [str(pip)] + cmd[3:]
    print(" ".join(cmd))
    if approve and ask("approve")!="YES": say("cancel"); return False
    say("installing")
    if use_venv and not (project / ".venv").exists():
        result = subprocess.run([sys.executable, "-m", "venv", str(project / ".venv")], cwd=str(project), check=False)
        if result.returncode != 0:
            print("venv creation failed; nothing was installed."); return False
    return subprocess.run(cmd,cwd=str(project),check=False).returncode == 0

def install_node(project, approve=True):
    if not (project/"package.json").is_file(): say("no_nodefile"); return
    if not shutil.which("npm"): say("need_node"); return
    say("npmwarn"); show_json_scripts(project/"package.json", ["scripts"])
    lock = (project/"package-lock.json").is_file()
    cmd=["npm","ci"] if lock else ["npm","install"]
    print(" ".join(cmd))
    if approve and ask("approve")!="YES": say("cancel"); return False
    say("installing"); return subprocess.run(cmd,cwd=str(project),check=False).returncode == 0

def install_other(kind, project, approve=True):
    configs = {
        "go": ("go.mod", "go", ["go", "mod", "download"], False),
        "rust": ("Cargo.toml", "cargo", ["cargo", "fetch"], False),
        "php": ("composer.json", "composer", ["composer", "install"], True),
        "ruby": ("Gemfile", "bundle", ["bundle", "install"], True),
        "dart": ("pubspec.yaml", "dart", ["dart", "pub", "get"], False),
        "elixir": ("mix.exs", "mix", ["mix", "deps.get"], True),
        "java": ("pom.xml", "mvn", ["mvn", "-q", "dependency:resolve"], True),
        "dotnet": (None, "dotnet", ["dotnet", "restore"], True),
    }
    filename, tool, cmd, runs_scripts = configs[kind]
    if filename and not (project/filename).is_file():
        print(f"{filename} not found."); return
    if not shutil.which(tool):
        print(f"{t('need_tool')}: {tool}")
        hints = {"go": "pkg install golang", "composer": "pkg install composer",
                 "bundle": "pkg install ruby", "dart": "install Dart/Flutter SDK",
                 "mix": "pkg install elixir", "mvn": "pkg install maven",
                 "dotnet": "install the .NET SDK", "cargo": "install Rust/Cargo by a trusted Termux-compatible method"}
        print("Termux: " + hints.get(tool, f"install {tool}"))
        return
    if runs_scripts:
        say("composerwarn")
        if filename and filename.endswith(".json"):
            show_json_scripts(project/filename, ["scripts", "config"])
        elif filename:
            print(clean((project/filename).read_text(encoding="utf-8", errors="replace")[:3000]))
    print(" ".join(cmd))
    if approve and ask("approve") != "YES": say("cancel"); return False
    say("installing")
    return subprocess.run(cmd, cwd=str(project), check=False).returncode == 0

def setup_arabic():
    say("arabic_setup")
    # python-bidi 0.4.2 is pinned to avoid the newer Rust/maturin build path.
    cmd=[sys.executable, "-m", "pip", "install", "arabic-reshaper", "python-bidi==0.4.2"]
    print(" ".join(cmd))
    if ask("approve") != "YES": say("cancel"); return
    result=subprocess.run(cmd, check=False)
    if result.returncode == 0: say("arabic_ok")

# --- v1.2: bottom-line summary + one-approval auto install ---
README_HEADINGS = ("install", "installation", "setup", "getting started", "usage", "run", "quick start",
                   "تثبيت", "التثبيت", "تشغيل", "التشغيل", "استخدام", "الاستخدام", "البدء")

def read_readme(project):
    readme = next((p for p in project.iterdir() if p.is_file() and p.name.lower().startswith("readme")), None)
    if not readme: return ""
    try: return readme.read_text(encoding="utf-8", errors="replace")[:200000]
    except OSError: return ""

def readme_first_paragraph(text):
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if lines: break
            continue
        if stripped.startswith(("#", "!", "[", "<", "|", "---", "```")): continue
        lines.append(re.sub(r"[*_`>]", "", stripped))
        if sum(len(x) for x in lines) > 300: break
    return clean(" ".join(lines))[:400]

def readme_commands(text, limit=8):
    """Commands from install/usage sections first, then any shell code block."""
    sections, current, wanted = [], [], False
    for line in text.splitlines():
        heading = re.match(r"^#{1,4}\s+(.*)", line)
        if heading:
            if current: sections.append((wanted, current))
            title = heading.group(1).lower()
            wanted = any(h in title for h in README_HEADINGS)
            current = []
        else:
            current.append(line)
    if current: sections.append((wanted, current))
    commands = []
    for wanted_flag, lines in sorted(sections, key=lambda x: not x[0]):
        in_block, lang = False, ""
        for line in lines:
            fence = re.match(r"^```(\w*)", line.strip())
            if fence:
                in_block = not in_block
                lang = fence.group(1).lower() if in_block else ""
                continue
            if in_block and lang in ("", "bash", "sh", "shell", "console", "termux"):
                cmd = line.strip().lstrip("$ ").strip()
                if cmd and not cmd.startswith("#") and cmd not in commands:
                    commands.append(clean(cmd)[:200])
                    if len(commands) >= limit: return commands
    return commands

def find_run_commands(project, kinds):
    runs = []
    def add(cmd):
        if cmd and cmd not in runs: runs.append(cmd)
    if "Python" in kinds:
        pyproject = project / "pyproject.toml"
        if pyproject.is_file():
            text = pyproject.read_text(encoding="utf-8", errors="replace")
            section = re.search(r"\[project\.scripts\](.*?)(?:\n\[|\Z)", text, re.S)
            if section:
                for name in re.findall(r"^([A-Za-z0-9_.-]+)\s*=", section.group(1), re.M):
                    add(name)
        if (project / "manage.py").is_file(): add("python manage.py runserver")
        for entry in ("main.py", "app.py", "run.py", "cli.py"):
            if (project / entry).is_file(): add(f"python {entry}")
        if not runs and (project / "src").is_dir():
            add("(library: import it in your Python code)")
    if "Node.js" in kinds:
        try:
            data = json.loads((project / "package.json").read_text(encoding="utf-8", errors="replace"))
            scripts = data.get("scripts", {})
            for name in ("start", "dev", "serve"):
                if name in scripts: add(f"npm run {name}")
            if data.get("bin"): add("npx " + project.name)
        except Exception: pass
    if "Rust" in kinds and (project / "src" / "main.rs").is_file(): add("cargo run --release")
    if "Go" in kinds and (project / "main.go").is_file(): add("go run .")
    if "Dart/Flutter" in kinds:
        pubspec = (project / "pubspec.yaml").read_text(encoding="utf-8", errors="replace") if (project / "pubspec.yaml").is_file() else ""
        add("flutter run" if "flutter:" in pubspec else "dart run")
    if "Ruby" in kinds:
        exe = project / "exe"
        if exe.is_dir():
            for f in sorted(exe.iterdir()):
                if f.is_file(): add(f"bundle exec {f.name}")
    if ".NET" in kinds: add("dotnet run")
    if "Elixir" in kinds: add("mix run --no-halt")
    return runs

TOOL_FOR_KIND = {"Python": "python", "Node.js": "npm", "PHP": "composer", "Go": "go", "Rust": "cargo",
                 "Ruby": "bundle", "Dart/Flutter": "dart", "Elixir": "mix", "Java/Maven": "mvn", ".NET": "dotnet"}
ACTION_FOR_KIND = {"Python": "py", "Node.js": "node", "PHP": "php", "Go": "go", "Rust": "rust",
                   "Ruby": "ruby", "Dart/Flutter": "dart", "Elixir": "elixir", "Java/Maven": "java", ".NET": "dotnet"}

def install_plan(project, kinds):
    plan = []
    for kind in kinds:
        action = ACTION_FOR_KIND.get(kind)
        if not action: continue
        tool = TOOL_FOR_KIND[kind]
        available = bool(sys.executable) if kind == "Python" else shutil.which(tool) is not None
        plan.append((action, kind, tool, available))
    return plan

def bottom_line(project, meta, kinds, compact=False):
    ar = LANG == "ar"
    readme = read_readme(project)
    desc = clean(meta.get("description") or "") or readme_first_paragraph(readme) or "-"
    plan = install_plan(project, kinds)
    runs = find_run_commands(project, kinds)
    commands = readme_commands(readme)
    lines = []
    lines.append("=" * 46)
    lines.append(t("bottom_line") + f": {clean(meta.get('full_name') or project.name)}")
    lines.append("=" * 46)
    lines.append(("وش هو: " if ar else "What: ") + desc)
    lines.append(("النوع: " if ar else "Type: ") + ", ".join(kinds) +
                 (f"  |  ★{meta.get('stargazers_count', 0)}" if meta.get("stargazers_count") else "") +
                 (f"  |  {clean((meta.get('license') or {}).get('spdx_id') or '')}" if (meta.get("license") or {}).get("spdx_id") else ""))
    lines.append(("المكان: " if ar else "Folder: ") + str(project))
    if plan:
        lines.append(("التثبيت: " if ar else "Install: ") + " + ".join(
            f"{kind}" + ("" if ok else (" (الأداة ناقصة: " if ar else " (missing tool: ") + tool + ")")
            for _a, kind, tool, ok in plan))
    else:
        lines.append("التثبيت: ما يحتاج تثبيت اعتماديات معروفة." if ar else "Install: no known dependency step.")
    if runs:
        lines.append(("التشغيل: " if ar else "Run: ") + "  |  ".join(runs[:4]))
    else:
        lines.append("التشغيل: ما لقيت أمر تشغيل واضح؛ غالبًا مكتبة تُستورد أو يُرجع لتوثيقه." if ar
                     else "Run: no clear entry point; likely a library.")
    if commands and not compact:
        lines.append(("أوامر من README: " if ar else "README commands: "))
        for cmd in commands[:5]: lines.append("  $ " + cmd)
    if not compact:
        lines.append(("تنبيه: ما شغّلت كود المشروع؛ التثبيت والتشغيل بموافقتك فقط." if ar
                      else "Note: project code was not run; install/run need your approval."))
    return "\n".join(lines)

TERMUX_PKG = {"npm": "nodejs", "go": "golang", "cargo": "rust", "composer": "composer",
              "bundle": "ruby", "mvn": "maven", "mix": "elixir", "python": "python"}

def verify_install(project, kinds, use_venv=False):
    checks = []
    markers = {"Node.js": "node_modules", "PHP": "vendor", "Ruby": "Gemfile.lock",
               "Dart/Flutter": "pubspec.lock"}
    if use_venv: markers["Python"] = ".venv"
    for kind in kinds:
        marker = markers.get(kind)
        if marker:
            checks.append((kind, (project / marker).exists()))
    return checks

def auto_install(project, meta, kinds, use_venv=False, assume_yes=False, run_after=False):
    summary = bottom_line(project, meta, kinds)
    print("\n" + bottom_line(project, meta, kinds, compact=True))
    summary_path = project / "ABU-SAAD-SUMMARY.md"
    try:
        summary_path.write_text(summary + "\n", encoding="utf-8")
        say("summary_saved", summary_path)
    except OSError:
        pass
    full_plan = install_plan(project, kinds)
    missing = [(k, tool) for _a, k, tool, ok in full_plan if not ok]
    pkg_names = sorted({TERMUX_PKG[tool] for _k, tool in missing if tool in TERMUX_PKG})
    unfixable = [(k, tool) for k, tool in missing if tool not in TERMUX_PKG]
    for kind, tool in unfixable:
        print(f"{t('need_tool')}: {tool} ({kind})")
    if full_plan:
        print(f"\n{t('auto_plan')}: " + " + ".join(kind for _a, kind, _t, _ok in full_plan) +
              (f"  +  pkg install {' '.join(pkg_names)}" if pkg_names else ""))
        if not assume_yes and ask("auto_approve") != "YES":
            say("cancel"); return False
        if pkg_names and shutil.which("pkg"):
            print("$ pkg install -y " + " ".join(pkg_names))
            subprocess.run(["pkg", "install", "-y"] + pkg_names, check=False)
        plan = [(a, k, tool) for a, k, tool, _ok in full_plan
                if _ok or shutil.which(tool) is not None or k == "Python"]
        results = []
        for action, kind, _tool in plan:
            if action == "py": results.append(install_python(project, use_venv=use_venv, approve=False))
            elif action == "node": results.append(install_node(project, approve=False))
            else: results.append(install_other(action, project, approve=False))
        checks = verify_install(project, kinds, use_venv=use_venv)
        verified = all(ok for _k, ok in checks) if checks else True
        if all(results) and verified and not unfixable:
            print("خلصت كل حاجة. المشروع جاهز." if LANG == "ar" else "All done. The project is ready.")
        else:
            print("خلصت اللي أقدر عليه؛ باقي خطوات فشلت أو أدوات ناقصة فوق." if LANG == "ar"
                  else "Finished what I could; some steps failed or tools are missing above.")
    runs = find_run_commands(project, kinds)
    runnable = [r for r in runs if not r.startswith("(")]
    if runnable:
        print(("للتشغيل: " if LANG == "ar" else "To run: ") + runnable[0])
        if run_after and (assume_yes or ask("run_now") == "YES"):
            print("$ " + runnable[0])
            subprocess.run(runnable[0], shell=True, cwd=str(project), check=False)
    return True


def download_repo(owner,repo,out,ref=None,expected_sha256=None,use_venv=False,auto=False,assume_yes=False,run_after=False):
    say("checking",f"{owner}/{repo}")
    meta=api(f"https://api.github.com/repos/{owner}/{repo}")
    branch=validate_ref(ref) or meta.get("default_branch") or "main"
    print(f"Ref: {clean(branch)}  Stars: {meta.get('stargazers_count', 0)}  Language: {clean(meta.get('language') or '-')}")
    with tempfile.TemporaryDirectory(prefix="abu_saad_") as tmp:
        tmp=Path(tmp); archive=tmp/"source.zip"
        checksum, _ = download_to_file(
            f"https://api.github.com/repos/{owner}/{repo}/zipball/{urllib.parse.quote(branch, safe='')}",
            archive, MAX_SOURCE_BYTES, timeout=300, expected_sha256=expected_sha256, resume=True,
            headers={"Accept": "application/vnd.github+json"})
        print(f"{t('checksum')}: {checksum}")
        unpack=tmp/"unpack"; unpack.mkdir(); skipped=safe_extract(archive,unpack)
        if skipped: print(f"Skipped {len(skipped)} symlink(s) for safety: {', '.join(clean(x) for x in skipped[:5])}")
        roots=[p for p in unpack.iterdir() if p.is_dir()]
        project=roots[0] if roots else unpack
        print(f"{t('repo')}: {meta.get('full_name',repo)}")
        print(f"{t('desc')}: {clean(meta.get('description') or '-')}")
        print(f"{t('types')}: {', '.join(detect(project))}")
        preview(project)
        target=(out/repo)
        if target.parent.resolve() != out.resolve():
            raise RuntimeError("Unsafe destination blocked")
        if target.exists() or target.is_symlink():
            print(f"{t('exists')}: {target}")
            if ask("replace")!="YES": say("cancel"); return
            if target.is_symlink() or target.is_file(): target.unlink()
            else: shutil.rmtree(target)
        shutil.copytree(project,target)
        metadata = {
            "owner": owner, "repo": repo, "url": f"https://github.com/{owner}/{repo}",
            "ref": branch, "source_sha256": checksum,
            "downloaded_at": datetime.now(timezone.utc).isoformat(),
            "installer_version": VERSION,
            "description": meta.get("description"), "language": meta.get("language"),
            "stars": meta.get("stargazers_count"),
            "license": (meta.get("license") or {}).get("spdx_id"),
        }
        (target / ".abu-saad.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{t('saved')}:")
    print(target)
    say("security")
    kinds=detect(target)
    if auto:
        auto_install(target, meta, kinds, use_venv=use_venv, assume_yes=assume_yes, run_after=run_after)
        say("done"); return
    choices=[("auto","auto")]
    if "Python" in kinds: choices.append(("py","python"))
    if "Node.js" in kinds: choices.append(("node","node"))
    if "Go" in kinds: choices.append(("go","go"))
    if "Rust" in kinds: choices.append(("rust","rust"))
    if "PHP" in kinds: choices.append(("php","php"))
    if "Ruby" in kinds: choices.append(("ruby","ruby"))
    if "Dart/Flutter" in kinds: choices.append(("dart","dart"))
    if "Elixir" in kinds: choices.append(("elixir","elixir"))
    if "Java/Maven" in kinds: choices.append(("java","java"))
    if ".NET" in kinds: choices.append(("dotnet","dotnet"))
    choices.append(("skip","skip"))
    say("actions")
    for i,(_,key) in enumerate(choices,1): print(f"{i}) {t(key)}")
    p=ask("pick")
    if p.isdigit() and 1<=int(p)<=len(choices):
        action=choices[int(p)-1][0]
        if action=="auto": auto_install(target, meta, kinds, use_venv=use_venv)
        elif action=="py": install_python(target, use_venv=use_venv)
        elif action=="node": install_node(target)
        elif action in ("go", "rust", "php", "ruby", "dart", "elixir", "java", "dotnet"): install_other(action,target)
    else: say("invalid")
    say("done")

def download_release(owner,repo,out,tag=None,expected_sha256=None):
    endpoint = (f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{urllib.parse.quote(validate_ref(tag), safe='')}"
                if tag else f"https://api.github.com/repos/{owner}/{repo}/releases/latest")
    try: data=api(endpoint)
    except urllib.error.HTTPError as e:
        if e.code==404: say("release_none"); return
        raise
    print(f"Release: {clean(data.get('tag_name') or '-')}" + (" (prerelease)" if data.get("prerelease") else ""))
    assets=data.get("assets",[])
    if not assets: say("no_assets"); return
    say("assets")
    for i,a in enumerate(assets,1): print(f"{i}) {clean(a['name'])} — {a.get('size',0)//1024} KB")
    choice=ask("asset_pick")
    if not choice: return
    if not choice.isdigit() or not 1<=int(choice)<=len(assets): say("invalid"); return
    a=assets[int(choice)-1]; target=out/safe_asset_name(a["name"])
    if target.exists() or target.is_symlink():
        print(f"{t('exists_file')}: {target}")
        if ask("replace")!="YES": say("cancel"); return
    partial=target.with_name(target.name+".part")
    try:
        checksum, _ = download_to_file(a.get("url") or a["browser_download_url"], partial, MAX_RELEASE_BYTES,
                                       timeout=300, expected_sha256=expected_sha256, resume=True,
                                       headers={"Accept": "application/octet-stream"})
        partial.replace(target)
    except ValueError:
        partial.unlink(missing_ok=True); raise
    except Exception:
        print(f"Partial download kept for resume: {partial}")
        raise
    print(f"{t('downloaded')}:"); print(target)
    print(f"{t('checksum')}: {checksum}")
    if target.suffix.lower()==".apk": say("apk"); print("termux-open " + urllib.parse.quote(str(target)))
    elif target.suffix.lower()==".zip": say("zip")

def inspect_repo(owner, repo, ref=None):
    meta = api(f"https://api.github.com/repos/{owner}/{repo}")
    branch = validate_ref(ref) or meta.get("default_branch") or "main"
    print(f"{t('repo')}: {clean(meta.get('full_name', repo))}")
    print(f"{t('desc')}: {clean(meta.get('description') or '-')}")
    print(f"Ref: {clean(branch)}  Stars: {meta.get('stargazers_count', 0)}  Forks: {meta.get('forks_count', 0)}  "
          f"Language: {clean(meta.get('language') or '-')}  License: {clean((meta.get('license') or {}).get('spdx_id') or '-')}  "
          f"Size: {(meta.get('size') or 0)//1024} MB  Private: {bool(meta.get('private'))}")
    contents = api(f"https://api.github.com/repos/{owner}/{repo}/contents?ref={urllib.parse.quote(branch, safe='')}")
    names = [c.get("name", "") for c in contents if isinstance(c, dict)]
    print(f"{t('types')}: {', '.join(detect_names(names))}")
    for c in contents[:50]:
        if isinstance(c, dict):
            print(f"  {'[dir]' if c.get('type') == 'dir' else '     '} {clean(c.get('name', ''))}")
    say("inspect_only")
    return meta

def search_repos(query, limit=10):
    q = urllib.parse.quote(str(query).strip())
    data = api(f"https://api.github.com/search/repositories?q={q}&per_page={int(limit)}&sort=stars&order=desc")
    items = data.get("items", [])
    for i, item in enumerate(items, 1):
        print(f"{i}) {clean(item.get('full_name', ''))}  ★{item.get('stargazers_count', 0)}  "
              f"{clean(item.get('language') or '-')}  {clean((item.get('description') or '')[:90])}")
    if not items: print("(no results)")
    return items

def read_metadata(project):
    try:
        return json.loads((project / ".abu-saad.json").read_text(encoding="utf-8"))
    except Exception:
        return {}

def folder_size_mb(project):
    total = 0
    for path in project.rglob("*"):
        try:
            if path.is_file() and not path.is_symlink(): total += path.stat().st_size
        except OSError:
            pass
    return total / (1024 * 1024)

def list_projects(out):
    say("projects")
    projects = sorted([p for p in out.iterdir() if p.is_dir()], key=lambda p: p.name.lower()) if out.is_dir() else []
    if not projects:
        say("no_projects"); return []
    for project in projects:
        meta = read_metadata(project)
        source = f"{meta.get('owner', '?')}/{meta.get('repo', project.name)}" if meta else "(no metadata)"
        print(f"- {project.name}  {source}  ref={clean(meta.get('ref') or '-')}  "
              f"{folder_size_mb(project):.1f} MB  {clean((meta.get('downloaded_at') or '')[:10])}")
    return projects

def _project_target(out, name):
    name = str(name).strip()
    if not name or "/" in name or "\\" in name or name in (".", ".."):
        raise ValueError("Invalid project name")
    target = out / name
    if target.parent.resolve() != out.resolve():
        raise ValueError("Invalid project name")
    return target

def remove_project(out, name):
    target = _project_target(out, name)
    if not target.exists() and not target.is_symlink():
        print(f"Not found: {target}"); return False
    print(target)
    if ask("remove_confirm") != "YES":
        say("cancel"); return False
    if target.is_symlink() or target.is_file(): target.unlink()
    else: shutil.rmtree(target)
    say("removed", name)
    return True

def update_project(out, name, use_venv=False):
    target = _project_target(out, name)
    meta = read_metadata(target)
    if not meta.get("owner") or not meta.get("repo"):
        raise RuntimeError("No .abu-saad.json metadata; download it once with v1.1 first.")
    download_repo(meta["owner"], meta["repo"], out, ref=meta.get("ref"), use_venv=use_venv)

def config_path():
    return Path.home() / ".config" / "abu-saad" / "config.json"

def load_config():
    try:
        data = json.loads(config_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def save_config(values):
    try:
        path = config_path(); path.parent.mkdir(parents=True, exist_ok=True)
        data = load_config(); data.update(values)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass

def environment():
    say("env")
    print(f"{t('python_ver')}: {sys.version.split()[0]}")
    for label,tool in [("pip","pip"),("git","git"),("curl","curl"),("unzip","unzip"),("node/npm","npm"),("go","go"),("cargo","cargo"),("composer","composer"),("bundle","bundle"),("dart","dart"),("dotnet","dotnet"),("mvn","mvn"),("mix","mix")]:
        ok=shutil.which(tool) is not None
        print(f"{label}: {t('yes') if ok else t('no')}")
    print(f"GITHUB_TOKEN: {t('yes') if os.environ.get('GITHUB_TOKEN') else t('no')}")
    storage=Path.home()/"storage"/"downloads"
    print(f"{t('storage')}: {t('yes') if storage.exists() else t('no')}")
    if not storage.exists(): say("hint")

def choose_language(default):
    global LANG
    x=ask("lang_prompt")
    LANG={"1":"ar","2":"en","3":default}.get(x,LANG)
    if LANG=="ar" and not ARABIC_READY:
        print("Arabic terminal rendering packages missing. Install with:")
        print("python abu_saad.py --setup-arabic")
        LANG="en"
    save_config({"lang": LANG})
    say("lang_set")

def main():
    global LANG
    config = load_config()
    ap=argparse.ArgumentParser(description="ABU SAAD Universal Installer")
    ap.add_argument("url",nargs="?",help="GitHub repository URL (may include /tree/<ref>)")
    ap.add_argument("--dir",default=None,help="Projects folder (default ~/abu-saad-projects)")
    ap.add_argument("--release",action="store_true",help="Download an asset from a release")
    ap.add_argument("--release-tag",default=None,help="Release tag to use instead of latest")
    ap.add_argument("--ref",default=None,help="Branch, tag or commit to download/inspect")
    ap.add_argument("--sha256",default=None,help="Expected SHA-256 of the downloaded archive/asset")
    ap.add_argument("--venv",action="store_true",help="Install Python dependencies into project .venv")
    ap.add_argument("--auto",action="store_true",help="Bottom line + install everything after one YES (this is the default)")
    ap.add_argument("--manual",action="store_true",help="Old way: download only, then pick each action yourself")
    ap.add_argument("--yes",action="store_true",help="With --auto: skip the approval prompt (you typed it, you approved it)")
    ap.add_argument("--run",action="store_true",help="With --auto: offer to run the project after installing")
    ap.add_argument("--inspect",action="store_true",help="Inspect repository without downloading")
    ap.add_argument("--search",default=None,metavar="QUERY",help="Search GitHub repositories")
    ap.add_argument("--list",action="store_true",help="List downloaded projects")
    ap.add_argument("--remove",default=None,metavar="NAME",help="Remove a downloaded project (asks YES)")
    ap.add_argument("--update",default=None,metavar="NAME",help="Re-download a project from its saved metadata")
    ap.add_argument("--remember",action="store_true",help="Save --dir/--lang as defaults")
    ap.add_argument("--lang",choices=["ar","en","auto"],default=None)
    ap.add_argument("--check",action="store_true",help="Check Termux environment")
    ap.add_argument("--setup-arabic",action="store_true",help="Install optional Arabic terminal text support")
    ap.add_argument("--version",action="version",version=f"ABU SAAD {VERSION}")
    args=ap.parse_args()
    default="ar" if (locale.getlocale()[0] or "").lower().startswith("ar") else "en"
    lang_choice = args.lang or config.get("lang") or "auto"
    LANG=default if lang_choice=="auto" else lang_choice
    if LANG=="ar" and not ARABIC_READY:
        print("Arabic terminal rendering packages missing. Install with:")
        print("python abu_saad.py --setup-arabic")
        print("Switching to English until installed.")
        LANG="en"
    if args.remember:
        save_config({"lang": lang_choice, "dir": args.dir or config.get("dir") or "~/abu-saad-projects"})
    if args.setup_arabic: setup_arabic(); return
    if args.check: environment(); return
    out=Path(args.dir or config.get("dir") or "~/abu-saad-projects").expanduser().resolve()
    out.mkdir(parents=True,exist_ok=True)
    if args.list: list_projects(out); return
    if args.remove: remove_project(out, args.remove); return
    if args.update: update_project(out, args.update, use_venv=args.venv); return
    if args.search is not None: search_repos(args.search); return
    if args.url:
        owner,repo,url_ref=parse_repo_with_ref(args.url)
        ref = args.ref or url_ref
        if args.inspect: inspect_repo(owner,repo,ref=ref)
        elif args.release: download_release(owner,repo,out,tag=args.release_tag or ref,expected_sha256=args.sha256)
        else: download_repo(owner,repo,out,ref=ref,expected_sha256=args.sha256,use_venv=args.venv,auto=not args.manual,assume_yes=args.yes,run_after=args.run or not args.manual)
        return
    while True:
        print("\n"+t("title")+" v"+VERSION)
        print("\n"+t("menu"))
        for n,key in [("1","m1"),("2","m2"),("6","m6"),("8","m8"),("7","m7"),("3","m3"),("4","m4"),("5","m5"),("0","m0")]:
            print(f"{n}) {t(key)}")
        try:
            choice=ask("pick")
        except EOFError:
            print("\nGoodbye — Abu Saad."); return
        if choice=="0": print("Goodbye — Abu Saad."); return
        try:
            if choice=="3": choose_language(default)
            elif choice=="4": environment()
            elif choice=="5": setup_arabic()
            elif choice=="6":
                items=search_repos(ask("search_q"))
                pick=ask("pick")
                if pick.isdigit() and 1<=int(pick)<=len(items):
                    owner,repo,_=parse_repo_with_ref(items[int(pick)-1]["html_url"])
                    download_repo(owner,repo,out,use_venv=args.venv)
            elif choice=="7":
                list_projects(out)
                name=ask("project_pick")
                if name:
                    action=ask("project_action")
                    if action=="1": update_project(out,name,use_venv=args.venv)
                    elif action=="2": remove_project(out,name)
            elif choice in ("1","2","8"):
                url=ask("url")
                if url:
                    owner,repo,ref=parse_repo_with_ref(url)
                    if choice=="1": download_repo(owner,repo,out,ref=ref,use_venv=args.venv,auto=True,run_after=True)
                    elif choice=="2": download_release(owner,repo,out,tag=ref)
                    else: inspect_repo(owner,repo,ref=ref)
            else:
                say("invalid"); continue
        except EOFError:
            return
        except Exception as e:
            print(f"{t('error')}: {clean(e)}")
        try: input("\nPress Enter to return to menu...")
        except EOFError: return

if __name__=="__main__":
    try: main()
    except KeyboardInterrupt: print("\nCancelled.")
    except urllib.error.HTTPError as e: print(f"{t('error')}: HTTP {e.code}"); sys.exit(1)
    except Exception as e: print(f"{t('error')}: {e}"); sys.exit(1)
