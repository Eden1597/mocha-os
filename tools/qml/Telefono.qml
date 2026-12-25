import QtQuick
import QtQuick.Layouts
import org.kde.prison as Prison
import Mocha

// «Telefono»: tutto il telefono in una finestra. Collegarlo (Bluetooth e Wi-Fi), messaggi, schermo e controllo, file, chi può comandare il PC.
Window {
    id: win
    width: 820; height: misura.alta
    visible: true
    color: "transparent"
    title: "Telefono"
    flags: Qt.Window | Qt.FramelessWindowHint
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
        if (x.dev && x.dev.fermo && x.dev.comanda) return "Scollegato: comanda di nuovo il PC solo se lo consenti"
        if (!x.qui) return x.id === "iphone" ? "Lontano o con il Bluetooth spento" : x.dev && x.id === x.dev.id ? "Collegato dal " + x.dev.quando : "Lontano"
        return x.batteria >= 0 ? "Batteria " + x.batteria + "%" + (x.carica ? ", in carica" : "") : "Aperto adesso"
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
    Shortcut { sequence: "Escape"; onActivated: win.indietro() }
    function indietro() {
        if (collega && passo !== "scegli") { if (passo === "android") tel.fermaAndroid(); if (passo === "bt") tel.fermaAbbina(); if (altro && diretto) altro = false; else { passo = "scegli"; if (primaVolta) altro = false } }
        else if (altro) altro = false
        else if (pagina !== "casa") vista = "casa"
        else esci()
    }
    // con un lavoro a metà il primo «Chiudi» avvisa, il secondo chiude
    property bool avvisato: false
    readonly property string aMeta: lettura.parte ? "Il messaggio sta ancora partendo" : collega && passo === "bt" && bt.aMeta ? "L'abbinamento non è finito" : collega && passo === "android" && andro.fase === "installo" ? "Sto installando scrcpy" : installa ? "Sto installando la fotocamera" : ""
    onAMetaChanged: { if (avvisato) avviso = ""; avvisato = false }
    function esci() { if (aMeta && !avvisato) { avvisato = true; di(aMeta + ": premi di nuovo per chiudere.", false) } else Qt.quit() }
    onClosing: e => { if (aMeta && !avvisato) { e.accepted = false; esci() } }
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
        function onAndroid(m) { win.andro = m; if (m.fase === "aperto") { win.altro = false; win.di("Schermo aperto", true) } }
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
            else if (m.op === "caduto") { if (win.pronto) { win.caduto = true; win.di("Il servizio si è fermato: lo riavvio", false) } }
            else if (m.op === "codice") win.url = m.url
            else if (m.op === "webcam-codice") win.camUrl = m.url
            else if (m.op === "webcam-installata") { win.installa = false; win.di(m.ok ? "Fotocamera pronta" : m.frase, m.ok); api.chiedi("stato") }
            else if (m.op === "abbinato" && !m.ospite) { win.altro = false; win.di(m.nome + " collegato", true); api.chiedi("stato") }
            else if (m.op === "negato") { win.comanda = false; win.di("Il Telecomando è rimasto spento: per usarlo rispondi OK alla domanda di KDE", false) }
            else if (m.op === "porta" && m.frase) win.di(m.frase, m.ok)
            else if (m.op === "scelti") { win.di(m.quanti === 0 ? (m.cartelle ? "Posso mandare solo file, non cartelle" : "Non trovo questo file sul PC") : (m.quanti === 1 ? "File pronto" : "File pronti") + ": apri Mocha sul telefono", m.quanti > 0); api.chiedi("stato") }
        }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 780; serve: colonna.implicitHeight; pronta: win.pronto || win.muto; vistaScelta: win.collega + win.passo + win.pagina + (win.webcam && !!win.cam.attiva) }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                id: testa
                icona: "mochaglass-ponte"; titolo: win.collega ? "Collega il telefono" : "Telefono"
                sotto: !win.pronto || !win.visto ? (win.muto ? "Non risponde ancora" : "Mi preparo…")
                     : win.collega ? ({ scegli: "Una volta sola, poi si ritrovano da soli", bt: "iPhone · messaggi e controllo", codice: "Foto, file e telecomando", android: "Android · schermo e controllo" })[win.passo]
                     : win.s.usa ? win.s.usa + " sta comandando il PC" : win.t.qui || win.t.kc.qui ? "Collegato" : win.unTelefono ? "Il telefono è lontano" : win.acceso ? "Pronto nella rete «" + win.s.rete + "»" : "Il collegamento è spento"
                stato: !win.pronto || !win.visto || win.collega ? "transparent" : win.s.usa ? Theme.accent : win.t.qui || win.t.kc.qui || (!win.unTelefono && win.acceso) ? Theme.green : Theme.peach
                onChiudi: win.esci()
                TelTasto { visible: win.collega && win.passo === "codice" && win.unTelefono; text: "Lo faccio dopo"; onClicked: win.altro = false }
                TelTasto { visible: win.collega && (win.altro || win.passo !== "scegli"); text: "Indietro"; onClicked: win.indietro() }
                TelTasto { visible: win.webcam; text: "Indietro"; onClicked: win.indietro() }
                TelTasto { visible: !win.collega && !!win.s.usa; text: "Scollega"; danger: true; onClicked: api.scollega() }
            }
            RowLayout {
                id: schede
                visible: win.pronto && win.visto && !win.collega && win.pagina === "messaggi"
                Layout.fillWidth: true; spacing: 8
                TelTasto { text: "Telefono"; onClicked: win.vista = "casa" }
                TelTasto { text: win.nuovi ? "Messaggi · " + win.nuovi : "Messaggi"; selected: true }
            }

            // ---- il servizio non risponde (continuo a provare: appena risponde, questa parte sparisce)
            ColumnLayout {
                visible: win.muto && (!win.pronto || !win.visto)
                Layout.fillWidth: true; Layout.topMargin: 26; Layout.bottomMargin: 26; spacing: 8
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; text: "Non riesco a partire" }
                Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 440; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.75; wrapMode: Text.WordWrap
                      text: "Continuo a provare da solo. Se dura più di un minuto, chiudi la sessione e rientra." }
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
                            model: [{ id: "iphone", nome: "iPhone", cosa: win.soloSchermo ? "Schermo e controllo, foto, file e telecomando." : "Messaggi, schermo e controllo, foto, file e telecomando." },
                                    { id: "android", nome: "Android", cosa: "Foto, file e telecomando. Poi, da qui, anche schermo e controllo." }]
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
                                TelPasso { n: "1"; testo: "Impostazioni › Informazioni: tocca sette volte «Numero build»." }
                                TelPasso { n: "2"; testo: "Opzioni sviluppatore › accendi «Debug wireless» e aprilo." }
                                TelPasso { n: "3"; testo: "Tocca «Accoppia dispositivo con codice QR» e inquadra questo." }
                                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; text: "Con il cavo e il «Debug USB» acceso il codice non serve." } } }
                        Txt { visible: win.andro.fase !== "codice"; Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; lineHeight: 1.2; color: win.andro.fase === "errore" ? Theme.peach : Theme.text
                              text: ({ manca: "Lo schermo di Android usa scrcpy, un programma libero. Va installato una volta e chiede la password.", cerco: "Cerco il telefono…", installo: "Installo scrcpy…" })[win.andro.fase] || win.andro.frase || "" }
                        TelTasto { visible: win.andro.fase === "manca"; primary: true; text: "Installa"; onClicked: tel.installaAndroid() }
                        TelTasto { visible: win.andro.fase === "errore"; primary: true; text: "Riprova"; onClicked: tel.schermoAndroid() }
                    }

                    // ---- manca qualcosa: una cosa sola da fare
                    ColumnLayout {
                        visible: win.collega && win.passo === "codice" && !win.acceso
                        Layout.fillWidth: true; Layout.topMargin: 12; Layout.bottomMargin: 12; spacing: 12
                        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; wrapMode: Text.WordWrap
                              text: ({ rete: "Il PC non è in rete", spento: "Collega il telefono", nuova: "Questa rete è nuova", porta: "Manca l'ultimo passo" })[win.manca] || "Mi preparo…" }
                        Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 520; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; lineHeight: 1.2; visible: text !== ""
                              text: ({ rete: "Collegalo al Wi-Fi di casa.",
                                       spento: "Funziona solo nella rete «" + win.s.rete + "» e solo con i telefoni che colleghi tu. Usalo in una rete di cui ti fidi.",
                                       nuova: "Il telefono si collega solo nelle reti che scegli tu. Usa «" + win.s.rete + "» solo se ti fidi.",
                                       porta: "Il firewall blocca il telefono. Va aperta una porta, solo per la rete di casa. Chiede la password una volta sola." })[win.manca] || "" }
                        TelTasto { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 4; primary: true; visible: win.manca !== "" && win.manca !== "rete"
                              text: win.manca === "spento" ? "Collega" : win.manca === "nuova" ? "Usa anche qui" : "Apri la porta"; onClicked: win.avanti() }
                        TelTasto { Layout.alignment: Qt.AlignHCenter; visible: win.offreSchermo && win.scelto === "iphone"; spento: win.t.aperto; text: win.t.aperto ? "Schermo aperto" : "Schermo e controllo dell'iPhone"; onClicked: tel.schermo() }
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
                            TelPasso { n: "1"; testo: "Collega il telefono al Wi-Fi «" + win.s.rete + "»." }
                            TelPasso { n: "2"; testo: "Inquadra il codice con la fotocamera e apri il link." }
                            TelPasso { n: "3"; testo: win.numerico ? "Con questo codice non aggiungere l'icona: smette di funzionare se il PC cambia indirizzo." : "Sull'iPhone tocca «Aggiungi l'icona»: la prossima volta basta quella." }
                            RowLayout { Layout.topMargin: 2; spacing: 8
                                TelTasto { text: win.numerico ? "Torna al codice normale" : "Il link non si apre?"; size: 13; onClicked: win.numerico = !win.numerico }
                                TelTasto { visible: win.offreSchermo && win.scelto === "iphone"; size: 13; spento: win.t.aperto; text: win.t.aperto ? "Schermo aperto" : "Schermo e controllo dell'iPhone"; onClicked: tel.schermo() } }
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
                            TelInterruttore { acceso: win.comanda; Accessible.name: "Può comandare il PC"; opacity: win.s.chiede ? 0.45 : 1
                                onPremuto: { if (win.s.chiede) return; win.comanda = !win.comanda; if (win.comanda && !win.s.telecomando) api.comanda("", true) } } }
                    }

                    // ---- il telefono in primo piano
                    Protagonista {
                        visible: win.casa
                        titolo: win.primo.nome; sotto: win.comeSta(win.primo)
                        quota: win.primo.batteria >= 0 ? win.primo.batteria / 100 : -1
                        TelTasto { inverso: true; primary: true; visible: win.suoSchermo; readonly property bool gia: win.primo.tipo === "iphone" && win.t.aperto
                                   spento: gia; text: gia ? "Schermo aperto" : "Schermo e controllo"; onClicked: win.apriSchermo() }
                        TelTasto { inverso: true; visible: win.primo.id === "iphone"; text: win.nuovi ? "Messaggi · " + win.nuovi : "Messaggi"; onClicked: win.vista = "messaggi" }
                        TelTasto { inverso: true; visible: win.primo.id === "iphone" && !win.primo.qui; text: "Riprova"; onClicked: tel.riprova() }
                        TelTasto { inverso: true; visible: win.primo.id === "android" && win.primo.qui || win.primo.tipo === "iphone" && win.t.kc.qui && !win.t.kc.android; text: "Fallo squillare"; onClicked: tel.kc("ring") }
                        TelTasto { inverso: true; visible: win.primo.id === "android" && win.primo.qui || win.primo.tipo === "iphone" && win.t.kc.qui && !win.t.kc.android; text: "Manda gli appunti"; onClicked: tel.kc("clip") }
                        TelTasto { inverso: true; primary: !win.suoSchermo; visible: !!win.primo.dev && !!win.primo.dev.fermo && !!win.primo.dev.comanda && win.s.attivo; text: "Consenti"; onClicked: api.consenti(win.primo.dev.id) }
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
                        activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: "Manda un file a " + win.primo.nome; Accessible.onPressAction: vai()
                        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
                        MouseArea { id: lm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: lascia.vai() }
                        DropArea { id: cade; anchors.fill: parent; keys: ["text/uri-list"]
                            onDropped: e => { api.manda(e.urls, win.primo.dev.id); e.acceptProposedAction() } }
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 14; spacing: 12
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; size: 16; font.weight: Font.Bold
                                      text: cade.containsDrag ? "Lascia qui" : lascia.attesa ? (lascia.attesa === 1 ? "Un file aspetta" : lascia.attesa + " file aspettano") : "Trascina qui un file" }
                                Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; textFormat: Text.PlainText; text: lascia.attesa ? "Apri Mocha su " + win.primo.nome : "O fai clic per sceglierlo. Lo riceve solo " + win.primo.nome } }
                            TelTasto { visible: lascia.attesa > 0; text: "Annulla"; size: 13; onClicked: { win.avviso = ""; api.ritira(win.primo.dev.id) } } }
                    }
                    Riga { visible: win.casa && win.acceso && !!win.primo.dev; titolo: "Telefono come webcam"
                        sotto: win.cam.attiva ? "In onda da " + win.camDa : "Le videochiamate vedono «Fotocamera di Mocha»"
                        TelTasto { size: 13; visible: !!win.cam.attiva; text: "Ferma"; onClicked: api.webcam({ ferma: true }) }
                        TelTasto { size: 13; text: "Apri"; Accessible.name: "Apri Telefono come webcam"; onClicked: win.vista = "webcam" } }

                    // ---- il telefono come webcam
                    Protagonista {
                        visible: win.webcam
                        titolo: !win.cam.driver ? "Manca la fotocamera virtuale" : win.cam.attiva ? "Webcam in onda" : win.cam.errore ? "Webcam ferma" : "Telefono come webcam"
                        sotto: win.installa ? "La installo: può volerci qualche minuto."
                             : !win.cam.driver ? "Si installa una volta, chiede la password e occupa circa 420 MB."
                             : win.cam.attiva ? "Da " + win.camDa + ". Nelle videochiamate scegli «Fotocamera di Mocha»."
                             : ({ accordo: "Il PC non ha accettato il video: riprova dal telefono.", video: "Il video si è interrotto: riprova dal telefono.",
                                  pezzi: "Mancano dei pezzi per ricevere il video: installali da qui.", sfoca: "La sfocatura non funziona: spegnila qui sotto, poi riavvia dal telefono.",
                                  ferma: "Non arrivavano più immagini: riavvia dal telefono e tienilo sbloccato." })[win.cam.errore]
                               || "Le videochiamate vedono «Fotocamera di Mocha»."
                        TelTasto { inverso: true; primary: true; visible: !!win.cam.attiva; text: "Ferma"; onClicked: api.webcam({ ferma: true }) }
                        TelTasto { inverso: true; primary: true; visible: !win.cam.driver || win.cam.errore === "pezzi"; spento: win.installa; text: win.installa ? "Installo…" : "Installa"
                                   onClicked: win.camInstalla() }
                    }
                    RowLayout {
                        visible: win.camCodice; Layout.fillWidth: true; Layout.topMargin: 4; spacing: 26
                        Rectangle { Layout.preferredWidth: 260; Layout.preferredHeight: 260; Layout.alignment: Qt.AlignTop; radius: 24; color: "white"; opacity: win.camUrl ? 1 : 0.2
                            Accessible.role: Accessible.Graphic; Accessible.name: "Codice da inquadrare col telefono"
                            Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                            Prison.Barcode { visible: win.camUrl !== ""; anchors.fill: parent; anchors.margins: 14; barcodeType: Prison.Barcode.QRCode; content: win.camUrl
                                             foregroundColor: "#11111b"; backgroundColor: "white" } }
                        ColumnLayout { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 12
                            TelPasso { n: "1"; testo: "Inquadra il codice con la fotocamera e apri il link." }
                            TelPasso { n: "2"; testo: win.primo.tipo === "android" ? "Il browser dice che il sito non è sicuro: tocca «Avanzate», poi «Procedi»." : "Safari dice che la connessione non è privata: tocca «Mostra dettagli», poi «visita il sito web»." }
                            TelPasso { n: "3"; testo: "Tocca «Avvia la webcam» e consenti la fotocamera." }
                            Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; text: "L'avviso è normale: il certificato lo ha fatto questo PC, non un ente esterno." }
                            TelTasto { size: 13; text: win.camNumerico ? "Torna al codice normale" : "Il link non si apre?"; onClicked: win.camNumerico = !win.camNumerico } }
                    }
                    Riga { visible: win.webcam && !!win.cam.driver; titolo: "Fotocamera"
                        Repeater { model: ["posteriore", "anteriore"]
                            TelTasto { required property string modelData; size: 13; text: modelData === "posteriore" ? "Posteriore" : "Anteriore"; selected: win.cam.camera === modelData; onClicked: api.webcam({ camera: modelData }) } } }
                    Riga { visible: win.webcam && !!win.cam.driver; titolo: "Sfoca lo sfondo"; sotto: win.cam.puoSfocare ? "Lo fa il PC, senza mandare niente fuori" : "Manca il pezzo che riconosce la persona"
                        TelInterruttore { visible: !!win.cam.puoSfocare; acceso: !!win.cam.sfoca; Accessible.name: "Sfoca lo sfondo"; onPremuto: api.webcam({ sfoca: !win.cam.sfoca }) }
                        TelTasto { size: 13; visible: !win.cam.puoSfocare; spento: win.installa; text: win.installa ? "Installo…" : "Installa"; onClicked: win.camInstalla() } }
                    // ---- righe del telefono in primo piano
                    Rectangle {
                        id: ultimo
                        readonly property var d: win.lettere[0] || null
                        visible: win.casa && win.primo.id === "iphone" && !!d
                        function vai() { win.vista = "messaggi"; lettura.apri(d.chiave) }
                        Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: um.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                        activeFocusOnTab: true; Keys.onReturnPressed: vai(); Accessible.role: Accessible.Button; Accessible.name: "Ultimo messaggio"
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                            Rectangle { visible: !!ultimo.d && ultimo.d.nuovi; implicitWidth: 8; implicitHeight: 8; radius: 4; color: Theme.accent }
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; text: ultimo.d ? ultimo.d.nome : ""; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                                Txt { Layout.fillWidth: true; text: ultimo.d ? ultimo.d.ultimo : ""; size: 12; alpha: 0.75; textFormat: Text.PlainText } }
                            Txt { text: ultimo.d ? lettura.quando(ultimo.d.quando) : ""; size: 12; alpha: 0.6 } }
                        MouseArea { id: um; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ultimo.vai() }
                    }
                    RowLayout { visible: win.casa && win.primo.id === "iphone" && win.t.qui && !win.t.permesso; Layout.fillWidth: true; spacing: 12
                        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: Theme.peach; text: "L'iPhone non fa ancora leggere i messaggi al PC." }
                        TelTasto { size: 13; text: "Sistema"; onClicked: win.vai("bt", true) } }
                    GridLayout {
                        id: griglia                      // non guarda `visible` dei figli: nascosta lei, sarebbero nascosti per sempre
                        readonly property bool conAudio: win.casa && win.primo.id === "iphone" && win.t.qui && win.t.audio !== ""
                        readonly property bool conMani: win.casa && win.s.attivo && !!win.primo.dev && !(win.primo.dev.fermo && win.primo.dev.comanda)
                        visible: win.casa && (conAudio || conMani || win.primo.tipo !== "android")
                        Layout.fillWidth: true; columns: 2; columnSpacing: 12; rowSpacing: 12
                        Riga { Layout.preferredWidth: 1; visible: griglia.conAudio; id: suono; titolo: "Audio dalle casse del PC"
                            TelInterruttore { acceso: win.t.audio === "pc"; Accessible.name: "Audio dell'iPhone dalle casse del PC"; onPremuto: tel.audio(win.t.audio !== "pc") } }
                        Riga { Layout.preferredWidth: 1; visible: griglia.conMani; id: mani; titolo: "Può comandare il PC"; sotto: "Mai a schermo bloccato"
                            TelInterruttore { acceso: !!win.primo.dev && !!win.primo.dev.comanda; Accessible.name: "Può comandare il PC"; opacity: win.s.chiede ? 0.45 : 1
                                onPremuto: if (!win.s.chiede) api.comanda(win.primo.dev.id, !win.primo.dev.comanda) } }
                        Riga { Layout.preferredWidth: 1; visible: win.casa && win.primo.tipo !== "android"; Layout.columnSpan: griglia.conAudio === griglia.conMani ? 2 : 1; titolo: "Foto dell'iPhone"; sotto: "Col cavo, solo quelle nuove"
                            TelTasto { size: 13; text: "Importa"; onClicked: api.foto() } }
                    }
                    // un iPhone c'è già sulla pagina, ma senza Bluetooth: i messaggi si attivano da qui
                    Riga { visible: win.casa && !win.t.abbinato && !win.soloSchermo && !win.android; titolo: "Messaggi e schermo dell'iPhone"; sotto: "Si attivano una volta, via Bluetooth"
                        TelTasto { size: 13; text: "Attiva"; onClicked: win.vai("bt", true) } }
                    // ---- foto, file e telecomando: serve la rete di casa
                    Rectangle {
                        visible: win.casa && !win.acceso
                        Layout.fillWidth: true; implicitHeight: Math.max(64, spente.implicitHeight + 24); radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                            ColumnLayout { id: spente; Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; size: 14; font.weight: Font.DemiBold; text: "File e telecomando spenti" }
                                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.75
                                      text: ({ rete: "Il PC non è in rete.", spento: "Solo per i telefoni che colleghi tu. Accendi se ti fidi della rete «" + win.s.rete + "».", nuova: "La rete «" + win.s.rete + "» è nuova: usala solo se ti fidi.", porta: "Il firewall blocca il telefono. Chiede la password una volta." })[win.manca] || "" } }
                            TelTasto { visible: win.manca !== "" && win.manca !== "rete"; size: 13; text: win.manca === "spento" ? "Accendi" : win.manca === "nuova" ? "Usa anche qui" : "Apri la porta"; onClicked: win.avanti() } }
                    }
                    // ---- gli altri telefoni: «Scegli» li porta in primo piano, con tutto quello che sanno fare
                    Txt { visible: win.casa && win.telefoni.length > 1; Layout.topMargin: 4; text: win.telefoni.length > 2 ? "Altri telefoni" : "Un altro telefono"; size: 16; font.weight: Font.Bold }
                    Repeater {
                        model: win.casa ? win.telefoni.filter(x => x.id !== win.primo.id) : []
                        Riga { required property var modelData
                            titolo: modelData.nome; sotto: win.comeSta(modelData)
                            TelTasto { size: 13; text: "Scegli"; onClicked: win.preferito = modelData.id } }
                    }
                }
            }
            Txt { id: chiede; visible: win.casa && !!win.s.chiede; Layout.fillWidth: true; size: 13; color: Theme.peach; text: "KDE ti chiede il permesso: rispondi alla sua finestra." }
            RowLayout {
                id: fondo
                visible: win.pronto && win.visto && (win.avviso !== "" || win.casa)
                Layout.fillWidth: true; spacing: 12
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: win.bene ? Theme.green : Theme.peach; text: win.avviso }
                TelTasto { visible: win.casa && !!win.primo.dev; text: "Togli"; danger: true; conferma: true; Accessible.description: "Scollega " + win.primo.nome
                           onClicked: { const k = win.primo.dev.id; if (win.primo.id === k) win.preferito = ""; api.togli(k) } }
                TelTasto { text: "File ricevuti"; visible: win.casa; onClicked: api.apriCartella() }
                TelTasto { visible: win.casa; text: "Collega un altro"; onClicked: { win.comanda = win.s.telecomando; win.vai("scegli", false) } }
                TelTasto { visible: win.casa && win.s.attivo; text: "Spegni"; Accessible.name: "Spegni file e telecomando"; onClicked: api.accendi(false) }
            }
        }
    }
}
