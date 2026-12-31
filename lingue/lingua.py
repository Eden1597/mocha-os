"""Le lingue di Mocha OS.

I testi nel codice sono in italiano e passano da trad(): con un'altra lingua trad() cerca la frase
nel catalogo (en.json, es.json, …) che sta qui accanto. Se manca, usa l'inglese; se manca anche lì,
resta l'italiano. La lingua è quella scelta nelle Impostazioni di sistema (LANGUAGE, LANG): vale dal
prossimo accesso. Per QML e JavaScript c'è Lingua.js, che rigenera aggiorna.py.
"""
import json
import os
import re

QUI = os.path.dirname(os.path.abspath(__file__))
LINGUE = {"it": "Italiano", "en": "English", "es": "Español", "de": "Deutsch", "fr": "Français", "pt_BR": "Português (Brasil)"}


def scegli(codice):
    """Dal codice di sistema («es_MX.UTF-8») alla lingua di Mocha OS, o None se non c'è."""
    base = codice.split(".")[0].split("@")[0].replace("-", "_")
    if base.split("_")[0] == "pt":
        return "pt_BR"
    base = base.split("_")[0].lower()
    return base if base in LINGUE else None


def regioni(lingua):
    """I codici di sistema da provare per una lingua, dal più adatto: prima il Paese di adesso."""
    adesso = (os.environ.get("LANG") or "").split(".")[0]
    return ([adesso] if scegli(adesso) == lingua else []) + \
        {"it": ["it_IT"], "en": ["en_US", "en_GB"], "es": ["es_ES", "es_MX"], "de": ["de_DE", "de_AT", "de_CH"],
         "fr": ["fr_FR", "fr_CA", "fr_BE"], "pt_BR": ["pt_BR", "pt_PT"]}[lingua]


def _di_sistema():
    try:
        with open("/etc/locale.conf", encoding="utf-8") as f:
            for riga in f:
                if riga.startswith("LANG="):
                    return riga[5:].strip().strip("\"'")
    except OSError:
        pass
    return ""


def lingua_attuale(env=None):
    env = os.environ if env is None else env
    locale = env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or _di_sistema()
    scelte = [locale]
    # come fa gettext: LANGUAGE conta solo se c'è una lingua vera
    if locale.split(".")[0] not in ("", "C", "POSIX"):
        scelte = [x for x in env.get("LANGUAGE", "").split(":") if x] + scelte
    for c in scelte:
        lingua = scegli(c)
        if lingua:
            return lingua
    return "en"


