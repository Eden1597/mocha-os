"""I comandi scritti a parole nelle altre lingue («set volume to 40%», «recuérdame mañana a las 9…»).

Hover, Mocha AI e i promemoria capiscono l'italiano. Qui una frase in un'altra lingua diventa quella
italiana equivalente, e da lì in poi vale una strada sola: italiano("open Firefox") -> "apri Firefox".
Se la frase non è un comando conosciuto torna com'è, e allora risponde l'IA o la ricerca.
Le parole di ogni lingua stanno in frasi_dati.py; l'elenco pronto di Mocha AI passa dal catalogo.
"""
import re
import unicodedata

import frasi_dati
from lingua import LINGUA, _leggi

GIORNI = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
UNITA = {"s": ("secondo", "secondi"), "m": ("minuto", "minuti"), "h": ("ora", "ore"), "g": ("giorno", "giorni"),
         "w": ("settimana", "settimane"), "M": ("mese", "mesi"), "y": ("anno", "anni")}
# le frasi dell'elenco «Cosa so fare» (ai/azioni.py, GRUPPI): si riconoscono con la traduzione del catalogo
PRONTE = [
    "Alza il volume", "Volume al 30%", "Togli l'audio", "Spegni il microfono", "Cambia uscita audio", "Metti in pausa la musica", "Prossima canzone",
    "Che canzone è?", "Abbassa la luminosità al 40%", "Accendi la luce notturna", "Spegni lo schermo", "Disponi gli schermi", "Mostra la scrivania",
    "Fai uno screenshot", "Registra lo schermo", "Copia il testo dallo schermo", "Ricordami domani alle 9 di ", "Che promemoria ho?", "Timer di 10 minuti",
    "Quanto manca al timer?", "Nota: ", "Che giorno è?", "Quanto manca a Natale?", "Metti non disturbare per un'ora",
    "Avvia una sessione di concentrazione di 50 minuti", "Attiva la modalità gioco", "Attiva la modalità relax", "Inizia l'attività lavoro",
    "Cerca il file ", "Copia in Scaricati il file ", "Copia il file in allegato in Documenti", "Crea la cartella ", "Apri la cartella Scaricati",
    "Mostra l'ultimo file scaricato", "Quanto spazio ho sul disco?", "Libera spazio sul disco", "Svuota il cestino", "Apri ", "Chiudi ", "Installa ",
    "Aggiorna il sistema", "Perché un'app non si apre?", "Sono connesso a Internet?", "Accendi il Wi-Fi", "Accendi il Bluetooth", "Collega il telefono",
    "Apri le impostazioni della stampante", "Trasmetti alla TV", "Che tempo fa domani?", "Cerca su Internet ", "Cerca su YouTube ", "Apri il sito ",
    "Quanto fa 15% di 80?", "Quanti km sono 5 miglia?", "Perché il PC è lento?", "Quanta batteria ho?", "Cambia lo sfondo", "Mostra le scorciatoie",
    "Blocca lo schermo", "Spegni il PC tra 30 minuti", "Riavvia il PC"]


def piano(s):
    """Minuscole e senza accenti, lettera per lettera: le posizioni restano quelle del testo com'è scritto."""
    out = []
    for c in s:
        d = unicodedata.normalize("NFD", c)[0].lower()
        out.append({"’": "'", "‘": "'", "`": "'", "ß": "s", "\u00a0": " ", "\u202f": " "}.get(d, d)[:1] or c)
    return "".join(out)


def _rami(schema):
    """Le alternative di primo livello, una regex per ognuna: così <x> può stare in tutte."""
    out, livello, prima = [""], 0, ""
    for c in schema:
        if prima != "\\":
            livello += {"(": 1, ")": -1}.get(c, 0)
        if c == "|" and livello == 0 and prima != "\\":
            out.append("")
        else:
            out[-1] += c
        prima = c
    return out


