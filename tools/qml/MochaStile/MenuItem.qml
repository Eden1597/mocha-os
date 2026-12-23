import QtQuick
import QtQuick.Templates as T
import Mocha

T.MenuItem {
    id: v
    readonly property color scritta: /^edit-delete/.test(icon.name) ? Theme.red : Theme.text
    implicitWidth: riga.implicitWidth + 28
    implicitHeight: 36
    font.family: "Inter"; font.pixelSize: 14
    opacity: enabled ? 1 : 0.45
    background: Rectangle { radius: 10; color: v.highlighted ? Qt.rgba(1, 1, 1, 0.08) : "transparent" }
    contentItem: Item {
        Row {
            id: riga
            x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 12
            Icona { visible: nome !== "" || v.checkable; nome: v.icon.name || (v.checked ? "checkmark" : ""); color: v.scritta; anchors.verticalCenter: parent.verticalCenter }
            Text { text: v.text.replace(/&(?=\S)/, ""); font: v.font; color: v.scritta; anchors.verticalCenter: parent.verticalCenter }
        }
    }
}
