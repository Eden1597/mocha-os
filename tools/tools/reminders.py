"""Promemoria in italiano: «ricordami domani alle 9 di chiamare Luca».

Capisce: oggi, domani, dopodomani, stamattina, stasera, domattina, i giorni della settimana («venerdì», «lunedì
prossimo»), date («il 20», «il 20 dicembre», «20/12»), «tra 20 minuti / 2 ore / 3 giorni», l'ora («alle 9»,
«alle 15:30», «alle 9 e mezza», «a mezzogiorno», «alle 3 del pomeriggio»). Senza ora: alle 9 (stasera: alle 21).
Il promemoria va nel calendario personale (lo vedi nel widget Calendario e in «Oggi») e il servizio mochaglass-auto
avvisa all'ora giusta, anche dopo un riavvio.
Si ripete: «ogni giorno alle 8», «ogni lunedì», «dal lunedì al venerdì», «il 5 di ogni mese», «ogni anno il 3 maggio».
    mt.py promemoria <frase> | promemoria elenco | promemoria fatto <id> | promemoria ferma <id>
"""
import datetime
import os
import re
import uuid

import core
from tools import ripeti
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import trad  # noqa: E402

FILE = os.path.join(core.CONF, "promemoria.json")
ICS = os.path.join(core.HOME, ".local/share/apps/korganizer/std.ics")
GIORNI = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]
NUM = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "dieci": 10,
       "quindici": 15, "venti": 20, "trenta": 30, "mezz": 30, "mezza": 30, "mezzo": 30}


def _plain(s):
    import unicodedata
    return unicodedata.normalize("NFKD", s.replace("’", "'")).encode("ascii", "ignore").decode().lower()


_N = r"(\d+|un|uno|una|due|tre|quattro|cinque|sei|dieci|quindici|venti|trenta)"


def durata(t):
    """«tra un'ora e mezza», «fra 2 ore e 20 minuti», «tra un quarto d'ora» -> (timedelta, match) oppure None."""
    m = re.search(r"\b(?:tra|fra) (mezz'? ?ora|(?:un|tre) quart[oi] d'ora)\b", t)
    if m:
        return datetime.timedelta(minutes=30 if m.group(1).startswith("mezz") else 15 if m.group(1).startswith("un") else 45), m
    m = re.search(r"\b(?:tra|fra) (?:(\d+)[.,](\d+) ?(?:ore|h)|" + _N + r"'? ?(minuti|minuto|min|m|ore|ora|h|giorni|giorno|settimane|settimana)"
                  r"(?: e (mezza|mezzo|un quarto|" + _N + r" ?(?:minuti|minuto|min|m)))?)\b", t)
    if not m:
        return None
    if m.group(1):
        ore = float(m.group(1) + "." + m.group(2))
        return (datetime.timedelta(hours=ore), m) if ore < 90000 else None
    n, u, piu = int(m.group(3)) if m.group(3).isdigit() else NUM[m.group(3)], m.group(4), m.group(5) or ""
    uno = datetime.timedelta(minutes=1) if u.startswith("m") else datetime.timedelta(hours=1) if u[0] in "oh" else \
        datetime.timedelta(days=1) if u.startswith("g") else datetime.timedelta(weeks=1)
    if n * uno.total_seconds() > 10 * 366 * 86400 if n < 10 ** 9 else True:       # oltre dieci anni è un errore di battitura
        return None
    d = n * uno
    if piu.startswith("mezz"):
        d += uno / 2
    elif piu == "un quarto":
        d += uno / 4
    elif piu:
        d += datetime.timedelta(minutes=int(m.group(6)) if m.group(6).isdigit() else NUM[m.group(6)])
    return d, m


