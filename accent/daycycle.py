#!/usr/bin/env python3
"""Mocha OS — il desktop che segue la giornata.

Quattro momenti legati ad alba e tramonto reali: alba, giorno, tramonto, notte.
Gli sfondi della cartella si dividono da soli in tre gruppi guardandone i colori:
  giorno  (chiari e neutri)   dorato (caldi: per alba e tramonto)   notte (scuri)
La rotazione (wallpapers.py) pesca solo dal gruppo del momento; al cambio di momento
lo sfondo cambia subito. Un gruppo vuoto usa tutte le immagini.

  daycycle.py status                stato in JSON (momento, alba, tramonto, gruppi)
  daycycle.py tick                  se il momento e' cambiato, sfondo nuovo (timer ogni 5 min)
  daycycle.py on|off                segui la giornata si'/no
  daycycle.py lock <momento|none>   blocca un momento (es. notte anche di giorno)
  daycycle.py group <file> <giorno|dorato|notte|auto>   sposta un'immagine di gruppo
  daycycle.py where <lat> <lon>     posizione (default: dal fuso orario); aggiorna la luce notturna
  daycycle.py classify              ricalcola i gruppi e li stampa
  daycycle.py glass chiaro|scuro     vetro fisso quando la giornata e' spenta
  daycycle.py bright on|off          la luminosita' dei monitor segue la giornata (se accesa)
"""
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import cartella_sfondi  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
CONF = os.path.join(HOME, ".config/mochaglass/daycycle.json")
STATE = os.path.join(HOME, ".local/state/mochaglass-daycycle.json")
CACHE = os.path.join(HOME, ".cache/mochaglass-accent/daycycle-colors.json")
PHASES = ("alba", "giorno", "tramonto", "notte")
GROUPS = ("giorno", "dorato", "notte")
DEFAULT = {"enabled": False, "lock": "", "lat": None, "lon": None, "overrides": {},
           "glass": "scuro", "followBright": True, "bright": {}}
# quanto durano alba e tramonto attorno al sorgere/tramontare del sole
BEFORE, AFTER = dt.timedelta(minutes=45), dt.timedelta(minutes=75)


# ------------------------------------------------------------------ file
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


# ------------------------------------------------------------------ sole
def local_tz():
    try:
        name = os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]
        return name, ZoneInfo(name)
    except (IndexError, KeyError, ValueError):
        return "UTC", ZoneInfo("UTC")


def tz_coords(name, table="/usr/share/zoneinfo/zone1970.tab"):
    """Coordinate della citta' del fuso orario (es. Europe/Rome -> Roma)."""
    def deg(s, n):
        sign = -1 if s[0] == "-" else 1
        s = s[1:]
        d, m = int(s[:n]), int(s[n:n + 2])
        sec = int(s[n + 2:n + 4]) if len(s) > n + 2 else 0
        return sign * (d + m / 60 + sec / 3600)
    try:
        with open(table) as fh:
            for line in fh:
                if line.startswith("#"):
                    continue
                cols = line.rstrip("\n").split("\t")
                if len(cols) >= 3 and cols[2] == name:
                    c = cols[1]
                    i = max(c.rfind("+"), c.rfind("-"))
                    return deg(c[:i], 2), deg(c[i:], 3)
    except OSError:
        pass
    return None


def sun_times(day, lat, lon, tz):
    """Alba e tramonto (algoritmo NOAA, precisione di un paio di minuti)."""
    noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc)
    jd = noon.timestamp() / 86400 + 2440587.5
    n = jd - 2451545.0 + 0.0008
    js = n - lon / 360
    m = math.radians((357.5291 + 0.98560028 * js) % 360)
    c = 1.9148 * math.sin(m) + 0.02 * math.sin(2 * m) + 0.0003 * math.sin(3 * m)
    lam = math.radians((math.degrees(m) + c + 180 + 102.9372) % 360)
    transit = 2451545.0 + js + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * lam)
    dec = math.asin(math.sin(lam) * math.sin(math.radians(23.4397)))
    cos_w = ((math.sin(math.radians(-0.833)) - math.sin(math.radians(lat)) * math.sin(dec))
             / (math.cos(math.radians(lat)) * math.cos(dec)))
    cos_w = max(-1.0, min(1.0, cos_w))                     # sole di mezzanotte / notte polare
    w = math.degrees(math.acos(cos_w)) / 360
    to_dt = lambda j: dt.datetime.fromtimestamp((j - 2440587.5) * 86400, tz)
    return to_dt(transit - w), to_dt(transit + w)


def phase(now, sunrise, sunset):
    if sunrise - BEFORE <= now < sunrise + AFTER:
        return "alba"
    if sunset - AFTER <= now < sunset + BEFORE:
        return "tramonto"
    if sunrise + AFTER <= now < sunset - AFTER:
        return "giorno"
    return "notte"


