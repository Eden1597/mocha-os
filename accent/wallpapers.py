#!/usr/bin/env python3
"""Sfondi a rotazione Mocha OS.

  wallpapers.py next                      sfondo successivo su tutti i monitor (diverso per ognuno)
  wallpapers.py config <on|off> <minuti> [cartella]   salva le preferenze e aggiorna il timer
  wallpapers.py status                    stato in formato chiave=valore

Cambiare sfondo modifica la configurazione di Plasma: il servizio mochaglass-accent se ne
accorge da solo e ricalcola accento, icone, cursore, GTK, Konsole, Firefox e la schermata
Spegni/Riavvia. Qui si aggiorna in più lo sfondo della schermata di blocco.
"""
import json, os, random, subprocess, sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import cartella_sfondi  # noqa: E402

HOME = os.path.expanduser("~")
CONF_DIR = os.path.join(HOME, ".config/mochaglass")
CONF = os.path.join(CONF_DIR, "wallpapers.json")
STATE = os.path.join(HOME, ".local/state/mochaglass-wallpapers.json")
UNIT_DIR = os.path.join(HOME, ".config/systemd/user")
EXT = (".png", ".jpg", ".jpeg", ".webp")
DEFAULT = {"enabled": False, "minutes": 60, "folder": cartella_sfondi()}


def load(path, default):
    try:
        with open(path) as fh:
            return {**default, **json.load(fh)}
    except (OSError, ValueError):
        return dict(default)


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(data, fh, indent=1)
    os.replace(path + ".tmp", path)


