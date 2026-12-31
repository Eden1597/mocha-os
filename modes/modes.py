#!/usr/bin/env python3
"""Mocha OS — modalita' con un clic.

  modes.py concentrazione|gioco|presentazione|relax   attiva (o passa a) una modalita'
  modes.py off                                         la spegne e rimette tutto com'era
  modes.py status                                      mode=<nome o vuoto>

Ogni modalita' gira come servizio utente "mochaglass-mode": finche' e' acceso tiene
"Non disturbare", la modalita' gioco (GameMode) e il blocco della sospensione. Spento il
servizio, queste cose si liberano da sole; profilo energetico, luce notturna e
luminosita' tornano ai valori di prima.
"""
import json
import os
import shutil
import subprocess
import sys
import time
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HOME, ".local/state/mochaglass-mode.json")
UNIT = "mochaglass-mode"

CONFIG = os.path.join(HOME, ".config/mochaglass/modes.json")

# cosa fa ogni modalita' di base; Mocha Studio (sezione Modalita') puo' cambiarlo in CONFIG
BASE = {
    "concentrazione": {"title": trad("Concentrazione"), "icon": "view-visible", "dnd": True, "profile": "balanced"},
    "gioco":          {"title": trad("Gioco"), "icon": "input-gaming", "dnd": True, "gamemode": True,
                       "inhibit": True, "profile": "performance", "sched": "lavd"},
    "presentazione":  {"title": trad("Presentazione"), "icon": "video-display", "dnd": True,
                       "inhibit": True, "bright": 100},
    "relax":          {"title": trad("Relax"), "icon": "weather-clear-night", "profile": "power-saver",
                       "night": "true", "bright": 50},
}
KEYS = ("dnd", "gamemode", "inhibit", "profile", "night", "bright", "sched")
PROFILES = {"performance": trad("prestazioni al massimo"), "power-saver": trad("PC silenzioso"), "balanced": trad("profilo bilanciato")}


def describe(m):
    parts = []
    if m.get("profile"):
        parts.append(PROFILES.get(m["profile"], m["profile"]))
    if m.get("gamemode"):
        parts.append("GameMode")
    if m.get("inhibit"):
        parts.append(trad("schermo sempre acceso"))
    if m.get("night") == "true":
        parts.append(trad("luce calda"))
    elif m.get("night") == "false":
        parts.append(trad("senza luce notturna"))
    if m.get("bright"):
        parts.append(trad("luminosità %d%%") % m["bright"])
    if m.get("sched"):
        parts.append(trad("scheduler veloce"))
    if m.get("dnd"):
        parts.append(trad("niente notifiche"))
    text = ", ".join(parts) or trad("non cambia niente")
    return text[0].upper() + text[1:]


def configure(base, cfg):
    """La base con le scelte dell'utente: valori vuoti/0/False tolgono l'azione."""
    out = {}
    for mode, m in base.items():
        m = dict(m)
        for k, v in (cfg.get(mode) or {}).items():
            if k not in KEYS:
                continue
            if v in ("", 0, False, None):
                m.pop(k, None)
            else:
                m[k] = v
        m["what"] = describe(m)
        out[mode] = m
    return out


# ------------------------------------------------------------------ logica (testata)
def hold_cmd(mode):
    m = MODES[mode]
    cmd = ["systemd-run", "--user", "--unit=" + UNIT, "--collect", "--quiet",
           "--description=Modalita' " + m["title"] + " (Mocha OS)"]
    if m.get("inhibit"):
        cmd += ["systemd-inhibit", "--what=idle:sleep", "--who=Mocha OS",
                "--why=Modalita' " + m["title"], "--mode=block"]
    if m.get("gamemode"):
        cmd += ["gamemoderun"]
    return cmd + [sys.executable, os.path.abspath(__file__), "hold", mode]


def changes(mode, cur):
    m = MODES[mode]
    out = {}
    for k in ("profile", "night", "bright", "sched"):
        if k in m and cur.get(k) != m[k]:
            out[k] = m[k]
    return out


def saved_for(ch, cur):
    return {k: cur.get(k) for k in ch if cur.get(k) is not None}   # sched "" = torna al normale


def merge_saved(old, new):
    """Il "prima" e' quello di quando nessuna modalita' era accesa."""
    return {**new, **old}


def owns_brightness(state):
    return "bright" in MODES.get(state.get("mode", ""), {})


# ------------------------------------------------------------------ sistema
def load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return dict(default)


MODES = configure(BASE, load(CONFIG, {}))


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(data, fh, indent=1)
    os.replace(path + ".tmp", path)


