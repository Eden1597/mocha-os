import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Una domanda breve: poche voci da scegliere, o una riga da scrivere. La apre `mt.py domanda`.
Window {
    id: win
    width: 480; height: colonna.implicitHeight + 76
    visible: true
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.Window
    title: d.titolo
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    function rispondi(v) { if (v === "") return; api.risposta(v); Qt.quit() }
    Component.onCompleted: { api.aperta(); if (d.campo) campo.prendiFuoco(); else { const i = Math.max(0, d.voci.findIndex(v => v.v === d.adesso)); if (elenco.itemAt(i)) elenco.itemAt(i).forceActiveFocus() } }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata { icona: d.icona; titolo: d.titolo; onChiudi: Qt.quit() }
            Txt { visible: text !== ""; Layout.fillWidth: true; text: d.testo; textFormat: Text.PlainText; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; elide: Text.ElideNone; lineHeight: 1.2 }
            Flow {
                visible: !d.campo; Layout.fillWidth: true; spacing: 8
                Repeater {
                    id: elenco
                    model: d.voci
                    Btn {
                        id: v
                        required property var modelData
                        required property int index
                        text: modelData.t; activeFocusOnTab: true
                        width: Math.min(implicitWidth, colonna.width)
                        onClicked: win.rispondi(modelData.v)
                        Keys.onRightPressed: elenco.itemAt((index + 1) % elenco.count).forceActiveFocus()
                        Keys.onLeftPressed: elenco.itemAt((index + elenco.count - 1) % elenco.count).forceActiveFocus()
                    }
                }
            }
            Campo { id: campo; visible: d.campo; Layout.fillWidth: true; nome: d.testo; text: d.scrivi; onAccettato: win.rispondi(text.trim()) }
            RowLayout {
                visible: d.campo; Layout.fillWidth: true; spacing: 8
                Item { Layout.fillWidth: true }
                Btn { text: Lingua.t("Annulla"); activeFocusOnTab: true; onClicked: Qt.quit() }
                Btn { text: d.azione; primary: true; activeFocusOnTab: true; enabled: campo.text.trim() !== ""; opacity: enabled ? 1 : 0.45; onClicked: win.rispondi(campo.text.trim()) }
            }
        }
    }
}
