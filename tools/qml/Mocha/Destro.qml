import QtQuick

// Dentro un TextInput o un TextEdit: `Destro {}`. Il menu nasce solo al primo clic.
MouseArea {
    id: d
    property var campo: parent
    property var menu
    anchors.fill: parent
    acceptedButtons: Qt.RightButton; cursorShape: Qt.IBeamCursor
    onPressed: mouse => {
        campo.forceActiveFocus()
        if (!menu) menu = Qt.createComponent("MenuTesto.qml").createObject(d, { campo: campo })
        menu.popup(d, mouse.x, mouse.y)
    }
}
