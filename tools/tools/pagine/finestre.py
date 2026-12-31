"""Finestre, bordi, Alt+Tab, desktop virtuali, animazioni ed effetti (kwinrc e kdeglobals)."""
import glob
import json
import os

from .base import Conf, bus, kwin, pagina, proprieta, scrivi
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


def _w(gruppo, chiave):
    def f(v):
        scrivi("kwinrc", gruppo, chiave, v)
        kwin()
    return f


@pagina("kcm_kwinoptions", trad("Comportamento finestre"), trad("Clic, posizione e spostamento"))
def comportamento(b):
    c = Conf("kwinrc")
    b.sezione(trad("Quale finestra è attiva"))
    b.scelta("foc", trad("Una finestra si attiva"), "", c.leggi("Windows", "FocusPolicy", "ClickToFocus"),
             [("ClickToFocus", trad("Con un clic")), ("FocusFollowsMouse", trad("Quando ci passo sopra"))], _w("Windows", "FocusPolicy"),
             ignoto=trad("Solo sotto il puntatore"))
    b.interruttore("alz", trad("Il clic la porta davanti"), "", c.si("Windows", "ClickRaise", True), _w("Windows", "ClickRaise"))
    b.scelta("rub", trad("Le app possono mettersi davanti da sole"), "", c.leggi("Windows", "FocusStealingPreventionLevel", "1"),
             [("0", trad("Sempre")), ("1", trad("Quasi sempre")), ("2", trad("A volte")), ("3", trad("Quasi mai")), ("4", trad("Mai"))],
             lambda v: _w("Windows", "FocusStealingPreventionLevel")(int(v)))
    b.sezione(trad("Dove si aprono"))
    b.scelta("pos", trad("Posizione delle finestre nuove"), "", c.leggi("Windows", "Placement", "Centered"),
             [("Centered", trad("Al centro")), ("Smart", trad("Dove c'è posto")), ("UnderMouse", trad("Sotto il puntatore")), ("ZeroCornered", trad("In alto a sinistra")),
              ("Maximizing", trad("A tutto schermo")), ("Random", trad("A caso"))], _w("Windows", "Placement"))
    b.sezione(trad("Barra del titolo"))
    b.scelta("dop", trad("Doppio clic"), "", c.leggi("Windows", "TitlebarDoubleClickCommand", "Maximize"),
             [("Maximize", trad("Ingrandisce")), ("Minimize", trad("Riduce a icona")), ("Maximize (vertical only)", trad("Ingrandisce in altezza")),
              ("Lower", trad("Manda dietro")), ("Nothing", trad("Niente"))], _w("Windows", "TitlebarDoubleClickCommand"))
    b.scelta("rot", trad("Rotella sulla barra"), "", c.leggi("MouseBindings", "CommandTitlebarWheel", "Nothing"),
             [("Nothing", trad("Niente")), ("Raise/Lower", trad("Porta davanti o dietro")), ("Maximize/Restore", trad("Ingrandisce o ripristina")),
              ("Change Opacity", trad("Cambia la trasparenza")), ("Previous/Next Desktop", trad("Cambia desktop"))], _w("MouseBindings", "CommandTitlebarWheel"))
    b.sezione(trad("Spostamento"))
    b.scelta("tas", trad("Tasto per spostare una finestra da qualsiasi punto"), trad("Tieni premuto e trascina"), c.leggi("MouseBindings", "CommandAllKey", "Meta"),
             [("Meta", "Windows"), ("Alt", "Alt")], _w("MouseBindings", "CommandAllKey"))
    b.interruttore("mas", trad("Trascina in alto per ingrandire"), "", c.si("Windows", "ElectricBorderMaximize", True), _w("Windows", "ElectricBorderMaximize"))
    b.interruttore("til", trad("Trascina di lato per occupare metà schermo"), "", c.si("Windows", "ElectricBorderTiling", True), _w("Windows", "ElectricBorderTiling"))
    b.cursore("cal", trad("Calamita dei bordi"), trad("Da quanto lontano le finestre si agganciano al bordo dello schermo"), c.intero("Windows", "BorderSnapZone", 10), 0, 60, 5,
              lambda v: _w("Windows", "BorderSnapZone")(int(v)), unita=" px")
    b.cursore("cal2", trad("Calamita fra finestre"), "", c.intero("Windows", "WindowSnapZone", 10), 0, 60, 5, lambda v: _w("Windows", "WindowSnapZone")(int(v)), unita=" px")


