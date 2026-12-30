import QtQuick
import org.kde.kirigami as Kirigami

// Uso da tastiera di un pulsante: Tab ci arriva, Invio e Spazio premono, un bordo dice dove sei. Il mouse resta al MouseArea di sempre.
Item {
    id: p
    property string nome
    property real raggio: parent && parent.radius !== undefined ? parent.radius : 12
    property color tinta: Kirigami.Theme.highlightColor
    signal premuto()
    anchors.fill: parent
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: nome
    Accessible.onPressAction: premuto()
    Keys.onReturnPressed: e => { if (!e.isAutoRepeat) premuto() }
    Keys.onEnterPressed: e => { if (!e.isAutoRepeat) premuto() }
    Keys.onSpacePressed: e => { if (!e.isAutoRepeat) premuto() }
    Rectangle { visible: p.activeFocus; anchors.fill: parent; anchors.margins: -3; radius: p.raggio + 3; color: "transparent"; border.width: 2; border.color: p.tinta }
}