def effective_phase(cfg, real):
    return cfg.get("lock") if cfg.get("lock") in PHASES else real


def coords(cfg):
    if cfg.get("lat") is not None and cfg.get("lon") is not None:
        return float(cfg["lat"]), float(cfg["lon"])
    return tz_coords(local_tz()[0]) or (41.9, 12.5)


def now_info(cfg, now=None):
    _, tz = local_tz()
    now = now or dt.datetime.now(tz)
    lat, lon = coords(cfg)
    rise, sset = sun_times(now.date(), lat, lon, tz)
    real = phase(now, rise, sset)
    return dict(phase=real, effective=effective_phase(cfg, real), sunrise=rise.strftime("%H:%M"),
                sunset=sset.strftime("%H:%M"), lat=round(lat, 3), lon=round(lon, 3))


# ------------------------------------------------------------------ colori degli sfondi
def classify(r, g, b):
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # dorato: il rosso domina (oro, arancio, ma anche i tramonti rosa e viola), ne' bianco ne' nero
    spread = r - min(g, b)
    if r >= max(g, b) and (spread >= 0.18 or spread / max(r, 0.01) >= 0.25) and 0.15 <= lum <= 0.8:
        return "dorato"
    if lum < 0.33:
        return "notte"
    return "giorno"


def mean_rgb(path):
    r = subprocess.run(["magick", path + "[0]", "-resize", "64x64!", "-colorspace", "sRGB",
                        "-format", "%[fx:mean.r] %[fx:mean.g] %[fx:mean.b]", "info:"],
                       capture_output=True, text=True, timeout=60)
    vals = r.stdout.split()
    return tuple(float(v) for v in vals) if r.returncode == 0 and len(vals) == 3 else None


def groups_for(paths, cache_path=CACHE):
    """{file: gruppo}, con cache per data di modifica (l'analisi costa un processo per immagine)."""
    cache = load(cache_path, {})
    out, dirty = {}, False
    for p in paths:
        try:
            key = "%s|%d" % (p, os.path.getmtime(p))
        except OSError:
            continue
        if key not in cache:
            rgb = mean_rgb(p)
            if rgb is None:
                continue
            cache[key], dirty = list(rgb), True
        out[p] = classify(*cache[key])
    if dirty:
        save(cache_path, {k: v for k, v in cache.items() if k.split("|")[0] in paths})
    return out


def pool_for(ph, groups, overrides):
    merged = {**groups, **{k: v for k, v in overrides.items() if k in groups and v in GROUPS}}
    want = "dorato" if ph in ("alba", "tramonto") else ph
    pool = sorted(p for p, g in merged.items() if g == want)
    return pool or sorted(merged)


# ------------------------------------------------------------------ collegamenti
def filter_pool(pool, cfg=None):
    """Usata da wallpapers.py: le immagini adatte al momento (tutte se la funzione e' spenta)."""
    cfg = cfg or load(CONF, DEFAULT)
    if not cfg.get("enabled"):
        return pool
    return pool_for(now_info(cfg)["effective"], groups_for(pool), cfg.get("overrides", {}))


def advance_wallpaper():
    subprocess.run([sys.executable, os.path.join(HERE, "wallpapers.py"), "next"], check=False,
                   stdout=subprocess.DEVNULL)


def rotation_on():
    """Se hai scelto uno sfondo a mano la rotazione e' spenta: allora la giornata non lo tocca."""
    return bool(load(os.path.join(HOME, ".config/mochaglass/wallpapers.json"), {"enabled": False})["enabled"])


# ------------------------------------------------------------------ vetro e luminosita'
# livelli del vetro = parametri di Mocha Studio (pannelli, dock, popup di Plasma)
GLASS = {
    "scuro":  {"top.bgAlpha": 0.42, "dock.bgAlpha": 0.42, "theme.dialogOpacity": 0.8,
               "theme.widgetOpacity": 0.72, "theme.tooltipOpacity": 0.88},
    "medio":  {"top.bgAlpha": 0.32, "dock.bgAlpha": 0.32, "theme.dialogOpacity": 0.7,
               "theme.widgetOpacity": 0.62, "theme.tooltipOpacity": 0.8},
    "chiaro": {"top.bgAlpha": 0.22, "dock.bgAlpha": 0.22, "theme.dialogOpacity": 0.58,
               "theme.widgetOpacity": 0.5, "theme.tooltipOpacity": 0.72},
}
PHASE_GLASS = {"alba": "medio", "giorno": "chiaro", "tramonto": "medio", "notte": "scuro"}
BRIGHT = {"alba": 60, "giorno": 85, "tramonto": 60, "notte": 35}          # percentuale
STUDIO = os.path.join(HOME, ".local/share/mochaglass-studio/mgstudio.py")


