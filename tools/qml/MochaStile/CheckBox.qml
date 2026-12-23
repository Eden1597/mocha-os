import QtQuick
import QtQuick.Templates as T
import Mocha

T.CheckBox {
    id: c
    implicitWidth: text ? implicitContentWidth : 22
    implicitHeight: Math.max(28, implicitContentHeight)
    spacing: 10
    font.family: "Inter"; font.pixelSize: 14
    opacity: enabled ? 1 : 0.45
    Keys.onReturnPressed: { toggle(); toggled() }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    indicator: Rectangle {
        width: 22; height: 22; radius: 7
        x: 0; y: (c.height - height) / 2
        color: c.checkState !== Qt.Unchecked ? Theme.accent : "transparent"
        border.width: c.visualFocus || c.checkState === Qt.Unchecked ? 2 : 0
        border.color: c.visualFocus ? Theme.text : Qt.rgba(1, 1, 1, 0.3)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Text { anchors.centerIn: parent; visible: c.checkState !== Qt.Unchecked; text: c.checkState === Qt.Checked ? "✓" : "–"; color: Theme.crust; font.pixelSize: 14; font.weight: Font.Bold }
    }
    contentItem: Text {
        visible: c.text !== ""
        leftPadding: 22 + c.spacing; text: c.text; font: c.font; color: Theme.text; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }
}
