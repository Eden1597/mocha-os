"""Il tuo Mocha in un file: aspetto, widget, scorciatoie e preferenze da ritrovare su un altro PC o dopo una nuova installazione.

  mt.py ripristina salva FILE        scrive il file (.mocha, uno zip)
  mt.py ripristina riprendi FILE     lo applica; prima salva quello che c'è in ~/.local/state/mochaos/prima-di-riprendere

Regole che non si toccano:
- entra solo ciò che è in elenco qui sotto. Chiavi, account, note, promemoria e testi rapidi non sono in elenco;
- anche dentro i file in elenco, una voce che sembra una password o una chiave si salta;
- quando si riprende si scrive solo dove dice l'elenco, qualunque nome ci sia nel file, e i comandi non passano.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = core.HOME
CASA = "@MOCHA_CASA@"
FORMATO = 1
# da ~/.config: aspetto e scrivania di KDE
KDE = ["plasma-org.kde.plasma.desktop-appletsrc", "plasmashellrc", "kdeglobals", "kwinrc", "plasmarc", "kcminputrc", "ksplashrc",
       "kscreenlockerrc", "darklyrc", "krunnerrc", "dolphinrc", "plasmanotifyrc", "plasma_workspace.notifyrc", "kservicemenurc",
       "merkuro.calendarrc"]
TASTI = "kglobalshortcutsrc"
# da ~/.config/mochaglass: le scelte. Il resto (ai, ponte, chiavi, promemoria, testi…) resta sul PC
MOCHA = ["isola.json", "orologio.json", "icone.json", "widget-stile.json", "widget-scelte.json", "widgets.json", "widget-musica.json",
         "orari.json", "modes.json", "daycycle.json", "attivita.json", "wallpapers.json", "studio/current.json", "studio/accent.env"]
TEMA = ["mochaglass-tema.json", "mochaglass-coppia.json"]                      # da ~/.local/state
GRUPPI_VIA = ("[Tiling]", "[DirSelect Dialog]", "[KFileDialog Settings]", "[Recent")      # misure di questo schermo e cartelle visitate
SEGRETI = re.compile(r"passw|passphrase|token|secret|api_?key|cookie|credential", re.I)
COMANDI = re.compile(r"^(exec|command|terminalapplication|browserapplication|script)", re.I)
FOTO = (".png", ".jpg", ".jpeg", ".webp", ".avif", ".jxl", ".svg")
FOTO_MAX, TUTTO_MAX = 80 << 20, 600 << 20
RIPRESI = ".local/share/wallpapers/ripresi"
POSTI_FOTO = (".local/share/wallpapers/", ".local/share/mochaglass-accent/span/", ".local/share/mochaglass-temi/")
PRIMA = os.path.join(HOME, ".local/state/mochaos/prima-di-riprendere")


class Errore(Exception):
    pass


def elenco():
    """nome nel file -> percorso vero. È l'unica strada, in entrata e in uscita."""
    c = os.path.join(HOME, ".config")
    v = {"kde/" + n: os.path.join(c, n) for n in KDE + [TASTI]}
    v.update({"mocha/" + n: os.path.join(c, "mochaglass", n) for n in MOCHA})
    v.update({"tema/" + n: os.path.join(HOME, ".local/state", n) for n in TEMA})
    return v


def permesso(nome):
    """Dove va scritta una voce del file, o "" se non è tra quelle ammesse."""
    v = elenco()
    if nome in v:
        return v[nome]
    if re.fullmatch(r"profili/[^/\\\0]{1,80}\.json", nome) and not nome.startswith("profili/."):
        return os.path.join(HOME, ".config/mochaglass/studio/profiles", nome[8:])
    m = re.fullmatch(r"temi/([a-z0-9][a-z0-9_-]{0,60})/([\w-][\w.-]{0,80})", nome)
    if m and (m[2] == "tema.json" or m[2].lower().endswith(FOTO)):
        return os.path.join(HOME, ".local/share/mochaglass-temi", m[1], m[2])
    return ""


def pulisci_ini(t):
    """Toglie gruppi che valgono solo qui, segreti e comandi. Le righe restano nello stesso ordine."""
    out, salta = [], False
    for r in t.split("\n"):
        if r.startswith("["):
            salta = r.startswith(GRUPPI_VIA)
        elif not salta and "=" in r:
            k = r.split("=", 1)[0].split("[")[0].strip()
            if SEGRETI.search(k) or COMANDI.match(k):
                continue
        if not salta:
            out.append(r)
    return "\n".join(out)


