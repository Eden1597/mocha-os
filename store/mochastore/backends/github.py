"""Strumenti da GitHub: ricerca dei progetti e installazione dall'ultima versione pubblicata.

Per ogni progetto si sceglie il file più adatto a Fedora, in quest'ordine:
  rpm (x86_64 o noarch)  ->  Flatpak (.flatpak)  ->  AppImage  ->  programma da terminale (archivio per Linux x86_64)
Se il progetto non pubblica niente per Linux, resta il pulsante per aprire la sua pagina.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

API = "https://api.github.com"
REPO_RE = re.compile(r"^[\w.-]+/[\w.-]+$")
KIND_LABEL = {"rpm": trad("Pacchetto RPM"), "flatpak": "Flatpak", "appimage": "AppImage", "binary": trad("Da terminale"),
              "windows": trad("Programma Windows")}
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "mochastore", "github-info")
CACHE_TTL = 12 * 3600
WIN_RUNNER = os.path.expanduser("~/.local/share/mochaglass-windows/win.py")
BIN_DIR = os.path.expanduser("~/.local/bin")
MANIFESTS = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "mochastore", "github")


def token():
    """Token di GitHub se c'è (GITHUB_TOKEN o `gh auth login`): alza i limiti di ricerca. Facoltativo."""
    t = os.environ.get("GITHUB_TOKEN", "").strip()
    if t or not shutil.which("gh"):
        return t
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def get(path, timeout=20):
    headers = {"User-Agent": "MochaStore/1.0", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    t = token()
    if t:
        headers["Authorization"] = "Bearer " + t
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def search_path(query):
    q = query.strip()
    return "/search/repositories?" + urllib.parse.urlencode({"q": q + " in:name,description,topics fork:false archived:false",
                                                            "sort": "stars", "order": "desc", "per_page": 15})


def parse_search(data):
    out = []
    for it in (data or {}).get("items") or []:
        if not isinstance(it, dict) or not REPO_RE.match(str(it.get("full_name", ""))):
            continue
        out.append(dict(repo=it["full_name"], name=it.get("name") or it["full_name"],
                        summary=(it.get("description") or "").strip()[:180], stars=int(it.get("stargazers_count") or 0),
                        avatar=((it.get("owner") or {}).get("avatar_url") or "") + ("&s=64" if "?" in ((it.get("owner") or {}).get("avatar_url") or "") else "?s=64"),
                        url=it.get("html_url") or "https://github.com/" + it["full_name"],
                        language=it.get("language") or "", topics=list(it.get("topics") or [])[:5]))
    return out


def _x64(name):
    return re.search(r"x86[_-]64|amd64|x64", name, re.I) and not re.search(r"arm|aarch64|riscv|i[36]86|ppc|s390", name, re.I)


def _not_other_arch(name):
    return not re.search(r"arm|aarch64|riscv|i[36]86|ppc|s390", name, re.I)


def pick(assets):
    """Il file da installare -> (tipo, asset) oppure (None, None)."""
    names = [(a, a.get("name", "")) for a in assets if isinstance(a, dict) and a.get("browser_download_url")]
    low = lambda n: n.lower()  # noqa: E731
    rpms = [(a, n) for a, n in names if low(n).endswith(".rpm") and not low(n).endswith(".src.rpm")
            and (re.search(r"x86_64|noarch", n) or _not_other_arch(n))]
    if rpms:
        # meglio un rpm per Fedora (fc4x / fedora) se ce n'è più d'uno
        rpms.sort(key=lambda p: (not re.search(r"fc\d+|fedora", low(p[1])), not re.search(r"x86_64", p[1])))
        return "rpm", rpms[0][0]
    for kind, ext in (("flatpak", ".flatpak"), ("appimage", ".appimage")):
        c = [(a, n) for a, n in names if low(n).endswith(ext) and _not_other_arch(n)]
        if c:
            c.sort(key=lambda p: not _x64(p[1]))
            return kind, c[0][0]
    archives = [(a, n) for a, n in names if re.search(r"\.(tar\.gz|tgz|tar\.xz|tar\.bz2|zip)$", low(n))
                and re.search(r"linux", low(n)) and _x64(n) and not re.search(r"musl", low(n))]
    archives += [(a, n) for a, n in names if re.search(r"\.(tar\.gz|tgz|tar\.xz|zip)$", low(n))
                 and re.search(r"linux", low(n)) and _x64(n)]
    if archives:
        return "binary", archives[0][0]
    return None, None


# ---- per quali sistemi e' un progetto, e se si puo' installare davvero
PLATFORM_RULES = [
    ("Linux", r"\.(rpm|deb|appimage|flatpak|snap)$|linux"),
    ("Windows", r"\.(exe|msi|msix|appx)$|win(dows)?[-_.]?(x64|x86|64|32)?|win64|win32"),
    ("macOS", r"\.(dmg|pkg)$|darwin|mac(os|osx)?[-_.]|apple"),
    ("Android", r"\.apk$|android"),
]
TOPIC_PLATFORM = {"linux": "Linux", "windows": "Windows", "macos": "macOS", "osx": "macOS", "android": "Android",
                  "ios": "iOS", "web": "Web", "browser-extension": "Web", "chrome-extension": "Web"}


def platforms(assets, topics=()):
    """Sistemi per cui il progetto pubblica file (dai nomi dei file), altrimenti dagli argomenti."""
    found = []
    for a in assets or []:
        n = str((a or {}).get("name", "")).lower()
        if n.endswith((".sha256", ".sig", ".asc", ".txt", ".json", ".yml", ".blockmap", ".sbom")):
            continue
        for label, rx in PLATFORM_RULES:
            if label not in found and re.search(rx, n):
                found.append(label)
    if not found:
        for t in topics or []:
            lab = TOPIC_PLATFORM.get(str(t).lower())
            if lab and lab not in found:
                found.append(lab)
    order = ["Linux", "Windows", "macOS", "Android", "iOS", "Web"]
    return sorted(found, key=order.index)


def pick_windows(assets):
    """Installer Windows (msi, setup.exe) a 64 bit o neutro -> asset o None."""
    c = [a for a in assets or [] if isinstance(a, dict) and a.get("browser_download_url")
         and re.search(r"\.(msi|exe)$", a.get("name", ""), re.I)
         and not re.search(r"arm64|aarch64|ia32|x86(?!_64)|win32|32[-_]?bit", a.get("name", ""), re.I)]
    c.sort(key=lambda a: (not a["name"].lower().endswith(".msi"), not re.search(r"setup|install", a["name"], re.I),
                          not _x64(a["name"])))
    return c[0] if c else None


def windows_ready():
    return bool(shutil.which("wine")) and os.path.exists(WIN_RUNNER)


def info_from_release(rel, topics=()):
    assets = (rel or {}).get("assets") or []
    kind, asset = pick(assets)
    if not kind and windows_ready():
        w = pick_windows(assets)
        if w:
            kind, asset = "windows", w
    return {"platforms": platforms(assets, topics), "kind": kind or "", "file": (asset or {}).get("name", ""),
            "version": (rel or {}).get("tag_name", "") or "", "hasRelease": bool(assets)}


def inspect(repo, topics=(), now=None):
    """Informazioni di installazione di un progetto, con cache su disco (la ricerca anonima e' limitata)."""
    import time
    now = now or time.time()
    path = os.path.join(CACHE, repo.replace("/", "__") + ".json")
    try:
        with open(path) as f:
            c = json.load(f)
        if now - c.get("t", 0) < CACHE_TTL and c.get("winReady") == windows_ready():
            return c["info"]
    except (OSError, ValueError, KeyError):
        pass
    info = info_from_release(latest_release(repo), topics)
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"t": now, "info": info, "winReady": windows_ready()}, f)
    return info


