"""Scarica e installa file (AppImage, contenuti KDE Store) stampando l'avanzamento.

Eseguito come processo separato dalla coda di Mocha Store: stampa "NN%".
"""
import http.client
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

UA = {"User-Agent": "MochaStore/1.0"}


def data_home():
    return os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")


def check_url(url, allow_http=False):
    scheme = urllib.parse.urlsplit(url).scheme
    if scheme == "https" or (allow_http and scheme == "http"):
        return
    if scheme == "file" and os.environ.get("MOCHASTORE_ALLOW_FILE") == "1":  # solo test
        return
    raise ValueError(trad("indirizzo di download non sicuro: ") + url)


def download(url, dest, allow_http=False):
    check_url(url, allow_http)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done, last = 0, -1
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                pct = done * 100 // total
                if pct != last:
                    print("%d%%" % pct, flush=True)
                    last = pct
    if total and done != total:
        raise OSError("download interrotto: connection reset (%d di %d byte)" % (done, total))
    print("100%", flush=True)


def safe_extract(archive, dest):
    os.makedirs(dest, exist_ok=True)
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for m in z.namelist():
                target = os.path.realpath(os.path.join(dest, m))
                if not target.startswith(os.path.realpath(dest) + os.sep):
                    raise ValueError(trad("percorso non sicuro nell'archivio: ") + m)
            z.extractall(dest)
    else:
        with tarfile.open(archive) as t:
            t.extractall(dest, filter="data")


