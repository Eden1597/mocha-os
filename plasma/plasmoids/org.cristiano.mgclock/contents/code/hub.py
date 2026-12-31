#!/usr/bin/env python3
"""Dati per i widget nuovi di Mocha OS, in JSON su stdout.

  hub.py promemoria          prossimi promemoria non fatti (quelli di «ricordami …»)
  hub.py giochi              giochi Steam, i piu' recenti per primi, con le copertine
  hub.py foto [cartella]     foto da mostrare (in ordine casuale), senza screenshot e sfondi
  hub.py concentrazione [via MIN|stop|fine]   timer della sessione (accende la modalita' Concentrazione)
  hub.py batterie            batterie di mouse, cuffie, controller (UPower) e telefono (KDE Connect)
"""
import datetime
import json
import os
import random
import re
import subprocess
import sys
import time
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import cartella, nome_giorno, nome_mese, scrivi_data, trad  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/mochaglass")
TOOLS = os.path.join(HOME, ".local/share/mochaglass-tools")
PHOTO_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".avif")
# cartelle che non sono "foto": catture dello schermo e sfondi
PHOTO_SKIP = re.compile(r"(^|/)(schermate|screenshots?|sfondi|wallpapers?|\.[^/]*)(/|$)", re.I)


def sh(*cmd, timeout=6):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C.UTF-8")).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def reminders(items, now=None, limit=12):
    """Promemoria non fatti, dal piu' vicino; quelli scaduti da meno di un giorno restano (in ritardo)."""
    now = now or time.time()
    out = [dict(i, late=i["at"] < now) for i in items if not i.get("done") and i.get("at", 0) >= now - 86400]
    out.sort(key=lambda i: i["at"])
    return out[:limit]


def photos(root, limit=120, seed=None, walls=False):
    """Foto vere da `root`; con walls=True anche sfondi (se non c'e' ancora nessuna foto il widget mostra quelli)."""
    found = []
    for d, dirs, files in os.walk(root):
        rel = os.path.relpath(d, root)
        if rel != "." and PHOTO_SKIP.search(rel) and not (walls and re.search(r"sfondi|wallpapers?", rel, re.I)):
            dirs[:] = []
            continue
        dirs[:] = [x for x in dirs if not x.startswith(".")]
        for f in files:
            if f.lower().endswith(PHOTO_EXT) and not f.lower().startswith(("schermata", "schermi-", "screenshot", "screen shot", "cattura")) \
                    and (walls or not f.lower().startswith("wallhaven")):
                found.append(os.path.join(d, f))
    random.Random(seed).shuffle(found)
    return [{"path": p, "folder": os.path.basename(os.path.dirname(p)), "date": int(os.path.getmtime(p))}
            for p in found[:limit]]


KINDS = {"mouse": (trad("Mouse"), "input-mouse"), "keyboard": (trad("Tastiera"), "input-keyboard"),
         "headset": (trad("Cuffie"), "audio-headset"), "headphones": (trad("Cuffie"), "audio-headphones"),
         "gaming-input": (trad("Controller"), "input-gaming"), "phone": (trad("Telefono"), "smartphone"),
         "tablet": ("Tablet", "tablet"), "speakers": (trad("Cassa"), "audio-speakers"), "pen": (trad("Penna"), "input-tablet"),
         "battery": (trad("Batteria"), "battery"), "touchpad": (trad("Touchpad"), "input-touchpad")}


def nome_corto(n):
    """«Nintendo Co., Ltd. Pro Controller» -> «Pro Controller»: via la ragione sociale, se dopo resta un nome."""
    return re.sub(r"^.*?\b(?:Co\.,?\s*Ltd|Ltd|Inc|Corp|Corporation|GmbH|LLC)\b\.?,?\s+(?=\S)", "", n).strip() or n