def _leggi(lingua):
    try:
        with open(os.path.join(QUI, lingua + ".json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


LINGUA = lingua_attuale()


def _paese():
    """Il Paese scelto con la lingua («IT», «MX»): serve a chi cerca film, foto e meteo fuori dal PC."""
    r = regioni(LINGUA)
    return r[0].split("@")[0].partition("_")[2] or regioni(LINGUA)[-1].partition("_")[2]


PAESE = _paese()
CODICE = LINGUA.split("_")[0] + "-" + PAESE                     # «it-IT», per i siti
OCR = {"it": "ita", "en": "eng", "es": "spa", "de": "deu", "fr": "fra", "pt_BR": "por"}[LINGUA]      # i nomi di tesseract
# il punto o la virgola dei decimali: conta anche il Paese (Messico e Svizzera usano il punto)
PUNTO = LINGUA == "en" or LINGUA == "es" and PAESE in ("MX", "US", "PR", "GT", "HN", "NI", "PA", "PE", "DO", "SV", "CU") or LINGUA == "de" and PAESE in ("CH", "LI")
_testi = {}
if LINGUA != "it":
    _testi = _leggi("en")
    if LINGUA != "en":
        _testi.update({k: v for k, v in _leggi(LINGUA).items() if v})


def trad(testo, *valori):
    """La frase nella lingua dell'utente. Con dei valori riempie {0}, {1}…"""
    testo = _testi.get(testo, testo)
    return testo.format(*valori) if valori else testo


def voce(voci, chiave, riserva="", solo=False):
    """«Name» di un .desktop o di un metadata.json nella lingua dell'utente. solo: niente testo inglese al posto di quello che manca."""
    for l in (CODICE.replace("-", "_"), LINGUA.split("_")[0]):
        if voci.get("%s[%s]" % (chiave, l)):
            return voci["%s[%s]" % (chiave, l)]
    return riserva if solo and LINGUA != "en" else voci.get(chiave) or riserva


def in_tutte(testo):
    """{"": inglese, "it": italiano, "es": …}: per i file che valgono per tutte le lingue (.desktop)."""
    out = {"": _leggi("en").get(testo, testo), "it": testo}
    for l in LINGUE:
        if l not in ("it", "en"):
            out[l] = _leggi(l).get(testo) or out[""]
    return out


def di_serie(testo, frasi):
    """Un testo di serie salvato quando il PC parlava un'altra lingua, in quella di adesso; se l'ha cambiato l'utente resta il suo."""
    if testo:
        for f in frasi:
            if testo in in_tutte(f).values():
                return trad(f)
    return testo


def misura(testo):
    """Un numero scritto da Python, con o senza unità («1.5 MB»), come si scrive nella lingua dell'utente: 1,5 MB; 1,5 Mo."""
    if not PUNTO:
        testo = re.sub(r"(?<=\d)\.(?=\d)", ",", testo)
    return re.sub(r"\b([kKMGT]?)B\b", r"\1o", testo) if LINGUA == "fr" else testo


def migliaia(testo):
    """«1,234.5» (formato «,» di Python) coi segni della lingua dell'utente."""
    if PUNTO:
        return testo
    return testo.replace(",", "\0").replace(".", ",").replace("\0", "\u202f" if LINGUA == "fr" else ".")


def plurale(n, uno, tanti):
    """trad() della forma giusta per n («%d minuto», «%d minuti»), già riempita."""
    return trad(uno if n == 1 else tanti) % n


def cartella(nome, riserva):
    """La cartella personale vera (PICTURES, DOWNLOAD…): il suo nome cambia con la lingua."""
    casa = os.path.expanduser("~")
    try:
        with open(os.path.join(os.environ.get("XDG_CONFIG_HOME") or casa + "/.config", "user-dirs.dirs"), encoding="utf-8") as f:
            for riga in f:
                if riga.startswith("XDG_%s_DIR=" % nome):
                    p = riga.split("=", 1)[1].strip().strip('"').replace("$HOME", casa).rstrip("/")
                    if p and p != casa:
                        return p
    except OSError:
        pass
    return os.path.join(casa, riserva)


def cartella_mocha(dove, nome):
    """Una cartella creata da Mocha OS, col nome nella lingua dell'utente. Se ce n'è già una col nome di un'altra lingua resta quella: cambiando lingua i file non spariscono."""
    nomi = [trad(nome)] + list(in_tutte(nome).values())
    return next((p for p in (os.path.join(dove, n) for n in nomi) if os.path.isdir(p)), os.path.join(dove, nomi[0]))


def cartella_sfondi():
    """Dove stanno gli sfondi scelti: Immagini/Sfondi in italiano, Wallpapers nelle altre lingue. Se una delle due c'è già, resta quella."""
    base = cartella("PICTURES", "Immagini" if LINGUA == "it" else "Pictures")
    nomi = ("Sfondi", "Wallpapers") if LINGUA == "it" else ("Wallpapers", "Sfondi")
    return next((p for p in (os.path.join(base, n) for n in nomi) if os.path.isdir(p)), os.path.join(base, nomi[0]))


# ------------------------------------------------------------------ date
_NOMI = {
    "it": ("lunedì martedì mercoledì giovedì venerdì sabato domenica",
           "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "{d} {m}", "{m} {a}", "{g} {r}"),
    "en": ("Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
           "January February March April May June July August September October November December", "{m} {d}", "{m}, {a}", "{g}, {r}"),
    "es": ("lunes martes miércoles jueves viernes sábado domingo",
           "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "{d} de {m}", "{m} de {a}", "{g} {r}"),
    "de": ("Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag",
           "Januar Februar März April Mai Juni Juli August September Oktober November Dezember", "{d}. {m}", "{m} {a}", "{g}, {r}"),
    "fr": ("lundi mardi mercredi jeudi vendredi samedi dimanche",
           "janvier février mars avril mai juin juillet août septembre octobre novembre décembre", "{d} {m}", "{m} {a}", "{g} {r}"),
    "pt_BR": ("segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo",
              "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro", "{d} de {m}", "{m} de {a}", "{g}, {r}"),
}
_giorni, _mesi, _gm, _anno, _con_giorno = _NOMI[LINGUA]


def nome_giorno(i, corto=False):
    """0 = lunedì."""
    g = _giorni.split()[i]
    return g[:2 if LINGUA == "de" else 3] if corto else g


def nome_mese(i, corto=False):
    """1 = gennaio."""
    m = _mesi.split()[i - 1]
    return m[:3] if corto else m


def scrivi_data(d, anno=False, giorno_settimana=False, corto=False):
    """«6 dicembre», «6 dicembre 2026», «domenica 6 dicembre» come si scrive in quella lingua."""
    r = _gm.format(d=d.day, m=nome_mese(d.month, corto))
    if anno:
        r = "%s, %d" % (r, d.year) if LINGUA == "en" else _anno.format(m=r, a=d.year)
    return _con_giorno.format(g=nome_giorno(d.weekday()), r=r) if giorno_settimana else r


if __name__ == "__main__":                                      # per gli script: lingua.py "Inviati {0} file" 3
    import sys
    try:
        sys.stdout.write((OCR if sys.argv[1:] == ["--ocr"] else trad(sys.argv[1], *sys.argv[2:])) + "\n")
    except (IndexError, TypeError):
        sys.exit(1)