def orario(t):
    """«alle 9 e mezza», «alle 11 di sera», «all'una» -> (ora, minuti, parte del giorno, match); False se non esiste; None se manca."""
    m = re.search(r"\b(?:(?:alle|all'|verso le|per le|ore)\s?(\d{1,2})|all'una)(?:[:.](\d{2}))?( e mezza| e mezzo| e un quarto| e tre quarti| meno un quarto)?"
                  r"( del pomeriggio| di pomeriggio| di sera| della sera| di mattina| del mattino| di notte)?\b", t)
    if not m:
        return None
    hour, minute, extra, part = int(m.group(1) or 1), int(m.group(2) or 0), (m.group(3) or "").strip(), (m.group(4) or "").strip()
    if hour > 24 or minute > 59:
        return False
    if extra == "meno un quarto":
        hour, minute = (hour - 1) % 24, 45
    elif extra:
        minute = 30 if "mezz" in extra else 45 if "tre" in extra else 15
    if ("pomeriggio" in part or "sera" in part) and hour < 12:
        hour += 12
    return hour % 24, minute, part, m


# ------------------------------------------------------------------ logica (testata)
def parse(text, now=None):
    """-> (datetime, cosa) oppure None se non c'e' un quando."""
    r = parse_ogni(text, now)
    return r and r[:2]


def parse_ogni(text, now=None):
    """-> (datetime, cosa, ripetizione o None) oppure None se non c'e' un quando."""
    now = (now or datetime.datetime.now()).replace(second=0, microsecond=0)
    text = frasi.quando(text)
    t = " " + _plain(text).strip() + " "
    t = re.sub(r"^ (ricordami|ricorda(mi)? di|promemoria|ricordarmi|mi ricordi)\b", " ", t)
    date, hour, minute, rel, quando = None, None, 0, None, ""
    used = []

    def take(m):
        used.append(m.group(0))

    rip = ripeti.leggi(t)
    if rip:
        rip, hour, m, resto = rip
        t = t[:m.start()] + resto + t[m.end():]
        quando = "pomeriggio" if hour == 15 else "sera" if hour == 21 else ""
    d = None if rip else durata(t)
    if d:
        rel = d[0]
        take(d[1])
    elif re.search(r"\b(tra|fra) \d{7,}", t):
        return None
    # parole del giorno
    words = {"oggi": (0, None), "stamattina": (0, 9), "stamani": (0, 9), "oggi pomeriggio": (0, 15),
             "stasera": (0, 21), "stanotte": (0, 23), "domani mattina": (1, 9), "domattina": (1, 9),
             "domani pomeriggio": (1, 15), "domani sera": (1, 21), "domani": (1, None), "dopodomani": (2, None)}
    for w in sorted(words, key=len, reverse=True):
        m = re.search(r"\b" + w + r"\b", t)
        if m:
            d, h = words[w]
            date = now.date() + datetime.timedelta(days=d)
            if h is not None:
                hour = h
            quando = "sera" if w in ("stasera", "domani sera") else "pomeriggio" if "pomeriggio" in w else "notte" if w == "stanotte" else ""
            take(m)
            break
    if date is None:
        m = re.search(r"\b(" + "|".join(GIORNI) + r")( prossimo| prossima)?\b", t)
        if m:
            wd = GIORNI.index(m.group(1))
            ahead = (wd - now.weekday()) % 7 or 7
            date = now.date() + datetime.timedelta(days=ahead)
            take(m)
    if date is None:
        m = re.search(r"\b(il |l')?(\d{1,2})(?:/(\d{1,2})(?:/(\d{2,4}))?| (" + "|".join(MESI) + r"))?\b(?! ?:| ?minut| ?or| ?giorn)", t)
        if m and (m.group(1) or m.group(3) or m.group(5)):
            day = int(m.group(2))
            month = int(m.group(3)) if m.group(3) else (MESI.index(m.group(5)) + 1 if m.group(5) else now.month)
            year = int(m.group(4)) if m.group(4) else now.year
            year = year + 2000 if year < 100 else year
            for _ in range(60):                  # «il 31» o «il 29 febbraio»: la prossima volta che quel giorno esiste
                try:
                    date = datetime.date(year, month, day)
                except ValueError:
                    date = None
                if m.group(4) or date and date >= now.date():
                    break
                date = None
                if m.group(3) or m.group(5):
                    year += 1
                else:
                    month, year = month % 12 + 1, year + (month == 12)
            if date is None:
                return None
            take(m)
    # l'ora
    m = re.search(r"\b(a mezzogiorno|a mezzanotte)\b", t)
    if m:
        hour, minute = (12, 0) if "giorno" in m.group(1) else (23, 59)
        take(m)
    else:
        o = orario(t)
        if o is False:
            return None
        if o:
            hour, minute, part, m = o
            if not part and quando in ("sera", "notte") and 5 <= hour < 12 or not part and quando == "pomeriggio" and 1 <= hour < 12:
                hour += 12           # «stasera alle 8»
            elif quando in ("sera", "notte") and (hour < 5 or hour == 12):
                hour, date = hour % 12, date and date + datetime.timedelta(days=0 if quando == "notte" and now.hour < 5 else 1)
            elif rip:
                pass                 # «ogni giorno alle 6» è la mattina
            elif not part and hour < 7 and date is None and rel is None:
                hour += 12           # «alle 3» senza altro: di pomeriggio
            elif not part and hour < 12 and date == now.date() and (hour, minute) <= (now.hour, now.minute):
                hour += 12           # «oggi alle 5» detto alle due
            take(m)
    if rel is None and date is None and hour is None and not rip:
        return None
    if rel is not None:
        when = now + rel
        if hour is not None and rel >= datetime.timedelta(days=1):
            when = when.replace(hour=hour, minute=minute)
    else:
        detta = date is not None
        if date is None:
            date = now.date()
        if hour is None:
            hour = 21 if " stasera " in t else 9
        when = datetime.datetime.combine(date, datetime.time(hour % 24, minute))
        if rip:
            when = ripeti.prima(when, rip, now, detta)
            rip = ripeti.completa(rip, when)
        elif when <= now and date == now.date() and not any(w in t for w in (" oggi ", " stamattina ", " stasera ")):
            when += datetime.timedelta(days=1)
    what = t
    for u in used:
        what = what.replace(u, " ", 1)
    what = re.sub(r"\s+", " ", what).strip()
    what = re.sub(r"^(di |che |a |da |per |e )+", "", what).strip(" ,.")
    # rimette le maiuscole e gli accenti del testo originale, se la frase c'e' tale e quale
    plain = _plain(text)
    orig = re.search(re.escape(what).replace(r"\ ", r"\s+"), plain) if what else None
    if orig and len(plain) == len(text):
        what = text[orig.start():orig.end()]
    what = what[:1].upper() + what[1:] if what else trad("Promemoria")
    return when, what, rip or None


