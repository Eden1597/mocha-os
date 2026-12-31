"""App predefinite, tipi di file, avvio automatico, permessi Flatpak, ricerca, ricerche web, correttore."""
import glob
import os
import re
import shutil

from .base import Conf, Errore, bus, cartella_conf, fai, leggi_ini, pagina, scrivi, sh
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import CODICE, trad  # noqa: E402


# ------------------------------------------------------------------ le app installate
def cartelle_app():
    d = [os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")]
    d += (os.environ.get("XDG_DATA_DIRS") or "/var/lib/flatpak/exports/share:/usr/local/share:/usr/share").split(":")
    for x in (os.path.expanduser("~/.local/share/flatpak/exports/share"), "/var/lib/flatpak/exports/share"):
        if x not in d:
            d.append(x)
    return [os.path.join(x, "applications") for x in d if x]


def leggi_desktop(percorso):
    """Le voci di [Desktop Entry]; il nome in italiano se c'è."""
    try:
        with open(percorso, encoding="utf-8", errors="replace") as fh:
            t = fh.read()
    except OSError:
        return {}
    m = re.search(r"^\[Desktop Entry\]\s*$(.*?)(?=^\[|\Z)", t, re.M | re.S)
    e = {}
    for r in (m.group(1) if m else "").splitlines():
        if "=" in r and not r.startswith("#"):
            k, v = r.split("=", 1)
            e.setdefault(k.strip(), v.strip())
    e["nome"] = e.get("Name[it]") or e.get("Name") or os.path.basename(percorso)[:-8]
    return e


def app():
    """{id.desktop: voci}; la prima cartella vince, come vuole lo standard."""
    out = {}
    for d in cartelle_app():
        for f in glob.glob(d + "/**/*.desktop", recursive=True):
            i = os.path.relpath(f, d).replace("/", "-")
            if i not in out:
                e = leggi_desktop(f)
                e["file"] = f
                out[i] = e
    return {i: e for i, e in out.items() if e.get("Type", "Application") == "Application" and e.get("Hidden", "").lower() != "true"}


def mimeapps():
    """(predefinite, tolte) dai mimeapps.list, in ordine di importanza."""
    pred, tolte = {}, {}
    for p in [os.path.join(cartella_conf(), "mimeapps.list"), "/etc/xdg/mimeapps.list"] + [os.path.join(d, "mimeapps.list") for d in cartelle_app()] \
            + ["/usr/share/applications/kde-mimeapps.list"]:
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                g = leggi_ini(fh.read())
        except OSError:
            continue
        for k, v in g.get(("Default Applications",), {}).items():
            pred.setdefault(k, []).extend(x for x in v.split(";") if x)
        for k, v in g.get(("Removed Associations",), {}).items():
            tolte.setdefault(k, []).extend(x for x in v.split(";") if x)
    return pred, tolte


def predefinita(mime, tutte, pred):
    for d in pred.get(mime, []):
        if d in tutte:
            return d
    r = sh("xdg-mime", "query", "default", mime)
    return r if r in tutte else ""


def scegli_app(mimes, desktop):
    """In mimeapps.list, come fa KDE; poi si aggiorna l'indice, così vale subito."""
    for m in mimes:
        scrivi("mimeapps.list", "Default Applications", m, desktop + ";" if desktop else None)
    sh("kbuildsycoca6", timeout=30)


RUOLI = [
    ("web", trad("Navigare su Internet"), "internet-web-browser-symbolic", ["x-scheme-handler/http", "x-scheme-handler/https", "text/html", "application/xhtml+xml"], "WebBrowser"),
    ("posta", trad("Posta"), "mail-message-symbolic", ["x-scheme-handler/mailto", "message/rfc822"], trad("Email")),
    ("cal", trad("Calendario"), "x-office-calendar-symbolic", ["text/calendar"], ""),
    ("tel", trad("Numeri di telefono"), "call-start-symbolic", ["x-scheme-handler/tel"], ""),
    ("mappe", trad("Mappe"), "map-symbolic", ["x-scheme-handler/geo"], ""),
    ("musica", trad("Musica"), "audio-x-generic-symbolic", ["audio/mpeg", "audio/flac", "audio/ogg", "audio/mp4", "audio/x-wav", "audio/aac", "audio/x-vorbis+ogg"], ""),
    ("video", trad("Video"), "video-x-generic-symbolic", ["video/mp4", "video/x-matroska", "video/matroska", "video/webm", "video/quicktime", "video/x-msvideo", "video/mpeg", "video/ogg"], ""),
    ("foto", trad("Immagini"), "image-x-generic-symbolic", ["image/jpeg", "image/png", "image/webp", "image/gif", "image/avif", "image/heif", "image/bmp", "image/tiff"], ""),
    ("pdf", "PDF", "application-pdf-symbolic", ["application/pdf"], ""),
    ("testo", trad("File di testo"), "text-x-generic-symbolic", ["text/plain", "text/markdown"], ""),
    ("cartelle", trad("Cartelle"), "folder-symbolic", ["inode/directory"], "FileManager"),
    ("zip", trad("Archivi compressi"), "package-x-generic-symbolic", ["application/zip", "application/x-7z-compressed", "application/x-tar", "application/x-compressed-tar", "application/vnd.rar"], ""),
]


def adatte(tutte, tolte, mime, categoria=""):
    out = []
    for i, e in tutte.items():
        if e.get("NoDisplay", "").lower() == "true" and i not in ("mochaglass-video.desktop",):
            continue
        if i in tolte.get(mime, []):
            continue
        if mime in e.get("MimeType", "").split(";") and (not categoria or categoria in e.get("Categories", "").split(";")):
            out.append((i, e["nome"]))
    return sorted(set(out), key=lambda x: x[1].lower())


@pagina("kcm_componentchooser", trad("App predefinite"), trad("Con cosa si apre ogni cosa"))
def predefinite(b):
    tutte = app()
    pred, tolte = mimeapps()
    b.sezione("", trad("Cliccando un link o un file, si apre l'app scelta qui."))
    for ident, nome, icona, mimes, cat in RUOLI:
        el = adatte(tutte, tolte, mimes[0], cat)
        ora = predefinita(mimes[0], tutte, pred)
        if ora and ora not in [x[0] for x in el]:
            el.insert(0, (ora, tutte[ora]["nome"]))
        if not el:
            continue

        def cambia(v, mimes=mimes, ora=ora):
            # chi apre le pagine .html con un editor non vuole perderlo cambiando browser
            mimes = [m for m in mimes if m != "text/html" or predefinita(m, tutte, pred) in ("", ora)]
            # solo i tipi che l'app dice di saper aprire, più il primo: un lettore video non prende i file che non legge
            sa = tutte.get(v, {}).get("MimeType", "").split(";")
            scegli_app([m for m in mimes if m in sa or m == mimes[0]], v)
            return trad("Fatto: ora si apre con «%s».") % tutte[v]["nome"]
        b.scelta(ident, nome, "", ora, el, cambia, icona=icona, ignoto=trad("Non scelta"))
    g = Conf("kdeglobals")
    term = [(i, e["nome"]) for i, e in tutte.items() if "TerminalEmulator" in e.get("Categories", "") and e.get("NoDisplay", "").lower() != "true"]
    if term:
        def terminale(v):
            scrivi("kdeglobals", "General", "TerminalService", v)
            scrivi("kdeglobals", "General", "TerminalApplication", tutte[v].get("Exec", "").split(" ")[0])
        b.scelta("term", trad("Terminale"), "", g.leggi("General", "TerminalService", "org.kde.konsole.desktop"), sorted(term, key=lambda x: x[1].lower()), terminale,
                 icona="utilities-terminal-symbolic", ignoto=trad("Non scelto"))


# ------------------------------------------------------------------ tipi di file
COMUNI = ["pdf", "docx", "xlsx", "pptx", "odt", "txt", "jpg", "png", "mp3", "mp4", "mkv", "zip", "html", "epub", "svg", "exe", "torrent", "md"]


@pagina("kcm_filetypes", trad("Tipi di file"), trad("Con cosa aprire ogni tipo di file"), cerca=trad("Cerca un'estensione, per esempio docx"))
def tipi(b):
    from PySide6.QtCore import QMimeDatabase
    db = QMimeDatabase()
    q = b.cerca.lower().lstrip("*.").strip()
    if q:
        trovati = [m for m in db.allMimeTypes() if any(s.startswith(q) for s in m.suffixes()) or q in m.name() or (len(q) > 3 and q in m.comment().lower())]
        trovati.sort(key=lambda m: (q not in m.suffixes(), len(m.name())))
    else:
        trovati = [db.mimeTypeForFile("a." + s, QMimeDatabase.MatchExtension) for s in COMUNI]
    tutte = app()
    pred, tolte = mimeapps()
    b.sezione("" if q else trad("I più comuni"), "" if trovati else trad("Nessun tipo di file con questo nome."))
    visti = set()
    for m in trovati[:40]:
        n = m.name()
        if n in visti or n == "application/octet-stream":
            continue
        visti.add(n)
        nomi = [n] + list(m.aliases())         # lo stesso tipo può avere più nomi: valgono tutti
        el = adatte(tutte, tolte, n)
        for p in nomi[1:] + list(m.parentMimeTypes()):
            el += [x for x in adatte(tutte, tolte, p) if x not in el]
        ora = next((x for x in (predefinita(y, tutte, pred) for y in nomi) if x), "")
        if ora and ora not in [x[0] for x in el]:
            el.insert(0, (ora, tutte[ora]["nome"]))
        est = ", ".join("." + s for s in list(dict.fromkeys(m.suffixes()))[:4])
        titolo = m.comment()[:1].upper() + m.comment()[1:]
        if el:
            b.scelta("m" + n, titolo, est, ora, el, lambda v, nomi=nomi: scegli_app(nomi, v), ignoto=trad("Non scelta"))
        else:
            b.info(titolo, trad("Nessuna app"), est)


# ------------------------------------------------------------------ avvio automatico
def esegue_qui(e):
    solo, non = e.get("OnlyShowIn", ""), e.get("NotShowIn", "")
    return (not solo or "KDE" in solo.split(";")) and "KDE" not in non.split(";")


def avvii():
    """[(file, voci, mia, acceso)]: quelle dell'utente e quelle di sistema che si vedono, con l'eventuale copia che le spegne."""
    mia = os.path.join(cartella_conf(), "autostart")
    out = {}
    for d in ("/etc/xdg/autostart", mia):
        for f in sorted(glob.glob(d + "/*.desktop")):
            n = os.path.basename(f)
            e = leggi_desktop(f)
            spento = e.get("Hidden", "").lower() == "true" or e.get("X-GNOME-Autostart-enabled", "").lower() == "false"
            prima = out.get(n)
            if prima and len(e) < 4:           # copia che serve solo a spegnere: il nome resta quello vero
                e = dict(prima[1], **{k: v for k, v in e.items() if k != "nome"})
            out[n] = (n, e, d == mia and not prima, not spento)
    return list(out.values())


# spegnerli romperebbe la sessione: non si mostrano
DI_SISTEMA = re.compile(r"^(at-spi|gnome-keyring|kxkb|kaccess|org\.kde\.plasma|pam_|polkit|powerdevil|gmenudbus|xembed|vmware|vboxclient|spice|xdg-user|snap-|geoclue|orca-|baloo)")


def imposta_avvio(n, on):
    d = os.path.join(cartella_conf(), "autostart")
    os.makedirs(d, exist_ok=True)
    scrivi(os.path.join(d, n), "Desktop Entry", "Hidden", None if on else True)
    if on:
        scrivi(os.path.join(d, n), "Desktop Entry", "X-GNOME-Autostart-enabled", None)
        try:                                    # la copia serviva solo a spegnerla: senza più righe, si toglie
            t = open(os.path.join(d, n), encoding="utf-8").read()
            if os.path.exists("/etc/xdg/autostart/" + n) and not re.search(r"^\w[^=]*=", t, re.M):
                os.remove(os.path.join(d, n))
        except OSError:
            pass


@pagina("kcm_autostart", trad("Avvio automatico"), trad("App che partono quando accedi"))
def avvio(b):
    tutte = app()
    d = os.path.join(cartella_conf(), "autostart")
    voci = sorted((v for v in avvii() if not DI_SISTEMA.match(v[0])), key=lambda v: v[1].get("nome", "").lower())
    b.sezione(trad("Partono con te"), trad("Meno app partono, prima il PC è pronto. Spente restano in elenco.") if voci else trad("Per ora nessuna app parte da sola."))
    for n, e, mia, on in voci:
        if not esegue_qui(e):
            continue

        def togli(_, n=n, nome=e["nome"]):
            f = os.path.join(d, n)
            if os.path.islink(f):
                os.unlink(f)
            else:
                fai("gio", "trash", f, errore=trad("Non riesco a toglierla"))
            return trad("«%s» non parte più da sola.") % nome
        r = b.interruttore("a" + n, e["nome"], e.get("Comment[it]") or "", on, lambda v, n=n: imposta_avvio(n, v), icona=e.get("Icon") or "application-x-executable")
        if mia:
            b.az["a" + n + "/via"] = togli
            r["azioni"] = [{"id": "a" + n + "/via", "testo": trad("Togli")}]
    gia = {v[0] for v in voci}

    def aggiungi(v):
        if not v:
            return None
        os.makedirs(d, exist_ok=True)
        dest = os.path.join(d, v)
        if not os.path.exists(dest):
            shutil.copyfile(tutte[v]["file"], dest)
        return trad("«%s» partirà al prossimo accesso.") % tutte[v]["nome"]
    b.sezione()
    el = sorted(((i, e["nome"]) for i, e in tutte.items() if e.get("NoDisplay", "").lower() != "true" and i not in gia and not i.startswith("kcm_")), key=lambda x: x[1].lower())
    b.scelta("agg", trad("Aggiungi un'app"), "", "", [("", trad("Scegli…"))] + el, aggiungi)


# ------------------------------------------------------------------ permessi Flatpak
PERM = [("Context", "shared", "network", "Internet", ""),
        ("Context", "filesystems", "home", trad("I tuoi file"), trad("Tutta la cartella personale. Senza, l'app chiede il file con la finestra di scelta")),
        ("Context", "filesystems", "host", trad("Tutti i file del PC"), trad("Compresi dischi e cartelle fuori dalla tua")),
        ("Context", "devices", "all", trad("Fotocamera, controller e altri dispositivi"), ""),
        ("Context", "sockets", "pulseaudio", trad("Audio e microfono"), ""),
        ("Context", "sockets", "cups", trad("Stampanti"), "")]


def permesso(metadati, gruppo, chiave, voce):
    v = [x.split(":")[0] for x in metadati.get((gruppo,), {}).get(chiave, "").split(";") if x]
    return voce in v and "!" + voce not in v


@pagina("kcm_app-permissions", trad("Permessi delle app"), trad("Cosa può fare ogni app dello Store"), cerca=trad("Cerca un'app"))
def permessi(b):
    righe = [r.split("\t") for r in sh("flatpak", "list", "--app", "--columns=application,name").splitlines() if "\t" in r]
    q = b.cerca.lower()
    b.sezione("", trad("Vale per le app installate come Flatpak. I cambiamenti partono dalla prossima apertura dell'app.") if righe else trad("Non hai app installate come Flatpak: le altre non hanno permessi da regolare."))
    for ident, nome in sorted(righe, key=lambda r: r[1].lower()):
        if q and q not in nome.lower() and q not in ident.lower():
            continue

        def det(c, ident=ident):
            meta = leggi_ini(sh("flatpak", "info", "--show-permissions", ident))
            for g, k, v, t, s in PERM:
                opz = {"shared": "share", "filesystems": "filesystem", "devices": "device", "sockets": "socket"}[k]
                no = {"share": "--unshare=", "filesystem": "--nofilesystem=", "device": "--nodevice=", "socket": "--nosocket="}[opz]
                tutto = v == "home" and permesso(meta, g, k, "host")
                c.interruttore(k + v, t, trad("Già compresi in «Tutti i file del PC»") if tutto else s, tutto or permesso(meta, g, k, v), lambda on, opz=opz, no=no, v=v: fai("flatpak", "override", "--user", ("--%s=" % opz if on else no) + v, ident) and None, fermo=tutto)
        mod = os.path.exists(os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "flatpak/overrides", ident))
        b.voce("f" + ident, nome, trad("Permessi cambiati da te") if mod else "", ident,
               [("pred", trad("Ripristina"), lambda _, i=ident: fai("flatpak", "override", "--user", "--reset", i) and None)] if mod else [], det)


