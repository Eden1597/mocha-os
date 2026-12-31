"""Sfondi di tutti i monitor da un'unica pagina: uno per monitor, lo stesso ovunque o uno esteso.

Plasma da' ogni monitor con la sua posizione (screenGeometry): per lo sfondo esteso l'immagine
riempie l'area complessiva senza deformarsi (ritaglio centrale) e viene tagliata in un pezzo per
monitor, salvato in ~/.local/share/mochaglass-accent/span. Si applica tutto con un solo script
Plasma; accento e lockscreen seguono da soli (segnale wallpaperChanged)."""
import hashlib, importlib.util, json, os, re, subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import cartella_sfondi, trad, voce  # noqa: E402

H = os.path.expanduser("~")
ACC = os.path.join(H, ".local/share/mochaglass-accent")
SPAN_DIR = os.path.join(ACC, "span")
GALLERY_DIRS = [("Mocha OS", os.path.join(H, ".local/share/mochaglass-sfondi")),
                ("/".join(cartella_sfondi().rsplit("/", 2)[1:]), cartella_sfondi()),
                (trad("I miei sfondi"), os.path.join(H, ".local/share/wallpapers")),
                (trad("Sfondi KDE"), "/usr/share/wallpapers")]
EXT = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".jxl")

SCREENS_JS = (
    'var o=[];for(var i=0;i<screenCount;i++){var g=screenGeometry(i);'
    'o.push({id:i,x:g.x,y:g.y,w:g.width,h:g.height,image:""})}'
    'var ds=desktops();for(var j=0;j<ds.length;j++){var d=ds[j];'
    'if(d.screen<0||d.screen>=o.length)continue;'
    'd.currentConfigGroup=["Wallpaper","org.kde.image","General"];o[d.screen].image=d.readConfig("Image","")}'
    'print(JSON.stringify(o))')