def ics_event(when, what, uid, ogni=None):
    def z(d):
        return d.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    now = datetime.datetime.now().astimezone()
    w = when.astimezone()
    if ogni:                              # ora locale senza fuso: con l'ora legale resta alla stessa ora
        z2 = lambda d: d.strftime("%Y%m%dT%H%M%S")  # noqa: E731
    else:
        z2 = z
    return ("BEGIN:VEVENT\r\nDTSTAMP:%s\r\nCREATED:%s\r\nUID:%s\r\nSUMMARY:%s\r\nCATEGORIES:Promemoria\r\n"
            "DTSTART:%s\r\nDTEND:%s\r\n%sTRANSP:TRANSPARENT\r\nX-MOCHAGLASS:promemoria\r\nEND:VEVENT\r\n"
            % (z(now), z(now), uid, what.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n"),
               z2(w), z2(w + datetime.timedelta(minutes=15)), "RRULE:%s\r\n" % ripeti.regola(ogni) if ogni else ""))


def senza_evento(cal, uid):
    """Il calendario senza l'evento con quell'UID."""
    return re.sub(r"BEGIN:VEVENT\r?\n(?:(?!END:VEVENT).*\r?\n)*?UID:" + re.escape(uid) + r"\r?\n(?:(?!END:VEVENT).*\r?\n)*END:VEVENT\r?\n", "", cal)


