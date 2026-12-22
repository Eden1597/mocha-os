"""Promemoria in italiano: «ricordami domani alle 9 di chiamare Luca».

Capisce: oggi, domani, dopodomani, stamattina, stasera, domattina, i giorni della settimana («venerdì», «lunedì
prossimo»), date («il 20», «il 20 dicembre», «20/12»), «tra 20 minuti / 2 ore / 3 giorni», l'ora («alle 9»,
«alle 15:30», «alle 9 e mezza», «a mezzogiorno», «alle 3 del pomeriggio»). Senza ora: alle 9 (stasera: alle 21).
Il promemoria va nel calendario personale (lo vedi nel widget Calendario e in «Oggi») e il servizio mochaglass-auto
avvisa all'ora giusta, anche dopo un riavvio.
    mt.py promemoria <frase> | promemoria elenco | promemoria fatto <id>
"""
import datetime
import os
import re
import uuid

import core

FILE = os.path.join(core.CONF, "promemoria.json")
ICS = os.path.join(core.HOME, ".local/share/apps/korganizer/std.ics")
GIORNI = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]
NUM = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "dieci": 10,
       "quindici": 15, "venti": 20, "trenta": 30, "mezz": 30, "mezza": 30, "mezzo": 30}


def _plain(s):
    import unicodedata
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


# ------------------------------------------------------------------ logica (testata)
def parse(text, now=None):
    """-> (datetime, cosa) oppure None se non c'e' un quando."""
    now = (now or datetime.datetime.now()).replace(second=0, microsecond=0)
    t = " " + _plain(text).strip() + " "
    t = re.sub(r"^ (ricordami|ricorda(mi)? di|promemoria|ricordarmi|mi ricordi)\b", " ", t)
    date, hour, minute, rel = None, None, 0, None
    used = []

    def take(m):
        used.append(m.group(0))

    # tra/fra N minuti/ore/giorni
    m = re.search(r"\b(tra|fra) (\d+|un|uno|una|due|tre|quattro|cinque|sei|dieci|quindici|venti|trenta|mezz)'? ?"
                  r"(minuti|minuto|min|ore|ora|giorni|giorno|settimane|settimana)\b", t)
    if m:
        n = int(m.group(2)) if m.group(2).isdigit() else NUM[m.group(2)]
        unit = m.group(3)
        if m.group(2) == "mezz":
            rel = datetime.timedelta(minutes=30)
        elif unit.startswith("min"):
            rel = datetime.timedelta(minutes=n)
        elif unit.startswith("or"):
            rel = datetime.timedelta(hours=n)
        elif unit.startswith("giorn"):
            rel = datetime.timedelta(days=n)
        else:
            rel = datetime.timedelta(weeks=n)
        take(m)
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
            try:
                date = datetime.date(year, month, day)
                if date < now.date() and not m.group(4):
                    date = datetime.date(year + 1, month, day) if (m.group(3) or m.group(5)) else \
                        (date.replace(month=month % 12 + 1, year=year + (month == 12)))
                take(m)
            except ValueError:
                date = None
    # l'ora
    m = re.search(r"\b(a mezzogiorno|a mezzanotte)\b", t)
    if m:
        hour, minute = (12, 0) if "giorno" in m.group(1) else (23, 59)
        take(m)
    else:
        m = re.search(r"\b(alle|all'|verso le|per le|ore)\s?(\d{1,2})(?:[:.](\d{2}))?( e mezza| e mezzo| e un quarto| meno un quarto)?"
                      r"( del pomeriggio| di pomeriggio| di sera| della sera| di mattina| del mattino| di notte)?\b", t)
        if m:
            hour = int(m.group(2))
            minute = int(m.group(3) or 0)
            extra = (m.group(4) or "").strip()
            if extra.startswith("e mezz"):
                minute = 30
            elif extra == "e un quarto":
                minute = 15
            elif extra == "meno un quarto":
                hour, minute = hour - 1, 45
            part = (m.group(5) or "").strip()
            if ("pomeriggio" in part or "sera" in part) and hour < 12:
                hour += 12
            elif not part and hour < 7 and date is None and rel is None:
                hour += 12           # «alle 3» senza altro: di pomeriggio
            take(m)
    if rel is None and date is None and hour is None:
        return None
    if rel is not None:
        when = now + rel
        if hour is not None and rel >= datetime.timedelta(days=1):
            when = when.replace(hour=hour, minute=minute)
    else:
        if date is None:
            date = now.date()
        if hour is None:
            hour = 21 if " stasera " in t else 9
        when = datetime.datetime.combine(date, datetime.time(hour % 24, minute))
        if when <= now and date == now.date() and not any(w in t for w in (" oggi ", " stamattina ", " stasera ")):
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
    what = what[:1].upper() + what[1:] if what else "Promemoria"
    return when, what


def ics_event(when, what, uid):
    def z(d):
        return d.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    now = datetime.datetime.now().astimezone()
    w = when.astimezone()
    return ("BEGIN:VEVENT\r\nDTSTAMP:%s\r\nCREATED:%s\r\nUID:%s\r\nSUMMARY:%s\r\nCATEGORIES:Promemoria\r\n"
            "DTSTART:%s\r\nDTEND:%s\r\nTRANSP:TRANSPARENT\r\nX-MOCHAGLASS:promemoria\r\nEND:VEVENT\r\n"
            % (z(now), z(now), uid, what.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n"),
               z(w), z(w + datetime.timedelta(minutes=15))))


# ------------------------------------------------------------------ comandi
def add(text):
    r = parse(text)
    if not r:
        core.notify("Promemoria: quando?", "Prova con «ricordami domani alle 9 di …» o «tra 20 minuti …».", icon="appointment-new")
        return None
    when, what = r
    uid = "mochaglass-" + uuid.uuid4().hex[:12]
    items = core.load_json(FILE, [])
    items.append({"id": uid, "at": int(when.timestamp()), "text": what, "done": False})
    os.makedirs(core.CONF, exist_ok=True)
    core.save_json(FILE, items)
    try:                                   # nel calendario personale (Akonadi legge il file quando cambia)
        os.makedirs(os.path.dirname(ICS), exist_ok=True)
        cal = open(ICS).read() if os.path.exists(ICS) else \
            "BEGIN:VCALENDAR\r\nPRODID:-//Mocha OS//promemoria//IT\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n"
        i = cal.rfind("END:VCALENDAR")
        cal = cal[:i] + ics_event(when, what, uid) + cal[i:]
        with open(ICS + ".tmp", "w") as fh:
            fh.write(cal)
        os.replace(ICS + ".tmp", ICS)
    except OSError:
        pass
    giorno = "oggi" if when.date() == datetime.date.today() else \
        "domani" if when.date() == datetime.date.today() + datetime.timedelta(days=1) else when.strftime("%d/%m")
    core.notify("Promemoria: " + what, "Te lo ricordo %s alle %s" % (giorno, when.strftime("%H:%M")), icon="appointment-new")
    return when, what


def main(cmd, args):
    if not args or args[0] == "elenco":
        for i in core.load_json(FILE, []):
            if not i.get("done"):
                print(datetime.datetime.fromtimestamp(i["at"]).strftime("%d/%m %H:%M"), i["text"], sep="\t")
        return 0
    if args[0] == "fatto" and len(args) > 1:
        items = core.load_json(FILE, [])
        for i in items:
            if i["id"] == args[1]:
                i["done"] = True
        core.save_json(FILE, items)
        return 0
    return 0 if add(" ".join(args)) else 1
