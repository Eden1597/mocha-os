"""Misure, valute e orari di altri Paesi: «5 miglia», «72 °F», «$49.99», «3 PM EST» diventano quello che usiamo noi.

Lo usano la Mocha Island (quando copi o scrivi una misura) e i suoi comandi. Tutto in locale, tranne i cambi: la tabella
del giorno della Banca Centrale Europea, scaricata intera (nessun dato tuo) al massimo ogni 12 ore e solo se serve.
"""
import datetime
import json
import os
import re
import time
import urllib.request

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import PUNTO, migliaia, trad  # noqa: E402

CAMBI = os.path.join(core.HOME, ".cache", "mochaglass", "cambi.json")
BCE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"

# unità: nome scritto -> (grandezza, quanto vale nell'unità base, da sola si converte?)
U = {}


def _u(grandezza, fattore, straniera, *nomi):
    for n in nomi:
        U[n] = (grandezza, fattore, straniera, nomi[0])
    U.setdefault(trad(nomi[0]).lower(), U[nomi[0]])          # «5 Meilen», «5 millas»


_u("lunghezza", 0.0254, True, "pollici", "in", "inch", "inches", "pollice", '"', "″")
_u("lunghezza", 0.3048, True, "piedi", "ft", "foot", "feet", "piede", "'", "′")
_u("lunghezza", 0.9144, True, "iarde", "yd", "yard", "yards", "iarda")
_u("lunghezza", 1609.344, True, "miglia", "mi", "mile", "miles", "miglio")
_u("lunghezza", 0.001, False, "mm", "millimetri", "millimetro")
_u("lunghezza", 0.01, False, "cm", "centimetri", "centimetro")
_u("lunghezza", 1, False, "m", "metri", "metro")
_u("lunghezza", 1000, False, "km", "chilometri", "chilometro")
_u("peso", 0.45359237, True, "libbre", "lb", "lbs", "pound", "pounds", "libbra")
_u("peso", 0.028349523, True, "once", "oz", "ounce", "ounces", "oncia")
_u("peso", 6.35029318, True, "stone")
_u("peso", 0.001, False, "g", "grammi", "grammo")
_u("peso", 1, False, "kg", "chili", "chilo", "chilogrammi", "chilogrammo")
_u("volume", 3.785411784, True, "galloni", "gal", "gallon", "gallons", "gallone")
_u("volume", 0.0295735296, True, "once liquide", "fl oz", "fl. oz", "fluid ounces", "fluid ounce")
_u("volume", 0.2365882365, True, "tazze", "cup", "cups", "tazza")
_u("volume", 0.473176473, True, "pinte", "pt", "pint", "pints", "pinta")
_u("volume", 0.0147867648, True, "cucchiai", "tbsp", "tablespoon", "tablespoons")
_u("volume", 0.00492892159, True, "cucchiaini", "tsp", "teaspoon", "teaspoons")
_u("volume", 0.001, False, "ml", "millilitri", "millilitro")
_u("volume", 1, False, "l", "litri", "litro")
_u("velocità", 0.44704, True, "mph", "miglia orarie", "miles per hour")
_u("velocità", 0.514444, True, "nodi", "kn", "knots", "kt")
_u("velocità", 1 / 3.6, False, "km/h", "kmh", "chilometri orari")
_u("superficie", 0.09290304, True, "piedi quadrati", "sq ft", "sqft", "ft²", "square feet")
_u("superficie", 4046.8564224, True, "acri", "acre", "acres", "ac")
_u("superficie", 1, False, "m²", "mq", "m2", "metri quadrati")
_u("superficie", 10000, False, "ettari", "ha", "ettaro")
_u("temperatura", 0, True, "°F", "f", "fahrenheit", "gradi fahrenheit")
_u("temperatura", 0, False, "°C", "c", "celsius", "gradi celsius", "gradi")
_u("temperatura", 0, True, "K", "kelvin")
# in cosa si converte quando non lo dici: (dalle nostre misure, dalle altre)
VERSO = dict(zip("lunghezza peso volume velocità superficie temperatura".split(), "miglia,libbre,galloni,mph,piedi quadrati,°F".split(",")))

