"""Finestre, bordi, Alt+Tab, desktop virtuali, animazioni ed effetti (kwinrc e kdeglobals)."""
import glob
import json
import os

from .base import Conf, bus, kwin, pagina, proprieta, scrivi


def _w(gruppo, chiave):
    def f(v):
        scrivi("kwinrc", gruppo, chiave, v)
        kwin()
    return f


@pagina("kcm_kwinoptions", "Comportamento finestre", "Clic, posizione e spostamento")
def comportamento(b):
    c = Conf("kwinrc")
    b.sezione("Quale finestra è attiva")
    b.scelta("foc", "Una finestra si attiva", "", c.leggi("Windows", "FocusPolicy", "ClickToFocus"),
             [("ClickToFocus", "Con un clic"), ("FocusFollowsMouse", "Quando ci passo sopra")], _w("Windows", "FocusPolicy"),
             ignoto="Solo sotto il puntatore")
    b.interruttore("alz", "Il clic la porta davanti", "", c.si("Windows", "ClickRaise", True), _w("Windows", "ClickRaise"))
    b.scelta("rub", "Le app possono mettersi davanti da sole", "", c.leggi("Windows", "FocusStealingPreventionLevel", "1"),
             [("0", "Sempre"), ("1", "Quasi sempre"), ("2", "A volte"), ("3", "Quasi mai"), ("4", "Mai")],
             lambda v: _w("Windows", "FocusStealingPreventionLevel")(int(v)))
    b.sezione("Dove si aprono")
    b.scelta("pos", "Posizione delle finestre nuove", "", c.leggi("Windows", "Placement", "Centered"),
             [("Centered", "Al centro"), ("Smart", "Dove c'è posto"), ("UnderMouse", "Sotto il puntatore"), ("ZeroCornered", "In alto a sinistra"),
              ("Maximizing", "A tutto schermo"), ("Random", "A caso")], _w("Windows", "Placement"))
    b.sezione("Barra del titolo")
    b.scelta("dop", "Doppio clic", "", c.leggi("Windows", "TitlebarDoubleClickCommand", "Maximize"),
             [("Maximize", "Ingrandisce"), ("Minimize", "Riduce a icona"), ("Maximize (vertical only)", "Ingrandisce in altezza"),
              ("Lower", "Manda dietro"), ("Nothing", "Niente")], _w("Windows", "TitlebarDoubleClickCommand"))
    b.scelta("rot", "Rotella sulla barra", "", c.leggi("MouseBindings", "CommandTitlebarWheel", "Nothing"),
             [("Nothing", "Niente"), ("Raise/Lower", "Porta davanti o dietro"), ("Maximize/Restore", "Ingrandisce o ripristina"),
              ("Change Opacity", "Cambia la trasparenza"), ("Previous/Next Desktop", "Cambia desktop")], _w("MouseBindings", "CommandTitlebarWheel"))
    b.sezione("Spostamento")
    b.scelta("tas", "Tasto per spostare una finestra da qualsiasi punto", "Tieni premuto e trascina", c.leggi("MouseBindings", "CommandAllKey", "Meta"),
             [("Meta", "Windows"), ("Alt", "Alt")], _w("MouseBindings", "CommandAllKey"))
    b.interruttore("mas", "Trascina in alto per ingrandire", "", c.si("Windows", "ElectricBorderMaximize", True), _w("Windows", "ElectricBorderMaximize"))
    b.interruttore("til", "Trascina di lato per occupare metà schermo", "", c.si("Windows", "ElectricBorderTiling", True), _w("Windows", "ElectricBorderTiling"))
    b.cursore("cal", "Calamita dei bordi", "Da quanto lontano le finestre si agganciano al bordo dello schermo", c.intero("Windows", "BorderSnapZone", 10), 0, 60, 5,
              lambda v: _w("Windows", "BorderSnapZone")(int(v)), unita=" px")
    b.cursore("cal2", "Calamita fra finestre", "", c.intero("Windows", "WindowSnapZone", 10), 0, 60, 5, lambda v: _w("Windows", "WindowSnapZone")(int(v)), unita=" px")


