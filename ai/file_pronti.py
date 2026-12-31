#!/usr/bin/env python3
"""Copiare, spostare e cestinare file detti a parole: «copia il file in allegato in Scaricati», «sposta la fattura di luglio nei Documenti».

Regole: riconosci() non legge il disco (Hover la chiama a ogni tasto); se i file possibili sono più d'uno si chiede quale;
niente si sovrascrive senza chiedere, e quello che viene sostituito finisce nel Cestino; l'ultima operazione si può annullare.
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.parse

import azioni
from azioni import CARTELLE, HOME, NOMI_CARTELLE, NonRiuscito, _a, _cartella_utente, _run
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

STATO = os.path.join(HOME, ".local/state/mochaglass-tools/ultimo-file.json")
TIPI = {"foto": "jpg jpeg png heic webp", "immagine": "jpg jpeg png heic webp gif svg", "screenshot": "png jpg", "schermata": "png jpg", "pdf": "pdf",
        "video": "mp4 mkv mov webm avi", "canzone": "mp3 flac ogg m4a opus wav", "documento": "pdf odt doc docx txt md rtf ods xls xlsx odp ppt pptx"}
PAROLA_FILE = r"\b(?:file|cartella|documento|foto|immagine|pdf|video|canzone|screenshot|schermata|allegat[oi]|copiat[oi]|scaricat[oi]|selezionat[oi]|quest[oi])\b"
ALLEGATO = r"^(?:(?:il|i|la|le|gli) |l')?(?:quest[oiae]|quell[oiae]|(?:file |document[oi] |foto |immagin[ei] )?(?:in allegato|allegat[oiae]|selezionat[oiae]|copiat[oiae]|che ho (?:copiato|allegato|selezionato)))(?: (?:file|document[oi]|foto|immagin[ei]|pdf|video|cartell[ae]))?$"
SCARICATO = r"^(?:l'|il )?(?:ultim[oa] )?(?:file |pdf |foto |documento )?(?:appena |che ho (?:appena )?)?(?:scaricat[oa]|download)$"
ULTIMO = r"^(?:l'|la mia |il mio )?ultim[oa] (" + "|".join(TIPI) + r")(?: che ho (?:fatto|scattato|salvato))?$"
SALTA = {"node_modules", "__pycache__", "venv", "Steam", "steamapps"}


# ------------------------------------------------------------------ riconoscere
def _pulito(s):
    return s.strip(" \t\"'“”«»„.,")


def dove(t):
    """Cartella detta a parole -> nome da mostrare, oppure None. Guarda solo i nomi noti e i percorsi, non cerca."""
    t = re.sub(r"^(?:la |il |lo |mia |mio |mie |miei )*(?:cartella|path|percorso|directory)\b[ :]*(?:dei |degli |delle |di )?", "", _pulito(t))
    t = re.sub(r"^(?:la |i |il |le |gli |lo )?(?:mia |miei |mie |mio )?", "", _pulito(t))
    if t in CARTELLE:
        return NOMI_CARTELLE[CARTELLE[t]]
    if re.fullmatch(r"(?:chiavetta|pennetta|penna)(?: usb)?|usb|disco esterno", t):
        return trad("chiavetta")
    if t in ("home", "cartella personale", "cartella home"):
        return trad("home")
    if t.startswith(("~", "/")):
        return t
    return None


def riconosci(t, seg):
    """Come azioni.riconosci: t senza accenti e minuscola, seg com'è scritta (stesse parole)."""
    if re.fullmatch(r"annulla(?:lo)?|(?:annulla|disfai) (?:l'ultim[oa] )?(?:copia|spostamento|operazione|modifica)|rimetti(?:lo)? (?:dov'era|a posto|com'era)", t):
        return _a("file-annulla", trad("Annulla l'ultima copia o spostamento"))
    m = re.match(r"^(copia|copiami|duplica|salva|sposta|spostami|metti|mettimi|manda)\s+(.+)$", t)
    if m:
        muovi = m.group(1).startswith("sposta")
        resto, off = m.group(2), m.start(2)
        # «copia in Scaricati il file fattura»
        g = re.match(r"^(?:in|su|sul|nel|nella|nei|negli|nelle)\s+(?:la |i |gli |le |il )?(?:cartella )?[\"“«]?(" + "|".join(CARTELLE) + r")[\"”»]?\s+(.+)$", resto)
        if g:
            c = _pulito(seg[off + g.start(2):]) if len(t) == len(seg) else _pulito(g.group(2))
            return _a("file", trad("%s %s in %s") % (trad("Sposta") if muovi else trad("Copia"), _nome_cosa(c), dove(g.group(1))), cosa=c, dove=g.group(1), muovi=muovi)
        # «copia il file in allegato in Scaricati»: si prova a tagliare dall'ultima preposizione
        for p in reversed(list(re.finditer(r"\s+(?:dentro (?:la |il |alla )?|in |su |sul |sulla |sullo |nel |nella |nei |negli |nelle |a |alla |ai |verso )", resto))):
            cosa, dest = _pulito(resto[:p.start()]), resto[p.end():]
            noto = dove(dest)
            vago = not noto and re.match(r"(?:la |mia )*(?:cartella|directory|path|percorso)\b", _pulito(dest))
            if not cosa or not (noto or vago) or not (re.search(PAROLA_FILE, cosa) or re.search(r"\.\w{2,5}$|[/~]", cosa) or (noto and m.group(1) in ("copia", "copiami", "sposta", "spostami"))):
                continue
            if re.fullmatch(r"(?:il )?testo|musica|(?:la )?canzone", cosa):
                continue
            uguali = len(t) == len(seg)          # con gli accenti tolti le lunghezze restano pari: si riprende il testo com'era
            c = _pulito(seg[off:off + p.start()]) if uguali else cosa
            d = _pulito(seg[off + p.end():]) if uguali else _pulito(dest)
            nome = _nome_cosa(c)
            return _a("file", trad("%s %s in %s") % (trad("Sposta") if muovi else trad("Copia"), nome, noto or re.sub(r"(?i)^(?:la |mia )*(?:cartella|directory|path|percorso)[ :]*", "", d).strip("\"“”«»")),
                      cosa=c, dove=d, muovi=muovi)
    m = re.match(r"^(?:elimina|cancella|cestina|butta(?: via)?|sposta nel cestino|metti nel cestino)\s+(.+)$", t)
    if m and (re.search(PAROLA_FILE, m.group(1)) or re.search(r"\.\w{2,5}$", m.group(1))):
        c = _pulito(seg[m.start(1):]) if len(t) == len(seg) else m.group(1)
        return _a("file-cestina", trad("Sposta nel Cestino ") + _nome_cosa(c), cosa=c)
    m = re.match(r"^(?:crea|fai|nuova|aggiungi)\s+(?:una |la )?(?:nuova )?cartella\s+(?:chiamata |di nome |che si chiama |con nome )?(.+)$", t)
    if m:
        c = seg[m.start(1):] if len(t) == len(seg) else m.group(1)
        d = trad("home")
        for p in reversed(list(re.finditer(r"\s+(?:in|su|sul|sulla|nel|nella|nei|negli|nelle|dentro)\s+", c))):
            if dove(_n(c[p.end():])):
                c, d = c[:p.start()], c[p.end():]
                break
        c = _pulito(c)
        if c and "/" not in c and c not in (".", ".."):
            return _a("file-cartella", trad("Crea la cartella «%s»") % c, nome=c, dove=d)
    m = re.match(r"^(?:apri|mostrami|mostra|trovami|trova) (?:il |la |lo |l'|un )?((?:file|documento|foto|pdf|video|immagine|screenshot|schermata|ultim[oa]) .+|ultim[oa] \w+)$", t)
    if m and (re.match(ULTIMO, _pulito(m.group(1))) or (t.startswith("apri ") and not re.match(r"^ultim", m.group(1)))):
        c = _pulito(seg[m.start(1):]) if len(t) == len(seg) else m.group(1)
        return _a("file-apri", trad("Apri ") + _nome_cosa(c), cosa=c)
    return None


