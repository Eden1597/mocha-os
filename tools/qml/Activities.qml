import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Scegli l'attivita': tre schede grandi al centro. Frecce + Invio, numeri 1-3, oppure clic.
Window {
    id: win
    width: 760; height: 440           // la scheda è al centro; sotto, il posto per le app che si aprono
    color: "transparent"
    title: Lingua.t("Attività")
    LayerShell.Window.scope: "mochaglass-activities"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorNone
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; row.forceActiveFocus() }
    property var items: api.items()
    property int sel: 0
    property var aperte: []         // le app dell'attività scelta: compaiono sotto, poi se ne va tutto
    property bool scelta: false
    property bool via: false
    function pick(i) { if (scelta) return; sel = i; scelta = true; aperte = api.start(items[i].key); aperte.length ? attesa.start() : Qt.quit() }
    Timer { id: attesa; interval: 1500; onTriggered: win.via = true }
    property real esce: 0           // 0 = qui, 1 = lontana: scheda e app si ritirano insieme
    SequentialAnimation { running: win.via
        NumberAnimation { target: win; property: "esce"; to: 1; duration: Theme.ms(260); easing.type: Easing.InCubic }
        ScriptAction { script: Qt.quit() } }

    Glass {
        id: scheda
        anchors.centerIn: parent; width: 736; height: 236; ariaOmbra: 10
        radius: 32; opacityLevel: 0.95
        property real k: 0.94
        property real vista: 0
        scale: k * (1 - 0.14 * win.esce); opacity: vista * (1 - win.esce)
        Component.onCompleted: { k = 1; vista = 1 }
        Behavior on k { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
        Behavior on vista { NumberAnimation { duration: Theme.ms(180) } }
        RowLayout {
            id: row
            anchors.fill: parent; spacing: 12; focus: true
            Keys.onLeftPressed: if (!win.scelta) win.sel = (win.sel + win.items.length - 1) % win.items.length
            Keys.onRightPressed: if (!win.scelta) win.sel = (win.sel + 1) % win.items.length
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
                        Rectangle { width: 54; height: 54; radius: 16; color: Theme.alpha(Theme.accent, 0.2)
                            Ico { anchors.centerIn: parent; name: modelData.icona; px: 30 } }
                        Item { Layout.fillHeight: true }
                        Txt { text: modelData.nome; size: 20; font.weight: Font.Bold }
                        Txt { text: modelData.descrizione || ""; size: 12; alpha: 0.65; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Txt { anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 16; text: index + 1; size: 12; alpha: 0.6 }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onEntered: if (!win.scelta) win.sel = index; onClicked: win.pick(index) }
                }
            }
        }
    }

    Row {
        anchors.horizontalCenter: parent.horizontalCenter; y: 350; spacing: 10
        Repeater {
            model: win.aperte
            Glass {
                id: app
                required property var modelData
                required property int index
                property real k: 0
                width: 230; height: 74; radius: 18; opacityLevel: 0.95; padding: 0; ariaOmbra: 10
                scale: (0.7 + 0.3 * k) * (1 - 0.3 * win.esce); opacity: Math.min(1, k * 2) * (1 - win.esce)
                SequentialAnimation { running: true
                    PauseAnimation { duration: 100 + app.index * 120 }
                    NumberAnimation { target: app; property: "k"; to: 1; duration: Theme.ms(400); easing.type: Easing.OutBack } }
                Ico { x: 15; anchors.verticalCenter: parent.verticalCenter; name: app.modelData.icona; px: 45 }
                Txt { x: 74; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 88; text: app.modelData.nome; display: true; size: 18; font.weight: Font.DemiBold }
            }
        }
    }
}
