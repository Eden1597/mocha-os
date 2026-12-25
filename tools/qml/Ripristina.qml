import QtQuick
import QtQuick.Layouts
import Mocha

// Ripristina Mocha OS: tre schede, dalla più leggera alla più profonda. Prima di agire chiede conferma.
Window {
    id: win
    width: 820; height: 520; visible: true; color: "transparent"
    title: "Ripristina Mocha OS"
    flags: Qt.Window | Qt.FramelessWindowHint
    property string conferma: ""            // "ripara" | "inizio"
    onConfermaChanged: if (conferma !== "") annulla.forceActiveFocus()
    property string incorso: ""
    property string esito: ""
    property bool esitoOk: true
    property var punti: []
    property bool letti: false
    Component.onCompleted: api.leggi()
    Shortcut { sequence: "Escape"; onActivated: win.conferma !== "" ? win.conferma = "" : Qt.quit() }
    Connections { target: api
        function onFatto(cosa, ok, testo) { win.incorso = ""; win.esitoOk = ok; win.esito = testo }
        function onSnapshotPronte(l) { win.punti = l; win.letti = true } }

    component Scheda: Rectangle {
        id: sc
        property string icona; property string titolo; property string testo; property string nota: ""
        property string tasto; property bool attivo: true; property bool occupato: false
        signal premuto()
        Layout.fillWidth: true; implicitHeight: 112; radius: 20
        color: Qt.rgba(1, 1, 1, 0.05); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
        RowLayout { anchors.fill: parent; anchors.margins: 20; spacing: 18
            Rectangle { width: 52; height: 52; radius: 16; color: Theme.alpha(Theme.accent, 0.18)
                Ico { anchors.centerIn: parent; name: sc.icona; px: 26; tinta: Theme.accent } }
            ColumnLayout { Layout.fillWidth: true; spacing: 4
                Txt { text: sc.titolo; size: 16; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; text: sc.testo; size: 13; alpha: 0.7; wrapMode: Text.WordWrap }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: sc.nota; size: 12; color: Theme.accent; wrapMode: Text.WordWrap } }
            Btn { text: sc.occupato ? "Un momento…" : sc.tasto; enabled: sc.attivo && !sc.occupato; opacity: enabled ? 1 : 0.45; onClicked: sc.premuto() }
        }
    }

    Glass { id: vetro; anchors.fill: parent; anchors.margins: 12; radius: 32; opacityLevel: 0.95; padding: 26
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        ColumnLayout { anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-ripristina"; titolo: "Ripristina Mocha OS"; sotto: "I tuoi file e le tue app non vengono toccati."
                onChiudi: Qt.quit()
            }
            Scheda { icona: "configure"; titolo: "Ripara"; tasto: "Ripara"
                testo: "Se qualcosa non funziona. Le tue impostazioni restano."
                nota: api.motivo; attivo: api.motivo === ""; occupato: win.incorso === "ripara"; onPremuto: win.conferma = "ripara" }
            Scheda { icona: "edit-undo"; titolo: "Torna all'inizio"; tasto: "Torna all'inizio"
                testo: "Aspetto e scrivania come al primo avvio."
                nota: api.motivo; attivo: api.motivo === ""; occupato: win.incorso === "inizio"; onPremuto: win.conferma = "inizio" }
            Scheda { icona: "view-history"; titolo: "Torna indietro"; tasto: "Scegli"
                testo: "Annulla gli ultimi aggiornamenti. Serve un riavvio."
                nota: win.punti.length ? "Ultimo punto salvato: " + win.punti[0].quando
                                       : !win.letti ? "" : api.riservati ? "Chiedi a chi amministra il PC" : "Nessun punto salvato"
                attivo: api.assistente && win.punti.length > 0; onPremuto: api.apriSnapshot() }
            Txt { Layout.fillWidth: true; visible: win.esito !== ""; text: win.esito; size: 13; wrapMode: Text.WordWrap; maximumLineCount: 2
                  color: win.esitoOk ? Theme.green : Theme.red }
            Item { Layout.fillHeight: true }
        }
        // conferma
        Rectangle { anchors.fill: parent; anchors.margins: -vetro.padding; radius: vetro.radius; visible: win.conferma !== ""; color: Theme.alpha(Theme.crust, 0.85)
            MouseArea { anchors.fill: parent }
            ColumnLayout { anchors.centerIn: parent; width: 480; spacing: 18
                Txt { Layout.alignment: Qt.AlignHCenter; size: 20; display: true; font.weight: Font.Bold
                      text: win.conferma === "inizio" ? "Tornare all'inizio?" : "Riparare Mocha OS?" }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.75
                      text: win.conferma === "inizio" ? "Perderai l'aspetto attuale. Ne salvo prima una copia."
                                                       : "Ci vuole qualche secondo." }
                RowLayout { Layout.alignment: Qt.AlignHCenter; spacing: 12
                    Btn { id: annulla; text: "Annulla"; onClicked: win.conferma = "" }
                    Btn { text: win.conferma === "inizio" ? "Torna all'inizio" : "Ripara"; primary: true; danger: win.conferma === "inizio"; onClicked: { win.incorso = win.conferma; win.esito = ""; api.fai(win.conferma); win.conferma = "" } } } } }
    }
}
