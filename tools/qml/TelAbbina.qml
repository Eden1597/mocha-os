import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Abbinamento Bluetooth dell'iPhone: messaggi, contatti e controllo. Una cosa sola da fare per volta.
ColumnLayout {
    id: a
    property var st: ({})
    property var passo: ({ fase: "pronto" })
    readonly property string fase: passo.fase
    readonly property bool aMeta: ["attesa", "codice"].includes(fase)      // un abbinamento sta andando
    signal fatto()                             // tutto pronto, o «Salta»
    spacing: 16
    Connections { target: tel; function onAbbina(p) { a.passo = p } }
    Timer { interval: 3000; repeat: true; running: a.visible && (a.fase === "permessi" || !a.st.motore); onTriggered: tel.aggiorna() }

    // manca BlueFerry
    ColumnLayout {
        visible: !a.st.motore; Layout.fillWidth: true; spacing: 12
        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; lineHeight: 1.2
              text: Lingua.t("I messaggi dell'iPhone arrivano via Bluetooth con BlueFerry, un programma libero. Va installato una volta e chiede la password.") }
        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; text: Lingua.t("Può togliere il microfono alle cuffie Bluetooth.") }
        RowLayout { spacing: 12
            TelTasto { visible: !!a.st.puoInstallare; primary: true; text: Lingua.t("Installa"); onClicked: tel.installa() }
            TelTasto { text: Lingua.t("Salta"); onClicked: a.fatto() } }
    }

    // prima di cercare
    ColumnLayout {
        visible: !!a.st.motore && ["pronto", "cerco", "errore"].includes(a.fase); Layout.fillWidth: true; spacing: 12
        TelPasso { n: "1"; testo: Lingua.t("Sull'iPhone apri Impostazioni › Bluetooth e resta lì, con lo schermo acceso.") }
        TelPasso { n: "2"; testo: Lingua.t("Se questo PC è già in elenco, tocca ⓘ e poi «Dissocia».") }
        TelPasso { n: "3"; testo: Lingua.t("Premi «Cerca l'iPhone» qui sotto.") }
        Txt { Layout.fillWidth: true; visible: a.fase === "errore"; wrapMode: Text.WordWrap; size: 13; color: Theme.peach; text: a.passo.frase || "" }
        RowLayout { spacing: 12
            TelTasto { primary: true; spento: a.fase === "cerco"; text: a.fase === "cerco" ? Lingua.t("Cerco, circa 15 secondi…") : a.fase === "errore" ? Lingua.t("Riprova") : Lingua.t("Cerca l'iPhone"); onClicked: tel.cercaTelefoni() }
            TelTasto { text: Lingua.t("Salta"); onClicked: a.fatto() } }
    }
    ColumnLayout {
        visible: a.fase === "trovati"; Layout.fillWidth: true; spacing: 8
        Txt { text: Lingua.t("Quale abbino?"); size: 16; font.weight: Font.Bold }
        Repeater { model: a.fase === "trovati" ? a.passo.telefoni : []
            Rectangle { id: q
                required property var modelData
                Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                    Ico { name: "smartphone"; px: 26 }
                    Txt { Layout.fillWidth: true; text: q.modelData.nome; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                    TelTasto { text: Lingua.t("Abbina"); onClicked: tel.abbinaTelefono(q.modelData.mac) } } } }
        TelTasto { Layout.topMargin: 4; text: Lingua.t("Cerca ancora"); onClicked: tel.cercaTelefoni() }
    }
    ColumnLayout {
        visible: a.fase === "attesa" || a.fase === "codice"; Layout.fillWidth: true; Layout.topMargin: 12; Layout.bottomMargin: 12; spacing: 12
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; text: a.fase === "attesa" ? Lingua.t("Aspetto l'iPhone…") : Lingua.t("È lo stesso codice?") }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; visible: a.fase === "codice" && !!a.passo.codice; size: 48; display: true; font.features: { "tnum": 1 }
              text: (a.passo.codice || "").replace(/(...)(...)/, "$1 $2") }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.75
              text: a.fase === "attesa" ? a.passo.frase || Lingua.t("Quando compare la richiesta sull'iPhone, tocca «Abbina». Può metterci 15 secondi.") : Lingua.t("Confronta con quello sull'iPhone. Se è diverso, premi «No».") }
        RowLayout { Layout.alignment: Qt.AlignHCenter; visible: a.fase === "codice" && !!a.passo.chiede; spacing: 12
            TelTasto { primary: true; text: Lingua.t("È uguale"); onClicked: tel.conferma(true) }
            TelTasto { text: Lingua.t("No"); onClicked: tel.conferma(false) } }
    }
    ColumnLayout {
        visible: a.fase === "permessi"; Layout.fillWidth: true; spacing: 12
        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; lineHeight: 1.2; text: Lingua.t("Sull'iPhone, in Impostazioni › Bluetooth, tocca ⓘ accanto a questo PC e accendi:") }
        TelPasso { n: "1"; fatto: !!a.st.permesso; testo: Lingua.t("«Mostra notifiche messaggi»") }
        TelPasso { n: "2"; fatto: !!a.st.contatti; testo: Lingua.t("«Sincronizza contatti»") }
        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; visible: !a.st.permesso; text: Lingua.t("Se non le vedi, esci e rientra in quella pagina un paio di volte. Me ne accorgo da solo.") }
        RowLayout { spacing: 12
            TelTasto { primary: !!a.st.permesso; text: a.st.permesso ? Lingua.t("Avanti") : Lingua.t("Lo faccio dopo"); onClicked: a.fatto() }
            TelTasto { visible: !a.st.permesso; text: Lingua.t("Abbina da capo"); onClicked: a.passo = { fase: "pronto" } } }
    }
}