@pagina("kcm_kwin_virtualdesktops", "Desktop virtuali", "Più scrivanie, una alla volta")
def desktop(b):
    D = ("org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager")
    p = proprieta(*D)
    c = Conf("kwinrc")
    ds = sorted(p.get("desktops", []), key=lambda x: x[0])
    b.sezione("Le tue scrivanie", "Si passa dall'una all'altra con Windows + Ctrl + freccia.")
    for n, ident, nome in ds:
        b.testo("nome" + ident, "Scrivania %d" % (n + 1), "In uso ora" if ident == p.get("current") else "", nome,
                lambda v, i=ident: bus(*D, "setDesktopName", "ss", (i, v.strip() or "Scrivania"), risposta=True), bottone="Rinomina",
                azioni=[{"id": "via" + ident, "testo": "Togli"}] if len(ds) > 1 else [])
        b.az["via" + ident] = lambda _, i=ident: bus(*D, "removeDesktop", "s", (i,), risposta=True)
    if len(ds) < 20:
        b.voce("agg", "Aggiungi una scrivania", "Le finestre della scrivania che togli passano a quella accanto", "list-add-symbolic",
               [("vai", "Aggiungi", lambda _: bus(*D, "createDesktop", "us", (len(ds), "Scrivania %d" % (len(ds) + 1)), risposta=True))])
    b.sezione("Passaggio")
    b.interruttore("gira", "Dall'ultima si torna alla prima", "", c.si("Windows", "RollOverDesktops"), _w("Windows", "RollOverDesktops"))
    b.interruttore("scr", "Ogni schermo per conto suo", "Cambi scrivania solo sullo schermo in uso", c.si("Windows", "PerOutputVirtualDesktops"), _w("Windows", "PerOutputVirtualDesktops"))


BORDI = [("TopLeft", 7, "Angolo in alto a sinistra"), ("Top", 0, "Bordo in alto"), ("TopRight", 1, "Angolo in alto a destra"), ("Right", 2, "Bordo destro"),
         ("BottomRight", 3, "Angolo in basso a destra"), ("Bottom", 4, "Bordo in basso"), ("BottomLeft", 5, "Angolo in basso a sinistra"), ("Left", 6, "Bordo sinistro")]
AZIONI = [("None", "Niente"), ("Overview", "Panoramica delle finestre"), ("ShowDesktop", "Mostra la scrivania"), ("LockScreen", "Blocca lo schermo"),
          ("ApplicationLauncher", "Apre il menu")]


def bordo_attuale(c, nome, numero):
    """Le azioni semplici stanno in [ElectricBorders]; la panoramica in un elenco di numeri dell'effetto."""
    v = c.leggi("Effect-overview", "BorderActivate", "7")
    if str(numero) in [x.strip() for x in v.split(",")] and c.si("Plugins", "overviewEnabled", True):
        return "Overview"
    return c.leggi("ElectricBorders", nome, "None")


@pagina("kcm_kwinscreenedges", "Bordi dello schermo", "Cosa succede portando il puntatore in un angolo")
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
    b.sezione("Angoli e bordi", "Porta il puntatore fino in fondo e premi un istante contro il bordo.")
    for nome, numero, testo in BORDI:
        b.scelta("b" + nome, testo, "", bordo_attuale(c, nome, numero), AZIONI, cambia(nome, numero))
    b.sezione("Quanto sono sensibili")
    b.cursore("rit", "Attesa prima di attivarsi", "", c.intero("Windows", "ElectricBorderDelay", 75), 0, 500, 25, lambda v: _w("Windows", "ElectricBorderDelay")(int(v)), unita=" ms")
    b.interruttore("pie", "Attivi anche a tutto schermo", "Nei giochi di solito danno fastidio", c.si("ScreenEdges", "RemainActiveOnFullscreen"), _w("ScreenEdges", "RemainActiveOnFullscreen"))
    b.sezione("Fra uno schermo e l'altro")
    b.cursore("bar", "Resistenza al passaggio", "Quanto devi spingere per passare con il puntatore all'altro schermo", c.intero("EdgeBarrier", "EdgeBarrier", 100), 0, 300, 20,
              lambda v: _w("EdgeBarrier", "EdgeBarrier")(int(v)), unita=" px")
    b.interruttore("ang", "Ferma il puntatore negli angoli", "Più facile centrare la X e i menu con due schermi", c.si("EdgeBarrier", "CornerBarrier", True), _w("EdgeBarrier", "CornerBarrier"))


