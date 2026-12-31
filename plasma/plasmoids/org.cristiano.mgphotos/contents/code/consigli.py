#!/usr/bin/env python3
"""Suggerimenti intelligenti dei widget di Mocha OS: uno alla volta, solo quando serve davvero.

  consigli.py <widget> ['{"opzione": valore}']      -> {"testo", "icona", "azione": {"etichetta", "tipo", "arg"}} oppure {}
  consigli.py fai <tipo> [arg]                       esegue l'azione di un suggerimento

widget: system, screentime, battery, photos, focus, games, notes, reminders, clock, music
(il calendario lo calcola da se', il meteo ha Consigli.js).
Nessun dato esce dal PC: tutto si legge da file locali e comandi di sistema."""
import datetime
import json
import os
import re
import subprocess
import sys
import time
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import cartella, trad  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HOME, ".local/share/mochaglass-tools")
CONF = os.path.join(HOME, ".config/mochaglass")
STATE = os.path.join(HOME, ".local/state/mochaglass-widgets")
REMINDERS = os.path.join(CONF, "promemoria.json")
NOTES = os.path.join(HOME, ".local/share/mochaglass-notes/note.json")
MT = ["python3", os.path.join(TOOLS, "mt.py")]


def sh(*cmd, timeout=6):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def tip(testo, icona, etichetta="", tipo="", arg="", id=""):
    """id: lo stesso suggerimento anche se il testo cambia un poco (il widget non lo ripresenta)."""
    out = {"testo": testo, "icona": icona}
    if id:
        out["id"] = id
    if tipo:
        out["azione"] = {"etichetta": etichetta, "tipo": tipo, "arg": arg}
    return out


