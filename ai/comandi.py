#!/usr/bin/env python3
"""Comandi di Mocha OS capiti in locale: niente IA, niente rete, risposta istantanea.

Hover e Mocha AI provano prima qui; solo se la frase non e' tutta capita si passa all'IA.
Capisce anche piu' azioni insieme («ricordami di andare dal dentista domani alle 9 e abbassa la luminosità al 40%»)
e le richieste vaghe in modo approssimato («abbassa la luminosità» = -15, «abbassa molto» = -40, «un po'» = -8).

Le azioni in più (musica, file, rete, conti, strumenti…) stanno in azioni.py e file_pronti.py, con l'elenco che si vede in Mocha AI.
Se una frase non si capisce si riprova correggendo gli errori di battitura («abassa il volumme»).

  comandi.py capisci "frase"     cosa farebbe (JSON), senza fare nulla
  comandi.py esegui "frase"      lo fa; esce con 3 se la frase non e' un comando conosciuto
"""
import datetime
import difflib
import glob
import json
import os
import re
import subprocess
import sys
import unicodedata
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import LINGUA, trad  # noqa: E402

HOME = os.path.expanduser("~")
TOOLS = os.path.join(HOME, ".local/share/mochaglass-tools")
MODES_DIR = os.path.join(HOME, ".local/share/mochaglass-modes")
EXTRA_DIR = os.path.join(HOME, ".local/share/mochaglass-hover-extra")

STEP = {"normale": 15, "molto": 40, "poco": 8}
MOLTO = r"\b(molto|tanto|parecchio|di molto|decisamente|al massimo possibile)\b"
POCO = r"(\bun po'?|\bun poco\b|\bun pochino\b|\bleggermente\b|\bpoco\b|\bappena\b)"
GIU = r"\b(abbass\w*|diminuisc\w*|diminui\w*|ridu\w*|cala|cala\w*|scurisci|scend\w*|meno)\b"
SU = r"\b(alza\w*|aument\w*|alz\w*|sali|schiarisci|piu)\b"
VERBI = (r"^(abbass|alz|aument|diminui|ridu|cala|scurisci|schiarisci|porta|metti|imposta|regola|luminosit|volume|audio|"
         r"muto|silenzia|togli|riattiva|riavvi|spegni|sospendi|standby|iberna|blocca|esci|disconnetti|logout|cerca|trova|"
         r"dov|dove|apri|mostra|nota|annota|crea|aggiungi|scrivi|segna|timer|avvia|fai partire|fa partire|ricord|promemoria|"
         r"mi ricordi|accendi|attiva|disattiva|non disturbare|modalita|concentrazione|luce notturna|sveglia|"
         r"copia|sposta|elimina|cancella|cestina|svuota|chiudi|installa|disinstalla|aggiorna|fai|fammi|scatta|registra|cambia|salta|"
         r"prossim|pausa|ferma|riprendi|annulla|dimmi|che |quant|collega|trasmetti|libera|inizia|prepara|vai|calcola|converti)")


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("’", "'")
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ dividere le frasi
def split(text):
    """Divide su «e», «ed», «poi», virgole e punti e virgola, ma solo davanti a un nuovo comando
    («ricordami di comprare pane e latte» resta intero)."""
    parts = re.split(r"(\s*(?:,|;|\.\s|\be poi\b|\bpoi\b|\bed\b|\be\b|\banche\b)\s*)", text.strip())
    segs = [parts[0]]
    i = 1
    while i < len(parts) - 1:
        sep, nxt = parts[i], parts[i + 1]
        if re.match(VERBI, norm(nxt)) and segs[-1].strip():
            segs.append(nxt)
        else:
            segs[-1] += sep + nxt
        i += 2
    return [s.strip(" ,;.") for s in segs if s.strip(" ,;.")]


# ------------------------------------------------------------------ per quanto tempo
NUMERI = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "otto": 8, "dieci": 10,
          "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50, "sessanta": 60}
