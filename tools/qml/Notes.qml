import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Note veloci: scrivi e Invio per aggiungere; clic sul cerchio per spuntare.
Strumento {
    id: win
    title: Lingua.t("Note veloci")
    property var notes: api.notes()
    readonly property var daFare: notes.filter(n => !n.done)
    property string fuoco            // la nota appena segnata da tastiera: l'elenco si rifà, il punto resta
    function dopo(id) {              // tolta una nota da tastiera si passa alla vicina, o al campo se era l'ultima
        const i = notes.findIndex(n => n.id === id), v = notes[i + 1] || notes[i - 1]
        if (v) fuoco = v.id; else input.forceActiveFocus()
    }
    function reload() { const n = api.notes(); if (JSON.stringify(n) === JSON.stringify(notes)) return     // uguale: l'elenco resta dov'è
        const y = elenco.contentY; notes = n; elenco.forceLayout()
        elenco.contentY = Math.max(0, Math.min(y, elenco.contentHeight - elenco.height))
        const i = notes.findIndex(x => x.id === fuoco); if (i >= 0) elenco.positionViewAtIndex(i, ListView.Contain)
        Qt.callLater(() => fuoco = "") }
    Timer { interval: 3000; running: true; repeat: true; onTriggered: win.reload() }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: Qt.quit() }

    Foglio {
        anchors.fill: parent
        Altezza { id: misura; massima: 560; serve: colonna.implicitHeight }
        ColumnLayout {
            id: colonna
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-note"; titolo: Lingua.t("Note"); sotto: win.daFare.length === 0 ? Lingua.t("Niente da fare") : win.daFare.length === 1 ? Lingua.t("1 da fare") : Lingua.t("%1 da fare", win.daFare.length); onChiudi: Qt.quit()
                Btn { visible: win.notes.some(n => n.done); text: Lingua.t("Togli le fatte"); danger: true; conferma: true; size: 13; onClicked: { api.clean(); win.reload() } }
            }
            Protagonista {
                visible: win.daFare.length > 0
                sopra: Lingua.t("Adesso"); titolo: win.daFare.length ? win.daFare[0].text : ""
                Btn { inverso: true; primary: true; text: Lingua.t("Fatto"); onClicked: { api.toggle(win.daFare[0].id); win.reload() } }
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 46; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                border.width: input.activeFocus ? 2 : 0; border.color: Theme.accent
                TextField {
                    id: input
                    anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
                    placeholderText: Lingua.t("Scrivi una nota e premi Invio")
                    placeholderTextColor: Theme.alpha(Theme.text, 0.6)
                    color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo)
                    background: null; focus: true; selectionColor: Theme.alpha(Theme.accent, 0.5); ContextMenu.menu: MenuTesto { campo: input }
                    onAccepted: { if (text.trim() !== "") { api.add(text); text = ""; win.reload() } }
                }
            }
            ListView {
                id: elenco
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
                            Tocca { id: fatta; hoverEnabled: false; nome: (modelData.done ? Lingua.t("Da rifare: ") : Lingua.t("Fatta: ")) + modelData.text; raggio: 17; Component.onCompleted: if (win.fuoco === modelData.id) { win.fuoco = ""; Qt.callLater(() => fatta.forceActiveFocus()) } anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                        onClicked: { if (activeFocus) win.fuoco = modelData.id; api.toggle(modelData.id); win.reload() } }
                        }
                        Txt { id: t; Layout.fillWidth: true; text: modelData.text; size: 14; wrapMode: Text.WordWrap
                              alpha: modelData.done ? 0.6 : 1; font.strikeout: modelData.done }
                        Txt { id: via; visible: ma.containsMouse || sicura || fatta.activeFocus || togli.activeFocus; text: sicura ? Lingua.t("Sicuro?") : "✕"; size: 13; alpha: sicura ? 1 : 0.6; color: sicura ? Theme.red : Theme.text
                              property bool sicura: false; property double chiesto: 0      // una nota non ancora fatta non si perde con un clic solo
                              Timer { id: ripensa; interval: 3000; onTriggered: via.sicura = false }
                              Tocca { id: togli; hoverEnabled: false; nome: Lingua.t("Togli: %1", modelData.text); anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                          onClicked: m => { if ((!modelData.done || !m) && !via.sicura) { via.sicura = true; via.chiesto = Date.now(); ripensa.restart() }
                                                       else if (Date.now() - via.chiesto > 450) { if (activeFocus) win.dopo(modelData.id); api.remove(modelData.id); win.reload() } } } }
                    }
                }
                Txt { anchors.centerIn: parent; width: Math.min(implicitWidth, parent.width - 16); wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; visible: win.notes.length === 0; size: 13; alpha: 0.6
                      text: Lingua.t("Nessuna nota. Anche da Hover: «nota comprare il latte»") }
            }
        }
    }
}
