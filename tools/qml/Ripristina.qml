import QtQuick
import QtQuick.Layouts
import Mocha

// Ripristina Mocha OS: tre schede, dalla più leggera alla più profonda. Prima di agire chiede conferma.
Window {
    id: win
    width: 820; height: 540; visible: true; color: "transparent"
    title: "Ripristina Mocha OS"
    flags: Qt.Window | Qt.FramelessWindowHint
    property string conferma: ""            // "ripara" | "inizio"
    property string incorso: ""
    property string esito: ""
    property bool esitoOk: true
    property var punti: []
    Component.onCompleted: api.leggi()
    Shortcut { sequence: "Escape"; onActivated: win.conferma !== "" ? win.conferma = "" : Qt.quit() }
    Connections { target: api
        function onFatto(cosa, ok, testo) { win.incorso = ""; win.esitoOk = ok; win.esito = testo }
        function onSnapshotPronte(l) { win.punti = l } }

    component Scheda: Rectangle {
        id: sc
        property string icona; property string titolo; property string testo; property string nota: ""
        property string tasto; property bool attivo: true; property bool occupato: false
        signal premuto()
        Layout.fillWidth: true; implicitHeight: 112; radius: 22
        color: Qt.rgba(1, 1, 1, 0.05); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
        RowLayout { anchors.fill: parent; anchors.margins: 20; spacing: 18
            Rectangle { width: 52; height: 52; radius: 16; color: Theme.alpha(Theme.accent, 0.18)
                Ico { anchors.centerIn: parent; name: sc.icona; px: 26 } }
            ColumnLayout { Layout.fillWidth: true; spacing: 4
                Txt { text: sc.titolo; size: 17; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; text: sc.testo; size: 13; alpha: 0.7; wrapMode: Text.WordWrap }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: sc.nota; size: 12; color: Theme.accent; wrapMode: Text.WordWrap } }
            Rectangle { implicitWidth: tt.implicitWidth + 34; implicitHeight: 40; radius: 20; opacity: sc.attivo ? 1 : 0.35
                color: Theme.alpha(Theme.accent, tm.containsMouse && sc.attivo ? 0.4 : 0.22)
                Txt { id: tt; anchors.centerIn: parent; text: sc.occupato ? "Un momento…" : sc.tasto; size: 13.5; font.weight: Font.DemiBold }
                MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; enabled: sc.attivo && !sc.occupato
                            cursorShape: Qt.PointingHandCursor; onClicked: sc.premuto() } }
        }
    }

    Glass { anchors.fill: parent; radius: 28; opacityLevel: 0.98
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        ColumnLayout { anchors.fill: parent; anchors.margins: 36; spacing: 14
            RowLayout { Layout.fillWidth: true
                ColumnLayout { Layout.fillWidth: true; spacing: 4
                    Txt { text: "Ripristina Mocha OS"; size: 28; display: true; font.weight: Font.Bold }
                    Txt { Layout.fillWidth: true; text: "I tuoi file e le tue app non vengono toccati."; size: 14; alpha: 0.65 } }
                Chiudi { onClicked: Qt.quit() } }
            Scheda { icona: "tools-report-bug"; titolo: "Ripara"; tasto: "Ripara"
                testo: "Se qualcosa non funziona. Le tue impostazioni restano."
                nota: api.motivo; attivo: api.motivo === ""; occupato: win.incorso === "ripara"; onPremuto: win.conferma = "ripara" }
            Scheda { icona: "edit-undo"; titolo: "Torna all'inizio"; tasto: "Torna all'inizio"
                testo: "Aspetto e scrivania come al primo avvio."
                nota: api.motivo; attivo: api.motivo === ""; occupato: win.incorso === "inizio"; onPremuto: win.conferma = "inizio" }
            Scheda { icona: "document-open-recent"; titolo: "Torna indietro"; tasto: "Scegli"
                testo: "Annulla gli ultimi aggiornamenti. Serve un riavvio."
                nota: win.punti.length ? "Ultimo punto salvato: " + win.punti[0].quando
                                       : "Nessun punto salvato"
                attivo: api.assistente && win.punti.length > 0; onPremuto: api.apriSnapshot() }
            Txt { Layout.fillWidth: true; visible: win.esito !== ""; text: win.esito; size: 13; wrapMode: Text.WordWrap; maximumLineCount: 2
                  color: win.esitoOk ? Theme.green : Theme.red }
            Item { Layout.fillHeight: true }
        }
        // conferma
        Rectangle { anchors.fill: parent; radius: 28; visible: win.conferma !== ""; color: Theme.alpha(Theme.crust, 0.85)
            MouseArea { anchors.fill: parent }
            ColumnLayout { anchors.centerIn: parent; width: 480; spacing: 18
                Txt { Layout.alignment: Qt.AlignHCenter; size: 24; display: true; font.weight: Font.DemiBold
                      text: win.conferma === "inizio" ? "Tornare all'inizio?" : "Riparare Mocha OS?" }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.75
                      text: win.conferma === "inizio" ? "Perderai l'aspetto attuale. Ne salvo prima una copia."
                                                       : "Ci vuole qualche secondo." }
                RowLayout { Layout.alignment: Qt.AlignHCenter; spacing: 12
                    Btn { text: "Annulla"; onClicked: win.conferma = "" }
                    Btn { text: "Continua"; primary: danger; danger: win.conferma === "inizio"; onClicked: { win.incorso = win.conferma; win.esito = ""; api.fai(win.conferma); win.conferma = "" } } } } }
    }
}
