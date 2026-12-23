import QtQuick
import QtQuick.Templates as T
import Mocha

T.ToolButton {
    id: b
    readonly property bool soloIcona: display === T.AbstractButton.IconOnly || text === ""
    implicitWidth: soloIcona ? 36 : riga.implicitWidth + 24
    implicitHeight: 36
    font.family: "Inter"; font.pixelSize: 14; font.weight: Font.DemiBold
    opacity: enabled ? 1 : 0.45
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.name: text || T.ToolTip.text
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: height / 2
        color: b.checked ? Theme.alpha(Theme.accent, 0.22) : b.hovered || b.visualFocus ? Qt.rgba(1, 1, 1, 0.12) : "transparent"
        border.width: b.visualFocus ? 2 : 0; border.color: Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    }
    contentItem: Item {
        Row {
            id: riga
            anchors.centerIn: parent; spacing: 8
            Icona { visible: nome !== ""; nome: b.icon.name; color: Theme.text; anchors.verticalCenter: parent.verticalCenter }
            Text { visible: !b.soloIcona; text: b.text; font: b.font; color: Theme.text; anchors.verticalCenter: parent.verticalCenter }
        }
    }
}
