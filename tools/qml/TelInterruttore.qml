import QtQuick
import Mocha

// Interruttore della finestra «Telefono».
Rectangle {
    id: it
    property bool acceso
    signal premuto()
    implicitWidth: 42; implicitHeight: 24; radius: 12; color: acceso ? Theme.accent : Qt.rgba(1, 1, 1, 0.14)
    activeFocusOnTab: true
    border.width: activeFocus ? 2 : 0; border.color: acceso ? Theme.text : Theme.accent
    Keys.onSpacePressed: premuto()
    Keys.onReturnPressed: premuto()
    Accessible.role: Accessible.CheckBox; Accessible.checked: acceso
    Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
    Rectangle { y: 3; x: it.acceso ? 21 : 3; width: 18; height: 18; radius: 9; color: it.acceso ? Theme.crust : Theme.subtext
                Behavior on x { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } } }
    MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: it.premuto() }
}
