"""Caratteri, puntatore, icone, suoni di sistema e notifiche."""
import glob
import os
import re
import shutil

from .app import app as _app
from .base import Conf, Errore, bus, fai, leggi_ini, pagina, scrivi, segnale, sh
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


# ------------------------------------------------------------------ caratteri
def leggi_font(testo, predefinito="Noto Sans,10"):
    """«Inter,10,-1,5,400,…» -> (famiglia, grandezza, resto)."""
    p = (testo or predefinito).split(",")
    try:
        return p[0], float(p[1]), p[2:]
    except (IndexError, ValueError):
        return p[0], 10.0, []


def scrivi_font(famiglia, grandezza, resto):
    # lo stile col nome («Medium») vale per la vecchia famiglia: cambiandola si toglie
    return ",".join([famiglia, "%g" % grandezza] + (resto or ["-1", "5", "400", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "1"]))


VOCI_FONT = [("General", "font"), ("General", "menuFont"), ("General", "toolBarFont"), ("General", "smallestReadableFont"), ("WM", "activeFont")]


def famiglie(soloFisse=False):
    a = ["fc-list", "--format", "%{family[0]}\n"] + ([":spacing=100"] if soloFisse else [":"])
    if soloFisse:
        a = ["fc-list", ":spacing=100", "--format", "%{family[0]}\n"]
    return sorted({f.replace("\\", "") for f in sh(*a).splitlines() if f and not f.startswith(".")}, key=str.lower)


def aggiorna_font():
    segnale("/KDEPlatformTheme", "org.kde.KDEPlatformTheme", "refreshFonts")


CARTELLA_FONT = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "fonts")
MIEI = trad("Aggiunti da te")
TESTO = os.path.expanduser("~/.local/share/mochaglass-accent/testo")


@pagina("kcm_fonts", trad("Caratteri"), trad("Carattere e grandezza dei testi"))
def caratteri(b):
    g = Conf("kdeglobals")
    fam, gr, resto = leggi_font(g.leggi("General", "font"))
    ffam, fgr, fresto = leggi_font(g.leggi("General", "fixed"), "Hack,10")
    tutte = famiglie()

    def tutti(nuova=None, delta=0):
        """Cambia insieme testo, menu, barre e titoli, tenendo le differenze di grandezza che c'erano."""
        for gruppo, chiave in VOCI_FONT:
            f, d, r = leggi_font(g.leggi(gruppo, chiave), "%s,%g" % (fam, gr if chiave != "smallestReadableFont" else 8))
            r = r if nuova is None or not r or not re.search("[A-Za-z]", r[-1]) else r[:-1]
            scrivi("kdeglobals", gruppo, chiave, scrivi_font(nuova or f, max(8, d + delta), r))
        try:                                     # i widget del desktop la leggono da qui, senza aspettare il prossimo accesso
            with open(TESTO, "w") as fh:
                fh.write("%g" % max(8, gr + delta))
        except OSError:
            pass
        aggiorna_font()
        return trad("Fatto. Le app già aperte lo prendono quando le riapri.")
    b.sezione(trad("Testi"), trad("Vale per finestre, menu e app. Gli strumenti di Mocha OS restano in Inter, ma seguono la grandezza quando li riapri. I widget la seguono subito."))
    b.scelta("fam", trad("Carattere"), "", fam, [(f, f) for f in tutte], lambda v: tutti(nuova=v), campione=True)
    b.cursore("gr", trad("Grandezza"), "", gr, 8, 18, 1, lambda v: tutti(delta=v - gr), unita=" pt")
    b.scelta("fis", trad("Carattere per il codice"), trad("Terminale ed editor: tutte le lettere larghe uguali"), ffam, [(f, f) for f in famiglie(True)],
             lambda v: (scrivi("kdeglobals", "General", "fixed", scrivi_font(v, fgr, [x for x in fresto if not re.search("[A-Za-z]", x)])), aggiorna_font()) and None, campione=True)
    if (fam, gr) != ("Inter", 10.0):
        def torna(_):
            tutti(nuova="Inter", delta=10 - gr)
            return trad("Tornato a Inter 10.")
        b.voce("pred", trad("Torna a quello di Mocha OS"), trad("Inter, grandezza 10"), "edit-undo-symbolic", [("vai", trad("Ripristina"), torna)])

    def installa(_):
        f = sh("kdialog", "--title", trad("Scegli i caratteri"), "--multiple", "--separate-output", "--getopenfilename", os.path.expanduser("~"), trad("Caratteri (*.ttf *.otf *.ttc *.woff2)"), timeout=600)
        el = [x for x in f.splitlines() if x]
        if not el:
            return None
        d = os.path.join(CARTELLA_FONT, MIEI)
        os.makedirs(d, exist_ok=True)
        buoni = 0
        for x in el:
            if not sh("fc-scan", "--format", "%{family}", x):
                continue
            shutil.copy(x, d)
            buoni += 1
        sh("fc-cache", timeout=60)
        if not buoni:
            raise Errore(trad("Quel file non è un carattere, oppure è rovinato."))
        return trad("Carattere aggiunto.") if buoni == 1 else trad("%d caratteri aggiunti.") % buoni
    b.sezione(trad("Caratteri aggiunti da te"))
    b.voce("agg", trad("Aggiungi un carattere"), trad("File .ttf o .otf"), "list-add-symbolic", [("vai", trad("Scegli i file…"), installa)])
    for f in sorted(glob.glob(os.path.join(CARTELLA_FONT, MIEI, "*"))):
        n = sh("fc-scan", "--format", "%{fullname[0]}\n", f).split("\n")[0] or os.path.basename(f)

        def via(_, f=f, n=n):
            fai("gio", "trash", f, errore=trad("Non riesco a toglierlo"))
            sh("fc-cache", timeout=60)
            return trad("«%s» è nel cestino.") % n
        b.voce("f" + os.path.basename(f), n, "", "preferences-desktop-font-symbolic", [("via", trad("Togli"), via, {"pericolo": True, "conferma": True})])


