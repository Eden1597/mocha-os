import QtQuick
import QtQuick.Layouts
import org.kde.prison as Prison
import Mocha

// «Ponte rapido»: accendi, inquadra il codice col telefono, e la lista dei telefoni abbinati.
Window {
    id: win
    width: 760; height: misura.alta
    visible: true
    color: "transparent"
    title: "Ponte rapido"
    flags: Qt.Window | Qt.FramelessWindowHint
    property var s: ({ attivo: false, dispositivi: [], reti: [], porta: true, rete: "", scelta: false, qui: false })
    property bool pronto: false
    property string url: ""
    property bool numerico: false
    property string avviso: ""
    property bool bene: false
    readonly property bool mostraCodice: s.attivo && s.qui && s.porta
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    function rifai() { if (mostraCodice) api.codice(numerico) }
    onMostraCodiceChanged: rifai()
    onNumericoChanged: rifai()
    Component.onCompleted: api.chiedi("stato")          // se il servizio aveva risposto prima che la finestra fosse pronta
    Timer { interval: 100000; running: win.mostraCodice; repeat: true; onTriggered: win.rifai() }
    Timer { id: pulito; interval: 5000; onTriggered: win.avviso = "" }
    function di(t, ok) { avviso = t; bene = ok; if (ok) pulito.restart(); else pulito.stop() }
    Connections {
        target: api
        function onArrivo(m) {
            if (m.op === "stato") { win.s = m; win.pronto = true }
            else if (m.op === "codice") win.url = m.url
            else if (m.op === "abbinato" && !m.ospite) { win.di(m.nome + " abbinato", true); api.chiedi("stato"); win.rifai() }
            else if (m.op === "negato") win.di("Il Telecomando è rimasto spento: premi Accendi e rispondi OK alla domanda di KDE", false)
            else if (m.op === "porta" && m.frase) win.di(m.frase, m.ok)
        }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 680; serve: 9999 }
        ColumnLayout {
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-ponte"; titolo: "Ponte rapido"; sotto: "Foto, link, testo e file fra il telefono e questo PC, senza app"
                onChiudi: Qt.quit()
                Btn { visible: win.pronto && win.s.attivo; text: "Spegni"; onClicked: api.accendi(false) }
            }

            // ---- spento, rete nuova o porta chiusa: una cosa sola da fare
            ColumnLayout {
                visible: win.pronto && !win.mostraCodice
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 14
                Item { Layout.fillHeight: true }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; wrapMode: Text.WordWrap
                      text: !win.s.rete ? "Il PC non è in rete" : !win.s.attivo ? "Il ponte è spento" : !win.s.scelta ? "Questa rete è nuova" : !win.s.porta ? "Manca l'ultimo passo" : "Mi preparo…" }
                Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 520; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; lineHeight: 1.2
                      text: !win.s.rete ? "Collegalo al Wi-Fi di casa e riprova."
                          : !win.s.attivo ? "Funzionerà solo nella rete «" + win.s.rete + "» e solo con i telefoni che abbini tu. Accendilo soltanto in una rete di cui ti fidi."
                          : !win.s.scelta ? "Il ponte resta spento nelle reti che non hai scelto. Usalo in «" + win.s.rete + "» solo se è una rete di cui ti fidi."
                          : !win.s.porta ? "Il firewall blocca il telefono. Va aperta una porta, solo per la rete di casa. Chiede la password una volta sola." : "" }
                Btn { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6; primary: true; visible: !!win.s.rete && (!win.s.attivo || !win.s.scelta || !win.s.porta)
                      text: !win.s.attivo ? "Accendi" : !win.s.scelta ? "Usa anche qui" : "Apri la porta"
                      onClicked: !win.s.attivo || !win.s.scelta ? api.accendi(true) : api.apriPorta() }
                Item { Layout.fillHeight: true }
            }

            // ---- acceso: il codice e i telefoni
            RowLayout {
                visible: win.pronto && win.mostraCodice
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 26
                ColumnLayout {
                    Layout.preferredWidth: 260; Layout.alignment: Qt.AlignTop; spacing: 12
                    Rectangle { Layout.preferredWidth: 260; Layout.preferredHeight: 260; radius: 24; color: "white"; opacity: win.url ? 1 : 0.2
                        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                        Prison.Barcode { visible: win.url !== ""; anchors.fill: parent; anchors.margins: 14; barcodeType: Prison.Barcode.QRCode; content: win.url
                                         foregroundColor: "#11111b"; backgroundColor: "white" } }
                    Txt { Layout.preferredWidth: 260; wrapMode: Text.WordWrap; size: 13; alpha: 0.7; text: "Inquadra con la fotocamera del telefono, nella rete «" + win.s.rete + "»." }
                    Btn { text: win.numerico ? "Torna al codice normale" : "Il link non si apre?"; size: 13; onClicked: win.numerico = !win.numerico }
                }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                    Txt { text: "Telefoni abbinati"; size: 16; font.weight: Font.Bold }
                    Txt { visible: win.s.dispositivi.length === 0; Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; alpha: 0.65; lineHeight: 1.2
                          text: "Ancora nessuno. Dopo averlo abbinato, la pagina resta nel telefono: tienila fra i preferiti." }
                    ListView {
                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 8; model: win.s.dispositivi; boundsBehavior: Flickable.StopAtBounds
                        delegate: Rectangle {
                            id: riga
                            required property var modelData
                            property bool sicuro: false
                            width: ListView.view.width; height: 60; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                            RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                                Ico { name: "smartphone"; px: 26 }
                                ColumnLayout { Layout.fillWidth: true; spacing: 1
                                    Txt { Layout.fillWidth: true; text: riga.modelData.nome; size: 14; font.weight: Font.DemiBold }
                                    Txt { Layout.fillWidth: true; size: 12; alpha: 0.6; text: "Dal " + riga.modelData.quando + (riga.modelData.condividi ? " · anche da Condividi" : "") } }
                                Btn { text: riga.sicuro ? "Sicuro?" : "Togli"; size: 13; primary: riga.sicuro; danger: riga.sicuro
                                      onClicked: { if (riga.sicuro) api.togli(riga.modelData.id); else { riga.sicuro = true; ripensa.start() } }
                                      Timer { id: ripensa; interval: 3000; onTriggered: riga.sicuro = false } } }
                        }
                    }
                }
            }
            // ---- il Telecomando del PC: spento finché non lo accendi tu
            Rectangle {
                visible: win.pronto && win.mostraCodice
                Layout.fillWidth: true; Layout.preferredHeight: 72; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                    Ico { name: "input-mouse"; px: 26 }
                    ColumnLayout { Layout.fillWidth: true; spacing: 1
                        Txt { Layout.fillWidth: true; size: 14; font.weight: Font.DemiBold; text: win.s.usa ? "Telecomando del PC · in uso da " + win.s.usa : "Telecomando del PC" }
                        Txt { Layout.fillWidth: true; size: 12; alpha: 0.65; wrapMode: Text.WordWrap; maximumLineCount: 2
                              text: win.s.chiede ? "KDE ti chiede il permesso: rispondi alla sua finestra."
                                  : win.s.telecomando ? "Dal telefono apri «Telecomando». Non funziona a schermo bloccato."
                                  : "Mouse, tastiera e volume dal telefono. Un telefono abbinato potrà fare quello che fai tu." } }
                    Btn { text: win.s.telecomando ? "Spegni" : win.s.chiede ? "Aspetto…" : "Accendi"; size: 13; enabled: !win.s.chiede
                          onClicked: api.telecomando(!win.s.telecomando) } }
            }
            Item { visible: !win.pronto; Layout.fillWidth: true; Layout.fillHeight: true
                Txt { anchors.centerIn: parent; text: "Mi preparo…"; size: 14; alpha: 0.6 } }
            RowLayout {
                Layout.fillWidth: true
                Txt { Layout.fillWidth: true; size: 13; color: win.bene ? Theme.green : Theme.peach; text: win.avviso }
                Btn { text: "File ricevuti"; icon: "folder-download"; onClicked: api.apriCartella() }
            }
        }
    }
}
