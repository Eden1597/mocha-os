import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha

// Pillola al centro: 4 disposizioni degli schermi. Frecce + Invio, oppure clic. Esc chiude.
Window {
    id: win
    width: 720; height: 190
    color: "transparent"
    title: "Schermi"
    LayerShell.Window.scope: "mochaglass-screens"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorNone
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; row.forceActiveFocus() }

    property string cur: api.current()
    property var opts: [["entrambi", "Entrambi", "Schermo esteso"], ["principale", "Solo principale", api.names()[0]],
                        ["duplica", "Duplica", "Stessa immagine"], ["secondo", "Solo secondo", api.names()[1]]]
    property int sel: Math.max(0, opts.findIndex(o => o[0] === cur))
    function pick(i) { api.choose(opts[i][0]); Qt.quit() }
    Timer { interval: 12000; running: true; onTriggered: Qt.quit() }    // se lasciata aperta

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95
        scale: 0.94; opacity: 0
        Component.onCompleted: { scale = 1; opacity = 1 }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        RowLayout {
            id: row
            anchors.fill: parent; spacing: 10
            focus: true
            Keys.onLeftPressed: win.sel = (win.sel + 3) % 4
            Keys.onRightPressed: win.sel = (win.sel + 1) % 4
            Keys.onReturnPressed: win.pick(win.sel)
            Keys.onEnterPressed: win.pick(win.sel)
            Keys.onEscapePressed: Qt.quit()
            Repeater {
                model: win.opts
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool on: win.sel === index
                    Layout.fillWidth: true; Layout.fillHeight: true; radius: 20
                    color: on ? Theme.alpha(Theme.accent, 0.25) : (ma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04))
                    border.width: on ? 2 : 0; border.color: Theme.accent
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    Column {
                        anchors.centerIn: parent; spacing: 8
                        // disegnino dei due schermi
                        Item {
                            width: 84; height: 44; anchors.horizontalCenter: parent.horizontalCenter
                            readonly property string k: modelData[0]
                            Rectangle { x: parent.k === "duplica" ? 18 : 0; y: parent.k === "duplica" ? 6 : 6; width: 40; height: 28; radius: 5
                                        color: parent.k === "secondo" ? "transparent" : Theme.alpha(Theme.accent, parent.k === "duplica" ? 0.5 : 0.9)
                                        border.width: 2; border.color: parent.k === "secondo" ? Theme.overlay : Theme.accent }
                            Rectangle { x: parent.k === "duplica" ? 26 : 44; y: parent.k === "duplica" ? 12 : 6; width: 40; height: 28; radius: 5
                                        color: parent.k === "principale" ? "transparent" : Theme.alpha(Theme.accent, 0.9)
                                        border.width: 2; border.color: parent.k === "principale" ? Theme.overlay : Theme.accent }
                        }
                        Txt { text: modelData[1]; size: 14; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
                        Txt { text: modelData[2]; size: 12; alpha: 0.6; anchors.horizontalCenter: parent.horizontalCenter }
                    }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onEntered: win.sel = index; onClicked: win.pick(index) }
                }
            }
        }
    }
}