_N = r"(\d{1,3}|" + "|".join(sorted(NUMERI, key=len, reverse=True)) + r")"


def durata(t):
    """«per un'ora», «per 1 ora e mezza», «per 20 minuti», «fino alle 18:30» -> minuti (da 1 a 24 ore), altrimenti None."""
    n = lambda x: int(x) if x.isdigit() else NUMERI[x]
    t = norm(t)
    tot = None
    m = re.search(r"\bfino all[e']\s*(\d{1,2}|una)(?:[:.](\d{2})| e (mezza|un quarto))?\b", t)
    if m:
        h, minuti = n(m.group(1)), int(m.group(2) or {"mezza": 30, "un quarto": 15}.get(m.group(3), 0))
        if h < 24 and minuti < 60:
            ora = datetime.datetime.now()
            fine = ora.replace(hour=h, minute=minuti, second=0, microsecond=0)
            if fine <= ora and h < 12 and fine + datetime.timedelta(hours=12) > ora:
                fine += datetime.timedelta(hours=12)        # «fino alle 6» detto di pomeriggio
            if fine <= ora:
                fine += datetime.timedelta(days=1)
            tot = max(1, round((fine - ora).total_seconds() / 60))
    elif re.search(r"\bmezz'?\s?ora\b", t):
        tot = 30
    else:
        h = re.search(r"\b(?:" + _N + r"\s*|un')(?:ore|ora|h)\b(?: e (mezza|un quarto))?", t)
        k = re.search(r"\b" + _N + r"\s*(?:minut[oi]|min)\b", t)
        if h or k:
            tot = (n(h.group(1) or "1") * 60 + {"mezza": 30, "un quarto": 15}.get(h.group(2), 0) if h else 0) + (n(k.group(1)) if k else 0)
    return tot if tot and 1 <= tot <= 1440 else None


def fine_silenzio(minuti=None):
    """Il valore «Until» di KDE: allo scadere le notifiche tornano da sole. Senza durata resta finché non si spegne."""
    if not minuti:
        return "2099,12,31,23,59,0"
    f = datetime.datetime.now() + datetime.timedelta(minutes=minuti)
    return "%d,%d,%d,%d,%d,%d" % (f.year, f.month, f.day, f.hour, f.minute, f.second)


def fino_a(minuti):
    f = datetime.datetime.now() + datetime.timedelta(minutes=minuti)
    return (trad("all'") if f.hour == 1 else trad("alle ")) + f.strftime("%-H:%M")


# ------------------------------------------------------------------ quanto (per luminosita' e volume)
def _amount(t):
    m = re.search(r"\b(?:al|a|su|sul|fino al|a un|ad)\s*(\d{1,3})\s*(%|per ?cento)?", t) or \
        re.search(r"^(?:luminosita|volume|audio)\s*(?:a|al)?\s*(\d{1,3})\s*(%|per ?cento)?$", t)
    if m:
        return ("set", int(m.group(1)))
    if re.search(r"\bal massimo\b|\bmassim[oa]\b|\bal top\b|\btutto\b", t):
        return ("set", 100)
    if re.search(r"\bal minimo\b|\bminim[oa]\b", t):
        return ("set", 5)
    if re.search(r"\ba meta\b|\bmeta\b", t):
        return ("set", 50)
    m = re.search(r"\bdi (\d{1,3})\s*(%|per ?cento|punti)?", t)
    n = int(m.group(1)) if m else None
    if re.search(GIU, t):
        return ("add", -(n or _step(t)))
    if re.search(SU, t):
        return ("add", n or _step(t))
    return None


def _step(t):
    if re.search(MOLTO, t):
        return STEP["molto"]
    if re.search(POCO, t):
        return STEP["poco"]
    return STEP["normale"]