def out(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    return r.stdout.strip()


def displays():
    return [l.strip() for l in out("busctl", "--user", "tree", "org.kde.ScreenBrightness", "--list").splitlines()
            if l.strip().rsplit("/", 1)[-1].startswith("display")]


def bright_get():
    for d in displays():
        try:
            mx = int(out("busctl", "--user", "get-property", "org.kde.ScreenBrightness", d,
                         "org.kde.ScreenBrightness.Display", "MaxBrightness").split()[-1])
            cur = int(out("busctl", "--user", "get-property", "org.kde.ScreenBrightness", d,
                          "org.kde.ScreenBrightness.Display", "Brightness").split()[-1])
            return round(cur * 100 / mx)
        except (ValueError, IndexError):
            continue
    return None


def bright_set(pct):
    sys.path.insert(0, os.path.join(HOME, ".local/share/mochaglass-accent"))
    try:
        import daycycle
        daycycle.set_brightness(pct, seconds=3)
    except Exception:
        pass


def current():
    return {
        "profile": (out("busctl", "get-property", "net.hadess.PowerProfiles", "/net/hadess/PowerProfiles",
                        "net.hadess.PowerProfiles", "ActiveProfile").split('"')[1:2] or [None])[0],
        "night": out("kreadconfig6", "--file", "kwinrc", "--group", "NightColor", "--key", "Active") or "false",
        "bright": bright_get(),
        "sched": sched_get(),
    }


def sched_get():
    """Scheduler sched_ext attivo ('' = quello normale del kernel). Senza scx installato: ''."""
    if not shutil.which("scxctl"):
        return ""
    try:                                        # se scx_loader non risponde non si blocca tutto
        o = subprocess.run(["scxctl", "get"], capture_output=True, text=True, timeout=2).stdout.lower()
    except subprocess.TimeoutExpired:
        return ""
    for name in ("lavd", "bpfland", "rusty", "flash", "cosmos", "p2dq"):
        if name in o and "not running" not in o and "no scx" not in o:
            return name
    return ""


def sched_set(name):
    if not shutil.which("scxctl"):
        return
    if name:
        verb = "switch" if sched_get() else "start"
        cmd = ["scxctl", verb, "--sched", name, "--mode", "gaming"]
    else:
        cmd = ["scxctl", "stop"]
    try:
        subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    except subprocess.TimeoutExpired:
        print("scx_loader non risponde: scheduler non cambiato", file=sys.stderr)


def apply(ch):
    if "profile" in ch:
        subprocess.run(["busctl", "set-property", "net.hadess.PowerProfiles", "/net/hadess/PowerProfiles",
                        "net.hadess.PowerProfiles", "ActiveProfile", "s", ch["profile"]], check=False)
    if "night" in ch:
        subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", "NightColor", "--key", "Active",
                        ch["night"]], check=False)
        subprocess.run(["busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"],
                       check=False)
    if ch.get("bright") is not None:
        bright_set(ch["bright"])
    if "sched" in ch:
        sched_set(ch["sched"])


def running():
    return subprocess.run(["systemctl", "--user", "is-active", "-q", UNIT + ".service"]).returncode == 0


def stop_unit():
    subprocess.run(["systemctl", "--user", "stop", UNIT + ".service"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(30):
        if not running():
            break
        time.sleep(0.1)


def hold(mode):
    """Gira dentro il servizio: tiene "Non disturbare" finche' non lo si ferma."""
    import signal
    if MODES[mode].get("dnd"):
        import dbus
        bus = dbus.SessionBus()
        n = bus.get_object("org.freedesktop.Notifications", "/org/freedesktop/Notifications")
        n.Inhibit("mochaglass-modes", trad("Modalita' ") + MODES[mode]["title"], dbus.Dictionary({}, signature="sv"),
                  dbus_interface="org.freedesktop.Notifications")
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
    while True:
        time.sleep(3600)


def sound(name):
    """Suoni Mocha 2 (se il file manca o i suoni sono spenti, niente). MOCHA_QUIET=1: silenzio."""
    if os.environ.get("MOCHA_QUIET") == "1":
        return
    subprocess.Popen([sys.executable, os.path.join(os.path.expanduser("~"), ".local/share/mochaglass-tools/suoni.py"), "play", name],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def notify(text):
    subprocess.run(["notify-send", "-a", "Mocha OS", "-i", "preferences-desktop-effects",
                    "-t", "2500", trad("Modalità"), text], check=False)


def start(mode, zitto=False):
    st = load(STATE, {})
    cur = current()
    ch = changes(mode, cur)
    # se un'altra modalita' aveva cambiato qualcosa che questa non tocca, lo si rimette a posto
    old = st.get("saved", {})
    back = {k: v for k, v in old.items() if k not in ch and k not in MODES[mode]}
    if not zitto:
        notify(MODES[mode]["title"] + ": " + MODES[mode]["what"])   # prima: dopo le notifiche tacciono
    sound("mocha-mode-" + mode)
    stop_unit()
    subprocess.run(hold_cmd(mode), check=False)
    apply(back)
    apply(ch)
    saved = merge_saved({k: v for k, v in old.items() if k not in back}, saved_for(ch, cur))
    save(STATE, {"mode": mode, "saved": saved, "since": int(time.time()), "ownsBright": "bright" in MODES[mode]})


def stop():
    st = load(STATE, {})
    stop_unit()
    apply(st.get("saved", {}))
    save(STATE, {})
    if st.get("mode"):
        notify(trad("Modalità %s spenta: tutto com'era") % MODES.get(st["mode"], {}).get("title", ""))
        sound("mocha-mode-off")


def main(argv):
    cmd = argv[0] if argv else "status"
    if cmd == "hold":
        hold(argv[1])
    elif cmd in MODES:
        start(cmd, "zitto" in argv[1:])          # zitto: lo racconta gia' qualcun altro (mt.py preparo)
    elif cmd == "off":
        stop()
    elif cmd == "toggle" and len(argv) > 1:
        (stop() if load(STATE, {}).get("mode") == argv[1] and running() else start(argv[1]))
    st = load(STATE, {})
    if st.get("mode") and not running():          # il servizio e' stato fermato da fuori
        st = {}
    print("mode=%s" % st.get("mode", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