class Frasario:
    def __init__(self, lingua):
        self.d = d = frasi_dati.LINGUE[lingua]
        catalogo = _leggi(lingua)
        self.pronte = {self._pulita(catalogo[f]): f for f in PRONTE if f in catalogo and not catalogo[f].endswith(" ")}
        self.inizi = {piano(catalogo[f]): f for f in PRONTE if f in catalogo and catalogo[f].endswith(" ")}
        macro = dict(d["macro"])
        self.regole = []
        for riga in d["comandi"].strip().split("\n"):
            if not riga.strip() or riga.startswith("#"):
                continue
            schema, italiano = riga.split(" => ")
            for _ in range(3):                          # le macro possono usare altre macro
                schema = re.sub(r"\{([A-Z]+)\}", lambda m: "(?:%s)" % macro[m.group(1)], schema)
            for nome, cosa in (("x", ".+?"), ("y", ".+?"), ("n", r"\d{1,3}"), ("t", ".+?")):
                schema = re.sub(r"(?<!\?P)<%s>" % nome, lambda _: "(?P<%s>%s)" % (nome, cosa), schema)
            self.regole += [(re.compile(ramo.strip()), italiano.strip()) for ramo in _rami(schema)]
        self.via = re.compile(r"\b(?:%s)(?!\w)" % d["riempitivi"])
        self.apostrofi = re.compile(d.get("apostrofi", "(?!)"))
        self.tempi = [(re.compile(p), v) for p, v in self._tempi()]

    def _pulita(self, s):
        return re.sub(r"[?!.…]+$", "", re.sub(r"\s+", " ", piano(s)).strip()).strip()

    # ------------------------------------------------------------------ quando
    def _tempi(self):
        """Le espressioni di tempo della lingua: (regex, testo italiano o funzione del riscontro)."""
        d = self.d
        U = "|".join("(?P<u%s>%s)" % (k, v) for k, v in d["unita"].items())
        num = r"(?P<n>\d{1,4}|%s)" % "|".join([d["uno"]] + sorted(d["numeri"], key=len, reverse=True))

        def unita(m):
            return next(k for k in d["unita"] if m.group("u" + k))

        def quanto(m, prima):
            grezzo = m.group("n")
            n = int(grezzo) if grezzo.isdigit() else d["numeri"].get(grezzo, 1)
            uno, tanti = UNITA[unita(m)]
            return "%s %s %s" % (prima, n if n != 1 or uno == "minuto" else {"ora": "un'", "settimana": "una", "secondo": "1"}.get(uno, "un"), uno if n == 1 else tanti) \
                if uno != "ora" or n != 1 else prima + " un'ora"

        def mezza(prima):
            return lambda m: prima + " mezz'ora"

        def ora(prima):
            def f(m):
                g = m.groupdict()
                h, minuti = int(g["h"]), g.get("min") or ""
                parte = g.get("ap") or ""
                if h > 24:
                    return None
                if parte:
                    pm = bool(re.match(d["pm"], parte.strip()))
                    h = h % 12 + 12 if pm and h <= 12 else 0 if not pm and h == 12 else h
                testo = "%s%d" % (prima, h) if h != 1 or minuti else prima.replace("alle ", "all'") + "una"
                return testo + (":" + minuti if minuti else "") + (" di mattina" if parte and 1 <= h < 12 and prima == "alle " else "")
            return f

        def frazione(coda, indietro=False):
            def f(m):
                h = int(m.group("h")) - (1 if indietro else 0)
                parte = m.groupdict().get("ap") or ""
                if parte and re.match(d["pm"], parte.strip()) and h < 12:
                    h += 12
                return ("alle %d" % h if h != 1 else "all'una") + coda
            return f

        H = d["ora"]                                     # l'ora con i gruppi h, min, ap
        nudo = d["ora_nuda"]
        gg = "|".join("(?P<g%d>%s)" % (i, g) for i, g in enumerate(d["giorni"]))
        mm = "|".join("(?P<m%d>%s)" % (i, g) for i, g in enumerate(d["mesi"]))

        def quale(m, lettera, nomi):
            return nomi[next(i for i in range(len(nomi)) if m.group("%s%d" % (lettera, i)))]

        out = [(r"\b(?:%s)\b" % p, v) for p, v in d["ogni_giorno"]]
        out += [(r"\b(?:%s) (?:%s)\b" % (d["ogni"], gg), lambda m: "ogni " + quale(m, "g", GIORNI)),
                (r"\b(?:%s) %s (?:%s)\b" % (d["ogni"], num, U), lambda m: quanto(m, "ogni")),
                (r"\b(?:%s) (?:%s)\b" % (d["ogni"], U), lambda m: "ogni " + UNITA[unita(m)][0]),
                (r"\b(?:%s)\b" % d["tra_mezza"], mezza("tra")), (r"\b(?:%s)\b" % d["per_mezza"], mezza("per")),
                (r"\b(?:%s) %s ?(?:%s)\b" % (d["tra"], num, U), lambda m: quanto(m, "tra")),
                (r"\b(?:%s) %s ?(?:%s)\b" % (d["per"], num, U), lambda m: quanto(m, "per"))]
        out += [(r"\b(?:%s)\b" % p, v) for p, v in d["parole_ora"]]
        out += [(r"\b(?:%s)\b" % p, frazione(c, i)) for p, c, i in d["frazioni"]]
        out += [(r"\b(?:%s) ?%s(?!\w)" % (d["fino"], H), ora("fino alle ")),
                (r"\b(?:%s) ?%s(?!\w)" % (d["alle"], H), ora("alle ")), (r"\b%s(?!\w)" % nudo, ora("alle "))]
        out += [(r"\b(?:%s)\b" % p, v) for p, v in d["quando"]]
        for p in d["date"]:
            out.append((r"\b" + p.replace("MESE", "(?:%s)" % mm) + r"\b", lambda m: "il %d %s" % (int(m.group("d")), quale(m, "m", MESI))))
        out.append((r"\b(?:%s)(?:%s)(?:%s)?\b" % (d["il_giorno"], gg, d.get("prossimo", "")), lambda m: quale(m, "g", GIORNI)))
        return out

    def tempo(self, testo):
        """«tomorrow at 9 call Luca» -> ("domani alle 9", "call Luca")."""
        trovati, base = [], piano(testo)
        for rx, v in self.tempi:
            for m in rx.finditer(base):
                if any(m.start() < f and m.end() > i for i, f, _ in trovati):
                    continue
                ita = v(m) if callable(v) else v
                if ita:
                    trovati.append((m.start(), m.end(), ita))
        trovati.sort()
        resto, c = "", 0
        for i, f, _ in trovati:
            resto += testo[c:i] + " "
            c = f
        return " ".join(x[2] for x in trovati), re.sub(r"\s+", " ", resto + testo[c:]).strip(" ,.;")

    # ------------------------------------------------------------------ una frase
    def _parole(self, testo):
        """La frase senza le parole di cortesia e gli articoli, e dove sta ogni parola nel testo com'è scritto."""
        base = piano(testo)
        for rx in (self.apostrofi, self.via):
            base = rx.sub(lambda m: " " * len(m.group(0)), base)
        return [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", base)]

    def una(self, testo):
        testo = testo.strip(" ¿¡")
        if not testo:
            return None
        for p, nuovo in self.d.get("riscrivi", ()):
            testo = re.sub("(?i)" + p, nuovo, testo)
        pulita = self._pulita(testo)
        if pulita in self.pronte:
            return self.pronte[pulita]
        # promemoria: si toglie il quando, e quello che resta è la cosa da ricordare
        m = re.match(r"(?:%s)\b[ :,]*" % self.d["ricordami"], piano(testo))
        if m:
            quando, cosa = self.tempo(testo[m.end():])
            cosa = re.sub(r"(?i)^(?:(?:%s)\b[ ,]*)+" % self.d["legami"], "", cosa).strip() if cosa else ""
            return ("ricordami " + quando + (" di " + cosa if cosa else "")).strip() if quando or cosa else None
        m = re.match(r"(?:%s)[ :,]+(?=\S)" % self.d["nota"], piano(testo))
        if m:
            return "nota: " + testo[m.end():]
        parole = self._parole(re.sub(r"[?!.…]+$", "", testo))
        frase = " ".join(p[2] for p in parole)
        inizi, c = {}, 0
        for i, p in enumerate(parole):
            inizi[c] = i
            c += len(p[2]) + 1
        for rx, italiano in self.regole:
            m = rx.fullmatch(frase)
            if not m:
                continue
            valori = {}
            for nome, v in m.groupdict().items():
                if v is None:
                    valori[nome] = ""
                    continue
                if nome == "n":                          # il numero può stare attaccato al segno: «40%»
                    valori[nome] = v
                    continue
                # in un quando servono anche gli articoli («às 9», «le 5 mars»)
                a = inizi.get(m.start(nome), 0)
                ci = max(k for k in inizi if k < m.end(nome))
                fine = parole[inizi[ci]][0] + m.end(nome) - ci
                valori[nome] = testo[parole[a - 1][1] if nome == "t" and a else parole[a][0]:fine].strip()
            if "{t}" in italiano and valori.get("t"):
                quando, resto = self.tempo(valori["t"])
                if not quando or resto:
                    continue
                valori["t"] = quando
            try:
                out = re.sub(r"\{(\w)(?::(\w+))?\}", lambda k: self._voce(k.group(2), valori.get(k.group(1), "")), italiano)
            except KeyError:
                continue
            return re.sub(r"\s+", " ", out).strip()
        for inizio, f in self.inizi.items():             # «Copia in Scaricati il file …», scritta dall'elenco
            if piano(testo).startswith(inizio) and len(testo) > len(inizio):
                return f + testo[len(inizio):]
        return None

    def _voce(self, elenco, valore):
        if not elenco or not valore:
            return valore
        base = piano(valore)
        for p, ita in self.d[elenco]:
            if elenco == "misure":
                base = re.sub(r"(?<!\w)(?:%s)(?!\w)" % p, ita, base)
            elif re.fullmatch(p, base):
                return ita
        if elenco == "misure":
            return base
        raise KeyError(valore)

    def italiano(self, testo):
        intera = self.una(testo)
        if intera:
            return intera
        # due comandi in una frase: «turn on wifi and set volume to 40%»
        pezzi = re.split(r"(?i)\s*(?:;|,|\b(?:%s)\b)\s*" % self.d["e"], testo)
        if 1 < len(pezzi) <= 4:
            tutti = [self.una(p) for p in pezzi]
            if all(tutti):
                return " e ".join(tutti)
        return testo


_frasari = {}


def frasario(lingua=None):
    lingua = lingua or LINGUA
    if lingua not in frasi_dati.LINGUE:
        return None
    if lingua not in _frasari:
        _frasari[lingua] = Frasario(lingua)
    return _frasari[lingua]


def italiano(testo, lingua=None):
    """La frase come la capisce Mocha OS. In italiano, o se non è un comando noto, torna uguale."""
    f = frasario(lingua)
    if not f or not testo:
        return testo
    try:
        return f.italiano(testo)
    except (re.error, KeyError, ValueError, IndexError):
        return testo


def quando(testo, lingua=None):
    """Un promemoria senza «ricordami» («tomorrow at 9 call Luca»): il tempo in italiano, il resto com'è scritto."""
    f = frasario(lingua)
    if not f or not testo or re.match(r"(?i)\s*ricordami\b", testo):
        return testo
    detto = f.una(testo) if re.match(r"(?:%s)\b" % f.d["ricordami"], piano(testo)) else None
    if detto:
        return detto
    tempo, resto = f.tempo(testo)
    return (tempo + (" di " + re.sub(r"(?i)^(?:(?:%s)\b[ ,]*)+" % f.d["legami"], "", resto) if resto else "")) if tempo else testo


def hover(testo, lingua=None):
    """Come italiano(), con in più le parole d'inizio di Hover («ask …», «inside …», «clipboard …»)."""
    f = frasario(lingua)
    if not f or not testo:
        return testo
    base = piano(testo)
    for p, ita in f.d["inizi"]:
        m = re.match(p, base)
        if m:
            return ita + testo[m.end():]
    return italiano(testo, lingua)


def parole_hover(comando, lingua=None):
    """Le parole con cui si trova uno strumento in Hover, oltre al suo nome."""
    d = frasi_dati.LINGUE.get(lingua or LINGUA)
    return [piano(p) for p in d["hover"].get(comando, "").split(";") if p] if d else []