def pulisci_json(d):
    if isinstance(d, dict):
        return {k: pulisci_json(v) for k, v in d.items() if not SEGRETI.search(str(k))}
    return [pulisci_json(x) for x in d] if isinstance(d, list) else d


def pulisci(nome, t):
    """-> testo pulito. ValueError se un .json non è leggibile."""
    if nome.endswith(".json"):
        return json.dumps(pulisci_json(json.loads(t)), ensure_ascii=False, indent=1)
    if nome.endswith(".env"):
        return "\n".join(r for r in t.split("\n") if re.fullmatch(r"MG_[A-Z]+=('[#\w. -]*'|[\w.#-]*)", r)) + "\n"      # lo legge una shell
    return pulisci_ini(t)


def sfondi_in(t):
    """Le immagini nominate in un testo, se stanno nella tua cartella personale."""
    out = set()
    for p in re.findall(re.escape(HOME) + r"/[^\n\"',;=]+", t):
        p = p.strip()
        if p.lower().endswith(FOTO) and os.path.isfile(p) and os.path.getsize(p) <= FOTO_MAX:
            out.add(p)
    return sorted(out)


def salva(dest):
    """Scrive il file. -> {"file", "voci", "sfondi", "peso"}"""
    voci, foto = {}, set()
    da = dict(elenco())
    for base, pre in ((os.path.join(HOME, ".config/mochaglass/studio/profiles"), "profili/"),):
        for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            if permesso(pre + n):
                da[pre + n] = os.path.join(base, n)
    temi = os.path.join(HOME, ".local/share/mochaglass-temi")
    for ident in sorted(os.listdir(temi)) if os.path.isdir(temi) else []:
        for n in sorted(os.listdir(os.path.join(temi, ident))) if os.path.isdir(os.path.join(temi, ident)) else []:
            if permesso("temi/%s/%s" % (ident, n)):
                da["temi/%s/%s" % (ident, n)] = os.path.join(temi, ident, n)
    for nome, p in da.items():
        try:
            if nome.lower().endswith(FOTO):
                if os.path.getsize(p) <= FOTO_MAX:
                    voci[nome] = p
                continue
            t = pulisci(nome, open(p, encoding="utf-8").read())
        except (OSError, ValueError):
            continue                                            # manca, o è rovinato: non lo porto in giro
        foto.update(sfondi_in(t))
        voci[nome] = t.replace(HOME, CASA).encode()
    if not any(n.startswith("kde/") for n in voci):
        raise Errore(trad("Non trovo le impostazioni da salvare"))
    capo = {"formato": FORMATO, "creato": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "sfondi": {"sfondi/%d%s" % (i, os.path.splitext(p)[1].lower()): p.replace(HOME, CASA) for i, p in enumerate(sorted(foto))}}
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".mocha-", dir=os.path.dirname(os.path.abspath(dest)))
    try:
        with os.fdopen(fd, "wb") as fh, zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("mocha.json", json.dumps(capo, ensure_ascii=False, indent=1))
            for nome, x in sorted(voci.items()):
                z.write(x, nome) if isinstance(x, str) else z.writestr(nome, x)
            for nome, p in capo["sfondi"].items():
                z.write(p.replace(CASA, HOME), nome, zipfile.ZIP_STORED)
        os.replace(tmp, dest)                                   # il file compare solo intero
    except BaseException:
        os.path.exists(tmp) and os.remove(tmp)
        raise
    return {"file": dest, "voci": len(voci), "sfondi": len(foto), "peso": os.path.getsize(dest)}


