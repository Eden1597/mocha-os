import QtQuick
import QtQuick.Layouts
import org.kde.prison as Prison
import Mocha
import "Lingua.js" as Lingua

// «Telefono»: tutto il telefono in una finestra. Collegarlo (Bluetooth e Wi-Fi), messaggi, schermo e controllo, file, chi può comandare il PC.
Strumento {
    id: win
    title: Lingua.t("Telefono")
    puoiChiudere: () => { if (!aMeta || avvisato) return true; esci(); return false }
    property var s: ({ attivo: false, dispositivi: [], reti: [], porta: true, rete: "", scelta: false, qui: false, usa: "", mandati: 0, webcam: { driver: false, puoSfocare: false, attiva: false, da: "", id: "", camera: "posteriore", sfoca: false, errore: "" } })
    property bool pronto: false
    property var t: ({ motore: false, abbinato: false, qui: false, batteria: -1, nome: "iPhone", messaggi: false, contatti: false, permesso: false, audio: "", schermo: false, aperto: false, scrcpy: false, kc: { id: "", nome: "", qui: false, batteria: -1, android: false } })
    property bool visto: false                 // so com'è messo il Bluetooth
    property var lettere: []                   // le conversazioni
    property string vista: "casa"              // casa, messaggi, webcam
    property string passo: "scegli"            // collegando: scegli, bt, codice, android
    property var andro: ({ fase: "" })
    readonly property int nuovi: lettere.filter(x => x.nuovi).length
    readonly property bool unTelefono: t.abbinato || !!t.kc.id
    readonly property bool android: !!t.kc.android || s.dispositivi.some(d => /android/i.test(d.nome))      // c'è un Android, anche accanto all'iPhone
    readonly property bool altroTelefono: !t.abbinato && !!t.kc.id && !t.kc.android      // un iPhone visto solo da KDE Connect
    // Un telefono compare una volta sola, anche se lo vedono in due (Bluetooth o KDE Connect, e la pagina di Mocha).
    // La pagina sa solo «iPhone» o «Android»: li unisco quando ce n'è uno solo di quel tipo, altrimenti restano separati.
    readonly property var telefoni: {
        const v = [], sono = r => s.dispositivi.filter(d => r.test(d.nome)), ip = sono(/iphone/i), an = sono(/android/i)
        const solo = l => l.length === 1 ? l[0] : null
        if (t.abbinato) v.push({ id: "iphone", tipo: "iphone", nome: t.nome, qui: t.qui, batteria: t.qui ? t.batteria : -1, carica: !!(t.kc.qui && !t.kc.android && t.kc.carica), dev: solo(ip) })
        else if (altroTelefono) v.push({ id: "kc", tipo: "iphone", nome: t.kc.nome, qui: t.kc.qui, batteria: t.kc.qui ? t.kc.batteria : -1, carica: !!t.kc.carica, dev: solo(ip) })
        if (t.kc.id && t.kc.android) v.push({ id: "android", tipo: "android", nome: t.kc.nome, qui: t.kc.qui, batteria: t.kc.qui ? t.kc.batteria : -1, carica: !!t.kc.carica, dev: solo(an) })
        const presi = v.map(x => x.dev ? x.dev.id : "")
        for (const d of s.dispositivi) if (!presi.includes(d.id)) v.push({ id: d.id, tipo: /android/i.test(d.nome) ? "android" : /iphone/i.test(d.nome) ? "iphone" : "", nome: d.nome, qui: !!d.qui, batteria: -1, carica: false, dev: d })
        return v
    }
    property string preferito: ""              // il telefono in primo piano: lo scegli tu, non cambia da solo
    readonly property var primo: telefoni.find(x => x.id === preferito) || telefoni.find(x => x.qui) || telefoni[0] || { id: "", tipo: "", nome: "", qui: false, batteria: -1, carica: false, dev: null }
    onCasaChanged: if (casa && !preferito) preferito = primo.id
    function comeSta(x) {
        if (x.dev && x.dev.fermo && x.dev.comanda) return Lingua.t("Scollegato: comanda di nuovo il PC solo se lo consenti")
        if (!x.qui) return x.id === "iphone" ? Lingua.t("Lontano o con il Bluetooth spento") : x.dev && x.id === x.dev.id ? Lingua.t("Collegato dal %1", x.dev.quando) : Lingua.t("Lontano")
        return x.batteria >= 0 ? (x.carica ? Lingua.t("Batteria %1%, in carica", x.batteria) : Lingua.t("Batteria %1%", x.batteria)) : Lingua.t("Aperto adesso")
    }
    // schermo e controllo del telefono in primo piano
    readonly property bool suoSchermo: primo.tipo === "android" || (primo.tipo === "iphone" && !!t.schermo && (t.abbinato || altroTelefono || offreSchermo))
    function apriSchermo() { if (primo.tipo === "android") schermoAndroid(); else tel.schermo() }
    readonly property bool primaVolta: s.dispositivi.length === 0 && !unTelefono
    readonly property string pagina: vista === "webcam" ? (primo.dev && acceso ? vista : "casa") : t.abbinato ? vista : "casa"
    // ---- il telefono come webcam
    readonly property var cam: s.webcam || ({})
    readonly property bool webcam: pronto && visto && !collega && pagina === "webcam"
    readonly property bool camCodice: webcam && !!cam.driver && !cam.attiva && !installa
    property string camUrl: ""
    property bool camNumerico: false
    readonly property string camDa: primo.dev && primo.dev.id === cam.id ? primo.nome : cam.da || ""
    function camRifai() { if (camCodice) api.webcamCodice(primo.dev.id, camNumerico) }
    function camInstalla() { avviso = ""; installa = true; api.installaWebcam() }
    onCamNumericoChanged: camRifai()
    property bool installa: false              // sto installando la fotocamera virtuale
    onCamCodiceChanged: { camUrl = ""; camRifai() }
    Timer { interval: 100000; running: win.camCodice; repeat: true; onTriggered: win.camRifai() }
    property bool altro: false                 // «Collega un altro»
    property bool premuto: false               // hai premuto «Collega»: i passi che mancano vanno avanti da soli
    property bool comanda: false               // il telefono che stai collegando potrà comandare il PC
    property string url: ""
    property bool numerico: false
    property bool caduto: false
    property string avviso: ""
    property bool bene: false
    readonly property bool acceso: s.attivo && s.qui && s.porta
    readonly property bool collega: pronto && visto && (altro || primaVolta)
    readonly property bool mostraCodice: collega && passo === "codice" && acceso
    readonly property bool casa: pronto && visto && !collega && pagina === "casa"
    readonly property string manca: !s.rete ? "rete" : !s.attivo ? "spento" : !s.scelta ? "nuova" : !s.porta ? "porta" : ""
    component Riga: Rectangle {
        id: rg
        property string titolo; property string sotto: ""
        default property alias fine: coda.data
        Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
        RowLayout { id: coda; anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 12; spacing: 12
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Txt { Layout.fillWidth: true; text: rg.titolo; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: rg.sotto; size: 12; alpha: 0.75; textFormat: Text.PlainText } } }
    }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: win.indietro() }
    function indietro() {
        if (collega && passo !== "scegli") { if (passo === "android") tel.fermaAndroid(); if (passo === "bt") tel.fermaAbbina(); if (altro && diretto) altro = false; else { passo = "scegli"; if (primaVolta) altro = false } }
        else if (altro) altro = false
        else if (pagina !== "casa") vista = "casa"
        else esci()
    }
    // con un lavoro a metà il primo «Chiudi» avvisa, il secondo chiude
    property bool avvisato: false
    readonly property string aMeta: lettura.parte ? Lingua.t("Il messaggio sta ancora partendo") : collega && passo === "bt" && bt.aMeta ? Lingua.t("L'abbinamento non è finito") : collega && passo === "android" && andro.fase === "installo" ? Lingua.t("Sto installando scrcpy") : installa ? Lingua.t("Sto installando la fotocamera") : ""
    onAMetaChanged: { if (avvisato) avviso = ""; avvisato = false }
    function esci() { if (aMeta && !avvisato) { avvisato = true; di(Lingua.t("%1: premi di nuovo per chiudere.", aMeta), false) } else Qt.quit() }
    property string scelto: ""                 // quale telefono sto collegando: iphone o android
    property bool diretto: false               // ci sono arrivato da un pulsante, non dalla scelta del telefono
    function vai(p, d) { diretto = d; passo = p; altro = true; if (p === "bt") bt.passo = { fase: t.abbinato ? "permessi" : "pronto" } }
    // senza il motore dei messaggi (non fa parte di Mocha OS) l'iPhone si collega solo per schermo, controllo e file
    readonly property bool soloSchermo: !t.motore && !t.puoInstallare
    readonly property bool offreSchermo: soloSchermo && !!t.schermo && manca !== "rete"
    function schermo() { if (t.abbinato || !android) tel.schermo(); else schermoAndroid() }
    function schermoAndroid() { andro = { fase: "cerco" }; vai("android", true); tel.schermoAndroid() }
    function rifai() { if (mostraCodice) api.codicePer(numerico, comanda && s.telecomando) }
    function avanti() { if (manca === "porta") api.apriPorta(); else { premuto = true; api.accendi(true) } }
    onMostraCodiceChanged: { url = ""; rifai() }
    onNumericoChanged: rifai()
    onComandaChanged: rifai()
    Component.onCompleted: { api.chiedi("stato"); tel.pronta() }          // se il servizio aveva risposto prima che la finestra fosse pronta
    Timer { interval: 100000; running: win.mostraCodice; repeat: true; onTriggered: win.rifai() }
    property bool muto: false                  // il servizio non risponde: lo dico, invece di restare su «Mi preparo…»
    Timer { interval: 8000; running: !win.pronto || !win.visto; onTriggered: win.muto = true }
    Timer { interval: 10000; running: win.pronto; repeat: true; onTriggered: { api.chiedi("stato"); tel.aggiorna() } }
    Timer { id: pulito; interval: 5000; onTriggered: win.avviso = "" }
    function di(t, ok) { avviso = t; bene = ok; if (ok) pulito.restart(); else pulito.stop() }
    Connections {
        target: tel
        function onStato(m) { win.t = m; win.visto = true }
        function onConversazioni(v) { win.lettere = v }
        function onEsito(f, ok) { win.di(f, ok) }
        function onAndroid(m) { win.andro = m; if (m.fase === "aperto") { win.altro = false; win.di(Lingua.t("Schermo aperto"), true) } }
        function onApri(v, k) {
            if (v === "collega") win.vai("scegli", false)
            else if (v === "schermo") win.schermo()
            else { win.altro = false; win.vista = v === "messaggi" ? v : "casa"; if (k) lettura.apri(k) }
            win.raise(); win.requestActivate()
        }
    }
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
            else if (m.op === "caduto") { if (win.pronto) { win.caduto = true; win.di(Lingua.t("Il servizio si è fermato: lo riavvio"), false) } }
            else if (m.op === "codice") win.url = m.url
            else if (m.op === "webcam-codice") win.camUrl = m.url
            else if (m.op === "webcam-installata") { win.installa = false; win.di(m.ok ? Lingua.t("Fotocamera pronta") : m.frase, m.ok); api.chiedi("stato") }
            else if (m.op === "abbinato" && !m.ospite) { win.altro = false; win.di(Lingua.t("%1 collegato", m.nome), true); api.chiedi("stato") }
            else if (m.op === "negato") { win.comanda = false; win.di(Lingua.t("Il Telecomando è rimasto spento: per usarlo rispondi OK alla domanda di KDE"), false) }
            else if (m.op === "porta" && m.frase) win.di(m.frase, m.ok)
            else if (m.op === "scelti") { win.di(m.quanti === 0 ? (m.cartelle ? Lingua.t("Posso mandare solo file, non cartelle") : Lingua.t("Non trovo questo file sul PC")) : (m.quanti === 1 ? Lingua.t("File pronto: apri Mocha sul telefono") : Lingua.t("File pronti: apri Mocha sul telefono")), m.quanti > 0); api.chiedi("stato") }
        }
    }

    Foglio {
        anchors.fill: parent
        Altezza { id: misura; massima: 780; serve: colonna.implicitHeight; pronta: win.pronto || win.muto; vistaScelta: win.collega + win.passo + win.pagina + (win.webcam && !!win.cam.attiva) }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                id: testa
                icona: "mochaglass-ponte"; titolo: win.collega ? Lingua.t("Collega il telefono") : Lingua.t("Telefono")
                sotto: !win.pronto || !win.visto ? (win.muto ? Lingua.t("Non risponde ancora") : Lingua.t("Mi preparo…"))
                     : win.collega ? ({ scegli: Lingua.t("Una volta sola, poi si ritrovano da soli"), bt: Lingua.t("iPhone · messaggi e controllo"), codice: Lingua.t("Foto, file e telecomando"), android: Lingua.t("Android · schermo e controllo") })[win.passo]
                     : win.s.usa ? Lingua.t("%1 sta comandando il PC", win.s.usa) : win.t.qui || win.t.kc.qui ? Lingua.t("Collegato") : win.unTelefono ? Lingua.t("Il telefono è lontano") : win.acceso ? Lingua.t("Pronto nella rete «%1»", win.s.rete) : Lingua.t("Il collegamento è spento")
                stato: !win.pronto || !win.visto || win.collega ? "transparent" : win.s.usa ? Theme.accent : win.t.qui || win.t.kc.qui || (!win.unTelefono && win.acceso) ? Theme.green : Theme.peach
                onChiudi: win.esci()
                TelTasto { visible: win.collega && win.passo === "codice" && win.unTelefono; text: Lingua.t("Lo faccio dopo"); onClicked: win.altro = false }
                TelTasto { visible: win.collega && (win.altro || win.passo !== "scegli"); text: Lingua.t("Indietro"); onClicked: win.indietro() }
                TelTasto { visible: win.webcam; text: Lingua.t("Indietro"); onClicked: win.indietro() }
                TelTasto { visible: !win.collega && !!win.s.usa; text: Lingua.t("Scollega"); danger: true; onClicked: api.scollega() }
            }
            RowLayout {
                id: schede
                visible: win.pronto && win.visto && !win.collega && win.pagina === "messaggi"
                Layout.fillWidth: true; spacing: 8
                TelTasto { text: Lingua.t("Telefono"); onClicked: win.vista = "casa" }
                TelTasto { text: win.nuovi ? Lingua.t("Messaggi · %1", win.nuovi) : Lingua.t("Messaggi"); selected: true }
            }

            // ---- il servizio non risponde (continuo a provare: appena risponde, questa parte sparisce)
            ColumnLayout {
                visible: win.muto && (!win.pronto || !win.visto)
                Layout.fillWidth: true; Layout.topMargin: 26; Layout.bottomMargin: 26; spacing: 8
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; text: Lingua.t("Non riesco a partire") }
                Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 440; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.75; wrapMode: Text.WordWrap
                      text: Lingua.t("Continuo a provare da solo. Se dura più di un minuto, chiudi la sessione e rientra.") }
            }

            // ---- messaggi
            TelMessaggi { id: lettura; visible: win.pronto && win.visto && !win.collega && win.pagina === "messaggi"
                lista: win.lettere; st: win.t; Layout.fillWidth: true; Layout.preferredHeight: 460; onAvanti: win.vai("bt", true) }

            // questa parte scorre se non ci sta; testata e pulsanti in fondo restano fermi
            Flickable {
                visible: win.pronto && win.visto && win.pagina !== "messaggi" || win.collega
                Layout.fillWidth: true; clip: true; boundsBehavior: Flickable.StopAtBounds
                Layout.preferredHeight: Math.min(corpo.implicitHeight, misura.tetto - 76 - testa.implicitHeight - 16 - (schede.visible ? schede.implicitHeight + 16 : 0) - (fondo.visible ? fondo.implicitHeight + 16 : 0) - (chiede.visible ? chiede.implicitHeight + 16 : 0))
                contentHeight: corpo.implicitHeight; interactive: contentHeight > height + 1
                ColumnLayout {
                    id: corpo
                    width: parent.width; spacing: 12
                    // ---- quale telefono
                    RowLayout {
                        visible: win.collega && win.passo === "scegli"
                        Layout.fillWidth: true; Layout.topMargin: 4; spacing: 16; uniformCellSizes: true
                        Repeater {
                            model: [{ id: "iphone", nome: "iPhone", cosa: win.soloSchermo ? Lingua.t("Schermo e controllo, foto, file e telecomando.") : Lingua.t("Messaggi, schermo e controllo, foto, file e telecomando.") },
                                    { id: "android", nome: "Android", cosa: Lingua.t("Foto, file e telecomando. Poi, da qui, anche schermo e controllo.") }]
                            Rectangle {
                                id: qt
                                required property var modelData
                                function scegli() { win.scelto = modelData.id; win.passo = modelData.id === "iphone" && !win.t.permesso && !win.soloSchermo ? "bt" : "codice"; win.diretto = false; win.altro = true; if (win.passo === "bt") bt.passo = { fase: win.t.abbinato ? "permessi" : "pronto" } }
                                Layout.fillWidth: true; implicitHeight: 190; radius: 20
                                color: qm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                                border.width: activeFocus ? 2 : 0; border.color: Theme.accent
                                Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                                activeFocusOnTab: true; Keys.onReturnPressed: scegli(); Keys.onSpacePressed: scegli()
                                Accessible.role: Accessible.Button; Accessible.name: modelData.nome
                                ColumnLayout { anchors.fill: parent; anchors.margins: 20; spacing: 8
                                    Ico { name: "smartphone"; px: 48 }
                                    Txt { text: qt.modelData.nome; size: 20; display: true; font.weight: Font.Bold }
                                    Txt { Layout.fillWidth: true; text: qt.modelData.cosa; size: 13; alpha: 0.75; wrapMode: Text.WordWrap }
                                    Item { Layout.fillHeight: true } }
                                MouseArea { id: qm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: qt.scegli() }
                            }
                        }
                    }
                    TelAbbina { id: bt; visible: win.collega && win.passo === "bt"; st: win.t; Layout.fillWidth: true
                        onFatto: { if (win.diretto) win.altro = false; else win.passo = "codice" } }

                    // ---- schermo di Android
                    ColumnLayout {
                        visible: win.collega && win.passo === "android"; Layout.fillWidth: true; spacing: 16
                        RowLayout { visible: win.andro.fase === "codice"; Layout.fillWidth: true; spacing: 26
                            Rectangle { Layout.preferredWidth: 260; Layout.preferredHeight: 260; radius: 24; color: "white"
                                Prison.Barcode { visible: win.andro.fase === "codice"; anchors.fill: parent; anchors.margins: 14; barcodeType: Prison.Barcode.QRCode; content: win.andro.url || " "
                                                 foregroundColor: "#11111b"; backgroundColor: "white" } }
                            ColumnLayout { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 12
                                TelPasso { n: "1"; testo: Lingua.t("Impostazioni › Informazioni: tocca sette volte «Numero build».") }
                                TelPasso { n: "2"; testo: Lingua.t("Opzioni sviluppatore › accendi «Debug wireless» e aprilo.") }
                                TelPasso { n: "3"; testo: Lingua.t("Tocca «Accoppia dispositivo con codice QR» e inquadra questo.") }
                                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; text: Lingua.t("Con il cavo e il «Debug USB» acceso il codice non serve.") } } }
                        Txt { visible: win.andro.fase !== "codice"; Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; lineHeight: 1.2; color: win.andro.fase === "errore" ? Theme.peach : Theme.text
                              text: ({ manca: Lingua.t("Lo schermo di Android usa scrcpy, un programma libero. Va installato una volta e chiede la password."), cerco: Lingua.t("Cerco il telefono…"), installo: Lingua.t("Installo scrcpy…") })[win.andro.fase] || win.andro.frase || "" }
                        TelTasto { visible: win.andro.fase === "manca"; primary: true; text: Lingua.t("Installa"); onClicked: tel.installaAndroid() }
                        TelTasto { visible: win.andro.fase === "errore"; primary: true; text: Lingua.t("Riprova"); onClicked: tel.schermoAndroid() }
                    }

                    // ---- manca qualcosa: una cosa sola da fare
                    ColumnLayout {
                        visible: win.collega && win.passo === "codice" && !win.acceso
                        Layout.fillWidth: true; Layout.topMargin: 12; Layout.bottomMargin: 12; spacing: 12
                        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; wrapMode: Text.WordWrap
                              text: ({ rete: Lingua.t("Il PC non è in rete"), spento: Lingua.t("Collega il telefono"), nuova: Lingua.t("Questa rete è nuova"), porta: Lingua.t("Manca l'ultimo passo") })[win.manca] || Lingua.t("Mi preparo…") }
                        Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 520; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; lineHeight: 1.2; visible: text !== ""
                              text: ({ rete: Lingua.t("Collegalo al Wi-Fi di casa."),
                                       spento: Lingua.t("Funziona solo nella rete «%1» e solo con i telefoni che colleghi tu. Usalo in una rete di cui ti fidi.", win.s.rete),
                                       nuova: Lingua.t("Il telefono si collega solo nelle reti che scegli tu. Usa «%1» solo se ti fidi.", win.s.rete),
                                       porta: Lingua.t("Il firewall blocca il telefono. Va aperta una porta, solo per la rete di casa. Chiede la password una volta sola.") })[win.manca] || "" }
                        TelTasto { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 4; primary: true; visible: win.manca !== "" && win.manca !== "rete"
                              text: win.manca === "spento" ? Lingua.t("Collega") : win.manca === "nuova" ? Lingua.t("Usa anche qui") : Lingua.t("Apri la porta"); onClicked: win.avanti() }
                        TelTasto { Layout.alignment: Qt.AlignHCenter; visible: win.offreSchermo && win.scelto === "iphone"; spento: win.t.aperto; text: win.t.aperto ? Lingua.t("Schermo aperto") : Lingua.t("Schermo e controllo dell'iPhone"); onClicked: tel.schermo() }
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
                            TelPasso { n: "1"; testo: Lingua.t("Collega il telefono al Wi-Fi «%1».", win.s.rete) }
                            TelPasso { n: "2"; testo: Lingua.t("Inquadra il codice con la fotocamera e apri il link.") }
                            TelPasso { n: "3"; testo: win.numerico ? Lingua.t("Con questo codice non aggiungere l'icona: smette di funzionare se il PC cambia indirizzo.") : Lingua.t("Sull'iPhone tocca «Aggiungi l'icona»: la prossima volta basta quella.") }
                            RowLayout { Layout.topMargin: 2; spacing: 8
                                TelTasto { text: win.numerico ? Lingua.t("Torna al codice normale") : Lingua.t("Il link non si apre?"); size: 13; onClicked: win.numerico = !win.numerico }
                                TelTasto { visible: win.offreSchermo && win.scelto === "iphone"; size: 13; spento: win.t.aperto; text: win.t.aperto ? Lingua.t("Schermo aperto") : Lingua.t("Schermo e controllo dell'iPhone"); onClicked: tel.schermo() } }
                        }
                    }
                    Rectangle {
                        visible: win.mostraCodice
                        Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                            Ico { name: "input-mouse"; px: 26 }
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; size: 14; font.weight: Font.DemiBold; text: Lingua.t("Può comandare il PC") }
                                Txt { Layout.fillWidth: true; size: 12; alpha: 0.65
                                      text: win.s.chiede ? Lingua.t("KDE ti chiede il permesso: rispondi alla sua finestra.") : Lingua.t("Mouse, tastiera e volume dal telefono. Mai a schermo bloccato.") } }
                            TelInterruttore { acceso: win.comanda; Accessible.name: Lingua.t("Può comandare il PC"); opacity: win.s.chiede ? 0.45 : 1
                                onPremuto: { if (win.s.chiede) return; win.comanda = !win.comanda; if (win.comanda && !win.s.telecomando) api.comanda("", true) } } }
                    }

                    // ---- il telefono in primo piano
                    Protagonista {
                        visible: win.casa
                        titolo: win.primo.nome; sotto: win.comeSta(win.primo)
                        quota: win.primo.batteria >= 0 ? win.primo.batteria / 100 : -1
                        TelTasto { inverso: true; primary: true; visible: win.suoSchermo; readonly property bool gia: win.primo.tipo === "iphone" && win.t.aperto
                                   spento: gia; text: gia ? Lingua.t("Schermo aperto") : Lingua.t("Schermo e controllo"); onClicked: win.apriSchermo() }
                        TelTasto { inverso: true; visible: win.primo.id === "iphone"; text: win.nuovi ? Lingua.t("Messaggi · %1", win.nuovi) : Lingua.t("Messaggi"); onClicked: win.vista = "messaggi" }
                        TelTasto { inverso: true; visible: win.primo.id === "iphone" && !win.primo.qui; text: Lingua.t("Riprova"); onClicked: tel.riprova() }
                        TelTasto { inverso: true; visible: win.primo.id === "android" && win.primo.qui || win.primo.tipo === "iphone" && win.t.kc.qui && !win.t.kc.android; text: Lingua.t("Fallo squillare"); onClicked: tel.kc("ring") }
                        TelTasto { inverso: true; visible: win.primo.id === "android" && win.primo.qui || win.primo.tipo === "iphone" && win.t.kc.qui && !win.t.kc.android; text: Lingua.t("Manda gli appunti"); onClicked: tel.kc("clip") }
                        TelTasto { inverso: true; primary: !win.suoSchermo; visible: !!win.primo.dev && !!win.primo.dev.fermo && !!win.primo.dev.comanda && win.s.attivo; text: Lingua.t("Consenti"); onClicked: api.consenti(win.primo.dev.id) }
                    }
                    // ---- mandare un file a quel telefono, e a nessun altro
                    Rectangle {
                        id: lascia
                        readonly property int attesa: win.primo.dev ? win.primo.dev.mandati || 0 : 0
                        function vai() { api.scegli(win.primo.dev.id) }
                        visible: win.casa && win.acceso && !!win.primo.dev
                        Layout.fillWidth: true; implicitHeight: 84; radius: 20
                        color: cade.containsDrag ? Theme.alpha(Theme.accent, 0.22) : lm.containsMouse || activeFocus ? Qt.rgba(0, 0, 0, 0.34) : Qt.rgba(0, 0, 0, 0.25)
                        border.width: cade.containsDrag || activeFocus ? 2 : 0; border.color: Theme.accent
                        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                        activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Manda un file a %1", win.primo.nome); Accessible.onPressAction: vai()
                        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
                        MouseArea { id: lm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: lascia.vai() }
                        DropArea { id: cade; anchors.fill: parent; keys: ["text/uri-list"]
                            onDropped: e => { api.manda(e.urls, win.primo.dev.id); e.acceptProposedAction() } }
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 14; spacing: 12
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; size: 16; font.weight: Font.Bold
                                      text: cade.containsDrag ? Lingua.t("Lascia qui") : lascia.attesa ? (lascia.attesa === 1 ? Lingua.t("Un file aspetta") : Lingua.t("%1 file aspettano", lascia.attesa)) : Lingua.t("Trascina qui un file") }
                                Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; textFormat: Text.PlainText; text: lascia.attesa ? Lingua.t("Apri Mocha su %1", win.primo.nome) : Lingua.t("O fai clic per sceglierlo. Lo riceve solo %1", win.primo.nome) } }
                            TelTasto { visible: lascia.attesa > 0; text: Lingua.t("Annulla"); size: 13; onClicked: { win.avviso = ""; api.ritira(win.primo.dev.id) } } }
                    }
                    Riga { visible: win.casa && win.acceso && !!win.primo.dev; titolo: Lingua.t("Telefono come webcam")
                        sotto: win.cam.attiva ? Lingua.t("In onda da %1", win.camDa) : Lingua.t("Le videochiamate vedono «Fotocamera di Mocha»")
                        TelTasto { size: 13; visible: !!win.cam.attiva; text: Lingua.t("Ferma"); onClicked: api.webcam({ ferma: true }) }
                        TelTasto { size: 13; text: Lingua.t("Apri"); Accessible.name: Lingua.t("Apri Telefono come webcam"); onClicked: win.vista = "webcam" } }

                    // ---- il telefono come webcam
                    Protagonista {
                        visible: win.webcam
                        titolo: !win.cam.driver ? Lingua.t("Manca la fotocamera virtuale") : win.cam.attiva ? Lingua.t("Webcam in onda") : win.cam.errore ? Lingua.t("Webcam ferma") : Lingua.t("Telefono come webcam")
                        sotto: win.installa ? Lingua.t("La installo: può volerci qualche minuto.")
                             : !win.cam.driver ? Lingua.t("Si installa una volta, chiede la password e occupa circa 420 MB.")
                             : win.cam.attiva ? Lingua.t("Da %1. Nelle videochiamate scegli «Fotocamera di Mocha».", win.camDa)
                             : ({ accordo: Lingua.t("Il PC non ha accettato il video: riprova dal telefono."), video: Lingua.t("Il video si è interrotto: riprova dal telefono."),
                                  pezzi: Lingua.t("Mancano dei pezzi per ricevere il video: installali da qui."), sfoca: Lingua.t("La sfocatura non funziona: spegnila qui sotto, poi riavvia dal telefono."),
                                  ferma: Lingua.t("Non arrivavano più immagini: riavvia dal telefono e tienilo sbloccato.") })[win.cam.errore]
                               || Lingua.t("Le videochiamate vedono «Fotocamera di Mocha».")
                        TelTasto { inverso: true; primary: true; visible: !!win.cam.attiva; text: Lingua.t("Ferma"); onClicked: api.webcam({ ferma: true }) }
                        TelTasto { inverso: true; primary: true; visible: !win.cam.driver || win.cam.errore === "pezzi"; spento: win.installa; text: win.installa ? Lingua.t("Installo…") : Lingua.t("Installa")
                                   onClicked: win.camInstalla() }
                    }
                    RowLayout {
                        visible: win.camCodice; Layout.fillWidth: true; Layout.topMargin: 4; spacing: 26
                        Rectangle { Layout.preferredWidth: 260; Layout.preferredHeight: 260; Layout.alignment: Qt.AlignTop; radius: 24; color: "white"; opacity: win.camUrl ? 1 : 0.2
                            Accessible.role: Accessible.Graphic; Accessible.name: Lingua.t("Codice da inquadrare col telefono")
                            Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                            Prison.Barcode { visible: win.camUrl !== ""; anchors.fill: parent; anchors.margins: 14; barcodeType: Prison.Barcode.QRCode; content: win.camUrl
                                             foregroundColor: "#11111b"; backgroundColor: "white" } }
                        ColumnLayout { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 12
                            TelPasso { n: "1"; testo: Lingua.t("Inquadra il codice con la fotocamera e apri il link.") }
                            TelPasso { n: "2"; testo: win.primo.tipo === "android" ? Lingua.t("Il browser dice che il sito non è sicuro: tocca «Avanzate», poi «Procedi».") : Lingua.t("Safari dice che la connessione non è privata: tocca «Mostra dettagli», poi «visita il sito web».") }
                            TelPasso { n: "3"; testo: Lingua.t("Tocca «Avvia la webcam» e consenti la fotocamera.") }
                            Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; text: Lingua.t("L'avviso è normale: il certificato lo ha fatto questo PC, non un ente esterno.") }
                            TelTasto { size: 13; text: win.camNumerico ? Lingua.t("Torna al codice normale") : Lingua.t("Il link non si apre?"); onClicked: win.camNumerico = !win.camNumerico } }
                    }
                    Riga { visible: win.webcam && !!win.cam.driver; titolo: Lingua.t("Fotocamera")
                        Repeater { model: ["posteriore", "anteriore"]
                            TelTasto { required property string modelData; size: 13; text: modelData === "posteriore" ? Lingua.t("Posteriore") : Lingua.t("Anteriore"); selected: win.cam.camera === modelData; onClicked: api.webcam({ camera: modelData }) } } }
                    Riga { visible: win.webcam && !!win.cam.driver; titolo: Lingua.t("Sfoca lo sfondo"); sotto: win.cam.puoSfocare ? Lingua.t("Lo fa il PC, senza mandare niente fuori") : Lingua.t("Manca il pezzo che riconosce la persona")
                        TelInterruttore { visible: !!win.cam.puoSfocare; acceso: !!win.cam.sfoca; Accessible.name: Lingua.t("Sfoca lo sfondo"); onPremuto: api.webcam({ sfoca: !win.cam.sfoca }) }
                        TelTasto { size: 13; visible: !win.cam.puoSfocare; spento: win.installa; text: win.installa ? Lingua.t("Installo…") : Lingua.t("Installa"); onClicked: win.camInstalla() } }
                    // ---- righe del telefono in primo piano
                    Rectangle {
                        id: ultimo
                        readonly property var d: win.lettere[0] || null
                        visible: win.casa && win.primo.id === "iphone" && !!d
                        function vai() { win.vista = "messaggi"; lettura.apri(d.chiave) }
                        Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: um.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                        activeFocusOnTab: true; Keys.onReturnPressed: vai(); Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Ultimo messaggio")
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                            Rectangle { visible: !!ultimo.d && ultimo.d.nuovi; implicitWidth: 8; implicitHeight: 8; radius: 4; color: Theme.accent }
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; text: ultimo.d ? ultimo.d.nome : ""; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                                Txt { Layout.fillWidth: true; text: ultimo.d ? ultimo.d.ultimo : ""; size: 12; alpha: 0.75; textFormat: Text.PlainText } }
                            Txt { text: ultimo.d ? lettura.quando(ultimo.d.quando) : ""; size: 12; alpha: 0.6 } }
                        MouseArea { id: um; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ultimo.vai() }
                    }
                    RowLayout { visible: win.casa && win.primo.id === "iphone" && win.t.qui && !win.t.permesso; Layout.fillWidth: true; spacing: 12
                        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: Theme.peach; text: Lingua.t("L'iPhone non fa ancora leggere i messaggi al PC.") }
                        TelTasto { size: 13; text: Lingua.t("Sistema"); onClicked: win.vai("bt", true) } }
                    GridLayout {
                        id: griglia                      // non guarda `visible` dei figli: nascosta lei, sarebbero nascosti per sempre
                        readonly property bool conAudio: win.casa && win.primo.id === "iphone" && win.t.qui && win.t.audio !== ""
                        readonly property bool conMani: win.casa && win.s.attivo && !!win.primo.dev && !(win.primo.dev.fermo && win.primo.dev.comanda)
                        visible: win.casa && (conAudio || conMani || win.primo.tipo !== "android")
                        Layout.fillWidth: true; columns: 2; columnSpacing: 12; rowSpacing: 12
                        Riga { Layout.preferredWidth: 1; visible: griglia.conAudio; id: suono; titolo: Lingua.t("Audio dalle casse del PC")
                            TelInterruttore { acceso: win.t.audio === "pc"; Accessible.name: Lingua.t("Audio dell'iPhone dalle casse del PC"); onPremuto: tel.audio(win.t.audio !== "pc") } }
                        Riga { Layout.preferredWidth: 1; visible: griglia.conMani; id: mani; titolo: Lingua.t("Può comandare il PC"); sotto: Lingua.t("Mai a schermo bloccato")
                            TelInterruttore { acceso: !!win.primo.dev && !!win.primo.dev.comanda; Accessible.name: Lingua.t("Può comandare il PC"); opacity: win.s.chiede ? 0.45 : 1
                                onPremuto: if (!win.s.chiede) api.comanda(win.primo.dev.id, !win.primo.dev.comanda) } }
                        Riga { Layout.preferredWidth: 1; visible: win.casa && win.primo.tipo !== "android"; Layout.columnSpan: griglia.conAudio === griglia.conMani ? 2 : 1; titolo: Lingua.t("Foto dell'iPhone"); sotto: Lingua.t("Col cavo, solo quelle nuove")
                            TelTasto { size: 13; text: Lingua.t("Importa"); onClicked: api.foto() } }
                    }
                    // un iPhone c'è già sulla pagina, ma senza Bluetooth: i messaggi si attivano da qui
                    Riga { visible: win.casa && !win.t.abbinato && !win.soloSchermo && !win.android; titolo: Lingua.t("Messaggi e schermo dell'iPhone"); sotto: Lingua.t("Si attivano una volta, via Bluetooth")
                        TelTasto { size: 13; text: Lingua.t("Attiva"); onClicked: win.vai("bt", true) } }
                    // ---- foto, file e telecomando: serve la rete di casa
                    Rectangle {
                        visible: win.casa && !win.acceso
                        Layout.fillWidth: true; implicitHeight: Math.max(64, spente.implicitHeight + 24); radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                            ColumnLayout { id: spente; Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; size: 14; font.weight: Font.DemiBold; text: Lingua.t("File e telecomando spenti") }
                                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.75
                                      text: ({ rete: Lingua.t("Il PC non è in rete."), spento: Lingua.t("Solo per i telefoni che colleghi tu. Accendi se ti fidi della rete «%1».", win.s.rete), nuova: Lingua.t("La rete «%1» è nuova: usala solo se ti fidi.", win.s.rete), porta: Lingua.t("Il firewall blocca il telefono. Chiede la password una volta.") })[win.manca] || "" } }
                            TelTasto { visible: win.manca !== "" && win.manca !== "rete"; size: 13; text: win.manca === "spento" ? Lingua.t("Accendi") : win.manca === "nuova" ? Lingua.t("Usa anche qui") : Lingua.t("Apri la porta"); onClicked: win.avanti() } }
                    }
                    // ---- gli altri telefoni: «Scegli» li porta in primo piano, con tutto quello che sanno fare
                    Txt { visible: win.casa && win.telefoni.length > 1; Layout.topMargin: 4; text: win.telefoni.length > 2 ? Lingua.t("Altri telefoni") : Lingua.t("Un altro telefono"); size: 16; font.weight: Font.Bold }
                    Repeater {
                        model: win.casa ? win.telefoni.filter(x => x.id !== win.primo.id) : []
                        Riga { required property var modelData
                            titolo: modelData.nome; sotto: win.comeSta(modelData)
                            TelTasto { size: 13; text: Lingua.t("Scegli"); onClicked: win.preferito = modelData.id } }
                    }
                }
            }
            Txt { id: chiede; visible: win.casa && !!win.s.chiede; Layout.fillWidth: true; size: 13; color: Theme.peach; text: Lingua.t("KDE ti chiede il permesso: rispondi alla sua finestra.") }
            RowLayout {
                id: fondo
                visible: win.pronto && win.visto && (win.avviso !== "" || win.casa)
                Layout.fillWidth: true; spacing: 12
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: win.bene ? Theme.green : Theme.peach; text: win.avviso }
                TelTasto { visible: win.casa && !!win.primo.dev; text: Lingua.t("Togli"); danger: true; conferma: true; Accessible.description: Lingua.t("Scollega %1", win.primo.nome)
                           onClicked: { const k = win.primo.dev.id; if (win.primo.id === k) win.preferito = ""; api.togli(k) } }
                TelTasto { text: Lingua.t("File ricevuti"); visible: win.casa; onClicked: api.apriCartella() }
                TelTasto { visible: win.casa; text: Lingua.t("Collega un altro"); onClicked: { win.comanda = win.s.telecomando; win.vai("scegli", false) } }
                TelTasto { visible: win.casa && win.s.attivo; text: Lingua.t("Spegni"); Accessible.name: Lingua.t("Spegni file e telecomando"); onClicked: api.accendi(false) }
            }
        }
    }
}
