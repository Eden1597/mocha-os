import QtQuick

// L'interruttore di tutte le finestre: 48×28, si usa anche da tastiera.
Rectangle {
    id: sw
    property bool on: false
    property string nome                 // per chi usa la lettura dello schermo
    signal toggled(bool v)
    implicitWidth: 48; implicitHeight: 28; radius: 14
    color: on ? Theme.accent : Qt.rgba(1, 1, 1, 0.14)
    border.width: activeFocus ? 2 : 0; border.color: Theme.text
    activeFocusOnTab: true
    Accessible.role: Accessible.CheckBox; Accessible.name: nome; Accessible.checked: on
    Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space
    Keys.onEnterPressed: sw.toggled(!sw.on)
    Keys.onSpacePressed: sw.toggled(!sw.on)
    Keys.onReturnPressed: sw.toggled(!sw.on)
    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    Rectangle { width: 22; height: 22; radius: 11; y: 3; x: sw.on ? sw.width - width - 3 : 3; color: sw.on ? Theme.crust : Theme.text
        Behavior on x { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } } }
    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: sw.toggled(!sw.on) }
}
