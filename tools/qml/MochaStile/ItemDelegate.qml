import QtQuick
import QtQuick.Templates as T
import Mocha

T.ItemDelegate {
    id: d
    property bool scelta: false             // la voce di adesso, in un elenco a comparsa
    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: 38
    leftPadding: 12; rightPadding: scelta ? 34 : 12
    font.family: "Inter"; font.pixelSize: 14; font.weight: scelta ? Font.DemiBold : Font.Normal
    opacity: enabled ? 1 : 0.45
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: 10; color: d.highlighted || d.hovered || d.visualFocus ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
        Text { visible: d.scelta; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: "✓"; font.pixelSize: 14; color: Theme.accent }
    }
    contentItem: Row {
        spacing: 10
        Icona { visible: nome !== ""; nome: d.icon.name; color: Theme.text; anchors.verticalCenter: parent.verticalCenter }
        Text { text: d.text; font: d.font; color: Theme.text; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
               width: Math.min(implicitWidth, Math.max(0, d.width - d.leftPadding - d.rightPadding - (d.icon.name !== "" ? 28 : 0))) }
    }
}
