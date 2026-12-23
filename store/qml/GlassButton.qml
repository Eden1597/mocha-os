import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import "."

// Pulsante a pillola: "primary" pieno con l'accento, altrimenti vetro.
QQC2.AbstractButton {
    id: b
    property bool primary: false
    property bool danger: false
    property string iconName: ""
    readonly property color tint: danger ? Theme.red : win.accent
    implicitHeight: 36
    implicitWidth: row.implicitWidth + 32
    hoverEnabled: true
    opacity: enabled ? 1 : 0.45
    background: Rectangle {
        radius: height / 2
        color: b.primary ? (b.hovered ? Qt.lighter(b.tint, 1.12) : b.tint)
                         : (b.hovered ? Qt.alpha(b.tint, 0.20) : Theme.glass)
        border.width: b.activeFocus && !b.primary ? 2 : b.primary ? 0 : 1
        border.color: b.activeFocus ? win.accent : b.hovered ? Qt.alpha(b.tint, 0.6) : Theme.line
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
    }
    contentItem: Item {
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Kirigami.Icon {
                visible: b.iconName !== ""
                width: 16; height: 16
                anchors.verticalCenter: parent.verticalCenter
                source: b.iconName; isMask: true
                color: b.primary ? Theme.base : (b.danger ? Theme.red : Theme.text)
            }
            QQC2.Label {
                text: b.text
                anchors.verticalCenter: parent.verticalCenter
                color: b.primary ? Theme.base : (b.danger ? Theme.red : Theme.text)
                font.weight: Font.DemiBold
            }
        }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