# ------------------------------------------------------------------ riconoscere un comando
def parse_one(seg):
    import azioni
    seg = azioni.semplifica(seg)
    t = norm(seg)
    # promemoria (prima di tutto: il testo puo' contenere qualsiasi parola)
    if re.match(r"^(ricordami|ricorda(mi)? di|ricordarmi|mi ricordi|promemoria|metti un promemoria|crea un promemoria|"
                r"aggiungi un promemoria|imposta un promemoria)\b", t):
        sys.path.insert(0, os.path.join(TOOLS, "tools"))
        sys.path.insert(0, TOOLS)
        try:
            import reminders
            r = reminders.parse_ogni(re.sub(r"^(metti|crea|aggiungi|imposta) un ", "", seg.strip(), flags=re.I))
        except Exception:
            r = None
        if not r:
            return None
        when, what, ogni = r
        return {"kind": "promemoria", "testo": re.sub(r"^(metti|crea|aggiungi|imposta) un ", "", seg.strip(), flags=re.I),
                "label": trad("Promemoria %s alle %s: %s") % (ogni["detto"] if ogni else _giorno(when), when.strftime("%H:%M"), what)}
    # note
    m = re.match(r"^(?:nota|annota|appunta|(?:crea|aggiungi|scrivi|fai|segna)(?:mi)? (?:una|la|nelle|tra le)? ?(?:nota|note|appunto))"
                 r"\s*(?:che|con scritto|:|-)?\s*(.+)$", t)
    if m:
        orig = re.split(r"(?i)\b(?:nota|note|appunto|annota|appunta)\b\s*(?:che|con scritto|:|-)?\s*", seg, maxsplit=1)
        testo = (orig[1] if len(orig) > 1 else m.group(1)).strip()
        return {"kind": "nota", "testo": testo, "label": trad("Nota: ") + testo} if testo else None
    # timer / sveglia tra
    m = re.match(r"^(?:(?:imposta|avvia|metti|fai partire|fa partire|crea|parti con)(?: un| il)? )?(timer|sveglia tra|sveglia fra|conto alla rovescia)"
                 r"\s*(?:di|da|per)?\s*(.+)$", t)
    if m:
        sys.path.insert(0, EXTRA_DIR)
        try:
            import runner
            rest = re.split(r"(?i)\b(?:timer|sveglia (?:tra|fra)|conto alla rovescia)\b\s*(?:di |da |per )?", seg, maxsplit=1)[-1]
            p = runner.parse_timer("timer " + re.sub(r"(?i)^(un|una)\s+(ora|minuto)", r"1 \2", rest.strip()))
        except Exception:
            p = None
        if not p:
            return None
        secs, label = p
        label = re.sub(r"^(per|di)\s+", "", label)
        return {"kind": "timer", "secondi": secs, "etichetta": label,
                "label": trad("Timer di %s%s") % (runner.human(secs), (" · " + label) if label else "")}
    # azioni pronte: musica, file, rete, conti, strumenti…
    a = azioni.riconosci(t, seg)
    if a:
        return a
    # accensione
    if re.match(r"^(riavvia|riavviare|riavvio)\b", t) and re.fullmatch(r"riavvi\w*( (il|lo|la) )?(pc|computer|sistema|mini ?pc|macchina)?( adesso| ora| subito)?", t):
        return {"kind": "power", "azione": "riavvia", "label": trad("Riavvia il PC (con 30 secondi per annullare)")}
    if re.fullmatch(r"(spegni|spegnere|spegnimento)( (il|lo) )?(pc|computer|sistema|mini ?pc|macchina)?( adesso| ora| subito)?", t):
        return {"kind": "power", "azione": "spegni", "label": trad("Spegni il PC (con 30 secondi per annullare)")}
    if re.fullmatch(r"(sospendi|metti in sospensione|vai in sospensione|standby|metti in standby|vai in standby|sospensione)"
                    r"( (il|lo) )?(pc|computer|sistema)?( adesso| ora| subito)?", t):
        return {"kind": "power", "azione": "sospendi", "label": trad("Sospendi il PC")}
    if re.fullmatch(r"(blocca|bloccare)( (il|lo|la) )?(schermo|pc|computer|sessione)?( adesso| ora| subito)?", t):
        return {"kind": "power", "azione": "blocca", "label": trad("Blocca lo schermo")}
    if re.fullmatch(r"(esci|disconnetti(ti)?|logout|termina la sessione|chiudi la sessione)", t):
        return {"kind": "power", "azione": "esci", "label": trad("Esci dalla sessione (con 30 secondi per annullare)")}
    # luce notturna / non disturbare / modalita'
    on = None
    if re.match(r"^(accendi|attiva|metti|abilita)\b", t):
        on = True
    elif re.match(r"^(spegni|disattiva|togli|disabilita|leva)\b", t):
        on = False
    if "luce notturna" in t or "filtro luce blu" in t:
        return {"kind": "notturna", "acceso": on is not False, "label": trad("Luce notturna ") + (trad("spenta") if on is False else trad("accesa"))}
    if "non disturbare" in t or re.search(r"\bsilenzia le notifiche\b", t):
        minuti = durata(t) if on is not False else None
        return {"kind": "dnd", "acceso": on is not False, "minuti": minuti,
                "label": trad("Non disturbare ") + (trad("spento") if on is False else trad("fino ") + fino_a(minuti) if minuti else trad("acceso"))}
    m = re.search(r"\bmodalita (concentrazione|gioco|presentazione|relax)\b", t)
    if m:
        return {"kind": "modalita", "mode": trad("spenta") if on is False else m.group(1),
                "label": (trad("Spegni la modalità %s") if on is False else trad("Modalità %s")) % trad(m.group(1).capitalize())}
    m = re.match(r"^(?:avvia |inizia |fai )?(?:una )?(?:sessione di )?concentrazione(?: di| per)? (\d{1,3}) ?(?:minuti|min)\b", t)
    if m:
        return {"kind": "concentrazione", "minuti": int(m.group(1)), "label": trad("Concentrazione per %s minuti") % m.group(1)}
    # luminosita'
    if re.search(r"\bluminosita\b|^(?:abbassa|alza|aumenta|diminuisci|riduci) (?:di molto |molto |un po'? |poco |leggermente )?(?:la )?luce\b(?! notturna)|\bschermo piu (chiaro|scuro)\b|\bluce dello schermo\b", t):
        a = _amount(t) or ("add", -STEP["normale"]) if re.search(r"\bscuro\b", t) else _amount(t)
        if re.search(r"\bpiu chiaro\b", t) and not a:
            a = ("add", _step(t))
        if not a:
            return None
        return {"kind": "luminosita", "modo": a[0], "valore": a[1], "label": _lab(trad("Luminosità"), a)}
    # volume
    if re.fullmatch(r"(metti |attiva )?(il )?muto|silenzia( l'audio| il pc| il volume)?|togli (l'audio|il suono)|azzera il volume", t):
        return {"kind": "muto", "acceso": True, "label": trad("Audio in muto")}
    if re.fullmatch(r"(togli il muto|riattiva (l'audio|il suono|il volume)|rimetti l'audio|smuta)", t):
        return {"kind": "muto", "acceso": False, "label": trad("Audio riattivato")}
    if re.search(r"\b(volume|audio|suono)\b", t) or re.fullmatch(r"(alza|abbassa)( (molto|un po'?|poco|leggermente))?", t):
        a = _amount(t)
        if not a:
            return None
        return {"kind": "volume", "modo": a[0], "valore": a[1], "label": _lab(trad("Volume"), a)}
    # file e cartelle
    m = re.match(r"^(?:apri (?:la cartella|il percorso|la directory)?\s*|vai (?:in|a|nella cartella)\s+)?((?:~|/)\S*)$", seg.strip(), re.I)
    if m:
        p = os.path.expanduser(m.group(1))
        if os.path.exists(p):
            return {"kind": "apri_percorso", "percorso": p, "label": trad("Apri ") + p.replace(HOME, "~")}
        return None
    m = re.match(r"^(?:apri la cartella|apri cartella|vai (?:nella|alla) cartella)\s+(.+)$", t)
    if m:
        return {"kind": "cerca", "testo": m.group(1), "cartelle": True, "label": trad("Apri la cartella «%s»") % m.group(1)}
    m = re.match(r"^(?:cerca|trova|dov'?e|dove si trova|dove ho messo|mostrami|cercami|trovami)\s+(?:il |la |lo |i |le |gli |l')?"
                 r"(?:file|cartella|documento|foto|pdf|percorso)?\s*(?:di |del |della |chiamat[oa] |che si chiama )?(.+?)\??$", t)
    if m and m.group(1).strip() and (re.search(r"\b(file|cartella|documento|foto|pdf|percorso)\b", t)
                                     or len(m.group(1).split()) <= 2):   # «cerca un ristorante a Roma» resta all'IA
        return {"kind": "cerca", "testo": m.group(1).strip(), "label": trad("Cerca «%s» nei file") % m.group(1).strip()}
    # app
    m = re.match(r"^(?:apri|avvia|lancia|fai partire|fa partire)\s+(.+)$", t)
    if m:
        app = _find_app(m.group(1))
        if app:
            return {"kind": "app", "id": app[0], "label": trad("Apri ") + app[1]}
    return None