def _resolver():
    spec = importlib.util.spec_from_file_location("resolve_wallpaper", os.path.join(ACC, "resolve-wallpaper.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def resolve(path):
    """Sfondo (file o pacchetto KDE) -> file immagine da mostrare."""
    try:
        return _resolver().resolve(path) or ""
    except (OSError, ImportError):
        return path if os.path.isfile(path) else ""


def _vero(link):
    """Il file scelto, com'era scritto: solo il nostro collegamento, non gli altri che attraversa."""
    try:
        return os.readlink(link.rstrip("/"))
    except OSError:
        return link.rstrip("/")


def plasma(js):
    """Esegue uno script di Plasma e ne restituisce l'output (print)."""
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    res = bus.call_sync("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript",
                        GLib.Variant("(s)", (js,)), GLib.VariantType("(s)"), Gio.DBusCallFlags.NONE, 10000, None)
    return res.unpack()[0]


def parse_screens(text):
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return []
    out = []
    for s in data:
        img = re.sub(r"^file://", "", s.get("image", "") or "")
        if img.startswith(os.path.join(ACC, "nomi") + "/"):       # nome con # ? %: quello che ha scelto lui
            img = _vero(img) + ("/" if img.endswith("/") else "")
        out.append({"id": int(s["id"]), "x": int(s["x"]), "y": int(s["y"]), "w": int(s["w"]), "h": int(s["h"]),
                    "image": img})
    return sorted(out, key=lambda s: (s["x"], s["y"]))


def screens():
    scr = parse_screens(plasma(SCREENS_JS))
    for s in scr:
        s["file"] = resolve(s["image"]) if s["image"] else ""
    return scr


def span_crops(scr, iw, ih):
    """Ritaglio (x, y, w, h) nell'immagine per ogni monitor: l'immagine copre l'area complessiva
    dei monitor senza deformarsi, centrata."""
    bx = min(s["x"] for s in scr); by = min(s["y"] for s in scr)
    bw = max(s["x"] + s["w"] for s in scr) - bx
    bh = max(s["y"] + s["h"] for s in scr) - by
    k = max(bw / iw, bh / ih)                     # pixel dell'area per pixel dell'immagine
    ox = (iw * k - bw) / 2; oy = (ih * k - bh) / 2
    out = {}
    for s in scr:
        out[s["id"]] = (round((s["x"] - bx + ox) / k), round((s["y"] - by + oy) / k),
                        round(s["w"] / k), round(s["h"] / k))
    return out


def make_span(img, scr, out_dir=SPAN_DIR):
    """Un pezzo dell'immagine per monitor, gia' della sua risoluzione."""
    size = subprocess.run(["magick", "identify", "-format", "%w %h", img + "[0]"],
                          capture_output=True, text=True, check=True).stdout.split()
    iw, ih = int(size[0]), int(size[1])
    os.makedirs(out_dir, exist_ok=True)
    tag = hashlib.sha1(("%s|%d|%s" % (os.path.realpath(img), os.stat(img).st_mtime_ns,
                                       [(s["x"], s["y"], s["w"], s["h"]) for s in scr])).encode()).hexdigest()[:12]
    out = {}
    for sid, (x, y, w, h) in span_crops(scr, iw, ih).items():
        s = next(t for t in scr if t["id"] == sid)
        dst = os.path.join(out_dir, "span-%s-%d.jpg" % (tag, sid))
        if not os.path.exists(dst):
            tmp = "%s.%d.tmp.jpg" % (dst, os.getpid())    # due insieme (temi.py scorta e applica) non si pestano i piedi
            subprocess.run(["magick", img + "[0]", "-crop", "%dx%d+%d+%d" % (w, h, x, y), "+repage",
                            "-resize", "%dx%d!" % (s["w"], s["h"]), "-quality", "92", tmp],
                           check=True, capture_output=True)
            os.replace(tmp, dst)
        out[sid] = dst
    # i pezzi di sfondi estesi precedenti non servono piu'
    for f in os.listdir(out_dir):
        if f.startswith("span-") and tag not in f:
            try:
                os.remove(os.path.join(out_dir, f))
            except OSError:
                pass
    return out


def plan(mode, picks, scr):
    """{id monitor: sfondo} da applicare. picks: per -> {"0": path, ...}; same -> {"all": path}."""
    if mode == "same":
        return {s["id"]: picks["all"] for s in scr} if picks.get("all") else {}
    return {s["id"]: picks[str(s["id"])] for s in scr if picks.get(str(s["id"]))}


def small_warning(img, mode, scr):
    """Avviso se l'immagine e' molto piu' piccola di cio' che deve coprire (sembrera' sgranata)."""
    if not scr:
        return ""
    try:
        w, h = map(int, subprocess.run(["magick", "identify", "-format", "%w %h", img + "[0]"],
                                       capture_output=True, text=True, check=True).stdout.split())
    except (subprocess.CalledProcessError, ValueError, OSError):
        return ""
    if mode == "span":
        nw = max(s["x"] + s["w"] for s in scr) - min(s["x"] for s in scr)
        nh = max(s["y"] + s["h"] for s in scr) - min(s["y"] for s in scr)
    else:
        nw, nh = max(s["w"] for s in scr), max(s["h"] for s in scr)
    if w < nw * 0.75 or h < nh * 0.75:
        return trad("%s è %d×%d, più piccola dello schermo (%d×%d): può apparire sgranata") % (
            os.path.basename(img), w, h, nw, nh)
    return ""


def assign_js(assign):
    parts = []
    for sid, path in sorted(assign.items()):
        # con gli Sfondi vivi accesi il plugin resta quello animato: l'immagine va in tutti e due i gruppi
        try:
            path = _resolver().pulito(path)
        except (OSError, ImportError, AttributeError):
            pass
        img = json.dumps("file://" + path)
        parts.append('if(d.screen==%d){if(d.wallpaperPlugin!="org.cristiano.mochavivo")d.wallpaperPlugin="org.kde.image";'
                     'd.currentConfigGroup=["Wallpaper","org.kde.image","General"];d.writeConfig("Image",%s);'
                     'd.currentConfigGroup=["Wallpaper","org.cristiano.mochavivo","General"];d.writeConfig("Image",%s)}' % (sid, img, img))
    return "var ds=desktops();for(var i=0;i<ds.length;i++){var d=ds[i];%s}" % "".join(parts)


def _pretty(name):
    m = re.fullmatch(r"Mocha OS - ([^()]+?)(?: \((esteso|verticale)\))?\.\w+", name)
    if m:                                       # quelli di Mocha OS: il nome del file è in italiano, quello mostrato no
        n = trad({"Lago all alba": "Lago all'alba", "Caffe e latte": "Caffè e latte"}.get(m.group(1), m.group(1)))
        return n + (" (%s)" % (trad("esteso") if m.group(2) == "esteso" else trad("verticale")) if m.group(2) else "")
    name = re.sub(r"[-_]+", " ", os.path.splitext(name)[0]).strip()
    return name[:1].upper() + name[1:]


def gallery(dirs=GALLERY_DIRS):
    items, seen = [], set()
    for group, top in dirs:
        if not os.path.isdir(top):
            continue
        for root, subdirs, files in os.walk(top):
            if os.path.isdir(os.path.join(root, "contents")):          # pacchetto KDE
                subdirs[:] = []
                f = resolve(root)
                if not f or root in seen:
                    continue
                seen.add(root)
                name = os.path.basename(root)
                try:
                    with open(os.path.join(root, "metadata.json")) as fh:
                        name = voce(json.load(fh)["KPlugin"], "Name", name)
                except (OSError, ValueError, KeyError):
                    pass
                items.append({"path": root.rstrip("/") + "/", "file": f, "name": name, "group": group})
                continue
            subdirs[:] = sorted(d for d in subdirs if not d.startswith("."))
            for fn in sorted(files):
                p = os.path.join(root, fn)
                if fn.lower().endswith(EXT) and p not in seen:
                    seen.add(p)
                    items.append({"path": p, "file": p, "name": _pretty(fn), "group": group})
    return items


THUMB_DIR = os.path.join(H, ".cache/mochaglass-accent/gallery")


def gallery_thumb(img, out_dir=None):
    """Miniatura 400x225 (16:9, ritaglio centrale) per la galleria, in cache."""
    out_dir = out_dir or THUMB_DIR
    try:
        st = os.stat(img)
    except OSError:
        return ""
    key = hashlib.sha1(("%s|%d|%d" % (os.path.realpath(img), st.st_mtime_ns, st.st_size)).encode()).hexdigest()
    out = os.path.join(out_dir, key + ".jpg")
    if os.path.exists(out):
        return out
    os.makedirs(out_dir, exist_ok=True)
    tmp = out + ".%d.tmp.jpg" % os.getpid()
    r = subprocess.run(["magick", "-define", "jpeg:size=800x450", img + "[0]", "-resize", "400x225^",
                        "-gravity", "center", "-extent", "400x225", "-quality", "85", tmp], capture_output=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        return ""
    os.replace(tmp, out)
    return out


def rotation():
    try:
        with open(os.path.join(H, ".config/mochaglass/wallpapers.json")) as fh:
            cfg = json.load(fh)
    except (OSError, ValueError):
        cfg = {}
    return {"enabled": bool(cfg.get("enabled", False)), "minutes": int(cfg.get("minutes", 60)),
            "folder": cfg.get("folder", cartella_sfondi())}


def parse_day(out):
    """Uscita di daycycle.py brief -> stato del desktop che segue la giornata."""
    kv = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    return {"enabled": kv.get("day") == "on", "phase": kv.get("dayphase", ""), "lock": kv.get("daylock", ""),
            "sunrise": kv.get("dayrise", ""), "sunset": kv.get("dayset", ""),
            "glass": kv.get("dayglass", "scuro"), "bright": kv.get("daybright", "on") != "off"}


def day_cmd(*args):
    a = list(args)
    if a[:1] == ["lock"]:
        a = ["lock", (a[1] if len(a) > 1 else "") or "none"]
    return ["python3", os.path.join(ACC, "daycycle.py")] + a


def day_state():
    try:
        r = subprocess.run(day_cmd("brief"), capture_output=True, text=True, timeout=15)
        return parse_day(r.stdout)
    except (OSError, subprocess.SubprocessError):
        return parse_day("")


def day_set(*args):
    subprocess.run(day_cmd(*args), capture_output=True, timeout=120)


def set_rotation(on):
    r = rotation()
    subprocess.run(["python3", os.path.join(ACC, "wallpapers.py"), "config", "on" if on else "off",
                    str(r["minutes"]), r["folder"]], capture_output=True, timeout=30)


def apply(mode, picks, scr):
    """Applica e restituisce {id: sfondo}. Spegne la rotazione (altrimenti cambierebbe la scelta)."""
    if mode == "span":
        img = resolve(picks.get("all", ""))
        if not img:
            return {}
        assign = make_span(img, scr)
    else:
        assign = plan(mode, picks, scr)
    if not assign:
        return {}
    plasma(assign_js(assign))
    if rotation()["enabled"]:
        set_rotation(False)
    # di riserva: l'accento parte anche dal segnale di Plasma
    subprocess.Popen(["systemctl", "--user", "start", "--no-block", "mochaglass-accent.service"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return assign


if __name__ == "__main__":
    import sys
    # walls.py metti FILE: stesso sfondo su ogni monitor, senza spegnere gli Sfondi vivi (menu di Dolphin)
    if sys.argv[1:2] == ["metti"] and len(sys.argv) == 3:
        f = resolve(os.path.abspath(sys.argv[2]))
        ok = f.lower().endswith(EXT) and apply("same", {"all": f}, screens())
        sys.exit(0 if ok else 1)
    sys.exit(__doc__)