# ------------------------------------------------------------------ comandi
def add(text):
    r = parse_ogni(text)
    if not r:
        core.notify(trad("Promemoria: quando?"), trad("Prova con «ricordami domani alle 9 di …» o «tra 20 minuti …»."), icon="appointment-new")
        return None
    when, what, ogni = r
    if when <= datetime.datetime.now():
        core.notify(trad("Quell'ora è già passata"), trad("Sarebbe stato alle %s. Prova con «domani alle %s».") % ((when.strftime("%H:%M"),) * 2), icon="appointment-new")
        return None
    uid = "mochaglass-" + uuid.uuid4().hex[:12]
    items = core.load_json(FILE, [])
    items.append(dict({"id": uid, "at": int(when.timestamp()), "text": what, "done": False}, **({"ogni": ogni} if ogni else {})))
    os.makedirs(core.CONF, exist_ok=True)
    core.save_json(FILE, items)
    try:                                   # nel calendario personale (Akonadi legge il file quando cambia)
        os.makedirs(os.path.dirname(ICS), exist_ok=True)
        cal = open(ICS).read() if os.path.exists(ICS) else \
            "BEGIN:VCALENDAR\r\nPRODID:-//Mocha OS//promemoria//IT\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n"
        i = cal.rfind("END:VCALENDAR")
        cal = cal[:i] + ics_event(when, what, uid, ogni) + cal[i:]
        with open(ICS + ".tmp", "w") as fh:
            fh.write(cal)
        os.replace(ICS + ".tmp", ICS)
    except OSError:
        pass
    giorno = trad("oggi") if when.date() == datetime.date.today() else \
        trad("domani") if when.date() == datetime.date.today() + datetime.timedelta(days=1) else when.strftime(trad("%d/%m"))
    if ogni:
        core.notify(trad("Promemoria: ") + what, trad("%s alle %s, da %s") % (ogni["detto"][:1].upper() + ogni["detto"][1:], when.strftime("%H:%M"),
                    giorno), icon="appointment-new")
        return when, what
    core.notify(trad("Promemoria: ") + what, trad("Te lo ricordo %s alle %s") % (giorno, when.strftime("%H:%M")), icon="appointment-new")
    return when, what


def ferma(rid):
    """Non ripetere più, qui e nel calendario."""
    items = core.load_json(FILE, [])
    it = next((i for i in items if i["id"] == rid), None)
    if not it:
        return
    serie = it.get("serie") or it["id"]
    if it["at"] <= datetime.datetime.now().timestamp():
        it["done"] = True                 # hai risposto all'avviso: non resta «in ritardo»
    core.save_json(FILE, ripeti.ferma(items, serie))
    try:
        with open(ICS, newline="") as fh:
            cal = fh.read()
        nuovo = senza_evento(cal, serie)
        if nuovo != cal:
            with open(ICS + ".tmp", "w", newline="") as fh:
                fh.write(nuovo)
            os.replace(ICS + ".tmp", ICS)
    except OSError:
        pass
    core.notify(trad("Non si ripete più"), it["text"], icon="appointment-new")


def main(cmd, args):
    if not args or args[0] == "elenco":
        for i in core.load_json(FILE, []):
            if not i.get("done"):
                print(datetime.datetime.fromtimestamp(i["at"]).strftime(trad("%d/%m %H:%M")),
                      i["text"] + (" (%s)" % i["ogni"].get("detto", trad("si ripete")) if i.get("ogni") else ""), sep="\t")
        return 0
    if args[0] == "fatto" and len(args) > 1:
        import time
        items = core.load_json(FILE, [])
        if any(i["id"] == args[1] and i.get("ogni") for i in items):       # spuntato in anticipo: resta quello dopo
            items = ripeti.avanza(items, time.time(), args[1])
        for i in items:
            if i["id"] == args[1]:
                i["done"] = True
        core.save_json(FILE, items)
        return 0
    if args[0] == "ferma" and len(args) > 1:
        ferma(args[1])
        return 0
    return 0 if add(" ".join(args)) else 1