def _n(s):
    import comandi
    return comandi.norm(s)


def _nome_cosa(c):
    t = _n(c)
    if re.match(ALLEGATO, t):
        return trad("il file allegato")
    if re.match(SCARICATO, t):
        return trad("l'ultimo file scaricato")
    return "«%s»" % (re.sub(r"(?i)^(?:il |la |lo |l'|i |le |un |una )?(?:file|documento)\s+(?:chiamato |che si chiama |di nome )?", "", c).strip("\"“”«» ") or c)


# ------------------------------------------------------------------ trovare
def file_copiati():
    """I file copiati in Dolphin con Ctrl+C."""
    try:
        if "text/uri-list" not in subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=2).stdout.split():
            return []
        righe = subprocess.run(["wl-paste", "--no-newline", "--type", "text/uri-list"], capture_output=True, text=True, timeout=2).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return []
    out = [urllib.parse.unquote(r[7:].strip()) for r in righe if r.startswith("file://")]
    return [p for p in out if os.path.exists(p)]


def _giro(radice, fondo=5, tempo=3.0, cartelle=False):
    """Tutti i file (o le cartelle) visibili sotto la radice, dal più vicino; si ferma dopo qualche secondo."""
    fine, coda = time.monotonic() + tempo, [(radice, 0)]
    while coda and time.monotonic() < fine:
        d, f = coda.pop(0)
        try:
            voci = list(os.scandir(d))
        except OSError:
            continue
        for v in voci:
            if v.name.startswith(".") or v.name in SALTA:
                continue
            try:
                dd = v.is_dir(follow_symlinks=False)
            except OSError:
                continue
            if dd and f + 1 < fondo:
                coda.append((v.path, f + 1))
            if dd == cartelle:
                yield v.path