def _nome_json(f):
    try:
        k = json.load(open(f, encoding="utf-8")).get("KPlugin", {})
        return k.get("Name[it]") or k.get("Name") or "", k.get("Description[it]") or k.get("Description") or ""
    except (OSError, ValueError):
        return "", ""


@pagina("kcm_kwintabbox", "Alt + Tab", "Come si passa da una finestra all'altra")
def alttab(b):
    c = Conf("kwinrc")
    n = lambda chiave: lambda v: _w("TabBox", chiave)(int(v))  # noqa: E731
    aspetti = []
    for d in (os.path.expanduser("~/.local/share/kwin/tabbox"), "/usr/share/kwin/tabbox"):
        for m in sorted(glob.glob(d + "/*/metadata.json")):
            ident = os.path.basename(os.path.dirname(m))
            aspetti.append((ident, "Mocha OS" if ident == "mochaglass" else _nome_json(m)[0] or ident))
    b.sezione("Aspetto")
    b.scelta("asp", "Elenco delle finestre", "Tieni premuto Alt e batti Tab per vederlo", c.leggi("TabBox", "LayoutName", "thumbnail_grid"), aspetti, _w("TabBox", "LayoutName"))
    b.interruttore("evi", "Mostra la finestra scelta", "Le altre diventano trasparenti finché tieni Alt", c.si("TabBox", "HighlightWindows", True), _w("TabBox", "HighlightWindows"))
    b.sezione("Quali finestre")
    b.scelta("ord", "Ordine", "", c.leggi("TabBox", "SwitchingMode", "0"), [("0", "Prima le più usate di recente"), ("1", "Come sono impilate")], n("SwitchingMode"))
    b.scelta("app", "Di ogni app", "", c.leggi("TabBox", "ApplicationsMode", "0"), [("0", "Tutte le finestre"), ("1", "Una sola")], n("ApplicationsMode"), ignoto="Solo l'app in uso")
    b.scelta("des", "Scrivanie", "", c.leggi("TabBox", "DesktopMode", "1"), [("1", "Solo quella in uso"), ("0", "Tutte")], n("DesktopMode"), ignoto="Solo le altre")
    b.scelta("sch", "Schermi", "", c.leggi("TabBox", "MultiScreenMode", "0"), [("0", "Tutti"), ("1", "Solo quello in uso")], n("MultiScreenMode"), ignoto="Solo gli altri")
    b.scelta("min", "Finestre ridotte a icona", "", c.leggi("TabBox", "MinimizedMode", "0"), [("0", "Comprese"), ("1", "Escluse")], n("MinimizedMode"), ignoto="Solo quelle")
    b.interruttore("scr", "Anche «Mostra la scrivania»", "", c.leggi("TabBox", "ShowDesktopMode", "0") == "1", lambda v: _w("TabBox", "ShowDesktopMode")(1 if v else 0))


@pagina("kcm_workspace", "Clic e suggerimenti", "Come si aprono file e cartelle")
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
    b.sezione("File e cartelle")
    b.scelta("clic", "Si aprono con", "", "1" if g.si("KDE", "SingleClick") else "2", [("2", "Doppio clic"), ("1", "Un clic")], lambda v: kde("SingleClick")(v == "1"))
    b.cursore("dop", "Tempo del doppio clic", "Più lungo, più comodo", g.intero("KDE", "DoubleClickInterval", 400), 200, 1000, 50, lambda v: kde("DoubleClickInterval")(int(v)), unita=" ms")
    b.scelta("tra", "Trascinando un file in un'altra cartella", "", g.leggi("KDE", "DndBehavior", "AlwaysAsk"),
             [("AlwaysAsk", "Chiede cosa fare"), ("MoveIfSameDevice", "Lo sposta, se il disco è lo stesso")], kde("DndBehavior"))
    b.sezione("Scorrimento")
    b.interruttore("mor", "Scorrimento morbido", "", g.si("KDE", "SmoothScroll", True), kde("SmoothScroll"))
    b.scelta("bar", "Clic nella barra di scorrimento", "", "1" if g.si("KDE", "ScrollbarLeftClickNavigatesByPage") else "0",
             [("0", "Va in quel punto"), ("1", "Avanza di una pagina")], lambda v: kde("ScrollbarLeftClickNavigatesByPage")(v == "1"))
    b.sezione("Altro")
    b.interruttore("cen", "Incolla con il clic centrale", "Il testo selezionato si incolla premendo la rotella", w.si("Wayland", "EnablePrimarySelection", True), _w("Wayland", "EnablePrimarySelection"))
    b.interruttore("sug", "Suggerimenti al passaggio", "Su pannelli e icone della barra", p.numero("PlasmaToolTips", "Delay", 0.7) > 0,
                   lambda v: scrivi("plasmarc", "PlasmaToolTips", "Delay", 0.7 if v else -1))
    b.scelta("tab", "Modalità tablet", "Pulsanti più grandi per il tocco", w.leggi("Input", "TabletMode", "auto"), [("auto", "Quando serve"), ("on", "Sempre"), ("off", "Mai")], _w("Input", "TabletMode"))


