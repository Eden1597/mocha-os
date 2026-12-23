import QtQuick
import QtQuick.Layouts
import org.kde.prison as Prison
import Mocha

// «Telefono»: una finestra sola. Senza telefoni mostra come collegarne uno; poi cosa farci e chi può comandare il PC.
Window {
    id: win
    width: 760; height: misura.alta
    visible: true
    color: "transparent"
    title: "Telefono"
    flags: Qt.Window | Qt.FramelessWindowHint
    property var s: ({ attivo: false, dispositivi: [], reti: [], porta: true, rete: "", scelta: false, qui: false, usa: "", mandati: 0 })
    property bool pronto: false
    property bool altro: false                 // «Collega un altro»
    property bool premuto: false               // hai premuto «Collega»: i passi che mancano vanno avanti da soli
    property bool comanda: false               // il telefono che stai collegando potrà comandare il PC
    property string url: ""
    property bool numerico: false
    property bool caduto: false
    property string avviso: ""
    property bool bene: false
    readonly property bool acceso: s.attivo && s.qui && s.porta
    readonly property bool collega: pronto && (s.dispositivi.length === 0 || altro)
    readonly property bool mostraCodice: collega && acceso
    readonly property string manca: !s.rete ? "rete" : !s.attivo ? "spento" : !s.scelta ? "nuova" : !s.porta ? "porta" : ""
    Shortcut { sequence: "Escape"; onActivated: { if (win.altro) win.altro = false; else Qt.quit() } }
    function rifai() { if (mostraCodice) api.codicePer(numerico, comanda && s.telecomando) }
    function avanti() { if (manca === "porta") api.apriPorta(); else { premuto = true; api.accendi(true) } }
    onMostraCodiceChanged: { url = ""; rifai() }
    onNumericoChanged: rifai()
    onComandaChanged: rifai()
    Component.onCompleted: api.chiedi("stato")          // se il servizio aveva risposto prima che la finestra fosse pronta
    Timer { interval: 100000; running: win.mostraCodice; repeat: true; onTriggered: win.rifai() }
    Timer { interval: 10000; running: win.pronto; repeat: true; onTriggered: api.chiedi("stato") }
    Timer { id: pulito; interval: 5000; onTriggered: win.avviso = "" }
    function di(t, ok) { avviso = t; bene = ok; if (ok) pulito.restart(); else pulito.stop() }
    Connections {
        target: api
        function onArrivo(m) {
            if (m.op === "stato") {
                const prima = win.s.telecomando
                win.s = m
                if (!win.pronto) win.comanda = m.telecomando
                else if (prima !== m.telecomando) win.rifai()
                win.pronto = true
                if (win.premuto && m.attivo && m.scelta) { win.premuto = false; if (!m.porta) api.apriPorta() }
                if (win.caduto) { win.caduto = false; win.avviso = "" }
            }
            else if (m.op === "caduto") { if (win.pronto) { win.caduto = true; win.di("Il servizio si è fermato: lo riavvio", false) } }
            else if (m.op === "codice") win.url = m.url
            else if (m.op === "abbinato" && !m.ospite) { win.altro = false; win.di(m.nome + " collegato", true); api.chiedi("stato") }
            else if (m.op === "negato") { win.comanda = false; win.di("Il Telecomando è rimasto spento: per usarlo rispondi OK alla domanda di KDE", false) }
            else if (m.op === "porta" && m.frase) win.di(m.frase, m.ok)
            else if (m.op === "scelti") win.di(m.quanti === 1 ? "File pronto" : "File pronti", true)
        }
    }

    component Tasto: Btn { activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: text; Accessible.onPressAction: clicked() }
    component Interruttore: Rectangle {
        id: it
        property bool acceso
        signal premuto()
        implicitWidth: 42; implicitHeight: 24; radius: 12; color: acceso ? Theme.accent : Qt.rgba(1, 1, 1, 0.14)
        activeFocusOnTab: true
        border.width: activeFocus ? 2 : 0; border.color: acceso ? Theme.text : Theme.accent
        Keys.onSpacePressed: premuto()
        Keys.onReturnPressed: premuto()
        Accessible.role: Accessible.CheckBox; Accessible.checked: acceso
        Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
        Rectangle { y: 3; x: it.acceso ? 21 : 3; width: 18; height: 18; radius: 9; color: it.acceso ? Theme.crust : Theme.subtext
                    Behavior on x { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } } }
        MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: it.premuto() }
    }
    component Passo: RowLayout {
        id: ps
        property int n
        property string testo
        Layout.fillWidth: true; spacing: 12
        Rectangle { Layout.alignment: Qt.AlignTop; implicitWidth: 26; implicitHeight: 26; radius: 13; color: Theme.alpha(Theme.accent, 0.18)
            Txt { anchors.centerIn: parent; text: ps.n; size: 13; font.weight: Font.Bold; color: Theme.accent } }
        Txt { Layout.fillWidth: true; Layout.topMargin: 3; text: ps.testo; size: 14; wrapMode: Text.WordWrap; lineHeight: 1.15 }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 720; serve: colonna.implicitHeight; pronta: win.pronto; vistaScelta: win.collega }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                icona: "mochaglass-ponte"; titolo: win.altro ? "Collega un altro" : "Telefono"
                sotto: !win.pronto ? "Mi preparo…" : win.collega ? "Foto, file, link e telecomando, senza app"
                     : win.s.usa ? win.s.usa + " sta comandando il PC" : win.acceso ? "Pronto nella rete «" + win.s.rete + "»" : "Il collegamento è spento"
                stato: !win.pronto || win.collega ? "transparent" : win.s.usa ? Theme.accent : win.acceso ? Theme.green : Theme.peach
                onChiudi: Qt.quit()
                Tasto { visible: win.altro; text: "Indietro"; onClicked: win.altro = false }
                Tasto { visible: !win.collega && !!win.s.usa; text: "Scollega"; danger: true; onClicked: api.scollega() }
            }

            // ---- manca qualcosa: una cosa sola da fare
            ColumnLayout {
                visible: win.pronto && !win.acceso
                Layout.fillWidth: true; Layout.topMargin: 12; Layout.bottomMargin: 12; spacing: 12
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; wrapMode: Text.WordWrap
                      text: ({ rete: "Il PC non è in rete", spento: win.collega ? "Collega il telefono" : "Il collegamento è spento", nuova: "Questa rete è nuova", porta: "Manca l'ultimo passo" })[win.manca] || "Mi preparo…" }
                Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 520; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; lineHeight: 1.2; visible: text !== ""
                      text: ({ rete: "Collegalo al Wi-Fi di casa.",
                               spento: "Funziona solo nella rete «" + win.s.rete + "» e solo con i telefoni che colleghi tu. Usalo in una rete di cui ti fidi.",
                               nuova: "Il telefono si collega solo nelle reti che scegli tu. Usa «" + win.s.rete + "» solo se ti fidi.",
                               porta: "Il firewall blocca il telefono. Va aperta una porta, solo per la rete di casa. Chiede la password una volta sola." })[win.manca] || "" }
                Tasto { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 4; primary: true; visible: win.manca !== "" && win.manca !== "rete"
                      text: win.manca === "spento" ? (win.collega ? "Collega" : "Accendi") : win.manca === "nuova" ? "Usa anche qui" : "Apri la porta"; onClicked: win.avanti() }
            }

            // ---- collega un telefono
            RowLayout {
                visible: win.mostraCodice
                Layout.fillWidth: true; spacing: 26
                Rectangle { Layout.preferredWidth: 260; Layout.preferredHeight: 260; Layout.alignment: Qt.AlignTop; radius: 24; color: "white"; opacity: win.url ? 1 : 0.2
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                    Prison.Barcode { visible: win.url !== ""; anchors.fill: parent; anchors.margins: 14; barcodeType: Prison.Barcode.QRCode; content: win.url
                                     foregroundColor: "#11111b"; backgroundColor: "white" } }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 12
                    Passo { n: 1; testo: "Collega il telefono al Wi-Fi «" + win.s.rete + "»." }
                    Passo { n: 2; testo: "Inquadra il codice con la fotocamera e apri il link." }
                    Passo { n: 3; testo: "Sull'iPhone tocca «Aggiungi l'icona»: la prossima volta basta quella." }
                    Tasto { Layout.topMargin: 2; text: win.numerico ? "Torna al codice normale" : "Il link non si apre?"; size: 13; onClicked: win.numerico = !win.numerico }
                }
            }
            Rectangle {
                visible: win.mostraCodice
                Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                    Ico { name: "input-mouse"; px: 26 }
                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                        Txt { Layout.fillWidth: true; size: 14; font.weight: Font.DemiBold; text: "Può comandare il PC" }
                        Txt { Layout.fillWidth: true; size: 12; alpha: 0.65
                              text: win.s.chiede ? "KDE ti chiede il permesso: rispondi alla sua finestra." : "Mouse, tastiera e volume dal telefono. Mai a schermo bloccato." } }
                    Interruttore { acceso: win.comanda; Accessible.name: "Può comandare il PC"; opacity: win.s.chiede ? 0.45 : 1
                        onPremuto: { if (win.s.chiede) return; win.comanda = !win.comanda; if (win.comanda && !win.s.telecomando) api.comanda("", true) } } }
            }

            // ---- i telefoni collegati
            RowLayout {
                visible: win.pronto && !win.collega && win.acceso
                Layout.fillWidth: true; spacing: 12
                Tasto { primary: true; text: "Manda file"; icon: "document-send"; onClicked: api.scegli() }
                Tasto { text: "Foto col cavo"; onClicked: api.foto() }
                Tasto { visible: api.haSchermo(); text: "Schermo dell'iPhone"; onClicked: api.schermo() }
                Item { Layout.fillWidth: true }
                Tasto { text: "File ricevuti"; icon: "folder-download"; onClicked: api.apriCartella() }
            }
            RowLayout {
                visible: win.pronto && !win.collega && win.acceso && win.s.mandati > 0
                Layout.fillWidth: true; spacing: 12
                readonly property bool uno: win.s.mandati === 1
                Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; elide: Text.ElideRight
                      text: (parent.uno ? "Un file aspetta: " : win.s.mandati + " file aspettano: ") + (win.s.dispositivi.length > 1 ? (parent.uno ? "lo prende" : "li prende") + " il primo telefono che apre Mocha" : "apri Mocha sul telefono") }
                Tasto { text: "Annulla"; size: 13; onClicked: { win.avviso = ""; api.chiedi("ritira") } }
            }
            ListView {
                id: elenco
                visible: win.pronto && !win.collega
                Layout.fillWidth: true; Layout.preferredHeight: Math.min(contentHeight, 312); clip: true; spacing: 8
                model: win.s.dispositivi.length; boundsBehavior: Flickable.StopAtBounds
                delegate: Rectangle {
                    id: riga
                    required property int index
                    readonly property var d: win.s.dispositivi[index] || ({ id: "", nome: "", quando: "" })
                    readonly property bool fermo: !!d.fermo && !!d.comanda
                    property bool sicuro: false
                    width: ListView.view.width; height: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                    RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                        Ico { name: "smartphone"; px: 26
                            Rectangle { visible: !!riga.d.qui; width: 10; height: 10; radius: 5; color: Theme.green; anchors { right: parent.right; bottom: parent.bottom; margins: -2 } } }
                        ColumnLayout { Layout.fillWidth: true; spacing: 2
                            Txt { Layout.fillWidth: true; text: riga.d.nome; size: 14; font.weight: Font.DemiBold; elide: Text.ElideRight }
                            Txt { Layout.fillWidth: true; size: 12; alpha: 0.65; elide: Text.ElideRight
                                  text: riga.fermo ? "Scollegato: riprende solo se lo consenti" : (riga.d.qui ? "Aperto adesso" : "Collegato dal " + riga.d.quando) + (riga.d.condividi ? " · anche da Condividi" : "") } }
                        Tasto { visible: riga.fermo && win.s.attivo; text: "Consenti"; size: 13; onClicked: api.consenti(riga.d.id) }
                        Txt { visible: !riga.fermo && win.s.attivo; text: "Telecomando"; size: 13; alpha: 0.75 }
                        Interruttore { visible: !riga.fermo && win.s.attivo; acceso: !!riga.d.comanda; Accessible.name: "Telecomando per " + riga.d.nome; opacity: win.s.chiede ? 0.45 : 1
                            onPremuto: if (!win.s.chiede) api.comanda(riga.d.id, !riga.d.comanda) }
                        Tasto { text: riga.sicuro ? "Sicuro?" : "Togli"; size: 13; danger: true; primary: riga.sicuro
                              onClicked: { if (riga.sicuro) { riga.sicuro = false; api.togli(riga.d.id) } else { riga.sicuro = true; ripensa.start() } }
                              Timer { id: ripensa; interval: 3000; onTriggered: riga.sicuro = false } } }
                }
            }
            Txt { visible: win.pronto && !win.collega && !!win.s.chiede; Layout.fillWidth: true; size: 13; color: Theme.peach; text: "KDE ti chiede il permesso: rispondi alla sua finestra." }
            RowLayout {
                visible: win.pronto && (win.avviso !== "" || (!win.collega && win.s.attivo))
                Layout.fillWidth: true; spacing: 12
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: win.bene ? Theme.green : Theme.peach; text: win.avviso }
                Tasto { visible: !win.collega && win.acceso; text: "Collega un altro"; icon: "list-add"; onClicked: { win.comanda = win.s.telecomando; win.altro = true } }
                Tasto { visible: !win.collega && win.s.attivo; text: "Spegni tutto"; onClicked: api.accendi(false) }
            }
        }
    }
}