VAL = {"€": "EUR", "eur": "EUR", "euro": "EUR", "$": "USD", "us$": "USD", "usd": "USD", "dollari": "USD", "dollaro": "USD",
       "dollars": "USD", "dollar": "USD", "£": "GBP", "gbp": "GBP", "sterline": "GBP", "sterlina": "GBP", "chf": "CHF",
       "franchi": "CHF", "franchi svizzeri": "CHF", "¥": "JPY", "jpy": "JPY", "yen": "JPY", "cny": "CNY", "yuan": "CNY",
       "cad": "CAD", "aud": "AUD", "pln": "PLN", "zloty": "PLN", "sek": "SEK", "nok": "NOK", "dkk": "DKK", "czk": "CZK",
       "ron": "RON", "huf": "HUF", "try": "TRY", "brl": "BRL", "inr": "INR", "krw": "KRW", "₹": "INR", "₩": "KRW", "₺": "TRY"}
# solo sigle senza doppioni (CST e IST vogliono dire più cose)
ZONE = {"utc": "UTC", "gmt": "UTC", "est": -5, "edt": -4, "pst": -8, "pdt": -7, "mst": -7, "mdt": -6, "cdt": -5,
        "et": "America/New_York", "pt": "America/Los_Angeles", "bst": 1, "jst": "Asia/Tokyo", "kst": "Asia/Seoul"}

NUM = r"[-−]?\d[\d.,'\u00a0\u202f ]*"


def numero(s, soldi=False):
    """«1.234,56» o «1,234.56» -> 1234.56. Un solo segno con tre cifre dopo: migliaia se è una virgola o se sono soldi."""
    s = re.sub(r"[\s'\u00a0\u202f]", "", s).replace("−", "-").rstrip(".,")
    if "," in s and "." in s:
        dec = max(s.rfind(","), s.rfind("."))
        s = re.sub(r"[.,]", "", s[:dec]) + "." + s[dec + 1:]
    elif s.count(",") > 1 or s.count(".") > 1:
        s = re.sub(r"[.,]", "", s)
    elif re.fullmatch(r"-?[1-9]\d{0,2},\d{3}", s) or (soldi and re.fullmatch(r"-?[1-9]\d{0,2}\.\d{3}", s)):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
    return float(s)


def scrivi(v, cifre=None, gruppi=True):
    """Numero nella lingua dell'utente, con un numero sensato di decimali."""
    if cifre is None:
        a = abs(v)
        cifre = 0 if a >= 1000 else 1 if a >= 100 else 2
    t = ("{:,.{}f}" if gruppi else "{:.{}f}").format(v, cifre)
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else migliaia(t)


def _unita(nome):
    n = nome.strip().rstrip(".")
    return U.get(n) or U.get(n.lower())


def _bella(v, grandezza, stesso=None):
    """Valore in unità base -> (testo) nella misura metrica più comoda."""
    a = abs(v)
    if grandezza == "lunghezza":
        return (scrivi(v / 1000) + " km") if a >= 1000 else (scrivi(v) + " m") if a >= 1 else (scrivi(v * 100) + " cm") if a >= 0.01 else scrivi(v * 1000) + " mm"
    if grandezza == "peso":
        return (scrivi(v) + " kg") if a >= 1 else scrivi(v * 1000, 0) + " g"
    if grandezza == "volume":
        return trad("%s litri") % scrivi(v) if a >= 1 else scrivi(v * 1000, 0) + " ml"
    if grandezza == "velocità":
        return scrivi(v * 3.6, 0 if a > 3 else 1) + " km/h"
    return trad("%s ettari") % scrivi(v / 10000) if a >= 10000 else scrivi(v) + " m²"


def _in(v, u):
    return scrivi(v / u[1]) + " " + trad(u[3])


def _gradi(x, da, a):
    c = {"°F": (x - 32) * 5 / 9, "K": x - 273.15}.get(da, x)
    return {"°F": c * 9 / 5 + 32, "K": c + 273.15}.get(a, c)


def _misura(x, da, a=None):
    """-> testo del risultato, oppure None se non si può."""
    g = da[0]
    if a is not None and (a[0] != g or a[3] == da[3]):
        return None
    if g == "temperatura":
        meta = a[3] if a else ("°C" if da[2] else "°F")
        return scrivi(_gradi(x, da[3], meta), 1) + " " + meta
    v = x * da[1]
    if a:
        return _in(v, a)
    return _bella(v, g) if da[2] else _in(v, U[VERSO[g]])