# ------------------------------------------------------------------ ricerca
@pagina("kcm_plasmasearch", trad("Ricerca"), trad("Cosa trova Hover"))
def ricerca(b):
    from PySide6.QtCore import QPluginLoader
    c = Conf("krunnerrc")
    b.sezione(trad("Cosa cercare"), trad("Meno fonti, risultati più rapidi e più puliti."))
    voci = []
    for d in ("/usr/lib64/qt6/plugins/kf6/krunner", "/usr/lib/x86_64-linux-gnu/qt6/plugins/kf6/krunner", "/usr/lib/qt6/plugins/kf6/krunner"):
        for f in glob.glob(d + "/*.so"):
            k = QPluginLoader(f).metaData().get("MetaData", {})
            k = k.get("KPlugin", {}) if hasattr(k, "get") else {}
            voci.append((k.get("Id") or os.path.basename(f)[:-3], k.get("Name[it]") or k.get("Name") or os.path.basename(f)[:-3], k.get("Description[it]") or k.get("Description") or "", k.get("EnabledByDefault", True)))
    for d in (os.path.expanduser("~/.local/share/krunner/dbusplugins"), "/usr/share/krunner/dbusplugins"):
        for f in glob.glob(d + "/*.desktop"):
            e = leggi_desktop(f)
            voci.append((e.get("X-KDE-PluginInfo-Name") or os.path.basename(f)[:-8], e["nome"], e.get("Comment[it]") or e.get("Comment") or "", True))

    def cambia(i):
        def f(v):
            scrivi("krunnerrc", "Plugins", i + "Enabled", bool(v))
            bus("org.kde.krunner", "/App", "org.kde.krunner.App", "reloadConfiguration")
        return f
    visti = set()
    for i, n, s, p in sorted(voci, key=lambda v: v[1].lower()):
        if i not in visti:
            visti.add(i)
            b.interruttore("r" + i, n, s, c.si("Plugins", i + "Enabled", p), cambia(i))
    b.sezione(trad("Ricordi"))
    b.interruttore("sto", trad("Ricorda le ricerche"), "", c.leggi("General", "historyBehavior", "ImmediateCompletion") != "Disabled",
                   lambda v: scrivi("krunnerrc", "General", "historyBehavior", "ImmediateCompletion" if v else "Disabled"))