def glass_for(cfg, ph):
    """Con la giornata accesa il vetro segue il momento; spenta, vale la scelta fissa (chiaro/scuro)."""
    if cfg.get("enabled"):
        return PHASE_GLASS.get(ph, "scuro")
    return cfg.get("glass") if cfg.get("glass") in GLASS else "scuro"


def bright_for(cfg, ph):
    if not cfg.get("enabled") or cfg.get("followBright") is False:
        return None
    return {**BRIGHT, **(cfg.get("bright") or {})}.get(ph)


def bright_steps(cur, target, maxv, n=12):
    if cur == target:
        return []
    return [round(cur + (target - cur) * (i + 1) / n) for i in range(n)]


def displays():
    r = subprocess.run(["busctl", "--user", "tree", "org.kde.ScreenBrightness", "--list"],
                       capture_output=True, text=True, timeout=10)
    return [l.strip() for l in r.stdout.splitlines() if re.search(r"/display\d+$", l.strip())]


def _bget(path, prop):
    r = subprocess.run(["busctl", "--user", "get-property", "org.kde.ScreenBrightness", path,
                        "org.kde.ScreenBrightness.Display", prop], capture_output=True, text=True, timeout=10)
    return int(r.stdout.split()[-1])


def set_brightness(pct, seconds=6):
    """Porta i monitor a pct% piano piano (in `seconds`), per non dare il colpo all'occhio."""
    import time
    plan = []
    for d in displays():
        try:
            mx, cur = _bget(d, "MaxBrightness"), _bget(d, "Brightness")
        except (ValueError, IndexError, subprocess.SubprocessError):
            continue
        plan.append((d, bright_steps(cur, round(mx * pct / 100), mx)))
    for i in range(max((len(s) for _, s in plan), default=0)):
        for d, steps in plan:
            if i < len(steps):
                subprocess.run(["busctl", "--user", "call", "org.kde.ScreenBrightness", d,
                                "org.kde.ScreenBrightness.Display", "SetBrightness", "iu", str(steps[i]), "0"],
                               check=False, timeout=10)
        time.sleep(seconds / 12)


def luminosita_subito(pct):
    """Porta i monitor a pct% senza gradini: per i cursori, dove la mano fa già da sé il passaggio graduale."""
    for d in displays():
        try:
            mx = _bget(d, "MaxBrightness")
        except (ValueError, IndexError, subprocess.SubprocessError):
            continue
        subprocess.run(["busctl", "--user", "call", "org.kde.ScreenBrightness", d, "org.kde.ScreenBrightness.Display",
                        "SetBrightness", "iu", str(round(mx * pct / 100)), "0"], check=False, timeout=10)


def vetro_valori(level):
    vals = dict(GLASS[level])
    vals["top.bgAlpha"] = max(vals["top.bgAlpha"], tema("vetro_minimo") or 0)     # sfondi chiari dei temi: barra leggibile
    return vals