# ------------------------------------------------------------------ cambi
def leggi_bce(xml):
    r = {c: float(v) for c, v in re.findall(r"currency=['\"]([A-Z]{3})['\"]\s+rate=['\"]([\d.]+)['\"]", xml)}
    g = re.search(r"time=['\"](\d{4}-\d\d-\d\d)['\"]", xml)
    if len(r) < 15 or not g:
        raise ValueError(trad("tabella dei cambi non riconosciuta"))
    r["EUR"] = 1.0
    return {"giorno": g.group(1), "cambi": r}


def cambi(rete=True):
    """Tabella dei cambi {giorno, cambi}; None se non c'è. Se la rete manca va bene anche quella vecchia."""
    d = core.load_json(CAMBI, None)
    try:
        if d and time.time() - os.path.getmtime(CAMBI) < 12 * 3600:
            return d
    except OSError:
        pass
    if not rete:
        return d
    try:
        req = urllib.request.Request(BCE, headers={"User-Agent": "MochaOS/1.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            n = leggi_bce(r.read(200_000).decode("utf-8", "replace"))
        os.makedirs(os.path.dirname(CAMBI), exist_ok=True)
        with open(CAMBI + ".tmp", "w") as fh:
            json.dump(n, fh)
        os.replace(CAMBI + ".tmp", CAMBI)
        return n
    except Exception:
        return d


def _soldi(x, da, a, rete):
    d = cambi(rete)
    if not d or da not in d["cambi"] or a not in d["cambi"]:
        return None
    v = x / d["cambi"][da] * d["cambi"][a]
    t = migliaia("{:,.2f}".format(v))
    g = datetime.date.fromisoformat(d["giorno"])
    return t + (" €" if a == "EUR" else " " + a), trad("Cambio BCE del %d/%d") % (g.day, g.month)


# ------------------------------------------------------------------ orari
def _ora(m, adesso=None):
    h, mi, ap, z = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower().replace(".", ""), m.group(4).lower()
    if ap and not 1 <= h <= 12 or h > 23 or mi > 59:
        return None
    if ap:
        h = h % 12 + (12 if ap == "pm" else 0)
    from zoneinfo import ZoneInfo
    zona = ZONE[z]
    tz = datetime.timezone(datetime.timedelta(hours=zona)) if isinstance(zona, int) else ZoneInfo(zona)
    adesso = adesso or datetime.datetime.now().astimezone()
    qui = adesso.astimezone(tz).replace(hour=h, minute=mi, second=0, microsecond=0)
    loc = qui.astimezone(adesso.tzinfo) if adesso.tzinfo and not isinstance(adesso.tzinfo, datetime.timezone) else qui.astimezone()
    salto = (loc.date() - qui.date()).days
    return loc.strftime("%H:%M") + (trad(" del giorno dopo") if salto > 0 else trad(" del giorno prima") if salto < 0 else "")


# ------------------------------------------------------------------ ingresso unico
def converti(testo, chiesto=False, rete=True, adesso=None):
    """-> {da, a, nota, icona} oppure None.

    chiesto=False: appunti appena copiati, si convertono solo misure e valute straniere.
    chiesto=True: l'hai chiesto tu, vale anche al contrario («20 km» -> miglia, «50 €» -> USD).
    """
    t = " ".join((testo or "").split())
    if not t or len(t) > 60 or not re.search(r"\d", t):
        return None
    t = re.sub(r"^(?:converti|quanto fa(?:nno)?|quanti? (?:sono|è)|trasforma)\s+", "", t, flags=re.I).rstrip("?! ")
    meta, base = None, t
    m = re.fullmatch(r"(.+?)\s+(?:in|a|to|en|em)\s+([^\d]+)", t, re.I)
    if m and (_unita(m.group(2)) or m.group(2).strip().lower() in VAL):
        base, meta = m.group(1), m.group(2).strip()

    def fatto(da, a, nota, icona):
        return {"da": da, "a": a, "nota": nota, "icona": icona}

    # orario
    z = "|".join(sorted(ZONE, key=len, reverse=True))
    m = re.fullmatch(r"(\d{1,2})(?:[:.](\d\d))?\s*([ap]\.?m\.?)?\s*(%s)" % z, base, re.I)
    if m and not meta and (m.group(2) or m.group(3)):
        o = _ora(m, adesso)
        return fatto(base, o, trad("Ora italiana") if time.tzname[0] == "CET" else trad("Ora di qui"), "preferences-system-time") if o else None
    # piedi e pollici: 5'11"
    m = re.fullmatch(r"(\d{1,2})\s*(?:'|′|ft|feet)\s*(\d{1,2}(?:[.,]\d)?)\s*(?:\"|″|''|in|inches)?", base, re.I)
    if m and not meta:
        v = int(m.group(1)) * 0.3048 + numero(m.group(2)) * 0.0254
        return fatto(base, scrivi(v) + " m", trad("Lunghezza"), "measure")
    # valute: simbolo prima o dopo
    v = "|".join(sorted(map(re.escape, VAL), key=len, reverse=True))
    m = re.fullmatch(r"(?:(%s)\s*(%s)|(%s)\s*(%s))" % (v, NUM, NUM, v), base, re.I)
    if m:
        da = VAL[(m.group(1) or m.group(4)).lower()]
        try:
            x = numero(m.group(2) or m.group(3), soldi=True)
        except ValueError:
            return None
        a = VAL.get(meta.lower()) if meta else ("EUR" if da != "EUR" else "USD" if chiesto else None)
        if not a or a == da:
            return None
        r = _soldi(x, da, a, rete)
        return fatto(base, r[0], r[1], "view-currency-list") if r else None
    # misure
    m = re.fullmatch(r"(%s)\s*([^\d\s].*)" % NUM, base)
    if not m:
        return None
    da, a = _unita(m.group(2)), _unita(meta) if meta else None
    if not da or (meta and not a) or not (da[2] or chiesto or a):
        return None
    if not (chiesto or meta) and m.group(2).strip().lower() in ("in", "c", "f", "k", "m", "l", "g", "'", "ac", "pt", "kt", "mi"):
        return None            # troppo ambiguo per farsi avanti da soli («5 in», «3 f»)
    try:
        r = _misura(numero(m.group(1), soldi=not PUNTO and not da[2]), da, a)      # «1.500 m» sono mille e cinquecento; «1.500 miles» arriva dall'inglese
    except ValueError:
        return None
    return fatto(base, r, trad("Capacità") if da[0] == "volume" else trad(da[0].capitalize()), "temperature-normal" if da[0] == "temperatura" else "measure") if r else None


# ------------------------------------------------------------------ conti, senza eval
def cifre(espr):
    """I numeri di un conto come li legge Python: «1.234,5» in italiano, «1,234.5» in inglese. Con tutti e due i segni i decimali sono dopo l'ultimo."""
    def uno(m):
        n = m.group(0)
        if "," in n and "." in n:
            n = n.replace("," if n.rfind(".") > n.rfind(",") else ".", "")
        elif re.fullmatch(r"[1-9]\d{0,2}(?:%s\d{3})+" % ("," if PUNTO else r"\."), n):
            n = re.sub("[.,]", "", n)
        return n.replace(",", ".")
    return re.sub(r"\d[\d.,]*", uno, re.sub(r"(?<=\d)[\u00a0\u202f](?=\d{3})", "", espr))


def calcola(espr):
    """Conto con + - * / ^ % e parentesi. ValueError se non è un conto o se verrebbe un numero enorme."""
    import ast
    import operator as op
    ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Mod: op.mod}
    if len(espr) > 160:
        raise ValueError(trad("troppo lungo"))

    def v(n):
        if isinstance(n, ast.Expression):
            return v(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -v(n.operand) if isinstance(n.op, ast.USub) else v(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = v(n.left), v(n.right)
            if isinstance(n.op, ast.Pow):
                if abs(b) > 64 or abs(a) > 1e9:
                    raise ValueError(trad("numero enorme"))
                r = a ** b
            elif type(n.op) in ops:
                r = ops[type(n.op)](a, b)
            else:
                raise ValueError("operazione")
            if isinstance(r, complex) or abs(r) > 1e30:
                raise ValueError(trad("numero enorme"))
            return r
        raise ValueError(trad("non è un conto"))
    try:
        return v(ast.parse(espr.strip(), mode="eval"))
    except (SyntaxError, ZeroDivisionError, OverflowError, RecursionError) as e:
        raise ValueError(str(e))