@pagina("kcm_kwin_virtualdesktops", trad("Desktop virtuali"), trad("Più scrivanie, una alla volta"))
def desktop(b):
    D = ("org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager")
    p = proprieta(*D)
    c = Conf("kwinrc")
    ds = sorted(p.get("desktops", []), key=lambda x: x[0])
    b.sezione(trad("Le tue scrivanie"), trad("Si passa dall'una all'altra con Windows + Ctrl + freccia."))
    for n, ident, nome in ds:
        b.testo("nome" + ident, trad("Scrivania %d") % (n + 1), trad("In uso ora") if ident == p.get("current") else "", nome,
                lambda v, i=ident: bus(*D, "setDesktopName", "ss", (i, v.strip() or trad("Scrivania")), risposta=True), bottone=trad("Rinomina"),
                azioni=[{"id": "via" + ident, "testo": trad("Togli")}] if len(ds) > 1 else [])
        b.az["via" + ident] = lambda _, i=ident: bus(*D, "removeDesktop", "s", (i,), risposta=True)
    if len(ds) < 20:
        b.voce("agg", trad("Aggiungi una scrivania"), trad("Le finestre della scrivania che togli passano a quella accanto"), "list-add-symbolic",
               [("vai", trad("Aggiungi"), lambda _: bus(*D, "createDesktop", "us", (len(ds), trad("Scrivania %d") % (len(ds) + 1)), risposta=True))])
    b.sezione(trad("Passaggio"))
    b.interruttore("gira", trad("Dall'ultima si torna alla prima"), "", c.si("Windows", "RollOverDesktops"), _w("Windows", "RollOverDesktops"))
    b.interruttore("scr", trad("Ogni schermo per conto suo"), trad("Cambi scrivania solo sullo schermo in uso"), c.si("Windows", "PerOutputVirtualDesktops"), _w("Windows", "PerOutputVirtualDesktops"))


BORDI = [("TopLeft", 7, trad("Angolo in alto a sinistra")), ("Top", 0, trad("Bordo in alto")), ("TopRight", 1, trad("Angolo in alto a destra")), ("Right", 2, trad("Bordo destro")),
         ("BottomRight", 3, trad("Angolo in basso a destra")), ("Bottom", 4, trad("Bordo in basso")), ("BottomLeft", 5, trad("Angolo in basso a sinistra")), ("Left", 6, trad("Bordo sinistro"))]
AZIONI = [("None", trad("Niente")), ("Overview", trad("Panoramica delle finestre")), ("ShowDesktop", trad("Mostra la scrivania")), ("LockScreen", trad("Blocca lo schermo")),
          ("ApplicationLauncher", trad("Apre il menu"))]


def bordo_attuale(c, nome, numero):
    """Le azioni semplici stanno in [ElectricBorders]; la panoramica in un elenco di numeri dell'effetto."""
    v = c.leggi("Effect-overview", "BorderActivate", "7")
    if str(numero) in [x.strip() for x in v.split(",")] and c.si("Plugins", "overviewEnabled", True):
        return "Overview"
    return c.leggi("ElectricBorders", nome, "None")


