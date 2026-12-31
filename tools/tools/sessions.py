"""Sessioni con nome: "salva questo momento" e riaprilo quando vuoi (anche da Hover).

Una sessione ricorda le finestre aperte (app, posizione, schermo, desktop), i file usati nelle ultime
due ore e la modalita' accesa. Riaprendola: rimette la modalita', apre i file, avvia le app che mancano
e rimette ogni finestra al suo posto (con uno script KWin temporaneo).
    mt.py sessione salva <nome> | apri <nome> | elimina <nome> | elenco
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import unicodedata

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

DIR = os.path.join(core.CONF, "sessioni")
WINFILE = os.path.join(core.HOME, ".local/state/mochaglass-auto/finestre.json")
KWIN_DIR = os.path.join(core.HOME, ".cache/mochaglass-tools/kwin")
ACTIVITY_DB = os.path.join(core.HOME, ".local/share/kactivitymanagerd/resources/database")
MODES = os.path.join(core.HOME, ".local/share/mochaglass-modes/modes.py")
# pezzi del sistema che aprono finestre ma non sono app usate da qualcuno: un elenco solo, per Giornata, tempo d'uso e sessioni
SISTEMA = ("org.kde.plasmashell", "plasmashell", "org.kde.plasmawindowed", "org.kde.krunner", "org.kde.polkit-kde-authentication-agent-1",
           "ksmserver", "ksmserver-logout-greeter", "kscreenlocker_greet", "plasma-login-greeter", "org.freedesktop.impl.portal.desktop.kde",
           "xdg-desktop-portal-kde", "org.kde.ksecretd", "kwalletd6", "org.kde.ksshaskpass", "org.kde.kwin.killer", "org.kde.kde-open",
           "org.kde.xwaylandvideobridge", "xwaylandvideobridge")
SKIP_APPS = SISTEMA + ("org.kde.spectacle", "mochaglass-tools")


def is_system(app):
    """Finestre di sistema o senza un'app da riaprire (richieste di password, schermata di uscita, finestre di Python...)."""
    return app in SKIP_APPS or app.startswith(("python", "polkit")) or not app


APP_DIRS = [os.path.join(core.HOME, ".local/share/applications"),
            os.path.join(core.HOME, ".local/share/flatpak/exports/share/applications"),
            "/var/lib/flatpak/exports/share/applications", "/usr/local/share/applications", "/usr/share/applications"]


