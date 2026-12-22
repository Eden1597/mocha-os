import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Mocha

// Rinomina intelligente: scegli il modo, guarda l'anteprima, applica.
Window {
    id: win
    width: 760; height: 600
    visible: true
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.Window
    title: "Rinomina " + fileCount + " file"

    property string mode: api.photos() ? "data" : "numera"
    property var rows: []
    function refresh() { rows = api.preview(mode, label.text, start.value, find.text, repl.text) }
    Component.onCompleted: refresh()
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    Glass {
        anchors.fill: parent; anchors.margins: 14
        opacityLevel: 0.94
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        ColumnLayout {
            anchors.fill: parent; spacing: 14
            RowLayout {
                Layout.fillWidth: true
                Ico { name: "edit-rename"; px: 30 }
                Txt { Layout.fillWidth: true; text: "Rinomina " + fileCount + " file"; size: 28; display: true; font.weight: Font.Bold }
                Chiudi { onClicked: Qt.quit() }
            }
            // modi a pillola
            Flow {
                Layout.fillWidth: true; spacing: 8
                Repeater {
                    model: [["data", "Data di scatto"], ["numera", "Numera"], ["pulisci", "Pulisci nomi"], ["sostituisci", "Trova e sostituisci"]]
                    Btn { required property var modelData; text: modelData[1]; selected: win.mode === modelData[0]
                          onClicked: { win.mode = modelData[0]; win.refresh() } }
                }
            }
            // parametri
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                visible: win.mode !== "pulisci"
                component Field: TextField {
                    Layout.fillWidth: true; color: Theme.text; font.family: "Inter"; font.pixelSize: 14
                    placeholderTextColor: Theme.alpha(Theme.text, 0.6); leftPadding: 14
                    background: Rectangle { radius: 12; color: Qt.rgba(1, 1, 1, 0.06); border.width: parent.activeFocus ? 2 : 0; border.color: Theme.accent }
                    onTextChanged: win.refresh()
                }
                Field { id: label; visible: win.mode === "data" || win.mode === "numera"
                        placeholderText: win.mode === "data" ? "Descrizione facoltativa (es. Natale)" : "Nome di base (es. Vacanze)" }
                SpinBox { id: start; visible: win.mode === "numera"; from: 0; to: 99999; value: 1; editable: true; onValueChanged: win.refresh()
                    implicitWidth: 132; implicitHeight: 36; leftPadding: 36; rightPadding: 36
                    background: Rectangle { radius: height / 2; color: Qt.rgba(1, 1, 1, 0.07) }
                    contentItem: TextInput { text: start.displayText; color: Theme.text; font.pixelSize: 14; horizontalAlignment: Qt.AlignHCenter; verticalAlignment: Qt.AlignVCenter
                                             validator: start.validator; selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5) }
                    down.indicator: Rectangle { x: 3; y: 3; width: 30; height: 30; radius: 15; color: Qt.rgba(1, 1, 1, start.down.pressed ? 0.2 : start.down.hovered ? 0.13 : 0.06)
                                                Txt { anchors.centerIn: parent; text: "−"; size: 16 } }
                    up.indicator: Rectangle { x: start.width - 33; y: 3; width: 30; height: 30; radius: 15; color: Qt.rgba(1, 1, 1, start.up.pressed ? 0.2 : start.up.hovered ? 0.13 : 0.06)
                                              Txt { anchors.centerIn: parent; text: "+"; size: 16 } } }
                Field { id: find; visible: win.mode === "sostituisci"; placeholderText: "Trova" }
                Field { id: repl; visible: win.mode === "sostituisci"; placeholderText: "Sostituisci con" }
            }
            // anteprima
            Rectangle {
                Layout.fillWidth: true; Layout.fillHeight: true
                radius: 16; color: Qt.rgba(0, 0, 0, 0.22); clip: true
                ListView {
                    anchors.fill: parent; anchors.margins: 10
                    model: win.rows; spacing: 2
                    ScrollBar.vertical: ScrollBar {}
                    delegate: RowLayout {
                        required property var modelData
                        width: ListView.view.width; height: 30; spacing: 10
                        Txt { Layout.preferredWidth: parent.width * 0.44; text: modelData.old; alpha: 0.6; size: 13 }
                        Txt { text: "→"; color: Theme.accent; size: 13 }
                        Txt { Layout.fillWidth: true; text: modelData.new; size: 13; font.weight: modelData.same ? Font.Normal : Font.DemiBold
                              alpha: modelData.same ? 0.6 : 1 }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Txt { Layout.fillWidth: true; size: 12; alpha: 0.6
                      text: win.mode === "data" ? "Le foto vengono ordinate per data di scatto (dall'EXIF, altrimenti data di modifica)."
                          : win.mode === "pulisci" ? "Minuscole, senza accenti, trattini al posto di spazi e simboli." : "" }
                Btn { text: "Annulla"; onClicked: Qt.quit() }
                Btn { text: "Rinomina"; primary: true; onClicked: { api.apply(win.mode, label.text, start.value, find.text, repl.text); Qt.quit() } }
            }
        }
    }
}