def _lab(what, a):
    if a[0] == "set":
        return trad("%s al %d%%") % (what, a[1])
    return "%s %s%d%%" % (what, "+" if a[1] > 0 else "−", abs(a[1]))


def _giorno(when):
    import datetime
    d = (when.date() - datetime.date.today()).days
    return trad("oggi") if d == 0 else trad("domani") if d == 1 else trad("dopodomani") if d == 2 else when.strftime(trad("%d/%m"))


def _find_app(q):
    q = norm(q).strip(" .!")
    best = None
    for d in [os.path.join(HOME, ".local/share/applications"), "/usr/share/applications",
              os.path.join(HOME, ".local/share/flatpak/exports/share/applications"), "/var/lib/flatpak/exports/share/applications"]:
        for f in glob.glob(os.path.join(d, "*.desktop")):
            name, loc, hidden = "", "", False
            try:
                for line in open(f, errors="ignore"):
                    if line.startswith("[") and line.strip() != "[Desktop Entry]" and name:
                        break
                    if line.startswith("Name=") and not name:
                        name = line[5:].strip()
                    if line.startswith("Name[%s]=" % LINGUA) and not loc:
                        loc = line.split("=", 1)[1].strip()
                    if line.strip() in ("NoDisplay=true", "Hidden=true"):
                        hidden = True
            except OSError:
                continue
            if not name or hidden:
                continue
            n = norm(name)
            score = 3 if q in (n, norm(loc)) else 2 if n.startswith(q) or q == norm(os.path.basename(f)[:-8]).split(".")[-1] else 0
            if not score and len(q) >= 5 and difflib.SequenceMatcher(None, q, n).ratio() >= 0.84:      # «firefoz»
                score = 1
            if score and (not best or score > best[0]):
                best = (score, os.path.basename(f)[:-8], name)
    return (best[1], best[2]) if best else None


