#!/usr/bin/python3
"""Mocha OS: prepara la configurazione del primo avvio dentro il repository.

  predefiniti.py REPOSITORY

Scrive:
  predefiniti/.config/…            impostazioni iniziali (vanno in /etc/skel della ISO e nel pacchetto)
  plasma/look-and-feel/…/layouts   lo script che crea barra, dock, sfondo e widget su qualunque monitor

Dal PC di chi sviluppa si legge SOLO lo stile (colori della barra, forma di dock e menu), per elenco di
chiavi ammesse: niente preferenze, città, orari, app, percorsi o messaggi.
"""
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
QUI = os.path.dirname(os.path.abspath(__file__))
SFONDO = "Mocha OS - Curva di luce.jpg"
SFONDO_SISTEMA = "/usr/share/mochaos/payload/.local/share/mochaglass-sfondi/" + SFONDO
ACCENTO = "#f2b48c"      # uguale in mochaglass-accent/accento_serie.py
# le app della presentazione, nello stesso ordine
DOCK_APP = ["org.kde.dolphin", "org.mozilla.firefox", "mochaglass-store", "mochaglass-ai", "org.kde.elisa",
            "mochaglass-studio", "mochaglass-tv", "mochaglass-ponte", "systemsettings"]
DOCK_STILE = ["badgeColorMode", "badgeCustomColor", "clipIconBackgroundEnabled", "clipIconToShape", "cursorGlow",
              "disableButtonInactiveSvg", "disableButtonSvg", "groupingStrategy", "iconClipRadius", "iconOnly",
              "iconScaleFromEdge", "iconSizeOverride", "iconSizePx", "iconSpacing", "iconZoomDuration", "iconZoomFactor", "indicateAudioStreams",
              "indicatorAccentColor", "indicatorActiveLength", "indicatorActiveSize", "indicatorDesaturate",
              "indicatorDimInactive", "indicatorDominantColor", "indicatorEdgeOffset", "indicatorHoverLength",
              "indicatorHoverSize", "indicatorInactiveOpacity", "indicatorLength", "indicatorLocation", "indicatorMaxLimit",
              "indicatorRadius", "indicatorResize", "indicatorShowPlus", "indicatorSize", "indicatorStyle",
              "indicatorsAnimated", "indicatorsEnabled", "middleClickAction", "previewSize", "showBadges",
              "showLivePreview", "showToolTips", "smokeExplosionOnClose", "taskHoverEffect", "taskHoverEffectStyle",
              "taskSpacingSize", "unhideOnAttention"]
VASSOIO_NASCOSTI = ("org.kde.plasma.networkmanagement,org.kde.plasma.bluetooth,org.kde.plasma.volume,"
                    "org.kde.plasma.brightness,org.kde.kdeconnect,org.kde.plasma.clipboard,org.kde.merkuro.contact.applet")


