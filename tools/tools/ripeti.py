"""Promemoria che si ripetono: «ogni giorno», «ogni lunedì», «ogni 2 settimane», «ogni 5 del mese», «ogni anno».

Solo libreria standard: lo usano reminders.py (quando scrivi la frase) e mochaglass-auto (quando il promemoria scatta).
Nel file promemoria.json la ripetizione sta in "ogni": {"u": unità, "n": quante, "g": giorno del mese, "detto": "ogni lunedì"}.
"""
import calendar
import datetime
import re
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import nome_giorno, scrivi_data, trad  # noqa: E402

GIORNI = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
_G, _M = "|".join(GIORNI), "|".join(MESI)
_NUM = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "dieci": 10}


def leggi(t):
    """Frase minuscola senza accenti -> (ripetizione, ora di partenza o None, match, testo da lasciare al suo posto), o None."""
    def r(u, n=1, **k):
        return dict({"u": u, "n": n}, **k)
    m = re.search(r"\b(?:ogni giorno feriale|tutti i giorni feriali|nei giorni feriali|dal lunedi al venerdi)\b", t)
    if m:
        return r("feriali"), None, m, " "
    m = re.search(r"\b(?:ogni|tutte le|tutti i) (giorno|giorni|mattina|mattine|pomeriggio|pomeriggi|sera|sere)\b", t)
    if m:
        return r("giorni"), 9 if m.group(1)[0] == "m" else 21 if m.group(1)[0] == "s" else 15 if m.group(1)[0] == "p" else None, m, " "
    m = re.search(r"\b(?:ogni|tutti i|tutte le) (" + _G + r"|domeniche|sabati)\b", t)
    if m:
        g = {"domeniche": "domenica", "sabati": "sabato"}.get(m.group(1), m.group(1))
        return r("settimane", w=GIORNI.index(g)), None, m, " "
    m = re.search(r"\b(?:ogni|il|l')? ?(\d{1,2}) (?:di ogni mese|del mese|di tutti i mesi)\b", t)
    if m and 1 <= int(m.group(1)) <= 31:
        return r("mesi", g=int(m.group(1))), None, m, " "
    m = re.search(r"\b(?:ogni|tutti gli anni il|ogni anno il) (\d{1,2}) (" + _M + r")\b", t)
    if m and 1 <= int(m.group(1)) <= 31:
        return r("anni", g=int(m.group(1))), None, m, " il %s %s " % (m.group(1), m.group(2))
    m = re.search(r"\b(?:ogni (\d{1,3}|due|tre|quattro|cinque|sei|dieci) (giorni|settimane|mesi|anni)|ogni (settimana|mese|anno)|tutte le (settimane)|tutti i (mesi)|tutti gli (anni))\b", t)
    if m:
        n = int(m.group(1)) if (m.group(1) or "").isdigit() else _NUM.get(m.group(1), 1)
        u = m.group(2) or {"settimana": "settimane", "mese": "mesi", "anno": "anni"}.get(m.group(3)) or m.group(4) or m.group(5) or m.group(6)
        return (r(u, n), None, m, " ") if n else None
    return None


def prossimo(d, o):
    """La volta dopo `d`, alla stessa ora."""
    n, u = max(1, int(o.get("n", 1))), o["u"]
    if u == "feriali":
        d += datetime.timedelta(days=1)
        while d.weekday() > 4:
            d += datetime.timedelta(days=1)
        return d
    if u in ("giorni", "settimane"):
        return d + datetime.timedelta(days=n * (7 if u == "settimane" else 1))
    m = d.month - 1 + n * (12 if u == "anni" else 1)
    y, m = d.year + m // 12, m % 12 + 1
    return d.replace(year=y, month=m, day=min(o.get("g") or d.day, calendar.monthrange(y, m)[1]))     # il 31 nei mesi corti: l'ultimo


def prima(d, o, now, data_detta=False):
    """La prima volta, da adesso in poi, partendo da `d` (oggi all'ora chiesta, o la data scritta)."""
    if not data_detta:
        if "w" in o:
            d += datetime.timedelta(days=(o["w"] - d.weekday()) % 7)
        elif o["u"] == "mesi" and o.get("g"):
            d = d.replace(day=min(o["g"], calendar.monthrange(d.year, d.month)[1]))
    while d <= now or o["u"] == "feriali" and d.weekday() > 4:
        d = prossimo(d, o)
    return d


def completa(o, d):
    """Fissa il giorno del mese e la frase da mostrare."""
    o = dict(o)
    if o["u"] in ("mesi", "anni"):
        o.setdefault("g", d.day)
    n, u = o["n"], o["u"]
    if u == "feriali":
        o["detto"] = trad("dal lunedì al venerdì")
    elif n > 1:
        o["detto"] = {"giorni": trad("ogni %d giorni"), "settimane": trad("ogni %d settimane"), "mesi": trad("ogni %d mesi"), "anni": trad("ogni %d anni")}[u] % n
    else:
        o["detto"] = {"giorni": trad("ogni giorno"), "settimane": trad("ogni %s") % nome_giorno(d.weekday()), "mesi": trad("il %d di ogni mese") % o.get("g", d.day),
                      "anni": trad("ogni anno, il %s") % scrivi_data(d)}[u]
    return o


def regola(o):
    """RRULE per il calendario."""
    n = ";INTERVAL=%d" % o["n"] if o["n"] > 1 else ""
    if o["u"] == "feriali":
        return "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR"
    if o["u"] == "mesi" and o.get("g", 1) > 28:
        return "FREQ=MONTHLY%s;BYMONTHDAY=%s;BYSETPOS=-1" % (n, ",".join(str(g) for g in range(28, o["g"] + 1)))
    return "FREQ=" + {"giorni": "DAILY", "settimane": "WEEKLY", "mesi": "MONTHLY", "anni": "YEARLY"}[o["u"]] + n


def successivo(it, now):
    """Da un promemoria che si ripete, quello dopo (sempre nel futuro). Le volte perse a PC spento non si accumulano."""
    d, adesso = datetime.datetime.fromtimestamp(it.get("era", it["at"])), datetime.datetime.fromtimestamp(now)
    d = prossimo(d, it["ogni"])
    while d <= adesso:
        d = prossimo(d, it["ogni"])
    serie = it.get("serie") or it["id"]
    return {"id": "%s-%s" % (serie, d.strftime("%Y%m%d%H%M")), "at": int(d.timestamp()), "text": it["text"], "done": False,
            "ogni": it["ogni"], "serie": serie}


def avanza(items, now, fatto=None):
    """Per ogni promemoria che si ripete ormai scattato (o spuntato: `fatto`) aggiunge il successivo. -> elenco nuovo."""
    out = []
    for i in items:
        o = i.get("ogni")
        if isinstance(o, dict) and o.get("u") and (i.get("at", 0) <= now or i["id"] == fatto):
            dopo = successivo(i, max(now, i["at"]) if i["id"] == fatto else now)
            vecchio = dict({k: v for k, v in i.items() if k != "ogni"}, serie=dopo["serie"])
            if now - i.get("at", 0) > 86400:                  # PC spento da giorni: quella volta è passata
                vecchio["done"] = True
            out += [vecchio, dopo]
        else:
            out.append(i)
    return out


def ferma(items, serie):
    """Non ripetere più: via le volte future, quella già scattata resta."""
    return [i for i in items if not ((i.get("serie") or i["id"]) == serie and i.get("ogni"))]