def install_kde(kind, url, filename):
    from mochastore.backends.kdestore import CATEGORIES
    if kind not in CATEGORIES:
        raise ValueError(trad("tipo sconosciuto: ") + kind)
    tmp = tempfile.mkdtemp(prefix="mochastore-")
    try:
        f = os.path.join(tmp, os.path.basename(filename) or "download")
        download(url, f)
        if kind == "plasmoids":
            subprocess.run(["kpackagetool6", "-t", "Plasma/Applet", "-i", f], check=True)
        elif kind == "global_themes":
            subprocess.run(["kpackagetool6", "-t", "Plasma/LookAndFeel", "-i", f], check=True)
        elif kind in ("icons", "cursors"):
            safe_extract(f, os.path.join(data_home(), "icons"))
        elif kind == "colors":
            dest = os.path.join(data_home(), "color-schemes")
            os.makedirs(dest, exist_ok=True)
            if f.endswith(".colors"):
                shutil.copy(f, dest)
            else:
                ex = os.path.join(tmp, "x")
                safe_extract(f, ex)
                for root, _d, files in os.walk(ex):
                    for n in files:
                        if n.endswith(".colors"):
                            shutil.copy(os.path.join(root, n), dest)
        print(trad("Installato: ") + filename, flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install_appimage(repo, name, icon, cats):
    from mochastore.backends import appimage as A
    req = urllib.request.Request("https://api.github.com/repos/%s/releases/latest" % repo, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        rel = json.load(r)
    asset = A.pick_asset(rel.get("assets") or [])
    if not asset:
        raise SystemExit(trad("Nessun file AppImage per x86_64 nell'ultima versione di ") + repo)
    path, desktop = A.paths(name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    download(asset["browser_download_url"], path + ".part")
    os.replace(path + ".part", path)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    icon_path = ""
    if icon:
        icon_path = os.path.join(data_home(), "icons", "appimage-%s.png" % A.slug(name))
        try:
            os.makedirs(os.path.dirname(icon_path), exist_ok=True)
            download(icon, icon_path)
        except OSError:
            icon_path = ""
    os.makedirs(os.path.dirname(desktop), exist_ok=True)
    with open(desktop, "w") as f:
        f.write(A.desktop_entry(name, path, icon_path, [c for c in cats.split(",") if c]))
    print(trad("Installato: ") + path, flush=True)


def remove_appimage(name):
    from mochastore.backends import appimage as A
    for p in A.paths(name) + (os.path.join(data_home(), "icons", "appimage-%s.png" % A.slug(name)),):
        if os.path.exists(p):
            os.remove(p)
    print(trad("Rimosso: ") + name, flush=True)


def install_github(repo):
    """Installa dall'ultima versione pubblicata su GitHub il file piu' adatto (vedi github.pick)."""
    from mochastore.backends import github as G
    from mochastore.backends import appimage as A
    rel = G.latest_release(repo)
    kind, asset = G.pick(rel.get("assets") or []) if rel else (None, None)
    if not kind and rel and G.windows_ready():
        asset = G.pick_windows(rel.get("assets") or [])
        kind = "windows" if asset else None
    if not kind:
        raise SystemExit(trad("%s non pubblica file pronti per Linux: aprilo su GitHub per le istruzioni.") % repo)
    name = repo.split("/")[1]
    version = rel.get("tag_name") or ""
    print(trad("Scarico %s %s (%s)") % (asset["name"], version, G.KIND_LABEL[kind]), flush=True)
    cache = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "mochastore", "github")
    os.makedirs(cache, exist_ok=True)
    f = os.path.join(cache, os.path.basename(asset["name"]))
    if kind == "appimage":
        path, desktop = A.paths(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        download(asset["browser_download_url"], path + ".part")
        os.replace(path + ".part", path)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        os.makedirs(os.path.dirname(desktop), exist_ok=True)
        with open(desktop, "w") as fh:
            fh.write(A.desktop_entry(name, path, "", []))
        G.save_manifest(repo, {"kind": kind, "version": version, "files": [path, desktop]})
        print(trad("Installato: ") + path, flush=True)
        return
    download(asset["browser_download_url"], f)
    try:
        if kind == "windows":
            # programma Windows: lo installa Mocha Windows (Wine) nel suo ambiente; il menu si aggiorna da solo
            r = subprocess.run([sys.executable, G.WIN_RUNNER, "install", f, "--name", name])
            if r.returncode:
                raise SystemExit(trad("Installazione Windows non riuscita (%d)") % r.returncode)
            G.save_manifest(repo, {"kind": kind, "version": version, "windows": name})
        elif kind == "rpm":
            # il pacchetto passa dal gestore di sistema (chiede la password): cosi' si aggiorna e si rimuove come gli altri
            r = subprocess.run(["pkexec", "dnf5", "-y", "install", f])
            if r.returncode:
                raise SystemExit(trad("Installazione annullata o non riuscita (%d)") % r.returncode)
            pkg = subprocess.run(["rpm", "-qp", "--qf", "%{NAME}", f], capture_output=True, text=True).stdout.strip()
            G.save_manifest(repo, {"kind": kind, "version": version, "package": pkg})
        elif kind == "flatpak":
            subprocess.run(["flatpak", "install", "--user", "-y", "--noninteractive", "--bundle", f], check=True)
            ref = subprocess.run(["flatpak", "info", "--show-ref", f], capture_output=True, text=True).stdout.strip()
            G.save_manifest(repo, {"kind": kind, "version": version, "ref": ref})
        else:
            ex = os.path.join(cache, "x-" + name)
            shutil.rmtree(ex, ignore_errors=True)
            safe_extract(f, ex)
            exe = G.executables(ex)
            if not exe:
                raise SystemExit(trad("Nell'archivio di %s non c'è un programma da avviare.") % repo)
            os.makedirs(G.BIN_DIR, exist_ok=True)
            done = []
            for p in exe[:6]:
                dest = os.path.join(G.BIN_DIR, os.path.basename(p))
                shutil.copy2(p, dest)
                os.chmod(dest, os.stat(dest).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                done.append(dest)
            shutil.rmtree(ex, ignore_errors=True)
            G.save_manifest(repo, {"kind": kind, "version": version, "files": done})
            print(trad("Comandi installati in ~/.local/bin: ") + ", ".join(os.path.basename(d) for d in done), flush=True)
    finally:
        if os.path.exists(f):
            os.remove(f)
    print(trad("Installato: %s %s") % (repo, version), flush=True)


def remove_github(repo):
    from mochastore.backends import github as G
    m = G.load_manifest(repo)
    if not m:
        raise SystemExit(trad("Non risulta installato da Mocha Store: ") + repo)
    if m["kind"] == "rpm" and m.get("package"):
        if subprocess.run(["pkexec", "dnf5", "-y", "remove", m["package"]]).returncode:
            raise SystemExit(trad("Rimozione annullata"))
    elif m["kind"] == "flatpak" and m.get("ref"):
        subprocess.run(["flatpak", "uninstall", "--user", "-y", "--noninteractive", m["ref"]], check=True)
    elif m["kind"] == "windows" and m.get("windows"):
        if subprocess.run([sys.executable, G.WIN_RUNNER, "remove", m["windows"]]).returncode:
            raise SystemExit(trad("«%s» c'è ancora: forse la disinstallazione è stata annullata.") % m["windows"])
    for p in m.get("files") or []:
        if os.path.exists(p):
            os.remove(p)
    os.remove(G.manifest_path(repo))
    print(trad("Rimosso: ") + repo, flush=True)


def main(argv):
    try:
        if argv[0] == "kde":
            install_kde(*argv[1:4])
        elif argv[0] == "appimage":
            install_appimage(*argv[1:5])
        elif argv[0] == "remove-appimage":
            remove_appimage(argv[1])
        elif argv[0] == "github":
            install_github(argv[1])
        elif argv[0] == "remove-github":
            remove_github(argv[1])
        else:
            raise SystemExit(trad("comando sconosciuto"))
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError,
            http.client.HTTPException) as e:
        print(trad("Errore: %s") % e, file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
