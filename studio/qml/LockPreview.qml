import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Controls as QQC2
import Qt5Compat.GraphicalEffects

// Anteprima in scala della lockscreen: schermo logico 2560×1440 rimpicciolito.
// Orologio e aurora sono i file veri della lockscreen; avatar e campo password sono imitati.
Item {
    id: pv
    property bool awake: false
    readonly property var s: studio.lockStyle
    readonly property color accent: win.accentNow
    function v(k, d) { const x = s[k]; return (x === undefined || x === null) ? d : x }
    clip: true

    Rectangle { anchors.fill: parent; radius: 14; color: "#11111b" }

    Item {
        id: screen
        width: 2560; height: 1440
        scale: pv.width / 2560
        transformOrigin: Item.TopLeft

        Image {
            id: wall
            anchors.fill: parent
            source: win.lockWall
            fillMode: Image.PreserveAspectCrop
            sourceSize.width: 1280
            asynchronous: true
        }
        FastBlur { anchors.fill: wall; source: wall; radius: 64; opacity: pv.awake ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 300 * Kirigami.Units.longDuration / 250 } } }

        Loader {
            anchors.fill: parent
            active: pv.v("aurora_visible", true) !== false
            source: studio.lockDir + "/Aurora.qml"
            opacity: pv.awake ? pv.v("aurora_awake", 0.85) : pv.v("aurora_idle", 1)
            onLoaded: { item.st = Qt.binding(() => pv.s); item.accentOverride = Qt.binding(() => pv.accent) }
        }
        Rectangle { anchors.fill: parent; color: "black"; opacity: pv.v("bg_dim", 0) }

        // ---- utente e password (imitazione dei file veri)
        Column {
            id: userBlock
            visible: pv.awake
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height / 2 - avatar.height / 2 - 40
            spacing: 18
            Rectangle {
                id: avatar
                visible: pv.v("avatar_visible", true)
                anchors.horizontalCenter: parent.horizontalCenter
                width: pv.v("avatar_size", 112); height: width; radius: width / 2
                color: "#313244"; border.width: 2; border.color: Qt.rgba(1, 1, 1, 0.3)
                Text { anchors.centerIn: parent; text: "C"; color: "#cdd6f4"; font.pixelSize: parent.width * 0.42; font.weight: Font.DemiBold }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Cristiano"; color: "#cdd6f4"
                font.pointSize: pv.v("avatar_nameSize", 0) > 0 ? pv.v("avatar_nameSize", 0) : 15
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: pv.v("btn_gap", 10)
                Rectangle {
                    width: Math.max(pv.v("pw_width", 0) || 300, 200); height: pv.v("pw_height", 48)
                    radius: Math.min(pv.v("pw_radius", 24), height / 2)
                    color: pv.v("pw_bgFocus", "#9e12121c")
                    border.width: pv.v("pw_focusBorder", 2)
                    border.color: pv.v("pw_focusMode", "accent") === "accent" ? pv.accent : pv.v("pw_focusColor", "#80d7f0")
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: pv.v("pw_padX", 22)
                        text: pv.v("pw_placeholder", "Password")
                        color: pv.v("pw_text", "#cdd6f4"); opacity: 0.55
                        font.pointSize: pv.v("pw_textSize", 0) > 0 ? pv.v("pw_textSize", 0) : 11
                    }
                }
                Rectangle {
                    visible: pv.v("btn_visible", true)
                    readonly property string mode: pv.v("btn_colorMode", "accent")
                    readonly property string shape: pv.v("btn_shape", "circle")
                    width: pv.v("pw_height", 48); height: width
                    radius: shape === "circle" ? width / 2 : shape === "rounded" ? width * 0.28 : 4
                    color: mode === "accent" ? pv.accent : mode === "glass" ? Qt.rgba(1, 1, 1, 0.14) : pv.v("btn_color", "#80d7f0")
                    border.width: mode === "glass" ? 1 : 0; border.color: Qt.rgba(1, 1, 1, 0.25)
                    Text { anchors.centerIn: parent; text: "➜"; color: pv.v("btn_icon", "#11111b"); font.pixelSize: pv.v("btn_iconSize", 22) }
                }
            }
        }

        // ---- orologio vero, posizionato come nella lockscreen
        Loader {
            id: clockLoader
            active: pv.v("clock_visible", true) !== false
            source: studio.lockDir + "/ModernClock.qml"
            onLoaded: { item.st = Qt.binding(() => pv.s); item.accentOverride = Qt.binding(() => pv.accent) }
            readonly property string anchorMode: pv.v("clock_anchor", "auto")
            readonly property string alignMode: pv.v("clock_align", "center")
            readonly property real edge: pv.v("clock_margin", 80)
            readonly property real autoY: (userBlock.y) / 2 - height / 2
            x: (alignMode === "left" ? edge : alignMode === "right" ? screen.width - width - edge : (screen.width - width) / 2) + pv.v("clock_offsetX", 0)
            y: (anchorMode === "top" ? edge : anchorMode === "center" ? (screen.height - height) / 2
                : anchorMode === "bottom" ? screen.height - height - edge : autoY) + pv.v("clock_offsetY", 0)
            scale: pv.awake ? pv.v("clock_awakeScale", 1) : 1
            Behavior on scale { NumberAnimation { duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            layer.enabled: pv.v("clock_shadow", true) !== false
            layer.effect: DropShadow {
                radius: pv.v("clock_shadowRadius", 7); samples: 17
                verticalOffset: pv.v("clock_shadowY", 0.8)
                color: pv.v("clock_shadowColor", Qt.rgba(0, 0, 0, 0.7))
            }
        }
    }

    Text {
        visible: !win.lockWall
        anchors.centerIn: parent
        text: "Sfondo della schermata di blocco non trovato"; color: "#a6adc8"
    }
}