def leggi(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def scrivi(p, testo):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(testo)


def applet(testo):
    """{plugin: [ {chiave: valore} di [Configuration][General] ]} da appletsrc."""
    gruppi, g = {}, None
    for r in testo.split("\n"):
        if r.startswith("["):
            g = gruppi.setdefault(r.strip(), {})
        elif g is not None and "=" in r:
            k, v = r.split("=", 1)
            g[k] = v
    out = {}
    for nome, val in gruppi.items():
        if re.fullmatch(r"\[Containments\]\[\d+\]\[Applets\]\[\d+\]", nome) and "plugin" in val:
            conf = gruppi.get(nome + "[Configuration][General]", {})
            pos = gruppi.get(nome.split("[Applets]")[0], {}).get("location")
            out.setdefault(val["plugin"], []).append((pos, conf))
    return out


def valore(v):
    """Testo di KConfig -> stringa vera (barre raddoppiate)."""
    return v.replace("\\\\", "\\").replace("\\s", " ")


def layout(a):
    def stile(plugin):
        c = a.get(plugin, [(None, {})])[0][1].get("studioStyle", "{}")
        json.loads(valore(c))                         # deve essere JSON valido
        return valore(c)
    barra = dock = None
    for pos, conf in a["luisbocanegra.panel.colorizer"]:
        g = json.loads(valore(conf["globalSettings"]))
        if pos == "4":
            dock = g
        else:
            barra = barra or g
    # il vetro cambia con l'ora e con lo sfondo di questo PC: nel pacchetto è sempre quello di giorno
    barra["panel"]["normal"]["backgroundColor"]["alpha"] = 0.44
    dock["panel"]["normal"]["backgroundColor"]["alpha"] = 0.32
    d = {k: v for k, v in a["io.github.daydve.fancytasksng"][0][1].items() if k in DOCK_STILE}
    d["unhideOnAttention"] = "false"      # un'app che chiede attenzione non tiene il dock sopra un'app ingrandita
    d["launchers"] = ",".join("applications:%s.desktop" % x for x in DOCK_APP)
    def pannello(colori):
        return {"globalSettings": json.dumps(colori), "hideWidget": True, "enableDBusService": False,
                "configurationOverrides": '{"overrides":{},"associations":[]}'}
    imp = {
        "luisbocanegra.panel.colorizer@top": pannello(barra),
        "luisbocanegra.panel.colorizer@bottom": pannello(dock),
        "org.cristiano.mochahover": {"studioStyle": stile("org.cristiano.mochahover")},
        "org.cristiano.mochamenu": {"studioStyle": stile("org.cristiano.mochamenu"), "icon": ""},
        "org.cristiano.quicktoggles": {"studioStyle": stile("org.cristiano.quicktoggles")},
        "org.kde.plasma.systemtray": {"hiddenItems": VASSOIO_NASCOSTI},
        "io.github.daydve.fancytasksng": d,
        "@sfondo": {"plugin": "org.cristiano.mochavivo", "file": SFONDO}}
    js = leggi(os.path.join(QUI, "layout-iniziale.js"))
    for k, v in {"SFONDO": SFONDO, "IMPOSTAZIONI": json.dumps(imp)}.items():
        js = js.replace("@%s@" % k, v)
    return js


def config():
    """{percorso sotto .config: testo}"""
    schema = leggi(os.path.join(HOME, ".local/share/color-schemes/CatppuccinMochaGlass.colors"))
    colori = "\n".join(b for b in re.split(r"\n(?=\[)", schema) if re.match(r"\[(Colors:|ColorEffects:|WM)", b))
    font = "%s,%d,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    c = {}
    # il lilla dello schema diventa il pesca di partenza: la prima schermata di accesso si vede prima che l'accento sia applicato
    rgb = ", ".join(str(int(ACCENTO[i:i + 2], 16)) for i in (1, 3, 5))
    colori = re.sub(r"180, ?190, ?254", rgb, colori)
    c["kdeglobals"] = colori.rstrip() + "\n\n" + "\n".join([
        "[General]", "AccentColorFromWallpaper=false", "ColorScheme=CatppuccinMochaGlass",
        "TerminalApplication=kitty", "TerminalService=kitty.desktop", "XftAntialias=true", "XftHintStyle=hintslight",
        "fixed=" + font % ("JetBrains Mono", 10), "font=" + font % ("Inter", 10), "menuFont=" + font % ("Inter", 10),
        "smallestReadableFont=" + font % ("Inter", 8), "toolBarFont=" + font % ("Inter", 10), "",
        "[Icons]", "Theme=MochaAccent", "", "[KDE]", "AnimationDurationFactor=1.25",
        "LookAndFeelPackage=org.cristiano.mochaglass", "DefaultDarkLookAndFeel=org.cristiano.mochaglass", "DefaultLightLookAndFeel=org.cristiano.mochaglass", "ShowIconsOnPushButtons=false", "contrast=4", "frameContrast=0.2", "widgetStyle=Darkly", ""])
    c["kwinrc"] = """[Desktops]
Number=1
Rows=1

[EdgeBarrier]
CornerBarrier=false
EdgeBarrier=0

[Effect-blur]
BlurStrength=12
NoiseStrength=5
Saturation=120

[NightColor]
Active=true
NightTemperature=4500

[Plugins]
blurEnabled=true
contrastEnabled=true
cubeEnabled=false
dimscreenEnabled=true
fadeEnabled=true
fadedesktopEnabled=false
fallapartEnabled=false
glideEnabled=false
magiclampEnabled=true
mochaglass-finestreEnabled=true
mochaglass-luceEnabled=true
mochaglass-ontopEnabled=true
mochaglass-screentimeEnabled=true
mochaglass-scuotiEnabled=true
mochahoverEnabled=true
scaleEnabled=false
sheetEnabled=false
slideEnabled=true
slidingpopupsEnabled=false
squashEnabled=false
translucencyEnabled=false
wobblywindowsEnabled=false

[TabBox]
HighlightWindows=true
LayoutName=mochaglass

[org.kde.kdecoration2]
BorderSize=None
BorderSizeAuto=false
ButtonsOnLeft=
ButtonsOnRight=IAX
library=org.kde.darkly
theme=Darkly
"""
    c["plasmarc"] = "[Theme]\nname=MochaGlass\n"
    c["kcminputrc"] = "[Mouse]\ncursorSize=24\ncursorTheme=MochaAccent-cursors\n"
    c["ksplashrc"] = "[KSplash]\nEngine=KSplashQML\nTheme=org.cristiano.mochaglass\n"
    c["kscreenlockerrc"] = ("[Daemon]\nLockGrace=10\nTimeout=10\n\n[Greeter][Wallpaper][org.kde.image][General]\n"
                            "Image=file://%s\nPreviewImage=file://%s\n" % (SFONDO_SISTEMA, SFONDO_SISTEMA))
    # l'uscita aspettava 5 secondi fissi un avviso che non si chiudeva mai: così l'isola lo riceve e lo chiude (island.py)
    c["plasma_workspace.notifyrc"] = "[Event/exitkde]\nAction=Popup\n"
    c["plasmanotifyrc"] = "[Notifications]\nPopupPosition=TopRight\nPopupTimeout=6000\n"
    # i file li trova la ricerca di Mocha, con la frase del documento: quella di KDE farebbe da doppione
    c["krunnerrc"] = "[General]\nFreeFloating=true\n\n[Plugins]\nbaloosearchEnabled=false\n"
    # senza «Version»: così Dolphin fa il suo primo avvio e tiene chiusi terminale, albero e informazioni
    c["dolphinrc"] = "[MainWindow]\nMenuBar=Disabled\n"
    c["merkuro.calendarrc"] = "[General]\nshowMenubar=false\n"      # il menu resta nel pulsante in alto
    # doppioni nel tasto destro: lo sfondo lo mette Mocha (tutti i monitor, accento), al telefono manda «Manda al telefono»
    c["kservicemenurc"] = "[Show]\nkdeconnectfileitemaction=false\nwallpaperfileitemaction=false\n"
    c["kwalletrc"] = ("[Wallet]\nClose When Idle=false\nClose on Screensaver=false\nEnabled=true\nFirst Use=false\n"
                      "Leave Open=true\nPrompt on Open=false\nUse One Wallet=true\n")
    c["kglobalshortcutsrc"] = ("[kwin]\nMochaGlassFrost=Meta+Alt+F,none,Mocha OS: vetro appannato sulle finestre dietro\n"
                               "Window Above Other Windows=Meta+Shift+T,none,Tieni la finestra sopra le altre\n"
                               # Alt+Spazio apre Hover: senza questa riga, dal secondo accesso se lo riprende KRunner
                               "\n[services][org.kde.krunner.desktop]\n_launch=Alt+F2\\tSearch\n")
    c["darklyrc"] = leggi(os.path.join(HOME, ".config/darklyrc"))
    # Kitty: il file generato da Mocha, con l'accento di partenza al posto di quello di oggi
    k = leggi(os.path.join(HOME, ".config/kitty/kitty.conf"))
    m = re.search(r"^cursor (#[0-9a-fA-F]{6})$", k, re.M)
    c["kitty/kitty.conf"] = k.replace(m.group(1), ACCENTO) if m else k
    # gli aggiornamenti li segnala Mocha Store: l'avviso di Discover sarebbe un doppione
    c["autostart/org.kde.discover.notifier.desktop"] = "[Desktop Entry]\nType=Application\nName=Discover\nHidden=true\n"
    # il collegamento Bluetooth «beta» di KDE Connect cerca dispositivi senza sosta e disturba cuffie e telefono: resta il Wi-Fi
    c["kdeconnect/config"] = "[General]\ndisabled_providers_v2=loopback, bluetooth\n"
    # i promemoria di Merkuro svegliano tutto il motore di posta e calendario: partono da quando qualcuno lo usa davvero
    c["autostart/org.kde.kalendarac.desktop"] = (
        "[Desktop Entry]\nType=Application\nName=Promemoria del calendario\nIcon=appointment-reminder\n"
        'Exec=sh -c "cd; until [ -e .config/mochaglass/promemoria ] || [ -e .cache/KDE/merkuro.calendar ]; do sleep 60; done; '
        'touch .config/mochaglass/promemoria; exec kalendarac"\n'
        "X-KDE-autostart-phase=2\nNoDisplay=true\n")
    c["autostart/mochaglass-benvenuto.desktop"] = (
        "[Desktop Entry]\nType=Application\nName=Benvenuto in Mocha OS\nIcon=mochaglass-benvenuto\n"
        "Exec=/usr/bin/mochaos benvenuto primo\nX-KDE-autostart-phase=2\nNoDisplay=true\nX-MochaGlass=true\n")
    # preferenze di Mocha: solo aspetto, il resto parte vuoto
    con = lambda n: json.loads(leggi(os.path.join(HOME, ".config/mochaglass", n)))
    j = lambda d: json.dumps(d, indent=1, ensure_ascii=False) + "\n"
    isola = con("isola.json")
    iniziale = {k: isola[k] for k in ("notifiche", "mostra", "aspetto") if k in isola}
    iniziale["aspetto"] = dict(iniziale.get("aspetto", {}), bordo="accento")
    iniziale["riposo"] = {"stile": "ora", "secondi": False, "meteo": False, "impegno": False, "modalita": False}   # solo l'ora, come nella presentazione
    c["mochaglass/isola.json"] = j(iniziale)
    # l'orologio della presentazione: ore bianche, minuti nel colore d'accento, a sinistra
    c["mochaglass/orologio.json"] = j(dict(con("orologio.json"), **{
        "tipo": "digitale", "digitale": "classico", "analogico": "vetro", "font": "Inter Display", "weight": 700, "size": 1.0,
        "spacing": -2.7, "colorMode": "white", "minutesMode": "accent", "opacity": 1.0, "seconds": False, "stacked": False,
        "date.visible": True, "date.position": "below", "date.colorMode": "white", "align": "left", "pill": False, "glow": False}))
    # la forma è quella del tema Mocha, non quella del tema acceso oggi su questo PC
    temi = json.loads(leggi(os.path.join(HOME, ".local/share/mochaglass-accent/temi.json")))["temi"]
    c["mochaglass/icone.json"] = j({"adatta": "tutte", "forma": next(t["forma"] for t in temi if t["id"] == "mocha"), "raggio": 24})
    ws = con("widget-stile.json")
    c["mochaglass/widget-stile.json"] = j({"*": ws.get("*", {})})
    c["mochaglass/widget-scelte.json"] = j({k: k == "clock" for k in con("widget-scelte.json")})
    c["mochaglass/widgets.json"] = j({"units": "celsius", "mode": "auto"})
    c["mochaglass/orari.json"] = j({"attivo": False, "regole": []})
    return c


DEFAULTS = """[kdeglobals][General]
ColorScheme=CatppuccinMochaGlass

[kdeglobals][Icons]
Theme=MochaAccent

[kdeglobals][KDE]
widgetStyle=Darkly

[plasmarc][Theme]
name=MochaGlass

[kcminputrc][Mouse]
cursorTheme=MochaAccent-cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.darkly
theme=Darkly

[ksplashrc][KSplash]
Theme=org.cristiano.mochaglass
"""


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    repo = os.path.abspath(os.path.expanduser(sys.argv[1]))
    a = applet(leggi(os.path.join(HOME, ".config/plasma-org.kde.plasma.desktop-appletsrc")))
    lnf = os.path.join(repo, "plasma/look-and-feel/org.cristiano.mochaglass/contents")
    scrivi(os.path.join(lnf, "layouts/org.kde.plasma.desktop-layout.js"), layout(a))
    scrivi(os.path.join(lnf, "defaults"), DEFAULTS)
    c = config()
    for p, t in c.items():
        if HOME in t:
            sys.exit("ERRORE: %s contiene il percorso della tua home" % p)
        scrivi(os.path.join(repo, "predefiniti/.config", p), t)
    print("configurazione iniziale: %d file + layout" % len(c))


if __name__ == "__main__":
    main()