def parse(text):
    """-> lista di azioni se TUTTA la frase e' capita, altrimenti None (allora decide l'IA)."""
    text = frasi.italiano((text or "").strip())      # con Mocha OS in un'altra lingua: la stessa frase, in italiano
    if not text or len(text) > 300:
        return None
    acts = _parse(text)
    if acts is None:
        giusto = correggi(text)
        acts = _parse(giusto) if giusto != text else None
    return acts


def _parse(text):
    import azioni
    acts, frasi = [], []
    text = azioni.semplifica(text)
    for seg in split(text):
        a = parse_one(seg)
        if a:
            acts.append(dict(a, frase=seg))
            frasi.append(seg)
        elif acts and acts[-1]["kind"] in ("promemoria", "nota"):      # «ricordami di comprare il pane e chiudi la porta»: è tutto promemoria
            insieme = text[text.index(frasi[-1]):text.index(seg) + len(seg)]
            a = parse_one(insieme)
            if not a:
                return None
            acts[-1], frasi[-1] = dict(a, frase=insieme), insieme
        else:
            return None
    return acts or None


# dopo queste parole viene un testo libero (nomi, note…): si corregge solo il comando
LIBERI = {"apri", "avvia", "lancia", "chiudi", "installa", "disinstalla", "nota", "annota", "appunta", "ricordami", "cerca", "trova", "copia", "sposta", "elimina",
          "cancella", "cestina", "crea", "metti", "salva", "scrivi"}