def parse_upower(text):
    """Blocchi di `upower -d`: tiene i dispositivi con una percentuale vera (non la batteria "virtuale")."""
    out = []
    for block in re.split(r"\n(?=Device: )", text):
        if not block.startswith("Device: ") or "DisplayDevice" in block.split("\n", 1)[0] or "line_power" in block:
            continue
        pct = re.search(r"percentage:\s*([\d.]+)%", block)
        if not pct:
            continue
        kind = next((k for k in KINDS if re.search(r"^\s{2}%s\s*$" % re.escape(k), block, re.M)), "")
        model = re.search(r"model:\s*(.+)", block)
        state = re.search(r"state:\s*(\S+)", block)
        label, icon = KINDS.get(kind, (trad("Dispositivo"), "battery"))
        if kind == "battery" and "power supply:         yes" in block:
            continue                                   # batteria del PC (qui e' un fisso: non c'e')
        out.append({"name": nome_corto(model.group(1).strip() if model else "") or label, "kind": label, "icon": icon,
                    "pct": round(float(pct.group(1))), "charging": bool(state and state.group(1) == "charging")})
    return out


def kdeconnect():
    out = []
    for line in sh("kdeconnect-cli", "-a", "--id-name-only").splitlines():
        if " " not in line:
            continue
        dev, name = line.split(" ", 1)
        path = "/modules/kdeconnect/devices/%s/battery" % dev
        get = lambda prop: sh("busctl", "--user", "get-property", "org.kde.kdeconnect", path,
                              "org.kde.kdeconnect.device.battery", prop).split()
        ch, chg = get("charge"), get("isCharging")
        if len(ch) == 2 and ch[1].lstrip("-").isdigit() and int(ch[1]) >= 0:
            out.append({"name": name, "kind": "Telefono", "icon": "smartphone", "pct": int(ch[1]),
                        "charging": len(chg) == 2 and chg[1] == "true"})
    return out


def games(limit=24):
    sys.path.insert(0, TOOLS)
    import steamlib
    out = []
    for g in steamlib.games()[:limit]:
        h = g["minutes"] // 60
        out.append(dict(g, played=("%d h" % h) if h else (trad("%d min") % g["minutes"]) if g["minutes"] else ""))
    return out


# ------------------------------------------------------------------ concentrazione
FOCUS = os.path.join(HOME, ".local/state/mochaglass-focus.json")
MODES = os.path.join(HOME, ".local/share/mochaglass-modes/modes.py")
UNIT = "mochaglass-focus-fine"


def load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(data, fh)
    os.replace(path + ".tmp", path)


def focus_today(log, now=None):
    """Minuti di concentrazione fatti oggi (sessioni finite o interrotte) e sessioni complete."""
    day = time.strftime("%Y-%m-%d", time.localtime(now or time.time()))
    done = [x for x in log if x.get("day") == day]
    return sum(x.get("min", 0) for x in done), sum(1 for x in done if x.get("full"))


def focus_status(now=None):
    now = now or time.time()
    st = load(FOCUS, {})
    mins, sessions = focus_today(st.get("log", []), now)
    left = max(0, int(st.get("end", 0) - now)) if st.get("end") else 0
    return {"running": left > 0, "left": left, "len": st.get("len", 25), "today": mins, "sessions": sessions,
            "mode": load(os.path.join(HOME, ".local/state/mochaglass-mode.json"), {}).get("mode", "")}


def focus_close(full):
    st = load(FOCUS, {})
    if not st.get("end"):
        return
    now = time.time()
    done_min = round((min(now, st["end"]) - st["start"]) / 60)
    log = [x for x in st.get("log", []) if x.get("day", "") >= time.strftime("%Y-%m-%d", time.localtime(now - 7 * 86400))]
    if done_min > 0:
        log.append({"day": time.strftime("%Y-%m-%d"), "min": done_min, "full": full})
    save(FOCUS, {"len": st.get("len", 25), "log": log})
    if load(os.path.join(HOME, ".local/state/mochaglass-mode.json"), {}).get("mode") == "concentrazione":
        sh("python3", MODES, "off")