# ------------------------------------------------------------------ puntatore
@pagina("kcm_cursortheme", trad("Puntatore"), trad("Forma e grandezza"))
def puntatore(b):
    c = Conf("kcminputrc")
    temi = {}
    for d in ("/usr/share/icons", os.path.expanduser("~/.icons"), os.path.join(os.path.dirname(CARTELLA_FONT), "icons")):
        for p in glob.glob(d + "/*/cursors") + glob.glob(d + "/*/cursors_scalable"):
            r = os.path.dirname(p)
            try:
                t = leggi_ini(open(r + "/index.theme", encoding="utf-8", errors="replace").read()).get(("Icon Theme",), {})
            except OSError:
                t = {}
            if t.get("Hidden", "").lower() != "true":
                temi[os.path.basename(r)] = "Mocha OS" if os.path.basename(r) == "MochaAccent-cursors" else t.get("Name") or os.path.basename(r)
    ora, gr = c.leggi("Mouse", "cursorTheme", "breeze_cursors"), c.intero("Mouse", "cursorSize", 24)

    def applica(tema, px):
        scrivi("kcminputrc", "Mouse", "cursorTheme", tema)
        scrivi("kcminputrc", "Mouse", "cursorSize", int(px))
        segnale_ = __import__("gi.repository", fromlist=["GLib"]).GLib.Variant("(ii)", (5, 0))
        from gi.repository import Gio, GLib
        try:
            k = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            k.emit_signal(None, "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", segnale_)
            k.flush_sync(None)
        except GLib.Error:
            pass
        bus("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
        return trad("Fatto. Alcune app lo prendono quando le riapri.")
    b.sezione("", trad("«Mocha OS» segue il colore d'accento."))
    b.scelta("tema", trad("Forma"), "", ora, sorted(temi.items(), key=lambda x: (x[0] != "MochaAccent-cursors", x[1].lower())), lambda v: applica(v, gr))
    b.scelta("gr", trad("Grandezza"), "", gr, [(24, trad("Normale")), (32, trad("Grande")), (48, trad("Molto grande")), (64, trad("Enorme"))], lambda v: applica(ora, v))

    def scuoti(v):
        scrivi("kwinrc", "Plugins", "shakecursorEnabled", bool(v))
        bus("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "loadEffect" if v else "unloadEffect", "s", ("shakecursor",))
    b.interruttore("scu", trad("Scuoti per trovarlo"), trad("Muovi in fretta il mouse e il puntatore si ingrandisce"), Conf("kwinrc").si("Plugins", "shakecursorEnabled", True), scuoti)


# ------------------------------------------------------------------ suoni
@pagina("kcm_soundtheme", trad("Suoni di sistema"), trad("Avvisi, notifiche e avvio"))
def suoni(b):
    g = Conf("kdeglobals")
    temi = {}
    for d in ("/usr/share/sounds", os.path.join(os.path.dirname(CARTELLA_FONT), "sounds")):
        for f in glob.glob(d + "/*/index.theme"):
            t = leggi_ini(open(f, encoding="utf-8", errors="replace").read()).get(("Sound Theme",), {})
            if t.get("Hidden", "").lower() != "true":
                temi[os.path.basename(os.path.dirname(f))] = (t.get("Name") or os.path.basename(os.path.dirname(f)), os.path.dirname(f))
    ora = g.leggi("Sounds", "Theme", "ocean")

    def ascolta(_):
        base = temi.get(ora, ("", ""))[1]
        for n in ("message-new-instant", "bell", "complete-download", "dialog-information"):
            for f in glob.glob(base + "/**/" + n + ".*", recursive=True):
                sh("pw-play", f, timeout=10)
                return None
        raise Errore(trad("Questo tema non ha un suono di prova."))
    b.sezione()
    b.interruttore("on", trad("Suoni di sistema"), trad("Avvisi, notifiche e altri eventi"), g.si("Sounds", "Enable", True), lambda v: scrivi("kdeglobals", "Sounds", "Enable", bool(v)))
    b.scelta("tema", trad("Suoni"), "", ora, sorted(((k, v[0]) for k, v in temi.items()), key=lambda x: x[1].lower()), lambda v: scrivi("kdeglobals", "Sounds", "Theme", v))
    b.voce("prova", trad("Ascolta"), trad("Il suono di una notifica"), "media-playback-start-symbolic", [("vai", trad("Ascolta"), ascolta)])


# ------------------------------------------------------------------ notifiche
def isola_accesa():
    import json
    try:
        return json.load(open(os.path.expanduser("~/.config/mochaglass/isola.json"))).get("notifiche", True)
    except (OSError, ValueError):
        return True


@pagina("kcm_notifications", trad("Notifiche"), trad("Cosa può avvisarti e come"), cerca=trad("Cerca un'app"))
def notifiche(b):
    c = Conf("plasmanotifyrc")
    F = "plasmanotifyrc"
    isola = isola_accesa()
    q = b.cerca.lower()
    if not q:
        b.sezione(trad("Non disturbare"), trad("Si accende da solo quando un avviso darebbe fastidio."))
        for i, k, t, p in (("dup", "WhenScreensMirrored", trad("Mentre duplichi lo schermo"), True), ("con", "WhenScreenSharing", trad("Mentre condividi lo schermo"), True), ("pie", "WhenFullscreen", trad("Con un video o un gioco a tutto schermo"), False)):
            b.interruttore(i, t, "", c.si("DoNotDisturb", k, p), lambda v, k=k: scrivi(F, "DoNotDisturb", k, bool(v)))
        b.interruttore("crit", trad("Lascia passare quelle urgenti"), trad("Per esempio la batteria quasi scarica"), c.si("Notifications", "CriticalInDndMode", True), lambda v: scrivi(F, "Notifications", "CriticalInDndMode", bool(v)))
        b.sezione(trad("Come si vedono"), trad("Gli avvisi compaiono in Mocha Island.") if isola else "")
        if not isola:
            b.scelta("pos", trad("Dove"), "", c.leggi("Notifications", "PopupPosition", "CloseToWidget"),
                     [("CloseToWidget", trad("Vicino all'orologio")), ("TopLeft", trad("In alto a sinistra")), ("TopCenter", trad("In alto al centro")), ("TopRight", trad("In alto a destra")),
                      ("BottomLeft", trad("In basso a sinistra")), ("BottomCenter", trad("In basso al centro")), ("BottomRight", trad("In basso a destra"))], lambda v: scrivi(F, "Notifications", "PopupPosition", v))
            b.scelta("tem", trad("Per quanto tempo"), "", c.leggi("Notifications", "PopupTimeout", "5000"), [("3000", "3 secondi"), ("5000", "5 secondi"), ("8000", "8 secondi"), ("15000", "15 secondi")],
                     lambda v: scrivi(F, "Notifications", "PopupTimeout", int(v)))
        b.interruttore("num", trad("Numero sulle icone"), trad("Quanti messaggi ci sono da leggere"), c.si("Badges", "InTaskManager", True), lambda v: scrivi(F, "Badges", "InTaskManager", bool(v)))
        b.interruttore("bas", trad("Tieni in cronologia anche quelle poco importanti"), "", c.si("Notifications", "LowPriorityHistory"), lambda v: scrivi(F, "Notifications", "LowPriorityHistory", bool(v)))
    tutte = _app()
    viste = {g[1]: v for s in c.strati for g, v in s.items() if len(g) == 2 and g[0] == "Applications"}
    el = {}
    for i in viste:
        e = tutte.get(i + ".desktop")
        if e:
            el[i] = (e["nome"], e.get("Icon", ""))
    for i, e in tutte.items():
        if e.get("X-GNOME-UsesNotifications", "").lower() == "true":
            el.setdefault(i[:-8], (e["nome"], e.get("Icon", "")))
    b.sezione(trad("App"), "" if el else trad("Le app compaiono qui dopo il primo avviso."))
    for i, (n, ic) in sorted(el.items(), key=lambda x: x[1][0].lower()):
        if q and q not in n.lower():
            continue
        G = ("Applications", i)

        def det(d, i=i, G=G):
            if not isola:            # con l'isola i popup di Plasma li spegne lei: qui sarebbero un comando finto
                d.interruttore("pop", trad("Mostra il riquadro"), "", c.si(G, "ShowPopups", True), lambda v: scrivi(F, G, "ShowPopups", bool(v)))
            d.interruttore("dnd", trad("Anche in «Non disturbare»"), "", c.si(G, "ShowPopupsInDndMode"), lambda v: scrivi(F, G, "ShowPopupsInDndMode", bool(v)))
            d.interruttore("sto", trad("Tieni in cronologia"), "", c.si(G, "ShowInHistory", True), lambda v: scrivi(F, G, "ShowInHistory", bool(v)))
            d.interruttore("num", trad("Numero sull'icona"), "", c.si(G, "ShowBadges", True), lambda v: scrivi(F, G, "ShowBadges", bool(v)))
        b.voce("a" + i, n, "", ic or "preferences-desktop-notification-symbolic", (), det)
