import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha

// Scegli l'attivita': tre schede grandi al centro. Frecce + Invio, numeri 1-3, oppure clic.
Window {
    id: win
    width: 760; height: 260
    color: "transparent"
    title: "Attività"
    LayerShell.Window.scope: "mochaglass-activities"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorNone
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; row.forceActiveFocus() }
    property var items: api.items()
    property int sel: 0
    function pick(i) { api.start(items[i].key); Qt.quit() }

    Glass {
        anchors.fill: parent; anchors.margins: 14
        radius: 32; opacityLevel: 0.94
        scale: 0.94; opacity: 0
        Component.onCompleted: { scale = 1; opacity = 1 }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        RowLayout {
            id: row
            anchors.fill: parent; spacing: 12; focus: true
            Keys.onLeftPressed: win.sel = (win.sel + win.items.length - 1) % win.items.length
            Keys.onRightPressed: win.sel = (win.sel + 1) % win.items.length
            Keys.onReturnPressed: win.pick(win.sel)
            Keys.onEnterPressed: win.pick(win.sel)
            Keys.onEscapePressed: Qt.quit()
            Keys.onPressed: e => { const n = parseInt(e.text); if (n >= 1 && n <= win.items.length) win.pick(n - 1) }
            Repeater {
                model: win.items
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool on: win.sel === index
                    Layout.fillWidth: true; Layout.fillHeight: true; radius: 24
                    color: on ? Theme.alpha(Theme.accent, 0.24) : (ma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04))
                    border.width: on ? 2 : 0; border.color: Theme.accent
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 18; spacing: 8
                        Rectangle { width: 54; height: 54; radius: 18; color: Theme.alpha(Theme.accent, 0.2)
                            Ico { anchors.centerIn: parent; name: modelData.icona; px: 30 } }
                        Item { Layout.fillHeight: true }
                        Txt { text: modelData.nome; size: 20; font.weight: Font.Bold }
                        Txt { text: modelData.descrizione || ""; size: 12; alpha: 0.65; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Txt { anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 16; text: index + 1; size: 12; alpha: 0.4 }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onEntered: win.sel = index; onClicked: win.pick(index) }
                }
            }
        }
    }
}
