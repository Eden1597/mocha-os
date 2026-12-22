/*
    Mocha OS — pulsante tondo in vetro per la schermata Spegni/Riavvia/Esci.
    Stessa interfaccia del pulsante di sistema (icon.name, text con "&", clicked, KeyNavigation).
*/
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

import "timer.js" as AutoTriggerTimer

QQC2.AbstractButton {
    id: btn
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Complementary

    property bool danger: icon.name.indexOf("shutdown") >= 0
    property bool subtle: icon.name === "dialog-cancel"
    readonly property bool lit: activeFocus || hovered
    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property string label: text.replace(/&(?!&)/, "")
    // ingresso a cascata: ogni pulsante parte un po' dopo il precedente
    property int order: 0

    implicitWidth: 120
    implicitHeight: 150
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus

    Accessible.name: label
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
    Keys.onPressed: (event) => {
        AutoTriggerTimer.cancelAutoTrigger();
        event.accepted = false;
    }

    opacity: 0
    transform: Translate { id: rise; y: 24 }
    Component.onCompleted: intro.start()
    SequentialAnimation {
        id: intro
        PauseAnimation { duration: (140 + btn.order * 55) * Kirigami.Units.longDuration / 250 }
        ParallelAnimation {
            NumberAnimation { target: btn; property: "opacity"; to: 1; duration: 260 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
            NumberAnimation { target: rise; property: "y"; to: 0; duration: 420 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutBack; easing.overshoot: 1.3 }
        }
    }

    contentItem: Item {}
    background: Item {
        Rectangle {
            id: disc
            width: btn.subtle ? 64 : 88
            height: width
            radius: width / 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: btn.subtle ? 12 : 0
            scale: btn.pressed ? 0.93 : (btn.lit ? 1.07 : 1)
            Behavior on scale { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            color: btn.lit ? (btn.danger ? Qt.rgba(0.95, 0.55, 0.66, 0.30) : Qt.alpha(btn.accent, 0.30))
                           : Qt.rgba(1, 1, 1, btn.subtle ? 0.06 : 0.10)
            border.width: btn.lit ? 2 : 1
            border.color: btn.lit ? (btn.danger ? "#f38ba8" : btn.accent) : Qt.rgba(1, 1, 1, 0.16)
            Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
            Behavior on border.color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }

            // alone esterno quando il pulsante è attivo
            Rectangle {
                anchors.centerIn: parent
                width: parent.width + 18; height: width; radius: width / 2
                color: "transparent"
                border.width: 6
                border.color: btn.danger ? "#f38ba8" : btn.accent
                opacity: btn.lit ? 0.18 : 0
                Behavior on opacity { NumberAnimation { duration: 220 * Kirigami.Units.longDuration / 250 } }
            }

            Kirigami.Icon {
                anchors.centerIn: parent
                width: btn.subtle ? 26 : 38
                height: width
                source: btn.icon.name + "-symbolic"
                fallback: btn.icon.name
                isMask: true
                color: btn.lit ? "#ffffff" : Qt.rgba(1, 1, 1, 0.88)
            }
        }
        Text {
            anchors.top: disc.bottom
            anchors.topMargin: 14
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width + 20
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: btn.label
            color: "#ffffff"
            opacity: btn.lit ? 1 : 0.75
            font.family: "Inter"
            font.pointSize: btn.subtle ? 10 : 11.5
            font.weight: btn.lit ? Font.DemiBold : Font.Normal
            Behavior on opacity { NumberAnimation { duration: 160 * Kirigami.Units.longDuration / 250 } }
        }
    }
}