def _voto(parole, nome):
    """1 = tutte le parole dette ci sono nel nome (anche con un errore di battitura); 0 = nessuna."""
    n = re.findall(r"[a-z0-9]+", _n(nome))
    if not parole:
        return 0
    tot = 0
    for p in parole:
        if any(p in x for x in n):
            tot += 1
        elif len(p) >= 4 and any(difflib.SequenceMatcher(None, p, x).ratio() >= 0.8 for x in n):
            tot += 0.9
    return tot / len(parole)


INUTILI = set("il lo la i gli le l un uno una di a da in con su per del della dello dei delle degli che mio mia miei mie file documento cartella chiamato chiamata "
              "nome si chiama dal dalla dall nel nella quello quella foto immagine pdf video screenshot schermata canzone".split())


def _recenti(est, radici):
    ff = [p for r in radici if os.path.isdir(r) for p in _giro(r, 3) if not est or p.rsplit(".", 1)[-1].lower() in est]
    return max(ff, key=os.path.getmtime) if ff else None


class Trovati(list):
    incerto = False


def trova(cosa, allegati=(), radice=None):
    """Quello che è stato detto -> elenco di percorsi possibili, dal più probabile. Se è uno solo non c'è da chiedere."""
    t = _n(_pulito(cosa))
    if re.match(ALLEGATO, t):
        ff = [p for p in allegati if os.path.exists(p)] or file_copiati()
        if not ff:
            raise NonRiuscito(trad("Non vedo nessun file allegato. Trascinalo dentro Mocha AI, oppure copialo in Dolphin con Ctrl+C, e riprova."))
        return [ff]                              # più file allegati sono una cosa sola: vanno insieme
    sc = _cartella_utente("DOWNLOAD")
    if re.match(SCARICATO, t):
        ff = [os.path.join(sc, x) for x in (os.listdir(sc) if os.path.isdir(sc) else []) if not x.startswith(".") and not x.endswith((".part", ".crdownload"))]
        ff = [p for p in ff if os.path.isfile(p)]
        if not ff:
            raise NonRiuscito(trad("La cartella Scaricati è vuota."))
        return [[max(ff, key=os.path.getmtime)]]
    m = re.match(ULTIMO, t)
    if m:
        p = _recenti(set(TIPI[m.group(1)].split()), {sc} | {_cartella_utente(x) for x in ("PICTURES", "DOCUMENTS", "DESKTOP", "VIDEOS", "MUSIC")} - {HOME})
        if not p:
            raise NonRiuscito((trad("Non trovo nessuna %s nelle tue cartelle.") if m.group(1) in ("foto", "immagine", "canzone", "schermata") else trad("Non trovo nessun %s nelle tue cartelle.")) % trad(m.group(1)))
        return [[p]]
    grezzo = re.sub(r"(?i)^(?:il |la |lo |l')?(?:file|cartella)\s+", "", _pulito(cosa))
    p = os.path.expanduser(grezzo)
    if p.startswith("/"):
        if not os.path.exists(p):
            raise NonRiuscito(trad("Non trovo «%s».") % grezzo)
        return [[p]]
    parole = [w for w in re.findall(r"[a-z0-9]+", t) if w not in INUTILI]
    tipo = next((x for x in TIPI if re.search(r"\b%s\b" % x, t)), None)
    est = set(TIPI[tipo].split()) if tipo else None
    if not parole and allegati:                  # «copia il file in Scaricati» con un file allegato: è quello
        return [[p for p in allegati if os.path.exists(p)]]
    if not parole:
        raise NonRiuscito(trad("Dimmi almeno una parola del nome del file, oppure trascinalo qui dentro."))
    voti = []
    cart = bool(re.match(r"(?:la |una )?cartella\b", t))
    for p in _giro(radice or HOME, cartelle=cart):
        b = os.path.basename(p)
        if est and b.rsplit(".", 1)[-1].lower() not in est:
            continue
        v = _voto(parole, b)
        if v >= 0.6:
            preciso = _n(os.path.splitext(b)[0]) == " ".join(parole) or _n(b) == t or _n(b) == _n(grezzo)
            voti.append((-(2 if preciso else v), p.count("/"), -os.path.getmtime(p) if os.path.exists(p) else 0, p))
    if not voti:
        raise NonRiuscito(trad("Non trovo nessun file che somigli a «%s». Prova con un'altra parola del nome, oppure trascinalo qui dentro.") % " ".join(parole))
    voti.sort()
    primi = [x for x in voti if x[0] == voti[0][0]]
    out = Trovati([x[3]] for x in primi[:5])
    out.incerto = voti[0][0] > -0.89               # combacia solo una parte delle parole: meglio chiedere
    return out


