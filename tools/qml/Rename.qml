import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Rinomina intelligente: scegli il modo, guarda l'anteprima, applica.
Window {
    id: win
    width: 760; height: 600
    visible: true
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.Window
    title: Lingua.t("Rinomina %1 file", fileCount)

    property string mode: api.photos() ? "data" : "numera"
    property var rows: []
    function refresh() { rows = api.preview(mode, label.text, start.value, find.text, repl.text) }
    function scrivi() { if (mode === "sostituisci") find.forceActiveFocus(); else if (mode !== "pulisci") label.forceActiveFocus() }
    function applica() { api.apply(mode, label.text, start.value, find.text, repl.text); Qt.quit() }
    Component.onCompleted: { refresh(); scrivi() }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        ColumnLayout {
            anchors.fill: parent; spacing: 16
            Testata { icona: "edit-rename"; titolo: Lingua.t("Rinomina %1 file", fileCount); onChiudi: Qt.quit() }
            // modi a pillola
            Flow {
                Layout.fillWidth: true; spacing: 8
                Repeater {
                    model: [["data", Lingua.t("Data di scatto")], ["numera", Lingua.t("Numera")], ["pulisci", Lingua.t("Pulisci nomi")], ["sostituisci", Lingua.t("Trova e sostituisci")]]
                    Btn { required property var modelData; text: modelData[1]; selected: win.mode === modelData[0]
                          onClicked: { win.mode = modelData[0]; win.refresh(); win.scrivi() } }
                }
            }
            // parametri
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                visible: win.mode !== "pulisci"
                component Field: TextField {
                    id: cam; selectionColor: Theme.alpha(Theme.accent, 0.5); ContextMenu.menu: MenuTesto { campo: cam }
                    Layout.fillWidth: true; implicitHeight: 40; color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo)
                    placeholderTextColor: Theme.alpha(Theme.text, 0.6); leftPadding: 14
                    background: Rectangle { radius: 16; color: Qt.rgba(0, 0, 0, 0.25); border.width: parent.activeFocus ? 2 : 0; border.color: Theme.accent }
                    onTextChanged: win.refresh()
                    onAccepted: win.applica()
                }
                Field { id: label; visible: win.mode === "data" || win.mode === "numera"
                        placeholderText: win.mode === "data" ? Lingua.t("Descrizione facoltativa (es. Natale)") : Lingua.t("Nome di base (es. Vacanze)") }
                SpinBox { id: start; visible: win.mode === "numera"; from: 0; to: 99999; value: 1; editable: true; onValueChanged: win.refresh()
                    implicitWidth: 136; implicitHeight: 40; leftPadding: 36; rightPadding: 36
                    background: Rectangle { radius: height / 2; color: Qt.rgba(1, 1, 1, 0.07) }
                    contentItem: TextInput { Destro {} text: start.displayText; color: Theme.text; font.pixelSize: Math.round(14 * Theme.testo); horizontalAlignment: Qt.AlignHCenter; verticalAlignment: Qt.AlignVCenter
                                             validator: start.validator; selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5) }
                    down.indicator: Rectangle { x: 5; y: 5; width: 30; height: 30; radius: 15; color: Qt.rgba(1, 1, 1, start.down.pressed ? 0.2 : start.down.hovered ? 0.13 : 0.06)
                                                Txt { anchors.centerIn: parent; text: "−"; size: 16 } }
                    up.indicator: Rectangle { x: start.width - 35; y: 5; width: 30; height: 30; radius: 15; color: Qt.rgba(1, 1, 1, start.up.pressed ? 0.2 : start.up.hovered ? 0.13 : 0.06)
                                              Txt { anchors.centerIn: parent; text: "+"; size: 16 } } }
                Field { id: find; visible: win.mode === "sostituisci"; placeholderText: Lingua.t("Trova") }
                Field { id: repl; visible: win.mode === "sostituisci"; placeholderText: Lingua.t("Sostituisci con") }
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
                      text: win.mode === "data" ? Lingua.t("Le foto vengono ordinate per data di scatto (dall'EXIF, altrimenti data di modifica).")
                          : win.mode === "pulisci" ? Lingua.t("Minuscole, senza accenti, trattini al posto di spazi e simboli.") : "" }
                Btn { text: Lingua.t("Annulla"); onClicked: Qt.quit() }
                Btn { text: Lingua.t("Rinomina"); primary: true; onClicked: win.applica() }
            }
        }
    }
}
