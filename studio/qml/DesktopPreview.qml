import QtQuick
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "Lingua.js" as Lingua

// Anteprima del desktop (schermo virtuale 1280×800 rimpicciolito): sfondo, barra in alto e dock
// disegnati dai valori della bozza. I pannelli a comparsa (Impostazioni rapide, menu, ecc.)
// si mettono come figli e finiscono sopra il desktop.
Item {
    id: dp
    default property alias overlay: layer.data
    property bool showPanels: true
    property bool dimPanels: false
    readonly property var d: win.v
    readonly property color accent: win.accentNow
    function v(k, def) { const x = d[k]; return (x === undefined || x === null) ? def : x }
    function withAlpha(c, a) { const q = Qt.color(c); return Qt.rgba(q.r, q.g, q.b, q.a * a) }
    property real zoom: 1          // ingrandimento sulla zona d'interesse
    property real ax: 0.5          // zona d'interesse: 0 = sinistra/alto, 1 = destra/basso
    property real ay: 0.5
    property real aspect: 800 / 1280
    // stili rapidi degli indicatori del dock (stessi valori di targets/dock.py)
    readonly property var looks: {"dots": {"indicatorStyle": 1, "indicatorSize": 6, "indicatorLength": 6, "indicatorActiveSize": 6, "indicatorActiveLength": 6, "indicatorHoverSize": 6, "indicatorHoverLength": 6, "indicatorRadius": 100}, "dash": {"indicatorStyle": 1, "indicatorSize": 4, "indicatorLength": 10, "indicatorActiveSize": 4, "indicatorActiveLength": 22, "indicatorHoverSize": 4, "indicatorHoverLength": 16, "indicatorRadius": 30}, "pill": {"indicatorStyle": 1, "indicatorSize": 6, "indicatorLength": 12, "indicatorActiveSize": 6, "indicatorActiveLength": 30, "indicatorHoverSize": 6, "indicatorHoverLength": 20, "indicatorRadius": 100}, "line": {"indicatorStyle": 0, "indicatorSize": 3, "indicatorLength": 3, "indicatorActiveSize": 3, "indicatorActiveLength": 20, "indicatorHoverSize": 3, "indicatorHoverLength": 12, "indicatorRadius": 100}}
    function iv(k, def) {
        const l = looks[v("dock.indicatorLook", "custom")]
        const key = k.replace("dock.", "")
        return l && l[key] !== undefined ? l[key] : v(k, def)
    }
    readonly property real sx: Math.max(width / 1280, height / 800) * zoom
    implicitHeight: width * aspect
    clip: true

    Item {
        id: screen
        width: 1280; height: 800
        scale: dp.sx
        transformOrigin: Item.TopLeft
        x: dp.ax * (dp.width - 1280 * dp.sx)
        y: dp.ay * (dp.height - 800 * dp.sx)
        Behavior on x { NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        layer.enabled: true
        

        Image {
            anchors.fill: parent
            source: win.lockWall
            fillMode: Image.PreserveAspectCrop
            sourceSize.width: 1280
            asynchronous: true
        }
        Rectangle { anchors.fill: parent; color: "#11111b"; visible: !win.lockWall }

        // ---------------- barra in alto
        GlassPanel {
            id: topBar
            visible: dp.showPanels
            opacity: dp.dimPanels ? 0.55 : 1
            p: "top."
            readonly property int gap: dp.v("top.floating", true) ? 8 : 0
            x: gap; y: gap
            width: screen.width - gap * 2
            height: dp.v("top.height", 36)
            readonly property color fg: dp.v("top.fgCustom", false)
                ? (dp.v("top.fgMode", "accent") === "accent" ? dp.accent : dp.v("top.fgColor", "#cdd6f4")) : "#cdd6f4"
            Row {
                anchors.left: parent.left; anchors.leftMargin: 12 + dp.v("top.paddingX", 0)
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10
                Island { Kirigami.Icon { anchors.centerIn: parent; width: 18; height: 18; source: studio.homeUrl + "/.local/share/plasma/plasmoids/org.cristiano.mochamenu/contents/icons/grid.svg"; isMask: true; color: topBar.fg } }
            }
            Island {
                anchors.centerIn: parent
                implicitW: clockT.implicitWidth + 20
                Text { id: clockT; anchors.centerIn: parent; text: new Date().toLocaleString(Qt.locale(Lingua.regione()), Lingua.t("ddd d MMM  hh:mm")); color: topBar.fg; font.pixelSize: 13; font.weight: Font.DemiBold }
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 12 + dp.v("top.paddingX", 0)
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6
                Repeater {
                    model: ["network-wireless-symbolic", "audio-volume-medium-symbolic", "battery-080-symbolic", "configure"]
                    Island { required property string modelData
                             Kirigami.Icon { anchors.centerIn: parent; width: 16; height: 16; source: modelData; isMask: true; color: topBar.fg } }
                }
            }
        }

        // ---------------- dock
        GlassPanel {
            id: dock
            visible: dp.showPanels
            opacity: dp.dimPanels ? 0.55 : 1
            p: "dock."
            readonly property int gap: dp.v("dock.floating", true) ? 8 : 0
            readonly property string align: dp.v("dock.align", "center")
            height: dp.v("dock.height", 60)
            width: icons.width + 2 * (dp.v("dock.paddingX", 8) + 6)
            y: screen.height - height - gap
            x: align === "left" ? gap : align === "right" ? screen.width - width - gap : (screen.width - width) / 2
            Row {
                id: icons
                anchors.centerIn: parent
                spacing: dp.v("dock.iconSpacing", 1) * 4 + dp.v("dock.taskSpacingSize", 0)
                Repeater {
                    model: [["system-file-manager", 1], ["utilities-terminal", 2], ["utilities-system-monitor", 0],
                            ["firefox", 1], ["steam", 0], ["org.telegram.desktop", 3], ["systemsettings", 0]]
                    Item {
                        id: task
                        required property var modelData
                        readonly property int sz: Math.min(dp.v("dock.iconSizePx", 50), dock.height - 6)
                        readonly property int wins: modelData[1]
                        width: sz; height: dock.height
                        Kirigami.Icon {
                            id: ic
                            anchors.centerIn: parent
                            width: task.sz; height: task.sz
                            source: task.modelData[0]
                            readonly property real zoom: dp.v("dock.taskHoverEffect", true) && tma.containsMouse ? 1 + dp.v("dock.iconZoomFactor", 18) / 100 : 1
                            scale: zoom
                            transformOrigin: Item.Bottom
                            Behavior on scale { NumberAnimation { duration: dp.v("dock.iconZoomDuration", 160); easing.type: Easing.OutCubic } }
                        }
                        // indicatori
                        Row {
                            visible: dp.iv("dock.indicatorsEnabled", true) && task.wins > 0
                            readonly property int loc: dp.iv("dock.indicatorLocation", 0)
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: loc === 1 ? dp.iv("dock.indicatorEdgeOffset", 2) : parent.height - height - dp.iv("dock.indicatorEdgeOffset", 2)
                            spacing: 3
                            Repeater {
                                model: Math.min(task.wins, dp.iv("dock.indicatorMaxLimit", 3))
                                Rectangle {
                                    required property int index
                                    readonly property bool first: index === 0
                                    readonly property bool line: dp.iv("dock.indicatorStyle", 1) === 0
                                    height: dp.iv("dock.indicatorSize", 5)
                                    width: first ? (line ? task.sz * 0.8 : dp.iv(tma.containsMouse ? "dock.indicatorHoverLength" : "dock.indicatorActiveLength", 20))
                                                 : dp.iv("dock.indicatorLength", 5)
                                    radius: Math.min(height / 2, height * dp.iv("dock.indicatorRadius", 100) / 100)
                                    color: dp.iv("dock.indicatorColor", "accent") === "custom" ? dp.iv("dock.indicatorCustomColor", "#ffffff")
                                         : dp.iv("dock.indicatorColor", "accent") === "dominant" ? "#89b4fa" : dp.accent
                                    Behavior on width { enabled: dp.iv("dock.indicatorsAnimated", true); NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                                }
                            }
                        }
                        Rectangle {  // badge
                            visible: dp.v("dock.showBadges", true) && task.modelData[0] === "org.telegram.desktop"
                            x: parent.width - 12; y: (parent.height - task.sz) / 2 - 4
                            width: 18; height: 18; radius: 9
                            readonly property int m: dp.v("dock.badgeColorMode", 0)
                            color: m === 2 ? dp.v("dock.badgeCustomColor", "#ff3b30") : m === 1 ? "#89b4fa" : dp.accent
                            Text { anchors.centerIn: parent; text: "3"; font.pixelSize: 12; font.bold: true; color: "#11111b" }
                        }
                        MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true }
                    }
                }
            }
        }

        Item { id: layer; anchors.fill: parent }
    }

    // ---- vetro di un pannello, come lo disegna Panel Colorizer
    component GlassPanel: Item {
        id: gp
        property string p
        readonly property string mode: dp.v(p + "bgMode", "system")
        readonly property real alpha: dp.v(p + "bgAlpha", 0.42)
        readonly property int rad: dp.v(p + "radius", 14)
        readonly property bool islands: dp.v(p + "islands", false)
        // ombra o bagliore
        RectangularGlow {
            anchors.fill: bg
            anchors.topMargin: dp.v(gp.p + "shadowY", 2); anchors.bottomMargin: -dp.v(gp.p + "shadowY", 2)
            visible: dp.v(gp.p + "shadow", false)
            glowRadius: dp.v(gp.p + "shadowSize", 8); spread: 0.05; cornerRadius: gp.rad + glowRadius
            color: dp.v(gp.p + "shadowColor", "#000000")
        }
        RectangularGlow {
            anchors.fill: bg
            visible: dp.v(gp.p + "glow", false)
            glowRadius: dp.v(gp.p + "glowSize", 12); spread: 0.2; cornerRadius: gp.rad + glowRadius
            color: dp.withAlpha(dp.v(gp.p + "glowMode", "accent") === "accent" ? dp.accent : dp.v(gp.p + "glowColor", "#cba6f7"), dp.v(gp.p + "glowAlpha", 0.6))
        }
        Rectangle {
            id: bg
            anchors.fill: parent
            anchors.margins: dp.v(gp.p + "margin", 0)
            radius: gp.rad
            visible: gp.mode !== "none"
            color: gp.mode === "accent" ? dp.withAlpha(dp.accent, gp.alpha)
                 : gp.mode === "custom" ? dp.withAlpha(dp.v(gp.p + "bgColor", "#1e1e2e"), gp.alpha)
                 : dp.withAlpha(dp.v("palette.base", "#1e1e2e"), gp.alpha)
            gradient: gp.mode === "gradient" ? grad : null
            Gradient {
                id: grad
                orientation: dp.v(gp.p + "gradDir", 0) === 0 ? Gradient.Horizontal : Gradient.Vertical
                GradientStop { position: 0; color: dp.withAlpha(dp.v(gp.p + "gradFrom", "#1e1e2e"), gp.alpha) }
                GradientStop { position: 1; color: dp.withAlpha(dp.v(gp.p + "gradTo", "#313244"), gp.alpha) }
            }
            border.width: dp.v(gp.p + "border", 1)
            border.color: dp.withAlpha(dp.v(gp.p + "borderMode", "custom") === "accent" ? dp.accent : dp.v(gp.p + "borderColor", "#ffffff"),
                                       dp.v(gp.p + "borderAlpha", 0.1))
        }
    }

    // ---- sfondo separato per un widget ("isole")
    component Island: Rectangle {
        property real implicitW: 30
        width: implicitW; height: 26
        readonly property string p: "top."
        radius: Math.min(height / 2, dp.v("top.islandRadius", 10))
        color: dp.v("top.islands", false) ? Qt.rgba(1, 1, 1, dp.v("top.islandAlpha", 0.08)) : "transparent"
        border.width: dp.v("top.islands", false) ? 1 : 0
        border.color: Qt.rgba(1, 1, 1, 0.08)
    }
}