@pagina("kcm_webshortcuts", trad("Ricerche sul web"), trad("Il motore di ricerca e le sigle come «dd:»"), cerca=trad("Cerca un sito"))
def web(b):
    c = Conf("kuriikwsfilterrc")
    G = "General"
    siti = {}
    for d in ("/usr/share/kf6/searchproviders", os.path.expanduser("~/.local/share/kf6/searchproviders")):
        for f in glob.glob(d + "/*.desktop"):
            e = leggi_desktop(f)
            i = os.path.basename(f)[:-8]
            if e.get("Hidden", "").lower() == "true":
                siti.pop(i, None)
            else:
                siti[i] = (e["nome"], [k for k in (e.get("Keys[it]") or e.get("Keys") or "").split(",") if k])

    def set_(k):
        def f(v):
            scrivi("kuriikwsfilterrc", G, k, v)
            from .base import segnale
            segnale("/", "org.kde.KUriFilterPlugin", "configure")
        return f
    pref = [x for x in c.leggi(G, "PreferredWebShortcuts", "").split(",") if x]
    if not b.cerca:
        b.sezione("", trad("Nella ricerca scrivi una sigla, i due punti e la parola: «wp:caffè» la cerca su Wikipedia."))
        b.interruttore("on", trad("Sigle di ricerca"), "", c.si(G, "EnableWebShortcuts", True), set_("EnableWebShortcuts"))
        principali = ["duckduckgo", "google", "bing", "ecosia", "qwant", "startpage", "brave", "wikipedia"]
        b.scelta("pred", trad("Motore di ricerca"), trad("Quando scrivi parole senza sigla"), c.leggi(G, "DefaultWebShortcut"),
                 [("", trad("Nessuno"))] + [(i, siti[i][0]) for i in principali if i in siti], set_("DefaultWebShortcut"))
    q = b.cerca.lower()
    el = [(i, v) for i, v in sorted(siti.items(), key=lambda x: x[1][0].lower()) if (q in v[0].lower() or q in v[1] if q else i in pref)]
    if el or q:
        b.sezione(trad("Risultati") if q else trad("Preferiti"), "" if el else trad("Nessun sito con questo nome."))
    for i, (n, k) in el[:40]:
        b.interruttore("s" + i, n, trad("Sigle: ") + ", ".join(x + ":" for x in k[:4]), i in pref,
                       lambda v, i=i: set_("PreferredWebShortcuts")(",".join(pref + [i] if v else [x for x in pref if x != i])), icona="")