def leggi(path):
    """Controlla il file. -> (capo, {nome: byte}, {percorso con segnaposto: (byte, dove metterlo)})"""
    try:
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist()) > TUTTO_MAX:
                raise Errore(trad("Il file è troppo grande per essere un Mocha salvato"))
            capo = json.loads(z.read("mocha.json"))
            if not isinstance(capo, dict) or not isinstance(capo.get("formato"), int):
                raise ValueError
            if capo["formato"] > FORMATO:
                raise Errore(trad("Il file viene da un Mocha OS più nuovo: aggiorna e riprova"))
            voci = {n: z.read(n) for n in z.namelist() if permesso(n)}
            foto = {}
            sf = capo.get("sfondi")
            for nome, p in (sf if isinstance(sf, dict) else {}).items():
                if not (isinstance(p, str) and re.fullmatch(r"sfondi/\d+\.\w+", nome) and nome.endswith(FOTO) and nome in z.namelist()):
                    continue
                rel = os.path.normpath(p[len(CASA) + 1:]) if p.startswith(CASA + "/") else ""
                if not (rel.startswith(POSTI_FOTO) and rel.lower().endswith(FOTO)):
                    rel = "%s/%s" % (RIPRESI, os.path.basename(rel) or os.path.basename(nome))
                    if not rel.lower().endswith(FOTO):
                        rel += os.path.splitext(nome)[1]
                foto[p] = (z.read(nome), rel)
    except Errore:
        raise
    except (OSError, zipfile.BadZipFile, KeyError, ValueError, AttributeError, RuntimeError, NotImplementedError):
        raise Errore(trad("Questo non è un file di Mocha, oppure è rovinato"))
    if not any(n.startswith("kde/") for n in voci):
        raise Errore(trad("Nel file non c'è un Mocha da riprendere"))
    return capo, voci, foto


def attivita_qui():
    """L'attività di KDE di questo PC: ogni installazione ha la sua, e la scrivania è legata a quella."""
    try:
        t = open(os.path.join(HOME, ".config/kactivitymanagerdrc"), encoding="utf-8").read()
    except OSError:
        return ""
    m = re.search(r"^currentActivity=([0-9a-f-]{36})$", t, re.M) or re.search(r"^\[activities\]\n([0-9a-f-]{36})=", t, re.M)
    return m[1] if m else ""


def app_presente(nome):
    dati = [os.path.join(HOME, ".local/share")] + os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    dati += [os.path.join(HOME, ".local/share/flatpak/exports/share"), "/var/lib/flatpak/exports/share", "/usr/share"]
    return any(os.path.exists(os.path.join(d, "applications", nome)) for d in dati if d)


def adatta_scrivania(t):
    """La barra e i widget salvati altrove, sistemati per questo PC: attività giusta e niente app che qui non ci sono."""
    qui = attivita_qui()
    viste = re.findall(r"^activityId=([0-9a-f-]{36})$", t, re.M)
    if qui and viste and qui not in viste:                       # senza, KDE butta la scrivania e ne fa una vuota
        t = t.replace("activityId=" + max(viste, key=viste.count), "activityId=" + qui)

    def filtra(m):
        voci = [x for x in m[2].split(",") if x]
        resta = [x for x in voci if not x.startswith("applications:") or app_presente(x[13:].split("?")[0])]
        return m[1] + ",".join(resta) if resta else m[0]
    return re.sub(r"^(launchers=)(.*)$", filtra, t, flags=re.M)


def _scrivi(p, dati):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".mocha-", dir=os.path.dirname(p))
    with os.fdopen(fd, "wb") as fh:
        fh.write(dati)
    os.chmod(tmp, 0o600 if "/.config/" in p else 0o644)
    os.replace(tmp, p)


def metti(voci, foto):
    """Scrive tutto al suo posto. Una foto che c'è già non si tocca. -> quante voci"""
    cambia = {}
    for p, (dati, rel) in foto.items():
        dove = os.path.join(HOME, rel)
        if os.path.exists(dove) and open(dove, "rb").read() != dati:
            a, b = os.path.splitext(dove)
            dove = a + "-" + trad("ripreso") + b
        if not os.path.exists(dove):
            _scrivi(dove, dati)
        cambia[p] = dove
    n = 0
    for nome, dati in voci.items():
        if nome == "kde/" + TASTI:
            continue                                            # le tiene KWin in memoria: passano da tasti()
        if not nome.lower().endswith(FOTO):
            try:
                t = dati.decode("utf-8")
                for p in sorted(cambia, key=len, reverse=True):
                    t = t.replace(p, cambia[p])
                t = pulisci(nome, t.replace(CASA, HOME))         # pulito anche in entrata: il file può venire da altri
                dati = (adatta_scrivania(t) if nome == "kde/" + KDE[0] else t).encode()
            except ValueError:
                continue
        _scrivi(permesso(nome), dati)
        n += 1
    return n