def focus(argv):
    what = argv[0] if argv else "stato"
    if what == "via":
        mins = max(1, min(240, int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 25))
        sh("systemctl", "--user", "stop", UNIT + ".timer")
        now = time.time()
        st = load(FOCUS, {})
        save(FOCUS, {"start": now, "end": now + mins * 60, "len": mins, "log": st.get("log", [])})
        # la modalita' Concentrazione (notifiche in silenzio, ecc.) per tutta la sessione
        if load(os.path.join(HOME, ".local/state/mochaglass-mode.json"), {}).get("mode") != "concentrazione":
            sh("python3", MODES, "concentrazione")
        sh("systemd-run", "--user", "--unit", UNIT, "--on-active=%ds" % (mins * 60), "--timer-property=AccuracySec=1s",
           "python3", os.path.abspath(__file__), "concentrazione", "fine")
    elif what == "fine":
        os.environ["MOCHA_QUIET"] = "1"          # un solo suono: quello di fine sessione
        focus_close(True)
        sh("python3", os.path.join(HOME, ".local/share/mochaglass-tools/suoni.py"), "play", "mocha-focus-end")
        sh("notify-send", "-a", trad("Concentrazione"), "-i", "chronometer", trad("Sessione finita"),
           trad("Bel lavoro! Alzati un attimo e bevi un bicchiere d'acqua."))
    elif what == "stop":
        sh("systemctl", "--user", "stop", UNIT + ".timer")
        focus_close(False)
    return focus_status()


# ------------------------------------------------------------------ rete
def rete():
    """La connessione principale: {nome, tipo: wifi|cavo|nessuna, segnale (0-100 o -1), iface, ip}."""
    out = {"nome": "", "tipo": "nessuna", "segnale": -1, "iface": "", "ip": ""}
    for l in sh("nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev").splitlines():
        p = l.split(":")
        if len(p) >= 4 and p[2] == "connected" and p[1] in ("wifi", "ethernet"):
            out.update(nome=p[3].replace("\\:", ":"), tipo="wifi" if p[1] == "wifi" else "cavo", iface=p[0])
            break
    if out["tipo"] == "wifi":
        for l in sh("nmcli", "-t", "-f", "ACTIVE,SIGNAL", "dev", "wifi").splitlines():
            if l.startswith("yes:") and l[4:].isdigit():
                out["segnale"] = int(l[4:])
    if out["iface"]:
        m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", sh("ip", "-4", "addr", "show", out["iface"]))
        out["ip"] = m.group(1) if m else ""
    return out


# ------------------------------------------------------------------ conto alla rovescia
DATE = os.path.join(CONF, "date.json")
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]


def pasqua(anno):
    """Domenica di Pasqua (algoritmo di Gauss/Meeus, calendario gregoriano)."""
    a, b, c = anno % 19, anno // 100, anno % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * l) // 433
    mese = (h + l - 7 * m + 90) // 25
    return datetime.date(anno, mese, (h + l - 7 * m + 33 * mese + 19) % 32)


def feste(anno):
    p = pasqua(anno)
    fisse = [(1, 1, trad("Capodanno")), (1, 6, trad("Epifania")), (2, 14, trad("San Valentino")), (4, 25, trad("Festa della Liberazione")),
             (5, 1, trad("Festa del lavoro")), (6, 2, trad("Festa della Repubblica")), (8, 15, trad("Ferragosto")), (10, 31, "Halloween"),
             (11, 1, trad("Ognissanti")), (12, 25, trad("Natale")), (12, 31, trad("San Silvestro"))]
    return ([(datetime.date(anno, m, g), n) for m, g, n in fisse]
            + [(p, trad("Pasqua")), (p + datetime.timedelta(days=1), trad("Pasquetta"))])