def durata(secs):
    m = int(secs // 60)
    return "%d h %02d" % (m // 60, m % 60) if m >= 60 else trad("%d min") % m


def gb(kib):
    g = kib / 1048576
    return ("%.1f GB" % g).replace(".", ",") if g >= 1 else "%d MB" % (kib // 1024)


# ------------------------------------------------------------------ Sistema
def meminfo(text):
    v = {k: int(x) for k, x in re.findall(r"^(\w+):\s+(\d+)", text, re.M)}
    tot = v.get("MemTotal", 0)
    return (100 - 100 * v.get("MemAvailable", tot) / tot) if tot else 0


def top_process(ps_text):
    """(nome, kiB) del processo che usa piu' memoria, raggruppando i processi con lo stesso nome."""
    per = {}
    for line in ps_text.splitlines():
        p = line.split(None, 1)
        if len(p) == 2 and p[0].isdigit():
            name = os.path.basename(p[1].strip())
            per[name] = per.get(name, 0) + int(p[0])
    if not per:
        return None
    name = max(per, key=per.get)
    nice = {"firefox": "Firefox", "claude-desktop": "Claude", "claude": "Claude", "plasmashell": "Plasma",
            "Isolated Web Co": "Firefox", "steam": "Steam", "steamwebhelper": "Steam", "kwin_wayland": "KWin",
            "telegram-desktop": "Telegram", "dolphin": "Dolphin", "flow": "Flow"}.get(name, name.capitalize())
    return nice, per[name]


def cpu_temp():
    base = "/sys/class/hwmon"
    try:
        for h in os.listdir(base):
            if open(os.path.join(base, h, "name")).read().strip() in ("k10temp", "coretemp", "zenpower"):
                return int(open(os.path.join(base, h, "temp1_input")).read()) / 1000
    except OSError:
        pass
    return 0


def sistema(o):
    soglia = o.get("soglia", 85)
    disco = os.statvfs(HOME)
    usato = 100 - 100 * disco.f_bavail / disco.f_blocks if disco.f_blocks else 0
    if usato >= 92:
        return tip(trad("Il disco è pieno al %d%%: liberiamo un po' di spazio?") % usato, "drive-harddisk-symbolic",
                   trad("Libera spazio"), "pulizia", id="disco")
    mem = meminfo(open("/proc/meminfo").read())
    if mem >= soglia:
        top = top_process(sh("ps", "-eo", "rss=,comm="))
        chi = (trad(": %s usa %s") % (top[0], gb(top[1]))) if top else ""
        return tip(trad("Memoria al %d%%%s") % (mem, chi), "media-flash-symbolic", trad("Vedi app"), "monitor", "Processes", id="mem")
    t = cpu_temp()
    if t >= o.get("temperatura", 88):
        return tip(trad("Il processore scalda (%d °C): chiudi ciò che non usi") % t, "temperature-warm", trad("Vedi app"), "monitor", "Processes", id="temp")
    return {}


# ------------------------------------------------------------------ Tempo d'uso
def seduta(now, cartella=None):
    """Da quanti secondi sei al PC senza una pausa di almeno 5 minuti, dalla giornata registrata per il Tempo d'uso."""
    cartella = cartella or os.path.join(HOME, ".local/state/mochaglass-screentime")
    d = datetime.date.fromtimestamp(now)
    pezzi = [p for g in (d - datetime.timedelta(days=1), d)
             for p in load(os.path.join(cartella, g.isoformat() + ".json"), {}).get("timeline", [])]
    inizio = now
    for _app, da, a in reversed(pezzi):
        if inizio - a >= 300:
            break
        inizio = min(inizio, da)
    return now - inizio


def tempo_oggi_ieri(now=None):
    d = datetime.date.fromtimestamp(now or time.time())
    base = os.path.join(HOME, ".local/state/mochaglass-screentime")
    tot = lambda day: sum(a.get("secs", 0) for a in load(os.path.join(base, day.isoformat() + ".json"), {}).get("apps", {}).values())
    return tot(d), tot(d - datetime.timedelta(days=1))


def tempo(o):
    now = time.time()
    pausa = o.get("pausa", 90) * 60
    s = seduta(now)
    if pausa and s >= pausa:
        return tip(trad("Sei al PC da %s: alzati 5 minuti, fa bene agli occhi") % durata(s), "chronometer",
                   id="pausa%d" % ((now - s) // 600))
    obiettivo = o.get("obiettivo", 0) * 3600
    oggi, ieri = tempo_oggi_ieri(now)
    if obiettivo and oggi >= obiettivo:
        return tip(trad("Hai superato le %d ore che ti eri dato per oggi") % (obiettivo // 3600), "appointment-soon")
    ora = datetime.datetime.now().hour
    if ieri and ora >= 17 and oggi < ieri * 0.7:
        return tip(trad("Oggi %s in meno di ieri al PC") % durata(ieri - oggi), "starred-symbolic", id="meno" + time.strftime("%F"))
    return {}


# ------------------------------------------------------------------ Batterie
def batterie(o):
    soglia = o.get("soglia", 20)
    sys.path.insert(0, HERE)
    import hub
    devs = hub.parse_upower(hub.sh("upower", "-d")) + hub.kdeconnect()
    basse = sorted((d for d in devs if d.get("pct", 100) <= soglia and not d.get("charging")), key=lambda d: d["pct"])
    if basse:
        d = basse[0]
        return tip(trad("%s al %d%%: mettilo in carica") % (d["name"], d["pct"]), "battery-caution", id="bat" + d["name"])
    return {}


# ------------------------------------------------------------------ Foto: ricordi di questo giorno
def ricordi(foto, oggi=None):
    """Foto scattate (data del file) in questo stesso giorno negli anni passati, dalla piu' vecchia."""
    oggi = oggi or datetime.date.today()
    out = []
    for f in foto:
        d = datetime.date.fromtimestamp(f["date"])
        if (d.month, d.day) == (oggi.month, oggi.day) and d.year < oggi.year:
            out.append(dict(f, anni=oggi.year - d.year))
    return sorted(out, key=lambda f: f["date"])


def foto(o):
    if not o.get("ricordi", True):
        return {}
    sys.path.insert(0, HERE)
    import hub
    root = o.get("cartella") or cartella("PICTURES", trad("Immagini"))
    r = ricordi(hub.photos(root, limit=100000, seed=1))
    if not r:
        return {}
    anni = r[0]["anni"]
    quando = trad("Un anno fa") if anni == 1 else trad("%d anni fa") % anni
    n = len(r)
    return tip(trad("%s, oggi: %s") % (quando, trad("una foto") if n == 1 else trad("%d foto") % n), "view-calendar-day-symbolic",
               trad("Guarda"), "ricordi", json.dumps([{"path": f["path"], "date": f["date"]} for f in r[:30]]))


# ------------------------------------------------------------------ Concentrazione
def concentrazione(o):
    sys.path.insert(0, HERE)
    import hub
    st = hub.focus_status()
    if st["running"]:
        return {}
    now = datetime.datetime.now()
    mins = o.get("minuti", 25)
    if now.weekday() < 5 and 9 <= now.hour < 12 and st["today"] == 0:
        return tip(trad("Mattina ancora libera: %d minuti di concentrazione?") % mins, "chronometer-start", trad("Inizia"), "focus", str(mins), id="focus-mattina" + now.strftime("%F"))
    if now.weekday() < 5 and 14 <= now.hour < 17 and 0 < st["today"] < 50:
        return tip(trad("Oggi %d min di concentrazione: un'altra sessione?") % st["today"], "chronometer-start", trad("Inizia"), "focus", str(mins), id="focus-pome" + now.strftime("%F"))
    return {}


# ------------------------------------------------------------------ Giochi
def giochi(o):
    sys.path.insert(0, TOOLS)
    try:
        import steamlib
        gs = steamlib.games()[:1]
    except Exception:
        return {}
    if not gs or not gs[0].get("last"):
        return {}
    g = gs[0]
    fa = time.time() - g["last"]
    sera = datetime.datetime.now().hour >= 18 or datetime.datetime.now().weekday() >= 5
    if 2 * 86400 <= fa <= 14 * 86400 and sera:
        giorni = int(fa // 86400)
        return tip(trad("Non giochi a %s da %d giorni: una partita?") % (g["name"], giorni), "input-gaming-symbolic",
                   trad("Gioca"), "steam", str(g["appid"]))
    return {}


# ------------------------------------------------------------------ Note -> promemoria
def note_quando(notes, gia):
    """La nota piu' recente, non fatta, che contiene un quando (es. «domani alle 9»), non ancora proposta."""
    sys.path.insert(0, os.path.join(TOOLS, "tools"))
    sys.path.insert(0, TOOLS)
    import reminders
    for n in sorted(notes, key=lambda n: -n.get("ts", 0)):
        if n.get("done") or n.get("id") in gia:
            continue
        r = reminders.parse(n.get("text", ""))
        if r and r[0] > datetime.datetime.now():
            return n, r
    return None


def note(o):
    gia = load(os.path.join(STATE, "note-proposte.json"), [])
    t = note_quando(load(NOTES, []), gia)
    if not t:
        return {}
    n, (quando, cosa) = t
    giorno = trad("oggi") if quando.date() == datetime.date.today() else \
        trad("domani") if quando.date() == datetime.date.today() + datetime.timedelta(days=1) else quando.strftime(trad("%d/%m"))
    return tip(trad("«%s»: te lo ricordo %s alle %s?") % (cosa[:40], giorno, quando.strftime("%H:%M")), "appointment-new",
               trad("Ricordamelo"), "nota-promemoria", n["id"])


# ------------------------------------------------------------------ Promemoria
def promemoria(o):
    now = time.time()
    late = [i for i in load(REMINDERS, []) if not i.get("done") and now - 86400 * 3 <= i.get("at", 0) < now - 600]
    if late:
        n = len(late)
        return tip(trad("Un promemoria è in ritardo: lo sposto a domani alle 9?") if n == 1 else
                   trad("%d promemoria in ritardo: li sposto a domani alle 9?") % n,
                   "appointment-missed", trad("Sposta"), "rinvia")
    return {}


# ------------------------------------------------------------------ orologio e musica
def cambio_ora(now=None, ore=36):
    """(datetime, +1/-1) se nelle prossime `ore` cambia l'ora legale, altrimenti None."""
    now = now or datetime.datetime.now().astimezone()
    prima = now.utcoffset()
    for h in range(1, ore + 1):
        t = (now + datetime.timedelta(hours=h)).astimezone()
        if t.utcoffset() != prima:
            return t, 1 if t.utcoffset() > prima else -1
    return None


def orologio(opt, now=None):
    now = now or datetime.datetime.now()
    sp = load(os.path.join(HOME, ".local/state/mochaglass-tools/spegnimento.json"), None)
    if sp and sp.get("at"):
        verbo = {"poweroff": trad("si spegne"), "suspend": trad("va in sospensione"), "reboot": trad("si riavvia")}.get(sp.get("verb"), trad("si spegne"))
        return tip(trad("Il PC %s alle %s") % (verbo, sp["at"][11:16]), "system-shutdown", trad("Annulla"), "annulla-spegni", id="spegni:" + sp["at"])
    c = cambio_ora()
    if c:
        quando, verso = c
        giorno = trad("Stanotte") if quando.date() <= now.date() + datetime.timedelta(days=1) else trad("Domani notte")
        testo = (trad("%s torna l'ora solare: alle 3 saranno le 2, si dorme un'ora in più") if verso < 0
                 else trad("%s arriva l'ora legale: alle 2 saranno le 3, un'ora di sonno in meno")) % giorno
        return tip(testo, "chronometer", id="ora:" + quando.date().isoformat())
    if (now.hour == 0 and now.minute >= 30) or 1 <= now.hour < 5:
        modo = load(os.path.join(HOME, ".local/state/mochaglass-mode.json"), {}).get("mode", "")
        if modo != "relax":
            return tip(trad("È tardi: abbasso luci e suoni con la modalità Relax?"), "weather-clear-night", trad("Relax"), "modo", "relax",
                       id="tardi:" + now.date().isoformat())
    return {}


def volume_attuale():
    m = re.search(r"Volume:\s*([\d.]+)", sh("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"))
    return int(round(float(m.group(1)) * 100)) if m else 0


def musica(opt, now=None):
    now = now or time.time()
    if sh("playerctl", "status").strip() != "Playing":
        return {}
    vol = volume_attuale()
    uscita = sh("pactl", "get-default-sink").lower()
    cuffie = "bluez" in uscita or "headphone" in uscita or "headset" in uscita
    if vol >= (80 if cuffie else 95):
        return tip(trad("Volume al %d%%%s: lo porto al 60%% per le orecchie?") % (vol, trad(" in cuffia") if cuffie else ""),
                   "audio-volume-high", trad("Abbassa"), "volume", "60", id="volume")
    # una volta a settimana (per 20 minuti) propone il colore che segue la copertina, se è spento
    if not os.path.exists(os.path.join(CONF, "accento-musica")):
        st = os.path.join(STATE, "musica-accento.json")
        ultimo = load(st, {}).get("ultimo", 0)
        if now - ultimo > 7 * 86400:
            save(st, {"ultimo": now})
            ultimo = now
        if now - ultimo < 1200:
            return tip(trad("Il colore di Mocha può seguire la copertina del brano"), "media-album-cover", trad("Prova"), "accento-musica",
                       id="accento-musica")
    return {}


def rete(opt):
    sys.path.insert(0, HERE)
    import hub
    r = hub.rete()
    if r["tipo"] == "nessuna":
        return tip(trad("Sei offline: nessuna rete collegata"), "network-offline", trad("Reti"), "reti", id="offline")
    if r["tipo"] == "wifi" and 0 <= r["segnale"] < 30:
        return tip(trad("Wi-Fi debole (%d%%): avvicinati al router o usa il cavo") % r["segnale"], "network-wireless-signal-weak",
                   id="wifi-debole")
    return {}


CONSIGLI = {"system": sistema, "screentime": tempo, "battery": batterie, "photos": foto, "focus": concentrazione,
            "games": giochi, "notes": note, "reminders": promemoria, "clock": orologio, "music": musica, "net": rete}


# ------------------------------------------------------------------ azioni
def rinvia(now=None):
    """I promemoria in ritardo passano a domani alle 9 (e saranno ricordati di nuovo)."""
    now = now or time.time()
    domani = datetime.datetime.combine(datetime.date.fromtimestamp(now) + datetime.timedelta(days=1), datetime.time(9))
    items = load(REMINDERS, [])
    n = 0
    for i in items:
        if not i.get("done") and i.get("at", 0) < now:
            i["at"], i["notified"] = int(domani.timestamp()), 0
            n += 1
    save(REMINDERS, items)
    return n


def fai(tipo, arg=""):
    bg = lambda *c: subprocess.Popen(c, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if tipo == "pulizia":
        bg(*(MT + ["pulizia"]))
    elif tipo == "monitor":
        bg("plasma-systemmonitor", *(["--page-name", arg] if arg else []))
    elif tipo == "focus":
        bg("python3", os.path.join(HERE, "hub.py"), "concentrazione", "via", arg or "25")
    elif tipo == "steam":
        bg("xdg-open", "steam://rungameid/" + arg)
    elif tipo == "nota-promemoria":
        n = next((n for n in load(NOTES, []) if n.get("id") == arg), None)
        gia = load(os.path.join(STATE, "note-proposte.json"), [])
        save(os.path.join(STATE, "note-proposte.json"), (gia + [arg])[-200:])
        if n:
            bg(*(MT + ["ricordami", n["text"]]))
    elif tipo == "salta-nota":
        gia = load(os.path.join(STATE, "note-proposte.json"), [])
        save(os.path.join(STATE, "note-proposte.json"), (gia + [arg])[-200:])
    elif tipo == "reti":
        bg(*(MT + ["impostazioni", "rete:kcm_networkmanagement"]))
    elif tipo == "annulla-spegni":
        bg(*(MT + ["spegni", "annulla"]))
    elif tipo == "modo":
        bg("python3", os.path.join(HOME, ".local/share/mochaglass-modes/modes.py"), "toggle", arg)
    elif tipo == "volume" and arg.isdigit():
        bg("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%d%%" % min(100, int(arg)))
    elif tipo == "accento-musica":
        bg(*(MT + ["accento", "musica", "on"]))
    elif tipo == "rinvia":
        n = rinvia()
        subprocess.run(["notify-send", "-a", trad("Promemoria"), "-i", "appointment-new", trad("Spostati a domani"),
                        trad("%d promemoria: te li ricordo domani alle 9.") % n])
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "fai":
        return fai(argv[1] if len(argv) > 1 else "", argv[2] if len(argv) > 2 else "")
    # niente consigli sulla chiavetta di prova, né finché il Benvenuto è aperto la prima volta: parlano di abitudini che non ci sono
    nuovo = os.path.isdir("/run/initramfs/live") or not os.path.exists(os.path.join(HOME, ".config/mochaglass/benvenuto-visto"))
    f = None if nuovo else CONSIGLI.get(argv[0])
    try:
        opt = json.loads(argv[1]) if len(argv) > 1 and argv[1] else {}
    except ValueError:
        opt = {}
    try:
        out = f(opt) if f else {}
    except Exception as e:           # un suggerimento che non riesce non deve mai rompere il widget
        out = {}
        print("consigli: %s: %s" % (argv[0], e), file=sys.stderr)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
