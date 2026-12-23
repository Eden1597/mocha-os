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
    property var s: ({ attivo: false, dispositivi: [], reti: [], porta: true, rete: "", scelta: false, qui: false, usa: "", mandati: 0 })
    property bool pronto: false
    property var t: ({ motore: false, abbinato: false, qui: false, batteria: -1, nome: "iPhone", messaggi: false, contatti: false, permesso: false, audio: "", schermo: false, aperto: false, scrcpy: false, kc: { id: "", nome: "", qui: false, batteria: -1, android: false } })
    property bool visto: false                 // so com'è messo il Bluetooth
    property var lettere: []                   // le conversazioni
    property string vista: "casa"              // casa, messaggi
    property string passo: "scegli"            // collegando: scegli, bt, codice, android
    property var andro: ({ fase: "" })
    readonly property int nuovi: lettere.filter(x => x.nuovi).length
    readonly property bool unTelefono: t.abbinato || !!t.kc.id
    readonly property bool android: !!t.kc.android || s.dispositivi.some(d => /android/i.test(d.nome))      // c'è un Android, anche accanto all'iPhone
    readonly property bool altroTelefono: !t.abbinato && !!t.kc.id && !t.kc.android      // un iPhone visto solo da KDE Connect
    readonly property bool primaVolta: s.dispositivi.length === 0 && !unTelefono
    readonly property string pagina: t.abbinato ? vista : "casa"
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
    Shortcut { sequence: "Escape"; onActivated: win.indietro() }
    function indietro() {
        if (collega && passo !== "scegli") { if (passo === "android") tel.fermaAndroid(); if (passo === "bt") tel.fermaAbbina(); if (altro && diretto) altro = false; else { passo = "scegli"; if (primaVolta) altro = false } }
        else if (altro) altro = false
        else if (pagina !== "casa") vista = "casa"
        else esci()
    }
    // con un lavoro a metà il primo «Chiudi» avvisa, il secondo chiude
    property bool avvisato: false
    readonly property string aMeta: lettura.parte ? "Il messaggio sta ancora partendo" : collega && passo === "bt" && bt.aMeta ? "L'abbinamento non è finito" : collega && passo === "android" && andro.fase === "installo" ? "Sto installando scrcpy" : ""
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
            else if (m.op === "abbinato" && !m.ospite) { win.altro = false; win.di(m.nome + " collegato", true); api.chiedi("stato") }
            else if (m.op === "negato") { win.comanda = false; win.di("Il Telecomando è rimasto spento: per usarlo rispondi OK alla domanda di KDE", false) }
            else if (m.op === "porta" && m.frase) win.di(m.frase, m.ok)
            else if (m.op === "scelti") win.di(m.quanti === 1 ? "File pronto" : "File pronti", true)
        }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 720; serve: colonna.implicitHeight; pronta: win.pronto || win.muto; vistaScelta: win.collega + win.passo + win.pagina }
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
                TelTasto { visible: !win.collega && !!win.s.usa; text: "Scollega"; danger: true; onClicked: api.scollega() }
            }
            RowLayout {
                id: schede
                visible: win.pronto && win.visto && !win.collega && win.t.abbinato
                Layout.fillWidth: true; spacing: 8
                TelTasto { text: "Telefono"; selected: win.pagina === "casa"; onClicked: win.vista = "casa" }
                TelTasto { text: win.nuovi ? "Messaggi · " + win.nuovi : "Messaggi"; selected: win.pagina === "messaggi"; onClicked: win.vista = "messaggi" }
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
                    width: parent.width; spacing: 16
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

                    // ---- il telefono
                    Rectangle {
                        visible: win.casa && (win.t.abbinato || win.altroTelefono)
                        Layout.fillWidth: true; implicitHeight: scheda.implicitHeight + 28; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
                        ColumnLayout {
                            id: scheda
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                            spacing: 12
                            RowLayout { Layout.fillWidth: true; spacing: 12
                                Ico { name: "smartphone"; px: 48 }
                                ColumnLayout { Layout.fillWidth: true; spacing: 2
                                    Txt { Layout.fillWidth: true; text: win.t.abbinato ? win.t.nome : win.t.kc.nome; size: 16; font.weight: Font.Bold; textFormat: Text.PlainText }
                                    Txt { Layout.fillWidth: true; size: 13; alpha: 0.75
                                          readonly property bool qui: win.t.abbinato ? win.t.qui : win.t.kc.qui
                                          readonly property int b: win.t.abbinato ? win.t.batteria : win.t.kc.batteria
                                          text: !qui ? (win.t.abbinato ? "Lontano o con il Bluetooth spento" : "Lontano") : (b >= 0 ? "Batteria " + b + "%" : "Collegato") + (!win.t.kc.android && win.t.kc.qui && win.t.kc.carica ? " · in carica" : "") } }
                                TelTasto { visible: win.t.abbinato && !win.t.qui; text: "Riprova"; onClicked: tel.riprova() }
                                TelTasto { visible: win.t.schermo; primary: true; icon: "view-fullscreen"; spento: win.t.aperto; text: win.t.aperto ? "Schermo aperto" : "Schermo e controllo"; onClicked: tel.schermo() } }
                            // l'ultimo messaggio
                            Rectangle {
                                id: ultimo
                                readonly property var d: win.lettere[0] || null
                                visible: win.t.abbinato && !!d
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
                            RowLayout { visible: win.t.abbinato && win.t.qui && !win.t.permesso; Layout.fillWidth: true; spacing: 12
                                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: Theme.peach; text: "L'iPhone non fa ancora leggere i messaggi al PC." }
                                TelTasto { size: 13; text: "Sistema"; onClicked: win.vai("bt", true) } }
                            RowLayout { visible: win.t.abbinato && win.t.qui && win.t.audio !== ""; Layout.fillWidth: true; spacing: 12
                                Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; text: "Audio dell'iPhone dalle casse del PC" }
                                TelInterruttore { acceso: win.t.audio === "pc"; Accessible.name: "Audio dell'iPhone dalle casse del PC"; onPremuto: tel.audio(win.t.audio !== "pc") } }
                        }
                    }
                    // ---- Android, da solo o accanto all'iPhone
                    Rectangle {
                        visible: win.casa && win.android
                        Layout.fillWidth: true; implicitHeight: 76; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
                        RowLayout { anchors.fill: parent; anchors.margins: 14; spacing: 12
                            Ico { name: "smartphone"; px: 48 }
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; text: win.t.kc.android ? win.t.kc.nome : "Android"; size: 16; font.weight: Font.Bold; textFormat: Text.PlainText }
                                Txt { Layout.fillWidth: true; size: 13; alpha: 0.75
                                      text: win.t.kc.android && win.t.kc.qui ? (win.t.kc.batteria >= 0 ? "Batteria " + win.t.kc.batteria + "%" : "Collegato") + (win.t.kc.carica ? " · in carica" : "") : "Col cavo o in Wi-Fi" } }
                            TelTasto { visible: win.t.kc.android && win.t.kc.qui; text: "Squilla"; onClicked: tel.kc("ring") }
                            TelTasto { visible: win.t.kc.android && win.t.kc.qui; text: "Appunti"; onClicked: tel.kc("clip") }
                            TelTasto { primary: !win.t.abbinato; icon: "view-fullscreen"; text: "Schermo e controllo"; onClicked: win.schermoAndroid() } }
                    }
                    RowLayout {
                        visible: win.casa && !win.t.abbinato && (win.soloSchermo ? win.offreSchermo && !win.altroTelefono : !win.android)
                        Layout.fillWidth: true; spacing: 12
                        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; text: win.soloSchermo ? "Con un iPhone puoi vederne lo schermo e comandarlo da qui." : "Con un iPhone puoi anche leggere i messaggi e comandarlo da qui." }
                        TelTasto { size: 13; spento: win.soloSchermo && win.t.aperto; text: !win.soloSchermo ? "Attiva" : win.t.aperto ? "Schermo aperto" : "Schermo e controllo"; onClicked: win.soloSchermo ? tel.schermo() : win.vai("bt", true) }
                    }
                    Flow {
                        visible: win.casa
                        Layout.fillWidth: true; spacing: 8
                        TelTasto { visible: win.acceso && win.s.dispositivi.length > 0; text: "Manda file"; icon: "document-send"; onClicked: api.scegli() }
                        TelTasto { text: "File ricevuti"; icon: "folder-download"; onClicked: api.apriCartella() }
                        TelTasto { visible: win.t.abbinato || !win.android; text: "Foto col cavo"; onClicked: api.foto() }
                        TelTasto { visible: win.t.kc.qui && !win.t.kc.android; text: "Fallo squillare"; onClicked: tel.kc("ring") }
                        TelTasto { visible: win.t.kc.qui && !win.t.kc.android; text: "Manda gli appunti"; onClicked: tel.kc("clip") }
                    }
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
                    RowLayout {
                        visible: win.casa && win.acceso && win.s.mandati > 0
                        Layout.fillWidth: true; spacing: 12
                        readonly property bool uno: win.s.mandati === 1
                        Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; elide: Text.ElideRight
                              text: (parent.uno ? "Un file aspetta: " : win.s.mandati + " file aspettano: ") + (win.s.dispositivi.length > 1 ? (parent.uno ? "lo prende" : "li prende") + " il primo telefono che apre Mocha" : "apri Mocha sul telefono") }
                        TelTasto { text: "Annulla"; size: 13; onClicked: { win.avviso = ""; api.chiedi("ritira") } }
                    }
                    Txt { visible: win.casa && win.s.dispositivi.length > 0; Layout.topMargin: 4; text: "Usano file e telecomando"; size: 16; font.weight: Font.Bold }
                    ListView {
                        id: elenco
                        visible: win.casa && win.s.dispositivi.length > 0
                        Layout.fillWidth: true; Layout.preferredHeight: contentHeight; interactive: false; spacing: 8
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
                                TelTasto { visible: riga.fermo && win.s.attivo; text: "Consenti"; size: 13; onClicked: api.consenti(riga.d.id) }
                                Txt { visible: !riga.fermo && win.s.attivo; text: "Telecomando"; size: 13; alpha: 0.75 }
                                TelInterruttore { visible: !riga.fermo && win.s.attivo; acceso: !!riga.d.comanda; Accessible.name: "Telecomando per " + riga.d.nome; opacity: win.s.chiede ? 0.45 : 1
                                    onPremuto: if (!win.s.chiede) api.comanda(riga.d.id, !riga.d.comanda) }
                                TelTasto { text: riga.sicuro ? "Sicuro?" : "Togli"; size: 13; danger: true; primary: riga.sicuro
                                      onClicked: { if (riga.sicuro) { riga.sicuro = false; api.togli(riga.d.id) } else { riga.sicuro = true; ripensa.start() } }
                                      Timer { id: ripensa; interval: 3000; onTriggered: riga.sicuro = false } } }
                        }
                    }
                }
            }
            Txt { id: chiede; visible: win.casa && !!win.s.chiede; Layout.fillWidth: true; size: 13; color: Theme.peach; text: "KDE ti chiede il permesso: rispondi alla sua finestra." }
            RowLayout {
                id: fondo
                visible: win.pronto && win.visto && (win.avviso !== "" || win.casa)
                Layout.fillWidth: true; spacing: 12
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; color: win.bene ? Theme.green : Theme.peach; text: win.avviso }
                TelTasto { visible: win.casa; text: "Collega un altro"; icon: "list-add"; onClicked: { win.comanda = win.s.telecomando; win.vai("scegli", false) } }
                TelTasto { visible: win.casa && win.s.attivo; text: "Spegni file e telecomando"; onClicked: api.accendi(false) }
            }
        }
    }
}
