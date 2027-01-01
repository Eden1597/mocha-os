import QtQuick
import QtQuick.Layouts
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "../fx"
import "Lingua.js" as Lingua

// Imitazione delle Impostazioni rapide, con gli stessi valori ed effetti del widget vero.
Item {
    id: qp
    readonly property var d: win.v
    function v(k, def) { const x = d["qt." + k]; return (x === undefined || x === null) ? def : x }
    readonly property color accent: v("useSystemAccent", true) ? win.accentNow : v("accentColor", "#80d7f0")
    readonly property color accentFg: v("accentFg", "#1e1e2e")
    readonly property color text: "#cdd6f4"
    width: v("width", 420) + 64
    height: col.implicitHeight + 2 * v("margin", 16)

    function play() { ofx.play() }
    OpenFx { id: ofx; style: qp.v("openFx", "none") === "none" ? "slide" : qp.v("openFx", "none"); duration: 260 * Kirigami.Units.longDuration / 250 }
    Component.onCompleted: play()

    Item {
        id: body
        anchors.fill: parent
        opacity: ofx.op; scale: ofx.sc
        transform: Translate { y: ofx.dy }
        Rectangle {  // il popup di Plasma (tema Mocha OS)
            anchors.fill: parent
            radius: win.v["theme.dialogRadius"] ?? 14
            color: Qt.rgba(0.12, 0.12, 0.18, win.v["theme.dialogOpacity"] ?? 0.8)
            border.width: 1; border.color: Qt.rgba(1, 1, 1, win.v["theme.dialogBorder"] ?? 0.1)
        }
        ColonnaFinta { height: parent.height; accent: qp.accent
            su: ["configure", "smartphone-symbolic", "notifications-symbolic"]
            giu: ["draw-brush", "mochaglass-ai-symbolic", "preferences-system-symbolic", "system-lock-screen", "system-shutdown"] }
        ColumnLayout {
            id: col
            anchors.fill: parent
            anchors.margins: qp.v("margin", 16); anchors.leftMargin: 64 + qp.v("margin", 16)
            spacing: qp.v("spacing", 14)
            Column {
                visible: qp.v("showTitle", true); spacing: 2
                Text { text: Lingua.t("Impostazioni rapide"); color: qp.text; font.weight: Font.Bold; font.pixelSize: 22 * qp.v("titleScale", 1.15) / 1.15 }
                Text { readonly property string dd: new Date().toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("dddd d MMMM"))
                       text: dd.charAt(0).toUpperCase() + dd.slice(1) + ", " + Qt.formatTime(new Date(), "HH:mm"); color: qp.text; opacity: 0.7; font.pixelSize: 12 }
            }
            Rectangle {  // il volume, in evidenza
                visible: qp.v("showVolume", true)
                Layout.fillWidth: true; implicitHeight: vc.implicitHeight + 32; radius: 20; color: qp.accent
                Column { id: vc; x: 16; y: 16; width: parent.width - 32; spacing: 8
                    Text { text: Lingua.t("Volume"); color: "#11111b"; opacity: 0.82; font.pixelSize: 12 }
                    Text { text: "62%"; color: "#11111b"; font.pixelSize: 22; font.weight: Font.Bold }
                    Rectangle { width: parent.width; height: qp.v("sliderHeight", 46); radius: height / 2; color: Qt.rgba(0.07, 0.07, 0.11, 0.18)
                        Rectangle { width: parent.width * 0.62; height: parent.height; radius: parent.radius; color: "#11111b"
                            Kirigami.Icon { x: (parent.height - width) / 2; anchors.verticalCenter: parent.verticalCenter; width: qp.v("iconSize", 20); height: width; source: "audio-volume-medium-symbolic"; isMask: true; color: qp.accent } } }
                }
            }
            Repeater {  // cursori a pillola
                model: [["brightness-high-symbolic", 0.7, "showBrightness"]]
                Rectangle {
                    id: sr
                    required property var modelData
                    visible: qp.v(modelData[2], true)
                    Layout.fillWidth: true
                    implicitHeight: qp.v("sliderHeight", 46); radius: height / 2
                    color: Qt.rgba(1, 1, 1, qp.v("glass", 0.07)); border.width: 1; border.color: Qt.rgba(1, 1, 1, qp.v("border", 0.08))
                    Rectangle {
                        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
                        width: sr.height + (sr.width - sr.height) * sr.modelData[1]; radius: sr.radius; color: qp.accent
                        Rectangle { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                                    width: 4; height: sr.height * 0.42; radius: 2; color: qp.accentFg; opacity: 0.55 }
                    }
                    Kirigami.Icon { anchors { left: parent.left; leftMargin: (sr.height - width) / 2; verticalCenter: parent.verticalCenter }
                                    width: qp.v("iconSize", 20); height: width; source: sr.modelData[0]; isMask: true; color: qp.accentFg }
                    Text { anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                           text: Math.round(sr.modelData[1] * 100) + "%"; color: qp.text; opacity: 0.85; font.weight: Font.DemiBold; font.pixelSize: 12 }
                }
            }
            GridLayout {
                Layout.fillWidth: true
                columns: qp.v("columns", 2)
                columnSpacing: qp.v("tileGap", 10); rowSpacing: qp.v("tileGap", 10)
                Repeater {
                    model: [["network-wireless-symbolic", "Wi‑Fi", Lingua.t("Casa"), true, "showWifi"],
                            ["network-bluetooth-symbolic", "Bluetooth", Lingua.t("Acceso"), true, "showBluetooth"],
                            ["notifications-disabled-symbolic", Lingua.t("Non disturbare"), Lingua.t("Disattivato"), false, "showDnd"],
                            ["redshift-status-on", Lingua.t("Luce notturna"), Lingua.t("Programmata"), true, "showNight"],
                            ["network-vpn-symbolic", "VPN", Lingua.t("Disconnessa"), false, "showVpn"],
                            ["battery-profile-powersave-symbolic", Lingua.t("Energia"), Lingua.t("Risparmio"), false, "showProfile"],
                            ["kt-speed-limits", Lingua.t("Caffeina"), Lingua.t("Spenta"), false, "showCaffeine"],
                            ["audio-input-microphone-symbolic", Lingua.t("Microfono"), Lingua.t("Attivo"), true, "showMic"]]
                    Tile { required property var modelData; visible: qp.v(modelData[4], true)
                           icon: modelData[0]; title: modelData[1]; subtitle: modelData[2]; on: modelData[3] }
                }
            }
            RowLayout {  // modalità
                visible: qp.v("showModes", true)
                Layout.fillWidth: true
                spacing: 4
                Repeater {
                    model: [["file:///usr/share/icons/Adwaita/symbolic/actions/view-reveal-symbolic.svg", Lingua.t("Concentrazione"), false], ["file:///usr/share/icons/Adwaita/symbolic/devices/input-gaming-symbolic.svg", Lingua.t("Gioco"), true], ["file:///usr/share/icons/Adwaita/symbolic/mimetypes/x-office-presentation-symbolic.svg", Lingua.t("Presentazione"), false], ["file:///usr/share/icons/Adwaita/symbolic/status/weather-clear-night-symbolic.svg", Lingua.t("Relax"), false]]
                    Column {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1
                        spacing: 5
                        Rectangle {
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: 46; height: 46; radius: modelData[2] ? 16 : 23
                            color: modelData[2] ? qp.accent : Qt.rgba(1, 1, 1, qp.v("glass", 0.07))
                            Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: modelData[0]; isMask: true; color: modelData[2] ? qp.accentFg : qp.text }
                        }
                        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: modelData[1]; color: qp.text; opacity: 0.75; font.pixelSize: 12; elide: Text.ElideRight }
                    }
                }
            }
            RowLayout {  // azioni con etichetta
                visible: qp.v("showActions", true)
                Layout.fillWidth: true
                spacing: qp.v("tileGap", 10)
                Repeater {
                    model: [["accessories-screenshot-symbolic", Lingua.t("Screenshot")], ["preferences-desktop-wallpaper-symbolic", Lingua.t("Altro sfondo")], ["view-split-left-right", Lingua.t("Sfondi")]]
                    Rectangle {
                        id: ab
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1
                        implicitHeight: qp.v("actionSize", 48)
                        radius: Math.min(height / 2, qp.v("actionRadius", 16))
                        color: Qt.rgba(1, 1, 1, abm.containsMouse && afx.lightens ? qp.v("hover", 0.13) + 0.03 : qp.v("glass", 0.07))
                        border.width: 1; border.color: Qt.rgba(1, 1, 1, qp.v("border", 0.08))
                        scale: afx.scaleV
                        transform: Translate { y: afx.liftY }
                        HoverFx { id: afx; style: qp.v("hoverFx", "lighten"); click: qp.v("clickFx", "none"); hovered: abm.containsMouse; accent: qp.accent; radius: ab.radius }
                        Row {
                            anchors.centerIn: parent; spacing: 7
                            Kirigami.Icon { anchors.verticalCenter: parent.verticalCenter; width: 16; height: 16; source: ab.modelData[0]; isMask: true; color: qp.text }
                            Text { anchors.verticalCenter: parent.verticalCenter; text: ab.modelData[1]; color: qp.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                        }
                        MouseArea { id: abm; anchors.fill: parent; hoverEnabled: true; onPressed: m => afx.trigger(m.x, m.y) }
                    }
                }
            }
        }
    }

    component Tile: Rectangle {
        id: t
        property string icon; property string title; property string subtitle; property bool on
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.preferredHeight: qp.v("tileHeight", 68)
        radius: qp.v("tileRadius", 22)
        readonly property string st: qp.v("activeStyle", "fill")
        readonly property color glass: Qt.rgba(1, 1, 1, ma.containsMouse && fx.lightens ? qp.v("hover", 0.13) : qp.v("glass", 0.07))
        color: !on ? glass : st === "fill" ? qp.accent : st === "tint" ? Qt.alpha(qp.accent, 0.28) : st === "gradient" ? "transparent"
             : st === "glow" ? Qt.alpha(qp.accent, 0.18) : glass
        gradient: on && st === "gradient" ? g : null
        Gradient {
            id: g; orientation: Gradient.Horizontal
            GradientStop { position: 0; color: qp.accent }
            GradientStop { position: 1; color: Qt.alpha(Qt.lighter(qp.accent, 1.25), 0.55) }
        }
        border.width: on && (st === "outline" || st === "glow") ? 2 : 1
        border.color: on ? (st === "fill" || st === "gradient" ? "transparent" : qp.accent) : Qt.rgba(1, 1, 1, qp.v("border", 0.08))
        Behavior on color { ColorAnimation { duration: qp.v("anim", 160) * Kirigami.Units.longDuration / 250 } }
        readonly property color fg: on && (st === "fill" || st === "gradient") ? qp.accentFg : qp.text
        scale: fx.scaleV
        transform: Translate { y: fx.liftY }
        HoverFx { id: fx; style: qp.v("hoverFx", "lighten"); click: qp.v("clickFx", "none"); hovered: ma.containsMouse; accent: qp.accent; radius: t.radius }
        RectangularGlow {  // bagliore dei riquadri accesi
            z: -2; anchors.fill: parent; visible: t.on && t.st === "glow"
            glowRadius: 9; spread: 0.1; cornerRadius: t.radius + glowRadius; color: Qt.alpha(qp.accent, 0.5)
        }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: Math.max(10, (t.height - ib.height) / 2); anchors.rightMargin: 10
            spacing: 12
            Rectangle {
                id: ib
                readonly property int c: Math.max(qp.v("iconCircle", 40), qp.v("iconSize", 20) + 8)
                implicitWidth: c; implicitHeight: c; radius: Math.round(c * 0.36)
                readonly property bool solid: t.st === "fill" || t.st === "gradient"
                color: t.on && solid ? Qt.rgba(0, 0, 0, 0.16) : t.on ? Qt.alpha(qp.accent, 0.22) : Qt.rgba(1, 1, 1, 0.08)
                Kirigami.Icon { anchors.centerIn: parent; width: qp.v("iconSize", 20); height: width; source: t.icon; color: t.on && !ib.solid ? qp.accent : t.fg; isMask: true }
            }
            Column {
                Layout.fillWidth: true
                Text { width: parent.width; text: t.title; color: t.fg; font.weight: Font.DemiBold; font.pixelSize: 13; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 12; elide: Text.ElideRight }
                Text { width: parent.width; text: t.subtitle; color: t.fg; opacity: qp.v("subtitle", 0.72); visible: qp.v("showSubtitle", true)
                       font.pixelSize: 12; elide: Text.ElideRight }
            }
        }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onPressed: m => fx.trigger(m.x, m.y); onClicked: t.on = !t.on }
    }
}