def set_glass(level):
    vals = vetro_valori(level)
    cur = {}
    for k in vals:                                    # niente da fare se e' gia' cosi'
        r = subprocess.run([sys.executable, STUDIO, "get", k], capture_output=True, text=True, timeout=30)
        try:
            cur[k] = float(r.stdout.strip())
        except ValueError:
            pass
    if all(abs(cur.get(k, -1) - v) < 0.005 for k, v in vals.items()):
        return False
    args = [x for k, v in vals.items() for x in (k, str(v))]
    subprocess.run([sys.executable, STUDIO, "set", *args], check=False, timeout=180,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


MODE_STATE = os.path.join(HOME, ".local/state/mochaglass-mode.json")


def mode_owns_brightness(path=MODE_STATE):
    """Presentazione e Relax decidono loro la luminosita' finche' sono accese."""
    st = load(path, {})
    return bool(st.get("ownsBright", st.get("mode") in ("presentazione", "relax")))


def tema(funzione, *a):
    """Chiede ai temi pronti (temi.py) qualcosa. Senza un tema o una coppia di sfondi non fa niente."""
    if not any(os.path.exists(os.path.join(HOME, ".local/state/mochaglass-%s.json" % n)) for n in ("tema", "coppia")):
        return None
    try:
        sys.path.insert(0, HERE)
        import temi
        return getattr(temi, funzione)(*a)
    except Exception as e:                                # un tema rotto non ferma la giornata
        print("tema:", e, file=sys.stderr)
        return None


def apply_look(ph, cfg=None):
    cfg = cfg or load(CONF, DEFAULT)
    if os.path.exists(STUDIO):
        set_glass(glass_for(cfg, ph))
    b = bright_for(cfg, ph)
    if b is not None and not mode_owns_brightness():
        set_brightness(b)


def tick(cfg, real_phase, state=STATE, advance=advance_wallpaper, rotating=None, look=None):
    """Al cambio di momento: sfondo nuovo (se la rotazione e' accesa), vetro e luminosita'."""
    if not cfg.get("enabled"):
        return False
    eff = effective_phase(cfg, real_phase)
    st = load(state, {"phase": ""})
    if st.get("phase") == eff:
        return False
    save(state, {"phase": eff})
    if rotation_on() if rotating is None else rotating:
        advance()
    if look is None:
        tema("aggiorna", eff)                             # stessa immagine, colori del momento (prima del vetro)
    (look or (lambda ph: apply_look(ph, cfg)))(eff)
    return True


def nightlight(lat, lon):
    """La luce notturna di KWin usa le stesse coordinate (altrimenti va a orari fissi 6:30/20:00)."""
    for key, val in (("Mode", "Location"), ("LatitudeFixed", "%.4f" % lat), ("LongitudeFixed", "%.4f" % lon)):
        subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", "NightColor", "--key", key, val], check=False)
    subprocess.run(["qdbus-qt6", "org.kde.KWin", "/KWin", "reconfigure"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wall_folder():
    w = load(os.path.join(HOME, ".config/mochaglass/wallpapers.json"),
             {"folder": cartella_sfondi()})
    d = w["folder"]
    try:
        return sorted(os.path.join(d, n) for n in os.listdir(d)
                      if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
    except OSError:
        return []


def status(cfg):
    groups = groups_for(wall_folder())
    merged = {**groups, **{k: v for k, v in cfg.get("overrides", {}).items() if k in groups}}
    info = now_info(cfg)
    info.update(enabled=bool(cfg.get("enabled")), lock=cfg.get("lock", ""),
                counts={g: sum(1 for v in merged.values() if v == g) for g in GROUPS},
                groups=merged)
    return info


def main(argv):
    cmd = argv[0] if argv else "status"
    cfg = load(CONF, DEFAULT)
    if cmd in ("on", "off"):
        cfg["enabled"] = cmd == "on"
        save(CONF, cfg)
        if cfg["enabled"]:
            save(STATE, {"phase": ""})                 # al prossimo tick sfondo del momento
            tick(cfg, now_info(cfg)["phase"])
        elif os.path.exists(STUDIO):
            tema("aggiorna")
            set_glass(glass_for(cfg, ""))              # torna al vetro scelto (chiaro o scuro)
    elif cmd == "glass" and len(argv) > 1 and argv[1] in ("chiaro", "scuro"):
        cfg["glass"] = argv[1]
        save(CONF, cfg)
        if not cfg.get("enabled"):
            tema("aggiorna")
            set_glass(argv[1])
    elif cmd == "bright" and len(argv) > 1:
        cfg["followBright"] = argv[1] == "on"
        save(CONF, cfg)
        b = bright_for(cfg, now_info(cfg)["effective"])
        if b is not None:
            set_brightness(b)
    elif cmd == "lock":
        cfg["lock"] = argv[1] if len(argv) > 1 and argv[1] in PHASES else ""
        save(CONF, cfg)
        save(STATE, {"phase": ""})
        tick(cfg, now_info(cfg)["phase"])
    elif cmd == "group" and len(argv) > 2:
        ov = cfg.setdefault("overrides", {})
        if argv[2] in GROUPS:
            ov[argv[1]] = argv[2]
        else:
            ov.pop(argv[1], None)
        save(CONF, cfg)
    elif cmd == "where" and len(argv) > 2:
        cfg["lat"], cfg["lon"] = float(argv[1]), float(argv[2])
        save(CONF, cfg)
        nightlight(cfg["lat"], cfg["lon"])
    elif cmd == "nightlight":
        nightlight(*coords(cfg))
    elif cmd == "tick":
        if not tick(cfg, now_info(cfg)["phase"]):
            tema("aggiorna")                              # monitor cambiati, o PC spento al cambio di momento
        return 0
    elif cmd == "brief":                         # per Quick Toggles: veloce, niente analisi immagini
        i = now_info(cfg)
        print("day=%s\ndayphase=%s\ndaylock=%s\ndayrise=%s\ndayset=%s\ndayglass=%s\ndaybright=%s" % (
            "on" if cfg.get("enabled") else "off", i["effective"], cfg.get("lock", ""), i["sunrise"], i["sunset"],
            cfg.get("glass", "scuro"), "off" if cfg.get("followBright") is False else "on"))
        return 0
    elif cmd == "classify":
        for p, g in sorted(groups_for(wall_folder()).items(), key=lambda kv: kv[1]):
            print("%-7s %s" % (g, os.path.basename(p)))
        return 0
    print(json.dumps(status(cfg), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
