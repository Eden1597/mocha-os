import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Ripristina Mocha OS: tre schede, dalla più leggera alla più profonda. Prima di agire chiede conferma.
Strumento {
    id: win
    title: Lingua.t("Ripristina Mocha OS")
    occupato: incorso !== ""
    property string conferma: ""            // "ripara" | "inizio" | "riprendi" | "torna"
    onConfermaChanged: if (conferma !== "") annulla.forceActiveFocus()
    property string incorso: ""
    property string esito: ""
    property bool esitoOk: true
    property string file: ""                // il Mocha salvato scelto, e di quando è
    property string fileData: ""
    property var punti: []
    property bool letti: false
    Component.onCompleted: api.leggi()
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: win.conferma !== "" ? win.conferma = "" : Qt.quit() }
    Connections { target: api
        function onFatto(cosa, ok, testo) { win.incorso = ""; win.esitoOk = ok; win.esito = testo }
        function onScelto(p, quando) { win.file = p; win.fileData = quando; win.esito = ""; win.conferma = "riprendi" }
        function onSnapshotPronte(l) { win.punti = l; win.letti = true } }

    component Scheda: Rectangle {
        id: sc
        property string icona; property string titolo; property string testo; property string nota: ""
        property string tasto; property bool attivo: true; property bool occupato: false
        signal premuto()
        Layout.fillWidth: true; implicitHeight: 96; radius: 20
        color: Qt.rgba(1, 1, 1, 0.05); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
        RowLayout { anchors.fill: parent; anchors.margins: 20; spacing: 18
            Rectangle { width: 52; height: 52; radius: 16; color: Theme.alpha(Theme.accent, 0.18)
                Ico { anchors.centerIn: parent; name: sc.icona; px: 26; tinta: Theme.accent } }
            ColumnLayout { Layout.fillWidth: true; spacing: 4
                Txt { text: sc.titolo; size: 16; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; text: sc.testo; size: 13; alpha: 0.7; wrapMode: Text.WordWrap }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: sc.nota; size: 12; color: Theme.accent; wrapMode: Text.WordWrap } }
            Btn { text: sc.occupato ? Lingua.t("Un momento…") : sc.tasto; enabled: sc.attivo && !sc.occupato; opacity: enabled ? 1 : 0.45; onClicked: sc.premuto() }
        }
    }

    Foglio { id: vetro;
        anchors.fill: parent
        ColumnLayout { anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-ripristina"; titolo: Lingua.t("Ripristina Mocha OS"); sotto: Lingua.t("I tuoi file e le tue app non vengono toccati.")
                onChiudi: Qt.quit()
            }
            Protagonista {
                titolo: Lingua.t("Il tuo Mocha in un file")
                sotto: Lingua.t("Aspetto, widget, scorciatoie e preferenze, da ritrovare su un altro PC. Password e chiavi non entrano mai.")
                Btn { inverso: true; primary: true; text: win.incorso === "salva" ? Lingua.t("Salvo…") : Lingua.t("Salva"); enabled: win.incorso === ""
                      onClicked: { win.incorso = "salva"; win.esito = ""; api.salvaFile() } }
                Btn { inverso: true; text: win.incorso === "riprendi" ? Lingua.t("Riprendo…") : Lingua.t("Riprendi da un file"); enabled: win.incorso === ""; onClicked: api.scegliFile() }
                Btn { inverso: true; visible: api.tornabile; text: Lingua.t("Torna a prima della ripresa"); enabled: win.incorso === ""; onClicked: win.conferma = "torna" }
            }
            Scheda { icona: "configure"; titolo: Lingua.t("Ripara"); tasto: Lingua.t("Ripara")
                testo: Lingua.t("Se qualcosa non funziona. Le tue impostazioni restano.")
                nota: api.motivo; attivo: api.motivo === ""; occupato: win.incorso === "ripara"; onPremuto: win.conferma = "ripara" }
            Scheda { icona: "edit-undo"; titolo: Lingua.t("Torna all'inizio"); tasto: Lingua.t("Torna all'inizio")
                testo: Lingua.t("Aspetto e scrivania come al primo avvio.")
                nota: api.motivo; attivo: api.motivo === ""; occupato: win.incorso === "inizio"; onPremuto: win.conferma = "inizio" }
            Scheda { icona: "view-history"; titolo: Lingua.t("Torna indietro"); tasto: Lingua.t("Scegli")
                testo: Lingua.t("Annulla gli ultimi aggiornamenti. Serve un riavvio.")
                nota: win.punti.length ? Lingua.t("Ultimo punto salvato: %1", win.punti[0].quando)
                                       : !win.letti ? "" : api.riservati ? Lingua.t("Chiedi a chi amministra il PC") : Lingua.t("Nessun punto salvato")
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
                      text: ({ inizio: Lingua.t("Tornare all'inizio?"), riprendi: Lingua.t("Riprendere questo Mocha?"), torna: Lingua.t("Tornare a prima?") })[win.conferma] || Lingua.t("Riparare Mocha OS?") }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.75
                      text: ({ inizio: Lingua.t("Perderai l'aspetto attuale. Ne salvo prima una copia."),
                               riprendi: (win.fileData ? Lingua.t("Salvato il %1. Prende il posto dell'aspetto attuale, di cui tengo una copia. La barra sparisce qualche secondo. Usa solo file tuoi.", win.fileData) : Lingua.t("Prende il posto dell'aspetto attuale, di cui tengo una copia. La barra sparisce qualche secondo. Usa solo file tuoi.")),
                               torna: Lingua.t("Rimetto com'era prima dell'ultima ripresa. La barra sparisce qualche secondo.") })[win.conferma] || Lingua.t("Ci vuole qualche secondo.") }
                RowLayout { Layout.alignment: Qt.AlignHCenter; spacing: 12
                    Btn { id: annulla; text: Lingua.t("Annulla"); onClicked: win.conferma = "" }
                    Btn { text: ({ inizio: Lingua.t("Torna all'inizio"), riprendi: Lingua.t("Ripristina"), torna: Lingua.t("Torna a prima") })[win.conferma] || Lingua.t("Ripara"); primary: true; danger: win.conferma === "inizio"
                          onClicked: {
                              const c = win.conferma; win.esito = ""; win.incorso = c === "torna" ? "riprendi" : c; win.conferma = ""
                              if (c === "riprendi") api.riprendiFile(win.file); else if (c === "torna") api.riprendiFile(""); else api.fai(c)
                          } } } } }
    }
}
