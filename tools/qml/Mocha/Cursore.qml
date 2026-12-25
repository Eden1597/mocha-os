import QtQuick

// Cursore fra `min` e `max`, a passi. `scelto` arriva quando si lascia, non a ogni pixel. Frecce da tastiera.
Item {
    id: c
    property real valore: 0
    property real min: 0
    property real max: 100
    property real passo: 1
    property string nome
    property real mostrato: valore       // quello sotto il dito, prima di lasciarlo
    signal scelto(real v)
    onValoreChanged: if (!ma.pressed) mostrato = valore
    implicitHeight: 28; implicitWidth: 220
    activeFocusOnTab: true
    Accessible.role: Accessible.Slider; Accessible.name: nome
    readonly property real parte: max > min ? Math.max(0, Math.min(1, (mostrato - min) / (max - min))) : 0
    function porta(v) { mostrato = Math.max(min, Math.min(max, min + Math.round((v - min) / passo) * passo)) }
    function tasto(d) { porta(mostrato + d * passo); attesa.restart() }
    Timer { id: attesa; interval: 350; onTriggered: if (c.mostrato !== c.valore) c.scelto(c.mostrato) }
    Keys.onLeftPressed: tasto(-1)
    Keys.onRightPressed: tasto(1)
    Rectangle { id: via; anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 6; radius: 3; color: Qt.rgba(1, 1, 1, 0.08) }
    Rectangle { anchors.verticalCenter: parent.verticalCenter; height: 6; radius: 3; color: Theme.accent; width: Math.max(8, via.width * c.parte) }
    Rectangle { width: 20; height: 20; radius: 10; color: "white"; anchors.verticalCenter: parent.verticalCenter
                border.width: 3; border.color: Qt.darker(Theme.accent, 1.15)
                x: Math.min(via.width - width, Math.max(0, via.width * c.parte - width / 2))
                Rectangle { visible: c.activeFocus; anchors.fill: parent; anchors.margins: -4; radius: 14; color: "transparent"; border.width: 2; border.color: Theme.accent } }
    MouseArea {
        id: ma
        anchors.fill: parent; cursorShape: Qt.PointingHandCursor; preventStealing: true
        function a(x) { c.porta(c.min + Math.max(0, Math.min(1, x / width)) * (c.max - c.min)) }
        onPressed: m => { c.forceActiveFocus(); a(m.x) }
        onPositionChanged: m => { if (pressed) a(m.x) }
        onReleased: if (c.mostrato !== c.valore) c.scelto(c.mostrato)
    }
}