@pagina("kcm_animations", "Velocità animazioni", "Più rapide o più lente", completa=False)
def animazioni(b):
    v = Conf("kdeglobals").numero("KDE", "AnimationDurationFactor", 1)

    def metti(x):
        scrivi("kdeglobals", "KDE", "AnimationDurationFactor", float(x))
        kwin()
    passi = [("0", "Spente"), ("0.5", "Molto rapide"), ("0.75", "Rapide"), ("1", "Normali di KDE"), ("1.25", "Mocha OS"), ("1.75", "Lente"), ("2.5", "Molto lente")]
    b.sezione("", "Vale per finestre, menu e strumenti di Mocha OS. Le finestre già aperte la prendono quando le riapri.")
    b.scelta("vel", "Animazioni", "", "%g" % v, passi, metti)


NASCOSTI = {"mochaglass-finestre", "mochahover", "blur", "contrast", "screenedge", "startupfeedback", "outputlocator", "kscreen", "blendchanges", "colorpicker",
            "tileseditor", "systembell", "showcompositing", "showpaint", "login", "logout", "sessionquit", "fullscreen", "maximize", "dialogparent", "windowaperture",
            "fadingpopups", "slidingpopups", "slidingnotifications", "highlightwindow", "frozenapp", "screentransform", "colorblindnesscorrection", "invert", "zoom",
            "magnifier", "dwellclicker", "shakecursor", "scale", "glide", "fade"}
# si sostituiscono a vicenda: accenderne uno spegne gli altri
GRUPPI = [("minimizza", ("magiclamp", "squash")), ("desktop", ("slide", "fadedesktop"))]


@pagina("kcm_kwin_effects", "Effetti", "Animazioni ed effetti delle finestre")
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
    b.sezione("Effetti di KDE", "Le aperture delle finestre e la sfocatura di Mocha OS non sono in elenco: restano sempre accese.")
    righe = sorted(((_nome_json(f), e) for e, f in tutti.items() if e not in NASCOSTI), key=lambda x: x[0][0].lower())
    for (nome, desc), e in righe:
        b.interruttore("e" + e, nome or e, desc, acceso(e), cambia(e))


@pagina("kcm_kwinxwayland", "App meno recenti", "Compatibilità con i programmi scritti per X11")
def xwayland(b):
    c = Conf("kwinrc")
    b.sezione("", "Alcune app più vecchie usano X11. Qui decidi quali tasti possono leggere mentre lavori in un'altra finestra: serve per le scorciatoie di Discord e simili, ma dà loro più libertà.")
    b.scelta("tas", "Possono leggere", "", c.leggi("Xwayland", "XwaylandEavesdrops", "Combinations"),
             [("None", "Niente"), ("Modifiers", "Solo Ctrl, Alt, Maiusc e Windows"), ("Combinations", "Le combinazioni di tasti"), ("All", "Tutti i tasti")], _w("Xwayland", "XwaylandEavesdrops"))
    b.interruttore("mou", "Anche i pulsanti del mouse", "", c.si("Xwayland", "XwaylandEavesdropsMouse"), _w("Xwayland", "XwaylandEavesdropsMouse"))