def cartelle(d):
    """Cartella detta a parole -> percorsi possibili."""
    t = _n(_pulito(d))
    noto = dove(t)
    if noto == "home":
        return [HOME]
    if noto == "chiavetta":
        base = os.path.join("/run/media", os.path.basename(HOME))
        cc = [os.path.join(base, x) for x in (os.listdir(base) if os.path.isdir(base) else [])]
        if not cc:
            raise NonRiuscito(trad("Non vedo chiavette o dischi esterni. Collegane uno e riprova."))
        return cc
    if noto in CARTELLE.values() or noto in NOMI_CARTELLE.values():
        return [_cartella_utente(next(k for k, v in NOMI_CARTELLE.items() if v == noto))]
    grezzo = re.sub(r"(?i)^(?:la |mia |il )*(?:cartella|directory|path|percorso)\b[ :]*", "", _pulito(d)).strip("\"“”«» ")
    p = os.path.expanduser(grezzo)
    if p.startswith("/"):
        if not os.path.isdir(p):
            raise NonRiuscito(trad("La cartella «%s» non c'è.") % grezzo)
        return [p]
    parole = [w for w in re.findall(r"[a-z0-9]+", _n(grezzo)) if w not in INUTILI]
    voti = sorted((-(2 if _n(os.path.basename(c)) == _n(grezzo) else _voto(parole, os.path.basename(c))), c.count("/"), c) for c in _giro(HOME, 4, cartelle=True)) if parole else []
    voti = [v for v in voti if v[0] <= -0.8]
    if not voti:
        raise NonRiuscito(trad("Non trovo la cartella «%s». Per crearla scrivi «crea la cartella %s».") % (grezzo, grezzo))
    return [v[2] for v in voti if v[0] == voti[0][0]][:5]


# ------------------------------------------------------------------ chiedere quando serve
def _corto(p):
    return p.replace(HOME, "~", 1) if p.startswith(HOME) else p


def _nome_dir(p):
    for k, v in NOMI_CARTELLE.items():
        if os.path.normpath(_cartella_utente(k)) == os.path.normpath(p) and os.path.normpath(p) != HOME:
            return v
    return trad("la tua cartella personale") if os.path.normpath(p) == HOME else "«%s»" % os.path.basename(p.rstrip("/"))


def _in(p, inizio=False):
    n = trad("nella tua cartella personale") if os.path.normpath(p) == HOME else trad("in %s") % _nome_dir(p)
    return n[0].upper() + n[1:] if inizio else n


def _opz(testo, sotto, a, danger=False):
    return {"testo": testo, "sotto": sotto, "azione": a, "danger": danger}


def _quando(p):
    try:
        return time.strftime(trad("%d/%m/%Y"), time.localtime(os.path.getmtime(p)))
    except OSError:
        return ""


