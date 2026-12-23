import QtQuick
import QtQuick.Templates as T
import Mocha

T.TabButton {
    id: b
    readonly property color scritta: checked ? Theme.accent : Theme.text
    implicitWidth: riga.implicitWidth + 28; implicitHeight: 28
    font.family: "Inter"; font.pixelSize: 14; font.weight: checked ? Font.DemiBold : Font.Normal
    opacity: enabled ? 1 : 0.45
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.name: text || T.ToolTip.text
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: height / 2; color: b.checked ? Theme.alpha(Theme.accent, 0.22) : b.hovered || b.visualFocus ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
        border.width: b.visualFocus ? 2 : 0; border.color: Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    }
    contentItem: Item {
        Row {
            id: riga
            anchors.centerIn: parent; spacing: 6
            Icona { visible: nome !== ""; nome: b.icon.name; px: 16; color: b.scritta; anchors.verticalCenter: parent.verticalCenter }
            Text { text: b.text; font: b.font; color: b.scritta; anchors.verticalCenter: parent.verticalCenter }
        }
    }
}