def pulito(path):
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("resolve_wallpaper", os.path.join(os.path.dirname(os.path.abspath(__file__)), "resolve-wallpaper.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.pulito(path)
    except (OSError, ImportError, AttributeError):
        return path


def plasma(script):
    r = subprocess.run(["gdbus", "call", "--session", "--dest", "org.kde.plasmashell",
                        "--object-path", "/PlasmaShell", "--method",
                        "org.kde.PlasmaShell.evaluateScript", script],
                       capture_output=True, text=True, timeout=20)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    out = r.stdout.strip()
    return out[2:-3] if out.startswith("('") else out


def screens():
    """Monitor con sfondo immagine: elenco di (indice desktop, immagine attuale)."""
    out = plasma('var ds=desktops(),o=[];for(var i=0;i<ds.length;i++){var d=ds[i];'
                 'if(d.screen<0||(d.wallpaperPlugin!="org.kde.image"&&d.wallpaperPlugin!="org.cristiano.mochavivo"))continue;'
                 'd.currentConfigGroup=["Wallpaper","org.kde.image","General"];'
                 'o.push(i+"@@"+d.readConfig("Image",""))}print(o.join("||"))')
    res = []
    for line in out.split("||"):
        if "@@" in line:
            i, img = line.split("@@", 1)
            img = img.replace("file://", "")
            res.append((int(i), os.readlink(img.rstrip("/")) if "/mochaglass-accent/nomi/" in img and os.path.islink(img.rstrip("/")) else img))
    return res


def images(folder):
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    return [os.path.join(folder, n) for n in names if n.lower().endswith(EXT)
            and os.path.isfile(os.path.join(folder, n))]


def day_pool(pool):
    """Se "segui la giornata" e' acceso, solo le immagini adatte al momento (daycycle.py)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "daycycle", os.path.join(os.path.dirname(os.path.abspath(__file__)), "daycycle.py"))
        dc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dc)
        return dc.filter_pool(pool) or pool
    except Exception as e:                      # la rotazione non deve mai fermarsi per questo
        print("giornata non disponibile:", e)
        return pool


def next_wallpaper():
    cfg = load(CONF, DEFAULT)
    pool = images(cfg["folder"])
    if not pool:
        print("nessuna immagine in", cfg["folder"]); return 1
    pool = day_pool(pool)
    st = load(STATE, {"queue": []})
    # coda mescolata: ogni immagine esce una volta prima di ripetersi
    queue = [p for p in st["queue"] if p in pool]
    scr = screens()
    current = {os.path.basename(img) for _, img in scr}
    picks = []
    for _ in scr:
        if not queue:
            queue = random.sample(pool, len(pool))
        # evita di rimettere la stessa immagine o la stessa su due monitor, se si può
        choice = next((p for p in queue if os.path.basename(p) not in current and p not in picks), queue[0])
        queue.remove(choice)
        picks.append(choice)
    picks = [pulito(p) for p in picks]
    js = []
    for (idx, _), img in zip(scr, picks):
        js.append('var d=desktops()[%d];d.currentConfigGroup=["Wallpaper","org.kde.image","General"];'
                  'd.writeConfig("Image",%s);'
                  'd.currentConfigGroup=["Wallpaper","org.cristiano.mochavivo","General"];'
                  'd.writeConfig("Image",%s);' % (idx, json.dumps("file://" + img), json.dumps("file://" + img)))
    plasma("".join(js))
    # schermata di blocco: lo sfondo del monitor principale
    lock = "file://" + picks[0]
    for key in ("Image", "PreviewImage"):
        subprocess.run(["kwriteconfig6", "--file", "kscreenlockerrc", "--group", "Greeter",
                        "--group", "Wallpaper", "--group", "org.kde.image", "--group", "General",
                        "--key", key, lock], check=False)
    st["queue"] = queue
    save(STATE, st)
    print("sfondi:", ", ".join(os.path.basename(p) for p in picks))
    return 0


def write_timer(cfg):
    os.makedirs(UNIT_DIR, exist_ok=True)
    with open(os.path.join(UNIT_DIR, "mochaglass-wallpapers.service"), "w") as fh:
        fh.write("[Unit]\nDescription=Sfondo successivo (Mocha OS)\n\n[Service]\nType=oneshot\n"
                 "ExecStart=/usr/bin/python3 %h/.local/share/mochaglass-accent/wallpapers.py next\n")
    with open(os.path.join(UNIT_DIR, "mochaglass-wallpapers.timer"), "w") as fh:
        fh.write("[Unit]\nDescription=Sfondi a rotazione (Mocha OS)\n\n[Timer]\n"
                 "OnActiveSec=%dmin\nOnUnitActiveSec=%dmin\nAccuracySec=30s\n\n"
                 "[Install]\nWantedBy=timers.target\n" % (cfg["minutes"], cfg["minutes"]))
    sc = lambda *a: subprocess.run(["systemctl", "--user", *a], check=False,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sc("daemon-reload")
    if cfg["enabled"]:
        sc("enable", "mochaglass-wallpapers.timer")
        sc("restart", "mochaglass-wallpapers.timer")
    else:
        sc("disable", "--now", "mochaglass-wallpapers.timer")


def config(args):
    cfg = load(CONF, DEFAULT)
    cfg["enabled"] = args[0] in ("on", "true", "1")
    cfg["minutes"] = max(1, min(24 * 60, int(float(args[1])))) if len(args) > 1 else cfg["minutes"]
    if len(args) > 2 and args[2].strip():
        cfg["folder"] = os.path.expanduser(args[2].replace("file://", ""))
    os.makedirs(cfg["folder"], exist_ok=True)
    save(CONF, cfg)
    write_timer(cfg)
    status()


def status():
    cfg = load(CONF, DEFAULT)
    print("enabled=%s" % ("on" if cfg["enabled"] else "off"))
    print("minutes=%d" % cfg["minutes"])
    print("folder=%s" % cfg["folder"])
    print("count=%d" % len(images(cfg["folder"])))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "next":
        return next_wallpaper()
    if cmd == "config":
        return config(sys.argv[2:])
    status()


if __name__ == "__main__":
    sys.exit(main() or 0)
