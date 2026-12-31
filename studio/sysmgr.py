"""Sezione "Store e avvio" di Mocha Studio: aggiornamenti, icona nel pannello, snapshot, avvio.

Logica pura (i comandi si passano come `run`, per i test); l'oggetto QML e' in sysmgr_qt.py.
"""
import json
import os
import re
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
STORE_DIR = os.path.join(HOME, ".local/share/mochaglass-store")
FIXES = os.path.join(HOME, ".local/share/mochaglass-fixes")
BOOT_DIR = os.path.join(FIXES, "boot")
ACCENT_FILE = os.path.join(HOME, ".local/share/mochaglass-accent/current")
PLYMOUTH_CONF = "/usr/share/plymouth/themes/mochaglass/mochaglass.plymouth"
WIDGET = "org.cristiano.mochaupdates"
BOOT_SETUP_CMD = "sudo bash ~/.local/share/mochaglass-fixes/boot/boot-setup.sh"
SNAP_SETUP_CMD = "sudo bash ~/.local/share/mochaglass-fixes/snapshots-setup.sh"

if STORE_DIR not in sys.path:
    sys.path.append(STORE_DIR)


def _run(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=cwd)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 127, ""


# ---------------------------------------------------------------- aggiornamenti
def update_counts(run=_run):
    """Stesso conteggio di Mocha Store e del widget del pannello."""
    code, out = run(["python3", "-m", "mochastore.count"], cwd=STORE_DIR)
    try:
        if code == 0:
            return json.loads(out.strip())
    except ValueError:
        pass
    return dict(rpm=0, flatpak=0, offline=0, error=trad("controllo non riuscito"))


# ---------------------------------------------------------------- snapshot
def snapshots(limit=6):
    """(attive, ultime snapshot): usa lo stesso codice di Mocha Store."""
    try:
        from mochastore.backends import rpm as R
    except ImportError:
        return False, []
    snaps = R.list_snapshots()
    return (bool(snaps) or R.snapshots_ready()), snaps[:limit]


def snapshot_now(desc=trad("Mocha Studio: snapshot manuale"), run=_run):
    code, _ = run(["snapper", "-c", "root", "create", "-t", "single", "-c", "number",
                   "-u", "important=yes", "-d", desc])
    return code == 0


# ---------------------------------------------------------------- avvio
def plymouth_accent(path=PLYMOUTH_CONF):
    try:
        with open(path) as fh:
            m = re.search(r"^ProgressBarForegroundColor=0x([0-9a-fA-F]{6})", fh.read(), re.M)
    except OSError:
        return ""
    return "#" + m.group(1).lower() if m else ""


def _read(path):
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return ""


def boot_state(run=_run, plymouth_conf=PLYMOUTH_CONF, accent_file=ACCENT_FILE):
    _, out = run(["plymouth-set-default-theme"])
    installed = out.strip() == "mochaglass"
    acc, cur = plymouth_accent(plymouth_conf), _read(accent_file).lower()
    return dict(installed=installed, accent=acc, current=cur,
                stale=installed and bool(acc) and bool(cur) and acc != cur)


def regenerate_boot(run=_run):
    """Ridisegna i temi di avvio con l'accento attuale (nella cartella utente: installa boot-setup.sh)."""
    code, _ = run(["python3", os.path.join(BOOT_DIR, "make-boot-theme.py")])
    return code == 0


# ---------------------------------------------------------------- icona nel pannello
def widget_query_js():
    return ('var n=0; panels().forEach(function(p){ p.widgets().forEach(function(w){ '
            'if (w.type=="%s") n++ }) }); print(n>0 ? "1" : "0")' % WIDGET)


def widget_set_js(on):
    if on:
        # nel pannello dell'area di notifica, se non c'e' gia'
        return ('var have=false; panels().forEach(function(p){ p.widgets().forEach(function(w){ '
                'if (w.type=="%s") have=true }) }); if (!have) { var done=false; '
                'panels().forEach(function(p){ if (done) return; p.widgets().forEach(function(w){ '
                'if (!done && w.type=="org.kde.plasma.systemtray") { p.addWidget("%s"); done=true } }) }); '
                'if (!done && panels().length) panels()[0].addWidget("%s") }' % (WIDGET, WIDGET, WIDGET))
    return ('panels().forEach(function(p){ p.widgets().forEach(function(w){ '
            'if (w.type=="%s") w.remove() }) })' % WIDGET)


def parse_present(out):
    return out.strip() == "1"


def plasma_js(js, run=_run):
    return run(["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", js])


def widget_present(run=_run):
    _, out = plasma_js(widget_query_js(), run)
    return parse_present(out)


def set_widget(on, run=_run):
    plasma_js(widget_set_js(on), run)
