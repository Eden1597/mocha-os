import QtQuick
import QtQuick.Templates as T
import Mocha

T.Switch {
    id: s
    implicitWidth: text ? implicitContentWidth : 48
    implicitHeight: Math.max(36, implicitContentHeight)
    spacing: 10
    font.family: "Inter"; font.pixelSize: 14
    opacity: enabled ? 1 : 0.45
    Keys.onReturnPressed: { toggle(); toggled() }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    indicator: Rectangle {
        width: 48; height: 28; radius: 14
        x: 0; y: (s.height - height) / 2
        color: s.checked ? Theme.accent : Qt.rgba(1, 1, 1, 0.14)
        border.width: s.visualFocus ? 2 : 0; border.color: Theme.text
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Rectangle {
            width: 22; height: 22; radius: 11; y: 3
            x: 3 + s.visualPosition * 20
            color: s.checked ? Theme.crust : Theme.text
            Behavior on x { enabled: !s.down; NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        }
    }
    contentItem: Text {
        visible: s.text !== ""
        leftPadding: 48 + s.spacing; text: s.text; font: s.font; color: Theme.text; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }
}