def latest_release(repo):
    """Ultima versione stabile con dei file (alcuni progetti non segnano «latest»)."""
    if not REPO_RE.match(repo):
        raise ValueError(trad("progetto non valido: ") + repo)
    try:
        rel = get("/repos/%s/releases/latest" % repo)
        if rel.get("assets"):
            return rel
    except OSError:
        pass
    for rel in get("/repos/%s/releases?per_page=10" % repo):
        if not rel.get("draft") and not rel.get("prerelease") and rel.get("assets"):
            return rel
    return None


def install_cmd(repo):
    return [sys.executable, "-m", "mochastore.backends.fetch", "github", repo]


def remove_cmd(repo):
    return [sys.executable, "-m", "mochastore.backends.fetch", "remove-github", repo]


def manifest_path(repo):
    return os.path.join(MANIFESTS, repo.replace("/", "__") + ".json")


def installed(repo):
    return os.path.exists(manifest_path(repo))


def save_manifest(repo, data):
    os.makedirs(MANIFESTS, exist_ok=True)
    with open(manifest_path(repo), "w") as f:
        json.dump(dict(data, repo=repo), f, indent=2)


def load_manifest(repo):
    try:
        with open(manifest_path(repo)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def executables(folder):
    """File eseguibili (ELF o script) dentro un archivio estratto, esclusi documenti e librerie."""
    out = []
    for root, _dirs, files in os.walk(folder):
        for n in files:
            p = os.path.join(root, n)
            if os.path.islink(p) or n.endswith((".so", ".md", ".txt", ".1", ".gz", ".json", ".yml", ".yaml", ".toml")):
                continue
            try:
                with open(p, "rb") as f:
                    head = f.read(4)
            except OSError:
                continue
            if head == b"\x7fELF" or (head[:2] == b"#!" and os.access(p, os.X_OK)):
                out.append(p)
    return sorted(out, key=lambda p: (p.count(os.sep), p))