_vocabolario = None


def correggi(text):
    """Corregge gli errori di battitura nelle parole dei comandi; quello che non somiglia a niente resta com'è."""
    global _vocabolario
    if _vocabolario is None:
        import azioni
        _vocabolario = {w for g in azioni.GRUPPI for v in g["voci"] for w in re.findall(r"[a-z]{4,}", norm(v[1]))} | set(azioni.INFINITI.values()) | LIBERI | {
            "volume", "luminosita", "microfono", "notturna", "disturbare", "promemoria", "timer", trad("minuti"), "sospendi", "screenshot", "schermo", "musica",
            "canzone", "successiva", "precedente", "scaricati", "documenti", "impostazioni", "aumenta", "diminuisci", "riavvia", "computer", "bluetooth",
            "appunti", "note", "emoji", "dentro", "contiene", "testo", "sveglia", "copiare", "spostare"}          # parole vere, da non «correggere»
    pezzi = re.split(r"([^\W\d_]+)", text)
    prima = True
    for i in range(1, len(pezzi), 2):
        w = norm(pezzi[i])
        if len(w) >= 4 and w not in _vocabolario:
            v = difflib.get_close_matches(w, _vocabolario, 1, 0.82)
            if v and abs(len(v[0]) - len(w)) <= 2:
                w = pezzi[i] = v[0]
        if prima and w in LIBERI:
            break
        prima = prima and w in ("per", "favore", "puoi", "potresti", "vorrei", "mocha", "mi")
    return "".join(pezzi)


# ------------------------------------------------------------------ eseguire
def _run(*cmd, timeout=8):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def _bg(*cmd):
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def _modes():
    sys.path.insert(0, MODES_DIR)
    import modes
    return modes


def _clamp(v, lo, hi):
    return max(lo, min(hi, int(round(v))))