@pagina("kcm_kwinscreenedges", trad("Bordi dello schermo"), trad("Cosa succede portando il puntatore in un angolo"))
def bordi(b):
    c = Conf("kwinrc")

    def cambia(nome, numero):
        def f(v):
            att = {x.strip() for x in Conf("kwinrc").leggi("Effect-overview", "BorderActivate", "7").split(",") if x.strip().isdigit()}
            att = (att | {str(numero)}) if v == "Overview" else (att - {str(numero)})
            # 9 vuol dire «nessun bordo»: un elenco vuoto tornerebbe al predefinito
            scrivi("kwinrc", "Effect-overview", "BorderActivate", ",".join(sorted(att - {"9"})) or "9")
            scrivi("kwinrc", "ElectricBorders", nome, "None" if v == "Overview" else v)
            kwin()
            bus("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "reconfigureEffect", "s", ("overview",))
        return f
    b.sezione(trad("Angoli e bordi"), trad("Porta il puntatore fino in fondo e premi un istante contro il bordo."))
    for nome, numero, testo in BORDI:
        b.scelta("b" + nome, testo, "", bordo_attuale(c, nome, numero), AZIONI, cambia(nome, numero))
    b.sezione(trad("Quanto sono sensibili"))
    b.cursore("rit", trad("Attesa prima di attivarsi"), "", c.intero("Windows", "ElectricBorderDelay", 75), 0, 500, 25, lambda v: _w("Windows", "ElectricBorderDelay")(int(v)), unita=" ms")
    b.interruttore("pie", trad("Attivi anche a tutto schermo"), trad("Nei giochi di solito danno fastidio"), c.si("ScreenEdges", "RemainActiveOnFullscreen"), _w("ScreenEdges", "RemainActiveOnFullscreen"))
    b.sezione(trad("Fra uno schermo e l'altro"))
    b.cursore("bar", trad("Resistenza al passaggio"), trad("Quanto devi spingere per passare con il puntatore all'altro schermo"), c.intero("EdgeBarrier", "EdgeBarrier", 100), 0, 300, 20,
              lambda v: _w("EdgeBarrier", "EdgeBarrier")(int(v)), unita=" px")
    b.interruttore("ang", trad("Ferma il puntatore negli angoli"), trad("Più facile centrare la X e i menu con due schermi"), c.si("EdgeBarrier", "CornerBarrier", True), _w("EdgeBarrier", "CornerBarrier"))


def _nome_json(f):
    try:
        k = json.load(open(f, encoding="utf-8")).get("KPlugin", {})
        return k.get("Name[it]") or k.get("Name") or "", k.get("Description[it]") or k.get("Description") or ""
    except (OSError, ValueError):
        return "", ""


@pagina("kcm_kwintabbox", "Alt + Tab", trad("Come si passa da una finestra all'altra"))
def alttab(b):
    c = Conf("kwinrc")
    n = lambda chiave: lambda v: _w("TabBox", chiave)(int(v))  # noqa: E731
    aspetti = []
    for d in (os.path.expanduser("~/.local/share/kwin/tabbox"), "/usr/share/kwin/tabbox"):
        for m in sorted(glob.glob(d + "/*/metadata.json")):
            ident = os.path.basename(os.path.dirname(m))
            aspetti.append((ident, "Mocha OS" if ident == "mochaglass" else _nome_json(m)[0] or ident))
    b.sezione(trad("Aspetto"))
    b.scelta("asp", trad("Elenco delle finestre"), trad("Tieni premuto Alt e batti Tab per vederlo"), c.leggi("TabBox", "LayoutName", "thumbnail_grid"), aspetti, _w("TabBox", "LayoutName"))
    b.interruttore("evi", trad("Mostra la finestra scelta"), trad("Le altre diventano trasparenti finché tieni Alt"), c.si("TabBox", "HighlightWindows", True), _w("TabBox", "HighlightWindows"))
    b.sezione(trad("Quali finestre"))
    b.scelta("ord", trad("Ordine"), "", c.leggi("TabBox", "SwitchingMode", "0"), [("0", trad("Prima le più usate di recente")), ("1", trad("Come sono impilate"))], n("SwitchingMode"))
    b.scelta("app", trad("Di ogni app"), "", c.leggi("TabBox", "ApplicationsMode", "0"), [("0", trad("Tutte le finestre")), ("1", trad("Una sola"))], n("ApplicationsMode"), ignoto=trad("Solo l'app in uso"))
    b.scelta("des", trad("Scrivanie"), "", c.leggi("TabBox", "DesktopMode", "1"), [("1", trad("Solo quella in uso")), ("0", trad("Tutte"))], n("DesktopMode"), ignoto=trad("Solo le altre"))
    b.scelta("sch", trad("Schermi"), "", c.leggi("TabBox", "MultiScreenMode", "0"), [("0", trad("Tutti")), ("1", trad("Solo quello in uso"))], n("MultiScreenMode"), ignoto=trad("Solo gli altri"))
    b.scelta("min", trad("Finestre ridotte a icona"), "", c.leggi("TabBox", "MinimizedMode", "0"), [("0", trad("Comprese")), ("1", trad("Escluse"))], n("MinimizedMode"), ignoto=trad("Solo quelle"))
    b.interruttore("scr", trad("Anche «Mostra la scrivania»"), "", c.leggi("TabBox", "ShowDesktopMode", "0") == "1", lambda v: _w("TabBox", "ShowDesktopMode")(1 if v else 0))


@pagina("kcm_workspace", trad("Clic e suggerimenti"), trad("Come si aprono file e cartelle"))
def generale(b):
    g, w, p = Conf("kdeglobals"), Conf("kwinrc"), Conf("plasmarc")

    def kde(chiave):
        def f(v):
            scrivi("kdeglobals", "KDE", chiave, v)
            from gi.repository import Gio, GLib
            try:        # KGlobalSettings: SettingsChanged, categoria mouse. Le app aperte cambiano subito
                c = Gio.bus_get_sync(Gio.BusType.SESSION, None)
                c.emit_signal(None, "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", GLib.Variant("(ii)", (3, 0)))
                c.flush_sync(None)
            except GLib.Error:
                pass
        return f
    b.sezione(trad("File e cartelle"))
    b.scelta("clic", trad("Si aprono con"), "", "1" if g.si("KDE", "SingleClick") else "2", [("2", trad("Doppio clic")), ("1", trad("Un clic"))], lambda v: kde("SingleClick")(v == "1"))
    b.cursore("dop", trad("Tempo del doppio clic"), trad("Più lungo, più comodo"), g.intero("KDE", "DoubleClickInterval", 400), 200, 1000, 50, lambda v: kde("DoubleClickInterval")(int(v)), unita=" ms")
    b.scelta("tra", trad("Trascinando un file in un'altra cartella"), "", g.leggi("KDE", "DndBehavior", "AlwaysAsk"),
             [("AlwaysAsk", trad("Chiede cosa fare")), ("MoveIfSameDevice", trad("Lo sposta, se il disco è lo stesso"))], kde("DndBehavior"))
    b.sezione(trad("Scorrimento"))
    b.interruttore("mor", trad("Scorrimento morbido"), "", g.si("KDE", "SmoothScroll", True), kde("SmoothScroll"))
    b.scelta("bar", trad("Clic nella barra di scorrimento"), "", "1" if g.si("KDE", "ScrollbarLeftClickNavigatesByPage") else "0",
             [("0", trad("Va in quel punto")), ("1", trad("Avanza di una pagina"))], lambda v: kde("ScrollbarLeftClickNavigatesByPage")(v == "1"))
    b.sezione(trad("Altro"))
    b.interruttore("cen", trad("Incolla con il clic centrale"), trad("Il testo selezionato si incolla premendo la rotella"), w.si("Wayland", "EnablePrimarySelection", True), _w("Wayland", "EnablePrimarySelection"))
    b.interruttore("sug", trad("Suggerimenti al passaggio"), trad("Su pannelli e icone della barra"), p.numero("PlasmaToolTips", "Delay", 0.7) > 0,
                   lambda v: scrivi("plasmarc", "PlasmaToolTips", "Delay", 0.7 if v else -1))
    b.scelta("tab", trad("Modalità tablet"), trad("Pulsanti più grandi per il tocco"), w.leggi("Input", "TabletMode", "auto"), [("auto", trad("Quando serve")), ("on", trad("Sempre")), ("off", trad("Mai"))], _w("Input", "TabletMode"))


@pagina("kcm_animations", trad("Velocità animazioni"), trad("Più rapide o più lente"), completa=False)
def animazioni(b):
    v = Conf("kdeglobals").numero("KDE", "AnimationDurationFactor", 1)

    def metti(x):
        scrivi("kdeglobals", "KDE", "AnimationDurationFactor", float(x))
        kwin()
    passi = [("0", trad("Spente")), ("0.5", trad("Molto rapide")), ("0.75", trad("Rapide")), ("1", trad("Normali di KDE")), ("1.25", "Mocha OS"), ("1.75", trad("Lente")), ("2.5", trad("Molto lente"))]
    b.sezione("", trad("Vale per finestre, menu e strumenti di Mocha OS. Le finestre già aperte la prendono quando le riapri."))
    b.scelta("vel", trad("Animazioni"), "", "%g" % v, passi, metti)


NASCOSTI = {"mochaglass-finestre", "mochahover", "blur", "contrast", "screenedge", "startupfeedback", "outputlocator", "kscreen", "blendchanges", "colorpicker",
            "tileseditor", "systembell", "showcompositing", "showpaint", "login", "logout", "sessionquit", "fullscreen", "maximize", "dialogparent", "windowaperture",
            "fadingpopups", "slidingpopups", "slidingnotifications", "highlightwindow", "frozenapp", "screentransform", "colorblindnesscorrection", "invert", "zoom",
            "magnifier", "dwellclicker", "shakecursor", "scale", "glide", "fade"}
# si sostituiscono a vicenda: accenderne uno spegne gli altri
GRUPPI = [("minimizza", ("magiclamp", "squash")), ("desktop", ("slide", "fadedesktop"))]


@pagina("kcm_kwin_effects", trad("Effetti"), trad("Animazioni ed effetti delle finestre"))
def effetti(b):
    c = Conf("kwinrc")
    tutti = {}
    for f in glob.glob("/usr/share/kwin/builtin-effects/*.json"):
        tutti[os.path.basename(f)[:-5]] = f
    for d in ("/usr/share/kwin/effects", os.path.expanduser("~/.local/share/kwin/effects")):
        for f in glob.glob(d + "/*/metadata.json"):
            tutti[os.path.basename(os.path.dirname(f))] = f
    caricati = proprieta("org.kde.KWin", "/Effects", "org.kde.kwin.Effects").get("loadedEffects", [])

    def acceso(e):
        return e in caricati if caricati else c.si("Plugins", e + "Enabled")

    def cambia(e):
        def f(v):
            lista = [(e, v)]
            for _, g in GRUPPI:
                if v and e in g:
                    lista += [(x, False) for x in g if x != e and x in tutti]
            for x, on in lista:
                scrivi("kwinrc", "Plugins", x + "Enabled", bool(on))
                bus("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "loadEffect" if on else "unloadEffect", "s", (x,))
        return f
    b.sezione(trad("Effetti di KDE"), trad("Le aperture delle finestre e la sfocatura di Mocha OS non sono in elenco: restano sempre accese."))
    righe = sorted(((_nome_json(f), e) for e, f in tutti.items() if e not in NASCOSTI), key=lambda x: x[0][0].lower())
    for (nome, desc), e in righe:
        b.interruttore("e" + e, nome or e, desc, acceso(e), cambia(e))


@pagina("kcm_kwinxwayland", trad("App meno recenti"), trad("Compatibilità con i programmi scritti per X11"))
def xwayland(b):
    c = Conf("kwinrc")
    b.sezione("", trad("Alcune app più vecchie usano X11. Qui decidi quali tasti possono leggere mentre lavori in un'altra finestra: serve per le scorciatoie di Discord e simili, ma dà loro più libertà."))
    b.scelta("tas", trad("Possono leggere"), "", c.leggi("Xwayland", "XwaylandEavesdrops", "Combinations"),
             [("None", trad("Niente")), ("Modifiers", trad("Solo Ctrl, Alt, Maiusc e Windows")), ("Combinations", trad("Le combinazioni di tasti")), ("All", trad("Tutti i tasti"))], _w("Xwayland", "XwaylandEavesdrops"))
    b.interruttore("mou", trad("Anche i pulsanti del mouse"), "", c.si("Xwayland", "XwaylandEavesdropsMouse"), _w("Xwayland", "XwaylandEavesdropsMouse"))