def leggi_data(testo, oggi=None):
    """«12/03 Compleanno di Anna», «25 dicembre Natale», «3/8/2027 Partenza» -> (giorno, mese, anno|None, nome)."""
    t = testo.strip()
    m = re.match(r"^(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?\s+(.+)$", t)
    if m:
        g, me, a, nome = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
    else:
        mesi = MESI + [nome_mese(i).lower() for i in range(1, 13)]
        # «25 dicembre Natale», «25 de diciembre Navidad», «25. Dezember Weihnachten», «December 25 Christmas»
        t = re.sub(r"(?i)^(%s)\s+(\d{1,2})\b,?" % "|".join(mesi), r"\2 \1", t)
        m = re.match(r"^(\d{1,2})\.?\s+(?:de\s+)?(%s)(?:(?:\s+de)?\s+(\d{4}))?\s+(.+)$" % "|".join(mesi), t, re.I)
        if not m:
            return None
        g, me, a, nome = int(m.group(1)), mesi.index(m.group(2).lower()) % 12 + 1, m.group(3), m.group(4)
    a = int(a) + (2000 if a and len(a) == 2 else 0) if a else None
    try:
        datetime.date(a or 2028, me, g)          # 2028: bisestile, così il 29/2 è accettato
    except ValueError:
        return None
    return g, me, a, nome.strip()[:40]


def prossima(g, me, a, oggi):
    if a:
        return datetime.date(a, me, g)
    for y in (oggi.year, oggi.year + 1, oggi.year + 2):
        try:
            d = datetime.date(y, me, g)
        except ValueError:                          # 29 febbraio negli anni non bisestili
            continue
        if d >= oggi:
            return d
    return None


def conto(oggi=None, feste_on=True, limite=8):
    oggi = oggi or datetime.date.today()
    voci = []
    for i, v in enumerate(load(DATE, [])):
        d = prossima(v["g"], v["m"], v.get("a"), oggi)
        if d and d >= oggi:
            voci.append({"nome": v["nome"], "data": d, "mia": True, "id": i})
    if feste_on:
        for y in (oggi.year, oggi.year + 1):
            voci += [{"nome": n, "data": d, "mia": False, "id": -1} for d, n in feste(y) if d >= oggi]
    voci.sort(key=lambda v: (v["data"], not v["mia"]))
    out, visti = [], set()
    for v in voci:
        if v["nome"] in visti:
            continue
        visti.add(v["nome"])
        n = (v["data"] - oggi).days
        out.append({"nome": v["nome"], "giorni": n, "mia": v["mia"], "id": v["id"],
                    "data": scrivi_data(v["data"], corto=True),
                    "quando": trad("Oggi") if n == 0 else trad("Domani") if n == 1 else trad("Tra %d giorni") % n,
                    "settimana": nome_giorno(v["data"].weekday(), True)})
        if len(out) >= limite:
            break
    return out


def date_cmd(argv):
    if argv and argv[0] == "aggiungi":
        x = leggi_data(" ".join(argv[1:]))
        if not x:
            return {"errore": trad("Scrivi la data e il nome, per esempio «12/03 Compleanno di Anna»")}
        g, me, a, nome = x
        items = load(DATE, [])
        items.append({"g": g, "m": me, "a": a, "nome": nome})
        save(DATE, items)
        return {"ok": nome}
    if argv and argv[0] == "togli" and len(argv) > 1 and argv[1].isdigit():
        items = load(DATE, [])
        i = int(argv[1])
        if 0 <= i < len(items):
            items.pop(i)
            save(DATE, items)
        return {"ok": ""}
    return conto(feste_on=not (argv and argv[0] == "solo-mie"))


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "promemoria":
        try:
            items = json.load(open(os.path.join(CONF, "promemoria.json")))
        except (OSError, ValueError):
            items = []
        data = reminders(items)
    elif cmd == "giochi":
        data = games()
    elif cmd == "foto":
        root = argv[1] if len(argv) > 1 and argv[1] else cartella("PICTURES", trad("Immagini"))
        data = photos(root) or photos(root, walls=True)
    elif cmd == "concentrazione":
        data = focus(argv[1:])
    elif cmd == "rete":
        data = rete()
    elif cmd == "date":
        data = date_cmd(argv[1:])
    elif cmd == "batterie":
        data = parse_upower(sh("upower", "-d")) + kdeconnect()
    else:
        print(__doc__)
        return 2
    print(json.dumps(data, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