def execute_one(a):
    k = a["kind"]
    mt = [sys.executable, os.path.join(TOOLS, "mt.py")]
    if k == "azione":
        import azioni
        return azioni.fai(a)
    if k == "luminosita":
        m = _modes()
        cur = m.bright_get() or 50
        v = a["valore"] if a["modo"] == "set" else cur + a["valore"]
        v = _clamp(v, 1, 100)
        m.bright_set(v)
        return trad("Luminosità al %d%%.") % v
    if k == "volume":
        code, out = _run("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")
        mm = re.search(r"([\d.]+)", out)
        cur = float(mm.group(1)) * 100 if mm else 50
        v = a["valore"] if a["modo"] == "set" else cur + a["valore"]
        v = _clamp(v, 0, 100)
        if _run("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%d%%" % v)[0]:
            raise _errore(trad("Non trovo casse o cuffie da regolare."))
        _run("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0")
        return trad("Volume al %d%%.") % v
    if k == "muto":
        _run("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if a["acceso"] else "0")
        return trad("Audio in muto.") if a["acceso"] else trad("Audio riattivato.")
    if k == "power":
        az = a["azione"]
        if az == "blocca":
            _run("loginctl", "lock-session")
            return trad("Schermo bloccato.")
        if az == "sospendi":
            _bg("sh", "-c", "sleep 1; systemctl suspend")
            return trad("Sospendo il PC.")
        meth = {"riavvia": "promptReboot", "spegni": "promptShutDown", "esci": "promptLogout"}[az]
        _run("gdbus", "call", "--session", "--dest", "org.kde.LogoutPrompt", "--object-path", "/LogoutPrompt",
             "--method", "org.kde.LogoutPrompt." + meth)
        return {"riavvia": trad("Riavvio tra 30 secondi (puoi annullare)."), "spegni": trad("Spengo tra 30 secondi (puoi annullare)."),
                "esci": trad("Esco dalla sessione tra 30 secondi (puoi annullare).")}[az]
    if k == "promemoria":
        code, out = _run(*(mt + ["ricordami", a["testo"]]))
        return a["label"] + "." if code == 0 else trad("Promemoria non salvato.")
    if k == "nota":
        _run(*(mt + ["nota", a["testo"]]))
        return trad("Nota salvata: ") + a["testo"]
    if k == "timer":
        sys.path.insert(0, EXTRA_DIR)
        import runner
        runner.start_timer(a["secondi"], a["etichetta"])
        return trad("Timer di %s avviato.") % runner.human(a["secondi"])
    if k == "notturna":
        _modes().apply({"night": "true" if a["acceso"] else "false"})
        return trad("Luce notturna ") + (trad("accesa.") if a["acceso"] else trad("spenta."))
    if k == "dnd":
        args = ["kwriteconfig6", "--notify", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until"]
        m = a.get("minuti")
        _run(*(args + ([fine_silenzio(m)] if a["acceso"] else ["--delete"])))
        return trad("Non disturbare ") + ((trad("acceso fino %s.") % fino_a(m) if m else trad("acceso.")) if a["acceso"] else trad("spento."))
    if k == "modalita":
        _run(sys.executable, os.path.join(MODES_DIR, "modes.py"), "off" if a["mode"] == "spenta" else a["mode"])
        return trad("Modalità spenta.") if a["mode"] == "spenta" else trad("Modalità %s accesa.") % trad(a["mode"].capitalize())
    if k == "concentrazione":
        _run(sys.executable, os.path.join(HOME, ".local/share/mochaglass-widgets/code/hub.py"), "concentrazione", "via",
             str(_clamp(a["minuti"], 1, 240)))
        return trad("Concentrazione per %d minuti avviata.") % a["minuti"]
    if k == "apri_percorso":
        p = a["percorso"]
        _bg("xdg-open", p) if os.path.isdir(p) else _bg("dolphin", "--select", p)
        return trad("Apro ") + p.replace(HOME, "~") + "."
    if k == "cerca":
        found = search_files(a["testo"], dirs_only=a.get("cartelle", False))
        if not found:
            return trad("Nessun file trovato per «%s».") % a["testo"]
        first = found[0]
        _bg("xdg-open", first) if os.path.isdir(first) else _bg("dolphin", "--select", first)
        rest = "\n".join(p.replace(HOME, "~") for p in found[:8])
        return trad("Trovati %d risultati, apro il primo:\n%s") % (len(found), rest)
    if k == "app":
        _bg("gtk-launch", a["id"])
        return a["label"] + "."
    return trad("Non so farlo.")


def search_files(text, dirs_only=False, limit=15):
    q = text.strip().strip("«»\"'")
    code, out = _run("baloosearch6", "-l", "40", q, timeout=6)
    found = [p for p in out.splitlines() if p.startswith("/") and os.path.exists(p)]
    code, out = _run("find", HOME, "-maxdepth", "5", "-not", "-path", "*/.*", "-iname", "*%s*" % q,
                     *(["-type", "d"] if dirs_only else []), timeout=6)
    found = [p for p in out.splitlines() if p] + found
    if dirs_only:
        found = [p for p in found if os.path.isdir(p)]
    nq = norm(q)
    # prima chi ha la parola nel nome, poi i piu' corti (piu' "vicini" alla home)
    found = sorted(dict.fromkeys(found), key=lambda p: (nq not in norm(os.path.basename(p)), p.count("/"), len(p)))
    return found[:limit]


def _errore(testo):
    import azioni
    return azioni.NonRiuscito(testo)


def esegui(acts, chiedi=None, allegati=()):
    """-> [(azione, riuscita, testo)]. Le azioni che chiedono qualcosa passano da chiedi({domanda, opzioni});
    senza chiedi (Hover, isola) la domanda si fa in Mocha AI, che si apre con quella frase."""
    import azioni
    out = []
    for a in acts:
        try:
            pronta, scelta = azioni.prepara(a, allegati)
            if scelta and chiedi:
                chiedi(scelta)
                continue
            if scelta:
                _bg(sys.executable, os.path.join(TOOLS, "mt.py"), "chiedi", a.get("frase") or a["label"])
                out.append((a, True, trad("Te lo chiedo in Mocha AI.")))
                continue
            out.append((pronta, True, execute_one(pronta)))
        except azioni.NonRiuscito as e:
            out.append((a, False, str(e)))
        except Exception as e:  # un'azione che fallisce non blocca le altre
            print("comandi:", repr(e), file=sys.stderr)
            out.append((a, False, trad("«%s» non è riuscito. Riprova tra poco.") % a.get("label", a["kind"])))
    return out


def execute(acts):
    return [r for _, _, r in esegui(acts)]


# ------------------------------------------------------------------ raccontare com'è andata
NOMI = {"dnd": trad("Non disturbare"), "luminosita": trad("Luminosità"), "volume": trad("Volume"), "muto": trad("Audio"), "notturna": trad("Luce notturna"), "promemoria": trad("Promemoria"),
        "nota": trad("Nota"), "timer": trad("Timer"), "modalita": trad("Modalità"), "concentrazione": trad("Concentrazione"), "cerca": trad("Cerca nei file"), "app": trad("Apri l'app"),
        "apri_percorso": trad("Apri la cartella")}


def nome(a):
    """Il nome corto che si vede nella pillola dell'azione: «Non disturbare», «Luminosità»."""
    return NOMI.get(a["kind"]) or a["label"]


def _per(m):
    if m % 60 == 0 or m % 60 == 30 and m > 60:
        h = m // 60
        return (trad("un'ora") if h == 1 else trad("%d ore") % h) + (trad(" e mezza") if m % 60 else "")
    return trad("%d minuti") % m if m != 1 else trad("un minuto")


def racconta(esiti):
    """«Fatto: **Non disturbare** è acceso per un'ora e la luminosità è al 40%.» per ciò che si regola; il resto parla da sé."""
    stato, altro = [], []
    for a, ok, testo in esiti:
        k, n = a["kind"], re.search(r"al (\d+)%", testo)
        if ok and k == "dnd":
            stato.append(trad("**Non disturbare** è ") + (trad("spento") if not a["acceso"] else trad("acceso") + (trad(" per ") + _per(a["minuti"]) if a.get("minuti") else "")))
        elif ok and k in ("luminosita", "volume") and n:
            stato.append((trad("la luminosità è al ") if k == "luminosita" else trad("il volume è al ")) + n.group(1) + "%")
        elif ok and k == "notturna":
            stato.append(trad("la luce notturna è ") + (trad("accesa") if a["acceso"] else trad("spenta")))
        elif ok and k == "muto":
            stato.append(trad("l'audio è ") + (trad("in muto") if a["acceso"] else trad("di nuovo acceso")))
        else:
            altro.append(testo)
    prima = trad("Fatto: ") + (", ".join(stato[:-1]) + trad(" e ") + stato[-1] if len(stato) > 1 else stato[0]) + "." if stato else ""
    return "\n\n".join(x for x in [prima] + altro if x)


def main(argv):
    if len(argv) < 2 or argv[0] not in ("capisci", "esegui"):
        print(__doc__)
        return 2
    text = " ".join(argv[1:])
    acts = parse(text)
    if argv[0] == "capisci":
        print(json.dumps(acts, ensure_ascii=False, default=str))
        return 0 if acts else 3
    if not acts:
        return 3
    esiti = esegui(acts)
    print("\n".join(r for _, _, r in esiti))
    return 0 if all(ok for _, ok, _ in esiti) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
