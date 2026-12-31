import QtQuick
import "Lingua.js" as Lingua

// La X di tutti gli strumenti: tonda, disegnata (l'icona del tema era un pallino rosso), si accende al passaggio.
Rectangle {
    id: c
    signal clicked()
    property real lato: 36
    implicitWidth: lato; implicitHeight: lato; radius: height / 2
    color: ma.containsMouse || activeFocus ? Theme.alpha(Theme.red, 0.22) : Qt.rgba(1, 1, 1, 0.06)
    border.width: activeFocus ? 2 : 0; border.color: Theme.red
    scale: ma.pressed ? 0.94 : 1
    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Chiudi")
    // Invio e Spazio premono questo pulsante, anche dove la finestra li usa come scorciatoia
    Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space
    Keys.onReturnPressed: c.clicked()
    Keys.onEnterPressed: c.clicked()
    Keys.onSpacePressed: c.clicked()
    Repeater {
        model: [45, -45]
        Rectangle {
            required property real modelData
            anchors.centerIn: parent; rotation: modelData
            width: c.lato * 0.36; height: Math.max(2, c.lato * 0.055); radius: height / 2; antialiasing: true
            color: ma.containsMouse || c.activeFocus ? Theme.red : Theme.text
            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        }
    }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.clicked() }
}
