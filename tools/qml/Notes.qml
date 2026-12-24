import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Mocha

// Note veloci: scrivi e Invio per aggiungere; clic sul cerchio per spuntare.
ApplicationWindow {
    id: win
    width: 440; height: misura.alta
    visible: true
    color: "transparent"
    title: "Note veloci"
    flags: Qt.Window | Qt.FramelessWindowHint
    property var notes: api.notes()
    function reload() { const n = api.notes(); if (JSON.stringify(n) !== JSON.stringify(notes)) notes = n }     // uguale: l'elenco resta dov'è
    Timer { interval: 3000; running: true; repeat: true; onTriggered: win.reload() }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 560; serve: colonna.implicitHeight }
        ColumnLayout {
            id: colonna
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-note"; titolo: "Note"; onChiudi: Qt.quit()
                Btn { visible: win.notes.some(n => n.done); text: "Togli le fatte"; danger: true; conferma: true; size: 13; onClicked: { api.clean(); win.reload() } }
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 46; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                border.width: input.activeFocus ? 2 : 0; border.color: Theme.accent
                TextField {
                    id: input
                    anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
                    placeholderText: "Scrivi una nota e premi Invio"
                    placeholderTextColor: Theme.alpha(Theme.text, 0.6)
                    color: Theme.text; font.family: "Inter"; font.pixelSize: 14
                    background: null; focus: true; selectionColor: Theme.alpha(Theme.accent, 0.5); ContextMenu.menu: MenuTesto { campo: input }
                    onAccepted: { if (text.trim() !== "") { api.add(text); text = ""; win.reload() } }
                }
            }
            ListView {
                Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: Math.max(80, contentHeight)
                clip: true; spacing: 6
                model: win.notes
                add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(180) } }
                delegate: Rectangle {
                    required property var modelData
                    width: ListView.view.width; height: Math.max(48, t.implicitHeight + 24); radius: 16
                    color: ma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04)
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true }
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                        Rectangle {
                            width: 22; height: 22; radius: 11
                            color: modelData.done ? Theme.accent : "transparent"
                            border.width: 2; border.color: modelData.done ? Theme.accent : Theme.overlay
                            Txt { anchors.centerIn: parent; visible: modelData.done; text: "✓"; size: 13; color: Theme.crust; font.weight: Font.Bold }
                            MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                        onClicked: { api.toggle(modelData.id); win.reload() } }
                        }
                        Txt { id: t; Layout.fillWidth: true; text: modelData.text; size: 14; wrapMode: Text.WordWrap
                              alpha: modelData.done ? 0.6 : 1; font.strikeout: modelData.done }
                        Txt { id: via; visible: ma.containsMouse || sicura; text: sicura ? "Sicuro?" : "✕"; size: 13; alpha: sicura ? 1 : 0.6; color: sicura ? Theme.red : Theme.text
                              property bool sicura: false; property double chiesto: 0      // una nota non ancora fatta non si perde con un clic solo
                              Timer { id: ripensa; interval: 3000; onTriggered: via.sicura = false }
                              MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                          onClicked: { if (!modelData.done && !via.sicura) { via.sicura = true; via.chiesto = Date.now(); ripensa.restart() }
                                                       else if (Date.now() - via.chiesto > 450) { api.remove(modelData.id); win.reload() } } } }
                    }
                }
                Txt { anchors.centerIn: parent; visible: win.notes.length === 0; size: 13; alpha: 0.6
                      text: "Nessuna nota. Anche da Hover: «nota comprare il latte»" }
            }
        }
    }
}