def leggi_tasti(t):
    """kglobalshortcutsrc -> {(componente, azione): (tasti, nome)}"""
    out, comp = {}, ""
    for r in t.split("\n"):
        if r.startswith("["):
            g = re.findall(r"\[([^\]]*)\]", r)
            comp = g[1] if len(g) == 2 and g[0] == "services" else g[0] if len(g) == 1 else ""
        elif comp and "=" in r and not r.startswith("_k_friendly_name"):
            k, v = r.split("=", 1)
            parti = re.split(r"(?<!\\),", v)
            servizio = len(parti) < 3                            # [services]: solo i tasti
            tasti = parti[0]
            out[(comp, k)] = ([x for x in tasti.replace("\\\\t", "\t").replace("\\t", "\t").split("\t") if x and x != "none"],
                              k if servizio else ",".join(parti[2:]).replace("\\,", ","))
    return out


def codici(tasti):
    from PySide6.QtGui import QKeySequence
    out = []
    for x in tasti:
        s = QKeySequence.fromString(x, QKeySequence.SequenceFormat.PortableText)
        if s.count():
            out.append(([s[i].toCombined() for i in range(s.count())],))
    return out


def tasti(nuovo, vecchio, chiama=None):
    """Le scorciatoie diverse da quelle di adesso: prima si liberano, poi si assegnano. -> quante"""
    if chiama is None:
        sys.path.insert(0, core.HERE)
        import keys
        chiama = keys.call
    n, v = leggi_tasti(nuovo), leggi_tasti(vecchio)
    diversi = [k for k in n if k in v and n[k][0] != v[k][0]]    # un'azione che qui non esiste non si può assegnare
    for giro in (0, 1):
        for k in diversi:
            try:
                chiama("setForeignShortcutKeys", "(asa(ai))", ([k[0], k[1], k[0], v[k][1]], codici(n[k][0]) if giro else []))
            except Exception:
                pass
    return len(diversi)


def _sh(*cmd):
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=90, check=False)
    except (OSError, subprocess.SubprocessError):
        pass


def riprendi(path, servizi=True):
    """Applica il file. -> {"voci", "copia", "tasti"}. Se qualcosa va storto a metà, rimette la copia."""
    capo, voci, foto = leggi(path)
    copia = os.path.join(PRIMA, time.strftime("%Y%m%d-%H%M%S") + ".mocha")
    salva(copia)
    if servizi:                                                  # ferma, la barra riscriverebbe la sua configurazione uscendo
        _sh("systemctl", "--user", "stop", "plasma-plasmashell.service")
    try:
        try:
            n = metti(voci, foto)
        except OSError as e:
            _, v2, f2 = leggi(copia)
            metti(v2, f2)
            raise Errore(trad("Non riesco a scrivere (%s). Ho rimesso com'era.") % (e.strerror or trad("errore")))
        nt = 0
        if servizi and "kde/" + TASTI in voci:
            try:
                nt = tasti(voci["kde/" + TASTI].decode("utf-8", "replace"), open(elenco()["kde/" + TASTI], encoding="utf-8").read())
            except (OSError, ImportError):
                pass
        try:
            os.remove(os.path.join(core.ACCENT_DIR, ".stamp"))    # l'accento si ricalcola sullo sfondo ripreso
        except OSError:
            pass
    finally:
        if servizi:
            _sh("systemctl", "--user", "start", "plasma-plasmashell.service")
            _sh("gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", "/KWin", "--method", "org.kde.KWin.reconfigure")
            _sh("systemctl", "--user", "try-restart", "mochaglass-island.service", "mochaglass-auto.service")
            _sh("systemctl", "--user", "start", "mochaglass-accent.service", "mochaglass-icone.service")
            _sh(sys.executable, os.path.join(core.ACCENT_DIR, "notify-colors.py"))
    return {"voci": n, "copia": copia, "tasti": nt}


def ultima_copia():
    try:
        f = sorted(x for x in os.listdir(PRIMA) if x.endswith(".mocha"))
        return os.path.join(PRIMA, f[-1]) if f else ""
    except OSError:
        return ""


def main(args):
    try:
        if args[0] == "salva":
            r = salva(os.path.abspath(args[1]))
            print(trad("Salvato: %s") % r["file"])
        else:
            r = riprendi(os.path.abspath(args[1]))
            print(trad("Ripreso. Quello di prima è in %s") % r["copia"])
        return 0
    except (Errore, OSError) as e:
        print(e if isinstance(e, Errore) else trad("Non riesco a scrivere il file: %s") % (e.strerror or e), file=sys.stderr)
        return 1
