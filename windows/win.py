#!/usr/bin/env python3
"""Mocha Windows: programmi Windows su Mocha OS, senza pensieri.

Usa Wine (pacchetto di Fedora) in un ambiente tutto suo (~/.local/share/mochaglass-windows/prefix),
separato dal resto. Quando un installer crea collegamenti nel menu Start, Wine li mette da solo
nel menu di Mocha OS (cartella «Wine»): i programmi installati si aprono come tutte le altre app.

  win.py stato                         Wine c'e'? ambiente pronto? (chiave=valore)
  win.py install FILE [--name NOME]    installa un .exe / .msi (anche portatile: .zip con un .exe dentro)
  win.py run FILE.exe                  avvia un programma Windows (doppio clic sui .exe)
  win.py apps                          programmi installati (dal registro di disinstallazione)
  win.py remove NOME                   disinstalla (apre il programma di disinstallazione di Windows)
  win.py configura                     impostazioni di Wine (winecfg)

Sicurezza: un programma Windows qui ha gli stessi permessi dei tuoi file, come ogni altra app.
Installa solo programmi di cui ti fidi.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".local/share/mochaglass-windows")
PREFIX = os.path.join(BASE, "prefix")
PORTABLE = os.path.join(BASE, "portatili")
STATE = os.path.join(BASE, "installati.json")


def env():
    e = dict(os.environ, WINEPREFIX=PREFIX, WINEARCH="win64", WINEDEBUG="-all")
    e.pop("LD_PRELOAD", None)
    return e


def notify(title, body, icon="wine"):
    subprocess.run(["notify-send", "-a", "Mocha Windows", "-i", icon, title, body], capture_output=True)


def need_wine():
    if shutil.which("wine"):
        return True
    notify("Mocha Windows non è ancora attivo",
           "Serve Wine: lancia una volta «sudo bash ~/.local/share/mochaglass-fixes/mocha-windows.sh».", "dialog-warning")
    print("Wine non installato", file=sys.stderr)
    return False


def ensure_prefix():
    if os.path.exists(os.path.join(PREFIX, "system.reg")):
        return
    os.makedirs(BASE, exist_ok=True)
    notify("Preparo Mocha Windows", "Prima volta: creo l'ambiente Windows (circa un minuto).")
    subprocess.run(["wineboot", "--init"], env=env(), capture_output=True, timeout=600)
    # carattere e tema leggibili; nessuna associazione dei file di Linux a programmi Windows
    subprocess.run(["wine", "reg", "add", r"HKCU\Software\Wine\FileOpenAssociations", "/v", "Enable", "/d", "N", "/f"],
                   env=env(), capture_output=True, timeout=60)


def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(st):
    os.makedirs(BASE, exist_ok=True)
    with open(STATE + ".tmp", "w") as f:
        json.dump(st, f, indent=1)
    os.replace(STATE + ".tmp", STATE)


def slug(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") or "programma"


def desktop_entry(name, exe):
    """Voce di menu per un programma portatile (gli installer veri le creano da soli)."""
    apps = os.path.join(HOME, ".local/share/applications")
    os.makedirs(apps, exist_ok=True)
    path = os.path.join(apps, "mochawin-%s.desktop" % slug(name))
    with open(path, "w") as f:
        f.write("[Desktop Entry]\nType=Application\nName=%s\nComment=Programma Windows (Mocha Windows)\n"
                "Exec=python3 %s run \"%s\"\nIcon=wine\nCategories=Wine;\nX-Mocha-Windows=true\n"
                % (name, os.path.abspath(__file__), exe))
    subprocess.run(["update-desktop-database", apps], capture_output=True)
    return path


def install(path, name=None):
    if not need_wine():
        return 2
    path = os.path.abspath(path)
    name = name or re.sub(r"(?i)[-_ ]?(setup|installer|install|x64|win64|amd64)?[-_ ]?v?[\d.]*\.(exe|msi|zip)$", "",
                          os.path.basename(path)) or os.path.basename(path)
    ensure_prefix()
    st = load_state()
    low = path.lower()
    if low.endswith(".zip"):           # programma portatile: si estrae e si crea la voce di menu
        dest = os.path.join(PORTABLE, slug(name))
        shutil.rmtree(dest, ignore_errors=True)
        with zipfile.ZipFile(path) as z:
            for m in z.namelist():
                t = os.path.realpath(os.path.join(dest, m))
                if not t.startswith(os.path.realpath(dest) + os.sep):
                    raise SystemExit("Archivio non sicuro: " + m)
            z.extractall(dest)
        exes = [os.path.join(r, n) for r, _d, fs in os.walk(dest) for n in fs
                if n.lower().endswith(".exe") and not re.search(r"unins|setup|update|crash", n, re.I)]
        if not exes:
            raise SystemExit("Nell'archivio non c'e' un programma .exe")
        exes.sort(key=lambda p: (p.count(os.sep), -os.path.getsize(p)))
        st[name] = {"portable": dest, "desktop": desktop_entry(name, exes[0])}
        save_state(st)
        notify("Installato", "%s è nel menu delle app." % name)
        return 0
    notify("Installo %s" % name, "Segui la finestra di installazione: alla fine lo trovi nel menu delle app.")
    cmd = ["wine", "msiexec", "/i", path] if low.endswith(".msi") else ["wine", path]
    r = subprocess.run(cmd, env=env())
    subprocess.run(["wineserver", "-w"], env=env(), timeout=600)
    st[name] = {"installer": os.path.basename(path)}
    save_state(st)
    notify("Installazione finita" if r.returncode == 0 else "Installazione terminata con un avviso",
           "%s: lo trovi nel menu delle app, in «Wine»." % name)
    return 0 if r.returncode == 0 else 1


def run(path):
    if not need_wine():
        return 2
    ensure_prefix()
    path = os.path.abspath(path)
    if path.lower().endswith(".msi"):
        return install(path)
    os.chdir(os.path.dirname(path))
    return subprocess.run(["wine", path], env=env()).returncode


def apps():
    if not shutil.which("wine") or not os.path.exists(PREFIX):
        return []
    r = subprocess.run(["wine", "uninstaller", "--list"], env=env(), capture_output=True, text=True, timeout=60)
    out = []
    for line in r.stdout.splitlines():
        m = re.match(r"\{?([^}|]+)\}?\|\|\|(.+)", line.strip())
        if m:
            out.append({"id": m.group(1), "name": m.group(2)})
    for name, v in load_state().items():
        if v.get("portable"):
            out.append({"id": "portable:" + name, "name": name})
    return out


def remove(name):
    st = load_state()
    v = st.get(name, {})
    if v.get("portable"):
        shutil.rmtree(v["portable"], ignore_errors=True)
        if v.get("desktop") and os.path.exists(v["desktop"]):
            os.remove(v["desktop"])
        st.pop(name, None)
        save_state(st)
        return 0
    if not need_wine():
        return 2
    # programma installato: si apre il suo disinstallatore (Wine trova il nome nel registro)
    match = [a for a in apps() if name.lower() in a["name"].lower()]
    if match:
        subprocess.run(["wine", "uninstaller", "--remove", "{%s}" % match[0]["id"].strip("{}")], env=env())
    else:
        subprocess.run(["wine", "uninstaller"], env=env())
    st.pop(name, None)
    save_state(st)
    return 0


def status():
    print("wine=%s" % ("si" if shutil.which("wine") else "no"))
    print("ambiente=%s" % ("pronto" if os.path.exists(os.path.join(PREFIX, "system.reg")) else "da creare"))
    print("programmi=%d" % len(load_state()))


def main(a):
    cmd = a[0] if a else "stato"
    if cmd == "install" and len(a) >= 2:
        name = a[a.index("--name") + 1] if "--name" in a else None
        return install(a[1], name)
    if cmd == "run" and len(a) >= 2:
        return run(a[1])
    if cmd == "apps":
        print(json.dumps(apps(), ensure_ascii=False))
        return 0
    if cmd == "remove" and len(a) >= 2:
        return remove(a[1])
    if cmd == "configura":
        return subprocess.run(["winecfg"], env=env()).returncode if need_wine() else 2
    status()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
