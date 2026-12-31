"""Finestre ed effetti: sfocatura, animazioni, effetti di KWin, bordi Darkly, trasparenze, Alt+Tab."""
from .common import H, kwrite, run
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

OPEN = {"glide": "glideEnabled"}  # lo "Zoom" lo fa già mochaglass-finestre: vedi scaleEnabled in writes()
MINI = {"magiclamp": "magiclampEnabled", "squash": "squashEnabled"}
ANGOLI = {"tl": ("TopLeft", 7), "tr": ("TopRight", 1), "bl": ("BottomLeft", 5), "br": ("BottomRight", 3)}
DESK = {"slide": "slideEnabled", "fadedesktop": "fadedesktopEnabled", "cube": "cubeEnabled"}


def writes(v):
    """Elenco di (file, gruppi, chiave, valore)."""
    w = []
    P = ("kwinrc", ["Plugins"])
    w.append(P + ("blurEnabled", v["kwin.blur"]))
    w.append(P + ("contrastEnabled", v["kwin.contrast"]))
    w.append(("kwinrc", ["Effect-blur"], "BlurStrength", v["kwin.blurStrength"]))
    w.append(("kwinrc", ["Effect-blur"], "NoiseStrength", v["kwin.noise"]))
    w.append(("kwinrc", ["Effect-blur"], "Saturation", v["kwin.blurSaturation"]))
    for table, pid in ((OPEN, "kwin.openEffect"), (MINI, "kwin.minimizeEffect"), (DESK, "kwin.desktopEffect")):
        for name, key in table.items():
            w.append(P + (key, v[pid] == name))
    # mai insieme a mochaglass-finestre: due animazioni sulla stessa finestra spengono la sfocatura per un attimo
    w.append(P + ("scaleEnabled", False))
    apre = v["kwin.openEffect"]
    w.append(("kwinrc", ["Effect-mochaglass-finestre"], "Anima", apre in ("scale", "glide")))
    if apre in ("fade", "none"):        # con gli altri «Dissolvenza» resta com'è
        w.append(P + ("fadeEnabled", apre == "fade"))
    w.append(P + ("wobblywindowsEnabled", v["kwin.wobbly"]))
    w.append(P + ("fallapartEnabled", v["kwin.closeFx"] == "fallapart"))
    w.append(P + ("translucencyEnabled", v["kwin.moveTranslucency"]))
    w.append(("kwinrc", ["Effect-translucency"], "MoveResize", v["kwin.moveOpacity"]))
    w.append(P + ("diminactiveEnabled", v["kwin.dimInactive"]))
    w.append(("kwinrc", ["Effect-diminactive"], "Strength", v["kwin.dimStrength"]))
    w.append(P + ("dimscreenEnabled", v["kwin.dimScreen"]))
    w.append(("kwinrc", ["TabBox"], "HighlightWindows", v["kwin.tabboxHighlight"]))
    w.append(("kwinrc", ["org.kde.kdecoration2"], "BorderSize", v["kwin.borderSize"]))
    w.append(("kdeglobals", ["KDE"], "AnimationDurationFactor", v["kwin.animSpeed"]))
    # angoli attivi: panoramica e griglia sono di un effetto, le altre azioni di KWin (9 = nessun bordo)
    angoli = {k: v["kwin.corner." + k] for k in ANGOLI}
    for azione, chiave in (("overview", "BorderActivate"), ("grid", "GridBorderActivate")):
        qui = [str(ANGOLI[k][1]) for k in ANGOLI if angoli[k] == azione]
        w.append(("kwinrc", ["Effect-overview"], chiave, ",".join(qui) or "9"))
    for k, (nome, _n) in ANGOLI.items():
        w.append(("kwinrc", ["ElectricBorders"], nome, {"desktop": "ShowDesktop", "lock": "LockScreen"}.get(angoli[k], "None")))
    w.append(("kwinrc", ["Windows"], "FocusStealingPreventionLevel", {"none": 0, "low": 1, "medium": 2, "high": 3}[v["kwin.focus"]]))
    D = "darklyrc"
    w += [(D, ["Common"], "CornerRadius", v["kwin.cornerRadius"]),
          (D, ["Common"], "ShadowSize", v["kwin.shadowSize"]),
          (D, ["Common"], "ShadowStrength", v["kwin.shadowStrength"]),
          (D, ["Windeco"], "ButtonSize", v["kwin.buttonSize"]),
          (D, ["Windeco"], "TitleAlignment", v["kwin.titleAlign"]),
          (D, ["Windeco"], "BlurTransparentTitleBar", v["kwin.blurTitle"]),
          (D, ["Style"], "MenuOpacity", v["kwin.menuOpacity"]),
          (D, ["Style"], "MenuBarOpacity", v["kwin.menuBarOpacity"]),
          (D, ["Style"], "ToolBarOpacity", v["kwin.toolBarOpacity"]),
          (D, ["Style"], "TabBarOpacity", v["kwin.tabBarOpacity"]),
          (D, ["Style"], "DolphinSidebarOpacity", v["kwin.sidebarOpacity"]),
          (D, ["Style"], "TransparentDolphinView", v["kwin.transparentDolphin"])]
    return w


def reconfigure():
    from PySide6.QtDBus import QDBusConnection, QDBusMessage
    bus = QDBusConnection.sessionBus()
    bus.call(QDBusMessage.createMethodCall("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"))
    m = QDBusMessage.createMethodCall("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "reconfigureEffect")
    m.setArguments(["mochaglass-finestre"])
    bus.call(m)
    sig = QDBusMessage.createSignal("/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange")
    sig.setArguments([3, 0])  # impostazioni generali (animazioni)
    bus.send(sig)


def apply(values, writer=kwrite, reconf=reconfigure):
    for f, g, k, val in writes(values):
        writer(f, g, k, val)
    try:
        reconf()
    except Exception as e:  # KWin non raggiungibile: le impostazioni restano scritte
        return trad("scritto, KWin non ricaricato (%s)") % e
    return "ok"
