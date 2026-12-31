import QtQuick
import QtQuick.Layouts
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "../fx"
import "Lingua.js" as Lingua

// Imitazione del menu applicazioni (kind: "menu") o di Hover (kind: "spot").
Item {
    id: mp
    property string kind: "menu"
    readonly property var d: win.v
    function v(k, def) { const x = d[kind + "." + k]; return (x === undefined || x === null) ? def : x }
    readonly property color accent: win.accentNow
    readonly property color text: "#cdd6f4"
    readonly property var apps: [["system-file-manager", Lingua.t("File")], ["utilities-terminal", "Konsole"], ["firefox", "Firefox"],
        ["steam", "Steam"], ["org.telegram.desktop", "Telegram"], ["systemsettings", Lingua.t("Impostazioni")], ["org.kde.kate", "Kate"],
        ["org.kde.gwenview", "Gwenview"], ["org.kde.okular", "Okular"], ["org.kde.spectacle", "Spectacle"], ["vlc", "VLC"],
        ["mochaglass-store", "Mocha Store"], ["org.kde.kcalc", Lingua.t("Calcolatrice")], ["org.kde.ark", "Ark"], ["org.kde.elisa", "Elisa"],
        ["utilities-system-monitor", Lingua.t("Monitor")], ["org.kde.konsole", Lingua.t("Terminale")], ["org.kde.dolphin", "Dolphin"]]
    width: kind === "menu" ? v("width", 640) + 64 : v("width", 680) + 64
    height: kind === "menu" ? v("height", 700) : spotCol.implicitHeight + 24

    function play() { ofx.play() }
    OpenFx { id: ofx; style: mp.v("openFx", mp.kind === "menu" ? "slide" : "bounce"); duration: mp.v("anim", mp.kind === "menu" ? 220 : 260) * Kirigami.Units.longDuration / 250 }
    Component.onCompleted: play()

    component Pillola: Rectangle {
        property string testo; property bool viva: false
        implicitWidth: pt.implicitWidth + 24; implicitHeight: 28; radius: 14
        color: viva ? Qt.alpha(mp.accent, 0.18) : Qt.rgba(1, 1, 1, 0.07); border.width: viva ? 1 : 0; border.color: Qt.alpha(mp.accent, 0.5)
        Text { id: pt; anchors.centerIn: parent; text: parent.testo; color: mp.text; font.pixelSize: 12 }
    }

    // evidenziazione secondo lo stile scelto
    component Sel: Item {
        id: sel
        property bool on
        property bool piena: false
        property real rad
        property real alphaFill: 0.09
        readonly property string st: mp.v("selStyle", "fill")
        anchors.fill: parent
        z: -1
        RectangularGlow {
            anchors.fill: parent; visible: sel.on && sel.st === "glow"
            glowRadius: 9; spread: 0.15; cornerRadius: sel.rad + glowRadius; color: Qt.alpha(mp.accent, 0.55)
        }
        Rectangle {
            anchors.fill: parent; radius: sel.rad
            visible: sel.on
            color: sel.st === "fill" && sel.piena ? mp.accent : sel.st === "fill" ? (mp.kind === "spot" ? Qt.alpha(mp.accent, sel.alphaFill) : Qt.rgba(1, 1, 1, sel.alphaFill))
                 : sel.st === "glow" ? Qt.alpha(mp.accent, 0.16) : sel.st === "bar" ? Qt.rgba(1, 1, 1, 0.05) : "transparent"
            border.width: sel.st === "outline" || sel.st === "glow" ? 2 : 0
            border.color: mp.accent
        }
        Rectangle {
            visible: sel.on && sel.st === "bar"
            width: 4; radius: 2; color: mp.accent
            anchors.left: parent.left; anchors.leftMargin: 3
            anchors.verticalCenter: parent.verticalCenter; height: parent.height * 0.6
        }
    }

    Item {
        anchors.fill: parent
        opacity: ofx.op; scale: ofx.sc
        transform: Translate { y: ofx.dy }
        Rectangle {
            anchors.fill: parent
            radius: win.v["theme.dialogRadius"] ?? 14
            color: Qt.rgba(0.12, 0.12, 0.18, win.v["theme.dialogOpacity"] ?? 0.8)
            border.width: 1; border.color: Qt.rgba(1, 1, 1, win.v["theme.dialogBorder"] ?? 0.1)
        }

        // ---------- menu
        ColonnaFinta { visible: mp.kind === "menu"; height: parent.height; accent: mp.accent
            su: ["go-home-symbolic", "view-app-grid-symbolic", "chronometer-symbolic"]; giu: ["configure", "system-shutdown-symbolic"] }
        ColumnLayout {
            visible: mp.kind === "menu"
            anchors.fill: parent; anchors.margins: 18; anchors.leftMargin: 64 + 18
            spacing: 14
            RowLayout {
                Layout.fillWidth: true
                Text { text: Lingua.t("Buongiorno"); color: mp.text; font.family: "Inter Display"; font.pixelSize: 22; font.weight: Font.DemiBold; Layout.fillWidth: true }
                Pillola { testo: Lingua.t("Mattina"); viva: true }
            }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: mp.v("searchHeight", 48); radius: mp.v("searchRadius", 24)
                color: Qt.rgba(1, 1, 1, mp.v("glass", 0.07)); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
                Row { anchors.verticalCenter: parent.verticalCenter; x: 16; spacing: 10
                      Kirigami.Icon { width: 18; height: 18; source: "search"; isMask: true; color: mp.text; opacity: 0.7 }
                      Text { text: Lingua.t("Scrivi per cercare"); color: mp.text; opacity: 0.55; font.pixelSize: 14 } }
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 124; radius: 20; color: mp.accent
                Column { x: 16; y: 14; spacing: 3
                    Text { text: Lingua.t("Riprendi"); color: "#11111b"; opacity: 0.82; font.pixelSize: 12 }
                    Text { text: Lingua.t("Relazione") + ".odt"; color: "#11111b"; font.pixelSize: 22; font.weight: Font.Bold }
                    Item { width: 1; height: 8 }
                    Rectangle { width: apri.implicitWidth + 28; height: 34; radius: 17; color: "#11111b"
                        Text { id: apri; anchors.centerIn: parent; text: Lingua.t("Apri"); color: mp.accent; font.pixelSize: 13; font.weight: Font.DemiBold } } }
            }
            Text { text: Lingua.t("Per iniziare"); color: mp.text; font.pixelSize: 14; font.weight: Font.DemiBold }
            RowLayout {
                Layout.fillWidth: true; spacing: 0
                Repeater {
                    model: mp.apps.slice(0, 6)
                    Column {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                        Kirigami.Icon { anchors.horizontalCenter: parent.horizontalCenter; width: 36; height: 36; source: modelData[0] }
                        Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData[1]; color: mp.text; font.pixelSize: 12 }
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Qt.rgba(1, 1, 1, 0.08) }
            RowLayout {
                Layout.fillWidth: true
                Text { text: Lingua.t("Fissate"); color: mp.text; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.fillWidth: true }
                Pillola { testo: Lingua.t("Tutte le app  ›") }
            }
            GridLayout {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                columns: mp.v("columns", 6); columnSpacing: 0; rowSpacing: 0
                Repeater {
                    model: mp.apps.slice(0, Math.min(mp.apps.length, mp.v("columns", 6) * 2))
                    Item {
                        id: cell
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1
                        Layout.preferredHeight: mp.v("cellHeight", 108)
                        Rectangle {
                            id: tile
                            anchors.fill: parent; anchors.margins: 3
                            radius: mp.v("tileRadius", 16)
                            color: "transparent"
                            scale: fx.scaleV
                            transform: Translate { y: fx.liftY }
                            HoverFx { id: fx; style: mp.v("hoverFx", "lighten"); click: mp.v("clickFx", "none"); hovered: cma.containsMouse; accent: mp.accent; radius: tile.radius
                                      z: -2; visible: true }
                            Sel { on: cma.containsMouse && fx.lightens || cma.pressed; rad: tile.radius; alphaFill: cma.pressed ? mp.v("hover", 0.09) + 0.07 : mp.v("hover", 0.09) }
                            Column {
                                anchors.centerIn: parent; spacing: 6
                                Kirigami.Icon { anchors.horizontalCenter: parent.horizontalCenter; width: mp.v("iconSize", 48); height: width; source: cell.modelData[0] }
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: cell.modelData[1]; color: mp.text; font.pixelSize: 12 }
                            }
                            MouseArea { id: cma; anchors.fill: parent; hoverEnabled: true; onPressed: m => fx.trigger(m.x, m.y) }
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }

        // ---------- Hover
        ColonnaFinta { visible: mp.kind === "spot"; y: mp.v("fieldHeight", 64) - 12; height: parent.height - y; accent: mp.accent
            su: ["view-grid-symbolic", "view-app-grid-symbolic", "folder-symbolic", "configure"] }
        Column {
            id: spotCol
            visible: mp.kind === "spot"
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; anchors.leftMargin: 64 + 8
            spacing: 8
            Item {
                width: parent.width; height: mp.v("fieldHeight", 64)
                Kirigami.Icon { x: -50; anchors.verticalCenter: parent.verticalCenter; width: 20; height: 20; source: "search"; isMask: true; color: mp.accent }
                Row { anchors.verticalCenter: parent.verticalCenter; x: 12; spacing: 14
                      Text { text: "fire"; color: mp.text; font.family: "Inter Display"; font.weight: Font.DemiBold; font.pointSize: mp.v("fontSize", 20) } }
            }
            Repeater {
                model: [["firefox", "Firefox", Lingua.t("Browser web")], ["org.kde.dolphin", Lingua.t("Firefox (cartella)"), "~/" + Lingua.t("Scaricati")], ["systemsettings", Lingua.t("Firewall"), Lingua.t("Impostazioni")]]
                Item {
                    id: row
                    required property var modelData
                    required property int index
                    readonly property bool piena: index === 0 && mp.v("selStyle", "fill") === "fill"
                    width: spotCol.width
                    height: mp.v("rowHeight", 0) > 0 ? mp.v("rowHeight", 0) : mp.v("iconSize", 38) + 24
                    // il primo è più alto
                    Component.onCompleted: if (index === 0) height = Qt.binding(() => (mp.v("rowHeight", 0) > 0 ? mp.v("rowHeight", 0) : mp.v("iconSize", 38) + 24) + 26)
                    Sel { piena: row.index === 0; on: row.index === 0 || rma.containsMouse; rad: mp.v("radius", 16); alphaFill: row.index === 0 ? 0.2 : 0.08 }
                    Row {
                        anchors.verticalCenter: parent.verticalCenter; x: 14; spacing: 14
                        Kirigami.Icon { width: mp.v("iconSize", 38); height: width; source: row.modelData[0] }
                        Column { anchors.verticalCenter: parent.verticalCenter
                                 Text { text: row.modelData[1]; color: row.piena ? "#11111b" : mp.text; font.family: "Inter Display"; font.pixelSize: 17; font.weight: Font.DemiBold }
                                 Text { text: row.modelData[2]; color: row.piena ? "#11111b" : mp.text; opacity: row.piena ? 0.86 : 0.72; font.pixelSize: 13 } }
                    }
                    MouseArea { id: rma; anchors.fill: parent; hoverEnabled: true }
                }
            Text { x: 14; text: Lingua.t("Frecce per scegliere, Invio per aprire"); color: mp.text; opacity: 0.6; font.pixelSize: 12 }
            }
        }
    }
}