# ------------------------------------------------------------------ correttore
@pagina("kcm_spellchecking", trad("Correttore"), trad("Controllo ortografico mentre scrivi"))
def correttore(b):
    c = Conf("KDE/Sonnet.conf")
    diz = sorted({os.path.basename(f)[:-4] for d in ("/usr/share/hunspell", "/usr/share/myspell", os.path.expanduser("~/.local/share/hunspell")) for f in glob.glob(d + "/*.dic")})
    from PySide6.QtCore import QLocale

    def nome(x):
        l = QLocale(x)
        t = l.nativeLanguageName()
        p = l.nativeTerritoryName()
        return (t[:1].upper() + t[1:] + (" (%s)" % p if p and "_" in x else "")) if t else x
    s = lambda k: lambda v: scrivi("KDE/Sonnet.conf", "General", k, v)  # noqa: E731
    b.sezione("", trad("Vale per le app di KDE. I browser e LibreOffice hanno il loro.") if diz else trad("Non c'è nessun dizionario. Nello Store cerca «hunspell-it»."))
    if diz:
        b.scelta("lin", trad("Lingua"), "", c.leggi("General", "defaultLanguage", CODICE.replace("-", "_")), [(x, nome(x)) for x in diz], s("defaultLanguage"), ignoto=nome(c.leggi("General", "defaultLanguage", CODICE.replace("-", "_"))) + trad(" · manca il dizionario"))
    b.interruttore("det", trad("Riconosci la lingua da solo"), "", c.si("General", "autodetectLanguage", True), s("autodetectLanguage"))
    b.interruttore("mentre", trad("Segna gli errori mentre scrivi"), "", c.si("General", "checkerEnabledByDefault"), s("checkerEnabledByDefault"))
    b.interruttore("mai", trad("Ignora le parole tutte maiuscole"), "", not c.si("General", "checkUppercase", True), lambda v: s("checkUppercase")(not v))