def prepara(a, allegati=()):
    """-> (azione completa, None) se si può fare subito, oppure (None, {domanda, opzioni}) se serve una scelta."""
    if a["id"] in ("file-annulla",):
        return a, None
    if a["id"] == "file-cartella":
        if "dest" not in a:
            cc = cartelle(a["dove"])
            if len(cc) > 1:
                return None, {"domanda": trad("In quale cartella la creo?"), "opzioni": [_opz(os.path.basename(c), _corto(c), dict(a, dest=c)) for c in cc]}
            a = dict(a, dest=cc[0])
        return a, None
    if "file" not in a:
        ff = trova(a["cosa"], allegati)
        if len(ff) > 1 or getattr(ff, "incerto", False):
            return None, {"domanda": trad("Quale file intendi?") if len(ff) > 1 else trad("Intendi questo?"), "righe": True, "opzioni": [_opz(os.path.basename(f[0]), "%s · %s" % (_corto(os.path.dirname(f[0])), _quando(f[0])), dict(a, file=f)) for f in ff]}
        a = dict(a, file=ff[0])
    if a["id"] == "file-apri":
        return a, None
    if a["id"] == "file-cestina":
        if not a.get("confermato"):
            n = "«%s»" % os.path.basename(a["file"][0]) if len(a["file"]) == 1 else trad("%d file") % len(a["file"])
            return None, {"domanda": (trad("Sposto %s nel Cestino? Da lì puoi ancora recuperarlo.") if len(a["file"]) == 1 else trad("Sposto %s nel Cestino? Da lì puoi ancora recuperarli.")) % n,
                          "opzioni": [_opz(trad("Sposta nel Cestino"), ", ".join(_corto(p) for p in a["file"][:3]), dict(a, confermato=True))]}
        return a, None
    if "dest" not in a:
        cc = cartelle(a["dove"])
        if len(cc) > 1:
            return None, {"domanda": trad("In quale cartella?"), "opzioni": [_opz(os.path.basename(c.rstrip("/")), _corto(c), dict(a, dest=c)) for c in cc]}
        a = dict(a, dest=cc[0])
    if "doppi" not in a:
        gia = [p for p in a["file"] if os.path.lexists(os.path.join(a["dest"], os.path.basename(p))) and os.path.normpath(os.path.dirname(p)) != os.path.normpath(a["dest"])]
        if gia:
            n = "«%s»" % os.path.basename(gia[0]) if len(gia) == 1 else trad("%d file con lo stesso nome") % len(gia)
            return None, {"domanda": trad("%s c'è già %s. Che cosa faccio?") % (_in(a["dest"], True), n), "opzioni": [
                _opz(trad("Tieni entrambi"), trad("Il nuovo prende un numero alla fine del nome"), dict(a, doppi="tieni")),
                _opz(trad("Sostituisci"), trad("Quello che c'è adesso va nel Cestino"), dict(a, doppi="sostituisci"))]}
    return a, None


# ------------------------------------------------------------------ fare
def _libero(p):
    base, est = os.path.splitext(p)
    if os.path.isdir(p):
        base, est = p, ""
    n = 2
    while os.path.lexists(p):
        p = "%s (%d)%s" % (base, n, est)
        n += 1
    return p


def _cestina(p):
    if _run("gio", "trash", p, timeout=60)[0] or os.path.lexists(p):
        raise NonRiuscito(trad("Non riesco a spostare «%s» nel Cestino.") % os.path.basename(p))


def _peso(p):
    if os.path.isdir(p) and not os.path.islink(p):
        return sum(os.lstat(os.path.join(r, f)).st_size for r, _, ff in os.walk(p) for f in ff)
    return os.path.getsize(p)