def desktop_path(app):
    """Il file .desktop di un'app a partire dal nome che dà KWin (es. org.telegram.desktop, firefox, steam)."""
    names = [app + ".desktop", app.lower() + ".desktop"]
    for d in APP_DIRS:
        for n in names:
            f = os.path.join(d, n)
            if os.path.isfile(f):
                return f
    for d in APP_DIRS:                      # altrimenti: l'app che dichiara quella classe di finestra
        try:
            entries = os.listdir(d)
        except OSError:
            continue
        for n in entries:
            if n.endswith(".desktop"):
                try:
                    text = open(os.path.join(d, n), encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                if re.search(r"^StartupWMClass=%s\s*$" % re.escape(app), text, re.M | re.I):
                    return os.path.join(d, n)
    return None


def launch_app(app):
    """Avvia un'app dal suo .desktop (percorso completo: con il solo nome KDE lo scambia per un sito e apre il browser)."""
    if is_system(app):
        return False
    f = desktop_path(app)
    if not f:
        return False
    subprocess.Popen(["kioclient", "exec", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return True

DUMP_JS = r"""
const out = workspace.windowList().filter(function (w) {
    return w.normalWindow && !w.skipTaskbar && w.desktopFileName;
}).map(function (w) {
    return { app: w.desktopFileName, caption: w.caption, x: w.frameGeometry.x, y: w.frameGeometry.y,
             w: w.frameGeometry.width, h: w.frameGeometry.height, output: w.output ? w.output.name : "",
             minimized: w.minimized, fullScreen: w.fullScreen, keepAbove: w.keepAbove,
             desktops: w.desktops.map(function (d) { return d.id; }) };
});
callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Windows", JSON.stringify(out));
"""

PLACE_JS = r"""
// Mocha OS: rimette al loro posto le finestre di una sessione (per %(secs)d secondi, poi si ferma).
const specs = %(specs)s;
const deadline = Date.now() + %(secs)d * 1000;
const used = [];
function place(w) {
    if (!w || !w.normalWindow || Date.now() > deadline) return;
    for (let i = 0; i < specs.length; i++) {
        const s = specs[i];
        if (used.indexOf(i) >= 0 || s.app !== w.desktopFileName) continue;
        used.push(i);
        if (s.desktops && s.desktops.length) {
            const ds = workspace.desktops.filter(function (d) { return s.desktops.indexOf(d.id) >= 0; });
            if (ds.length) w.desktops = ds;
        }
        w.frameGeometry = { x: s.x, y: s.y, width: s.w, height: s.h };
        if (s.keepAbove) w.keepAbove = true;
        if (s.minimized) w.minimized = true;
        return;
    }
}
workspace.windowList().forEach(place);
workspace.windowAdded.connect(function (w) {
    // aspetta che l'app abbia finito di sistemarsi da sola, poi la sposta
    w.mochaPlaceTimer = true;
    const t = new QTimer();
    t.singleShot = true; t.interval = 700;
    t.timeout.connect(function () { place(w); });
    t.start();
});
"""


# ------------------------------------------------------------------ logica (testata)
def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "sessione"


def to_launch(specs, running_apps):
    """App da avviare: quelle della sessione che non hanno gia' una finestra aperta (una volta sola)."""
    seen, out = set(), []
    for s in specs:
        a = s["app"]
        if a in running_apps or a in seen or is_system(a):
            continue
        seen.add(a)
        out.append(a)
    return out


XBEL = os.path.join(core.HOME, ".local/share/recently-used.xbel")


def xbel_files(text):
    """[(percorso, quando, app)] dal file dei documenti recenti (recently-used.xbel)."""
    import datetime
    import xml.etree.ElementTree as ET
    from urllib.parse import unquote
    out = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return out
    ns = "{http://www.freedesktop.org/standards/desktop-bookmarks}"
    for b in root.iter("bookmark"):
        href = b.get("href", "")
        if not href.startswith("file://"):
            continue
        best, app = 0, ""
        for key in ("added", "modified", "visited"):
            v = b.get(key)
            if v:
                try:
                    best = max(best, datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp())
                except ValueError:
                    pass
        for a in b.iter(ns + "application"):
            app = a.get("name", app)
        out.append((unquote(href[7:]), int(best), app))
    return out


def recent_files(since, until=None, limit=8, db=ACTIVITY_DB, xbel=XBEL):
    """File usati tra since e until (epoch): registro delle attivita' di KDE + documenti recenti.
    [(percorso, quando, app)], dal piu' recente."""
    until = until or time.time() + 1
    found = {}
    try:
        for path, t, app in xbel_files(open(xbel).read()):
            if since <= t <= until:
                found[path] = max(found.get(path, (0, ""))[0], t), app
    except OSError:
        pass
    try:
        c = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=2)
        rows = c.execute("SELECT targettedResource, MAX(start), initiatingAgent FROM ResourceEvent "
                         "WHERE start >= ? AND start <= ? AND (targettedResource LIKE '/%' OR targettedResource LIKE 'file:%') "
                         "GROUP BY targettedResource ORDER BY MAX(start) DESC", (int(since), int(until))).fetchall()
        c.close()
    except sqlite3.Error:
        rows = []
    for path, t, agent in rows:
        if path.startswith("file://"):
            from urllib.parse import unquote
            path = unquote(path[7:])
        if int(t) > found.get(path, (0, ""))[0]:
            found[path] = int(t), agent
    out = [(p, t, a) for p, (t, a) in sorted(found.items(), key=lambda kv: -kv[1][0])
           if os.path.isfile(p) and "/." not in p]
    return out[:limit]


# ------------------------------------------------------------------ KWin
def kwin_script(js, name):
    """Carica ed esegue uno script KWin temporaneo (sostituendo quello con lo stesso nome)."""
    os.makedirs(KWIN_DIR, exist_ok=True)
    path = os.path.join(KWIN_DIR, name + ".js")
    with open(path, "w") as fh:
        fh.write(js)
    q = ["qdbus-qt6", "org.kde.KWin", "/Scripting"]
    subprocess.run(q + ["org.kde.kwin.Scripting.unloadScript", name], capture_output=True, timeout=10)
    r = subprocess.run(q + ["org.kde.kwin.Scripting.loadScript", path, name], capture_output=True, text=True, timeout=10)
    sid = r.stdout.strip()
    if not sid.lstrip("-").isdigit() or int(sid) < 0:
        return False
    subprocess.run(["qdbus-qt6", "org.kde.KWin", "/Scripting/Script" + sid, "org.kde.kwin.Script.run"],
                   capture_output=True, timeout=10)
    return True


def kwin_unload(name):
    subprocess.run(["qdbus-qt6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", name],
                   capture_output=True, timeout=10)


def windows():
    """Finestre aperte adesso (le chiede a KWin; risponde tramite il servizio mochaglass-auto)."""
    before = os.path.getmtime(WINFILE) if os.path.exists(WINFILE) else 0
    if not kwin_script(DUMP_JS, "mochaglass-elenco-finestre"):
        return []
    for _ in range(40):
        if os.path.exists(WINFILE) and os.path.getmtime(WINFILE) > before:
            break
        time.sleep(0.1)
    kwin_unload("mochaglass-elenco-finestre")
    try:
        return [w for w in json.load(open(WINFILE)) if w["app"] not in SKIP_APPS]
    except (OSError, ValueError):
        return []


def current_mode():
    r = subprocess.run([sys.executable, MODES, "status"], capture_output=True, text=True, timeout=10)
    m = re.search(r"mode=(\w*)", r.stdout)
    return m.group(1) if m else ""


# ------------------------------------------------------------------ comandi
def path_of(name):
    return os.path.join(DIR, slug(name) + ".json")


def sessions():
    out = []
    if os.path.isdir(DIR):
        for f in sorted(os.listdir(DIR)):
            if f.endswith(".json"):
                s = core.load_json(os.path.join(DIR, f), None)
                if s:
                    s["key"] = f[:-5]
                    out.append(s)
    return sorted(out, key=lambda s: -s.get("saved", 0))


def save(name):
    name = name.strip() or time.strftime("Sessione del %d/%m %H:%M")
    wins = windows()
    files = [p for p, _, _ in recent_files(time.time() - 2 * 3600, limit=6)]
    data = {"name": name, "saved": int(time.time()), "windows": wins, "files": files, "mode": current_mode()}
    os.makedirs(DIR, exist_ok=True)
    core.save_json(path_of(name), data)
    core.notify(trad("Sessione salvata: ") + name,
                trad("%d finestre e %d file. Riaprila da Hover scrivendo «sessione %s».") % (len(wins), len(files), name),
                icon="document-save")
    return data


def find(name):
    p = path_of(name)
    if os.path.exists(p):
        return core.load_json(p, None)
    for s in sessions():               # anche per inizio del nome
        if slug(s["name"]).startswith(slug(name)):
            return s
    return None


def open_session(name):
    s = find(name)
    if not s:
        core.notify(trad("Sessione non trovata"), name, icon="dialog-warning")
        return False
    if s.get("mode"):
        subprocess.Popen([sys.executable, MODES, s["mode"]], start_new_session=True)
    running = {w["app"] for w in windows()}
    specs = s.get("windows", [])
    rimetti(specs)
    for f in s.get("files", []):
        if os.path.exists(f):
            subprocess.Popen(["xdg-open", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for app in to_launch(specs, running):
        launch_app(app)
    core.osd(trad("Sessione: ") + s["name"], "window-duplicate")
    return True


def rimetti(specs, secs=90):
    """Rimette le finestre al loro posto, anche quelle che si apriranno nei prossimi secondi."""
    if not specs:
        return
    kwin_script(PLACE_JS % {"specs": json.dumps(specs), "secs": secs}, "mochaglass-sessione")
    # lo script si toglie da solo dopo 2 minuti
    subprocess.Popen(["systemd-run", "--user", "--quiet", "--on-active=120", "--unit",
                      "mochaglass-sessione-pulizia-%d" % int(time.time()), "qdbus-qt6", "org.kde.KWin", "/Scripting",
                      "org.kde.kwin.Scripting.unloadScript", "mochaglass-sessione"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def delete(name):
    p = path_of(name)
    if os.path.exists(p):
        os.remove(p)
        return True
    return False


def main(cmd, args):
    verb = args[0] if args else "elenco"
    rest = " ".join(args[1:])
    if verb == "salva":
        save(rest)
    elif verb == "apri":
        return 0 if open_session(rest) else 1
    elif verb == "elimina":
        return 0 if delete(rest) else 1
    else:
        for s in sessions():
            print("%s\t%s\t%d finestre" % (s["name"], time.strftime("%d/%m %H:%M", time.localtime(s["saved"])),
                                           len(s.get("windows", []))))
    return 0