def fai(a):
    i = a["id"]
    if i == "file-annulla":
        return _annulla()
    if i == "file-cartella":
        d = os.path.join(a["dest"], a["nome"])
        if os.path.exists(d):
            return trad("La cartella «%s» c'è già %s.") % (a["nome"], _in(a["dest"]))
        try:
            os.mkdir(d)
        except OSError:
            raise NonRiuscito(trad("Non posso creare cartelle %s.") % _in(a["dest"]))
        return trad("Ho creato la cartella «%s» %s.") % (a["nome"], _in(a["dest"]))
    ff = a["file"]
    nome = "«%s»" % os.path.basename(ff[0].rstrip("/")) if len(ff) == 1 else trad("%d file") % len(ff)
    if i == "file-apri":
        # un programma scaricato non parte da solo: si mostra soltanto dov'è
        if os.path.isfile(ff[0]) and (os.access(ff[0], os.X_OK) or ff[0].lower().endswith((".sh", ".desktop", ".appimage", ".exe", ".msi", ".run", ".jar"))):
            azioni._bg("dolphin", "--select", ff[0])
            return trad("%s è un programma: te lo mostro nella sua cartella, decidi tu se aprirlo.") % nome
        azioni._bg("xdg-open", ff[0])
        return trad("Apro %s.") % nome
    if i == "file-cestina":
        for p in ff:
            _cestina(p)
        return trad("Ho spostato %s nel Cestino.") % nome
    dest = a["dest"]
    if not os.access(dest, os.W_OK):
        raise NonRiuscito(trad("Non posso scrivere %s.") % _in(dest))
    if all(os.path.normpath(os.path.dirname(p.rstrip("/"))) == os.path.normpath(dest) for p in ff):
        return (trad("%s è già %s.") if len(ff) == 1 else trad("%s sono già %s.")) % (nome, _in(dest))
    for p in ff:
        if os.path.isdir(p) and (os.path.realpath(dest) + "/").startswith(os.path.realpath(p) + "/"):
            raise NonRiuscito(trad("Non posso mettere la cartella %s dentro sé stessa.") % nome)
    if not a["muovi"] and sum(_peso(p) for p in ff) > shutil.disk_usage(dest).free:
        raise NonRiuscito(trad("%s non c'è abbastanza spazio.") % _in(dest, True))
    fatti = []
    for p in ff:
        q = os.path.join(dest, os.path.basename(p.rstrip("/")))
        if os.path.normpath(p) == os.path.normpath(q):
            continue
        if os.path.lexists(q):
            if a.get("doppi") == "sostituisci":
                _cestina(q)
            else:                                # anche se è comparso nel frattempo: mai sopra
                q = _libero(q)
        try:
            if a["muovi"]:
                shutil.move(p, q)
            elif os.path.isdir(p):
                shutil.copytree(p, q, symlinks=True)
            else:
                shutil.copy2(p, q)
        except OSError:
            _ricorda(a["muovi"], fatti)
            raise NonRiuscito((trad("Non riesco a spostare «%s». Controlla che il disco sia ancora collegato e che ci sia spazio, poi riprova.") if a["muovi"] else trad("Non riesco a copiare «%s». Controlla che il disco sia ancora collegato e che ci sia spazio, poi riprova.")) % os.path.basename(p))
        fatti.append([p, q])
    _ricorda(a["muovi"], fatti)
    nuovo = trad(" col nome «%s»") % os.path.basename(fatti[0][1]) if len(fatti) == 1 and os.path.basename(fatti[0][1]) != os.path.basename(fatti[0][0].rstrip("/")) else ""
    return (trad("Ho spostato %s %s%s. Per tornare indietro scrivi «annulla».") if a["muovi"] else trad("Ho copiato %s %s%s. Per tornare indietro scrivi «annulla».")) % (nome, _in(dest), nuovo)


def _ricorda(muovi, fatti):
    if fatti:
        os.makedirs(os.path.dirname(STATO), exist_ok=True)
        with open(STATO, "w") as fh:
            json.dump({"muovi": muovi, "fatti": fatti, "quando": time.time()}, fh)


def _annulla():
    try:
        with open(STATO) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return trad("Non c'è niente da annullare.")
    if time.time() - d["quando"] > 86400:
        return trad("L'ultima operazione è di più di un giorno fa: non la annullo.")
    for p, q in d["fatti"]:
        if not os.path.lexists(q):
            raise NonRiuscito(trad("«%s» non è più dove l'avevo messo.") % os.path.basename(q))
        if d["muovi"] and (os.path.lexists(p) or not os.path.isdir(os.path.dirname(p.rstrip("/")))):
            raise NonRiuscito(trad("Al posto di prima c'è già un altro «%s», quindi non sposto niente.") % os.path.basename(p))
    for p, q in d["fatti"]:
        shutil.move(q, p) if d["muovi"] else _cestina(q)
    os.remove(STATO)
    return trad("Ho rimesso tutto com'era.") if d["muovi"] else trad("Copia annullata: è nel Cestino.")
