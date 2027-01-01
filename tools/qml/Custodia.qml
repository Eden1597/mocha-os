import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import Mocha
import "Lingua.js" as Lingua

// «Custodia»: scegli il disco, poi le copie si fanno da sole. Da qui si torna a un giorno passato.
Strumento {
    id: win
    title: Lingua.t("Custodia")
    occupato: passo >= 0 || chiave !== "" || impegno
    attendeTe: chiave !== ""
    suUnFile: file !== ""
    property bool impegno: false            // accendo o riprendo: l'esito non deve perdersi
    property var s: ({ accesa: false, dischi: [], cartelle: [], collegato: false, ultima: 0, nome: "", completa: true })
    property string visto: ""
    property bool pronto: false
    property real passo: -1                 // copia in corso: 0…1
    property bool lavora: false
    property string chiave: ""
    property string chiedi: ""              // uuid del disco di cui serve la chiave
    property var giorni: []
    property string giorno: ""
    property string cartella: ""
    property var voci: []
    property string file: api.percorso()    // modo «versioni di un file»
    property var versioni: []
    property bool lette: false
    property string avviso: ""
    property bool bene: false
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: win.chiave ? win.chiave = "" : win.cartella ? win.su() : Qt.quit() }
    Component.onCompleted: api.leggi()
    Timer { interval: 3000; repeat: true; running: win.pronto && !win.lavora && win.passo < 0 && (!win.s.accesa || !win.s.collegato); onTriggered: api.leggi() }
    Timer { id: pulito; interval: 7000; onTriggered: win.avviso = "" }
    function di(t, ok) { avviso = t; bene = ok; pulito.restart() }
    function quandoE(d) { return new Date(d).toLocaleString(Qt.locale(Lingua.regione()), Lingua.t("ddd d MMMM, HH:mm")) }
    function peso(b) { return b < 1000 ? Lingua.misura(b + " B") : b < 1e6 ? Lingua.t("%1 KB", Math.round(b / 1000)) : b < 1e9 ? Lingua.t("%1 MB", Lingua.misura((b / 1e6).toFixed(1))) : Lingua.t("%1 GB", Lingua.misura((b / 1e9).toFixed(1))) }
    property bool tastiera: false      // cartella aperta da tastiera: il punto passa alla prima voce
    function entra(c) { lavora = true; api.apri(giorno, c) }
    function copia() { passo = 0; api.copia() }
    function radici() { const g = giorni.find(x => x.id === giorno); return g ? g.cartelle.filter(c => c.indexOf("/.config/") < 0) : [] }
    function su() { if (radici().indexOf(cartella) >= 0) { cartella = ""; voci = [] } else entra(cartella.substring(0, cartella.lastIndexOf("/"))) }
    Connections {
        target: api
        function onStato(m) {
            const prima = win.s.collegato
            // il controllo passa ogni 3 secondi: se non è cambiato niente l'elenco non si rifà, e un clic a metà non va perso
            const ora = JSON.stringify(m); if (ora !== win.visto) { win.visto = ora; win.s = m }
            win.pronto = true
            if (m.accesa && m.collegato && (!prima || !win.lette)) { win.lette = true; win.lavora = true; if (win.file) api.leggiVersioni(win.file); else api.leggiGiorni() }
            else if (!m.accesa) { win.lette = false; win.giorni = []; win.lavora = false }
        }
        function onAvanza(f) { win.passo = f }
        function onEsito(t, ok) { win.lavora = win.impegno = false; win.tastiera = false; win.di(t, ok) }
        function onChiave(k) { win.lavora = win.impegno = false; win.chiedi = ""; win.chiave = k; if (!win.visible || !win.Window.window.visible) win.raise() }      // va stampata: si fa vedere
        function onGiorni(l) { win.lavora = false; win.giorni = l; if (l.length && !l.some(x => x.id === win.giorno)) { win.giorno = l[0].id; win.cartella = ""; win.voci = [] } }
        function onDentro(c, l) { win.lavora = false; win.cartella = c; win.voci = l
            if (win.tastiera) { win.tastiera = false; Qt.callLater(() => { elencoVoci.forceLayout(); const p = elencoVoci.itemAtIndex(0); if (p) p.prendi() }) } }
        function onVersioni(l) { win.lavora = false; win.versioni = l }
    }

    component Riga: Rectangle {
        id: r
        property string icona; property string titolo; property string sotto; property string tasto
        property bool apribile: false
        signal scelto(); signal aperto()
        function prendi() { (apribile ? tocco : azione).forceActiveFocus() }
        width: ListView.view ? ListView.view.width : 0; height: 56; radius: 16
        color: apribile && tocco.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Tocca { id: tocco; anchors.fill: parent; enabled: r.apribile; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m => { win.tastiera = !m; r.aperto() } }
        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 8; spacing: 12
            Ico { name: r.icona; px: 26 }
            ColumnLayout { Layout.fillWidth: true; spacing: 1
                Txt { Layout.fillWidth: true; elide: Text.ElideMiddle; text: r.titolo; size: 14; font.weight: Font.DemiBold }
                Txt { visible: r.sotto !== ""; Layout.fillWidth: true; elide: Text.ElideRight; size: 12; alpha: 0.6; text: r.sotto } }
            Btn { id: azione; visible: r.tasto !== ""; text: r.tasto; size: 13; enabled: !win.lavora; opacity: enabled ? 1 : 0.45; onClicked: r.scelto() } }
    }

    Foglio {
        anchors.fill: parent
        Altezza { id: misura; massima: 640; minima: !win.s.accesa && !win.s.dischi.length && !win.chiave ? 200 : 420; serve: colonna.implicitHeight; pronta: win.pronto && !win.lavora }
        ColumnLayout {
            id: colonna
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-custodia"; titolo: win.file ? Lingua.t("Versioni precedenti") : Lingua.t("Custodia"); taglio: Text.ElideMiddle
                sotto: win.file ? win.file.split("/").pop() : win.s.accesa ? (win.s.collegato ? Lingua.t("Il disco è collegato") : Lingua.t("Il disco non è collegato")) : Lingua.t("Copie cifrate dei tuoi file su un disco esterno")
                onChiudi: Qt.quit()
            }
            Protagonista {
                visible: win.s.accesa && win.s.collegato && !win.file && !win.chiave
                sopra: win.s.ultima && win.passo < 0 ? Lingua.t("Ultima copia") : ""
                titolo: win.passo >= 0 ? Lingua.t("Copio… %1%", Math.round(win.passo * 100)) : win.s.ultima ? win.quandoE(win.s.ultima).replace(/^./, x => x.toUpperCase()) : Lingua.t("Ancora nessuna copia")
                sotto: win.passo >= 0 ? Lingua.t("Puoi continuare a usare il PC.") : win.s.ultima && !win.s.completa ? Lingua.t("Non è completa: premi «Copia adesso».") : Lingua.t("Sul disco «%1», cifrata.", win.s.nome)
                quota: win.passo >= 0 ? Math.max(0.02, win.passo) : -1
                Btn { visible: win.passo < 0; inverso: true; primary: true; enabled: !win.lavora; opacity: enabled ? 1 : 0.45; text: Lingua.t("Copia adesso"); onClicked: win.copia() }
            }

            // ---- la chiave, appena creata o rivista
            ColumnLayout {
                visible: win.chiave !== ""
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 16
                Item { Layout.fillHeight: true }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: Lingua.t("Stampa questa chiave"); size: 20; display: true; font.weight: Font.Bold }
                Rectangle { Layout.alignment: Qt.AlignHCenter; implicitWidth: ck.implicitWidth + 48; implicitHeight: ck.implicitHeight + 32; radius: 20; color: Qt.rgba(0, 0, 0, 0.25)
                    Txt { id: ck; anchors.centerIn: parent; size: 20; font.family: "JetBrains Mono"; horizontalAlignment: Text.AlignHCenter; lineHeight: 1.3
                          text: win.chiave.substring(0, 20) + "\n" + win.chiave.substring(20) } }
                Txt { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 540; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.75; lineHeight: 1.2
                      text: Lingua.t("Se questo PC si rompe, serve per aprire le copie. Senza, i file salvati non si leggono più. Tieni il foglio lontano dal disco.") }
                RowLayout { Layout.alignment: Qt.AlignHCenter; spacing: 10
                    Btn { text: Lingua.t("Apri il foglio da stampare"); primary: true; onClicked: api.stampa() }
                    Btn { text: Lingua.t("L'ho messa al sicuro"); onClicked: { win.chiave = ""; if (!win.s.ultima) win.copia() } } }
                Item { Layout.fillHeight: true }
            }

            // ---- spenta: scegli il disco
            ColumnLayout {
                visible: win.pronto && !win.s.accesa && !win.chiave
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Txt { text: win.s.dischi.length ? Lingua.t("Scegli il disco") : Lingua.t("Collega un disco esterno"); size: 16; display: true; font.weight: Font.Bold }
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; alpha: 0.7; lineHeight: 1.2
                      text: (win.s.dischi.length ? Lingua.t("Salvo %1 e l'aspetto di Mocha OS. Quello che c'è già sul disco non si tocca.", win.s.cartelle.join(", ")) : Lingua.t("Comparirà qui da solo. Salvo %1 e l'aspetto di Mocha OS. Quello che c'è già sul disco non si tocca.", win.s.cartelle.join(", "))) }
                ListView {
                    Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: contentHeight; clip: true; spacing: 8; model: win.s.dischi; boundsBehavior: Flickable.StopAtBounds
                    delegate: Riga { required property var modelData
                        icona: "drive-harddisk"; titolo: modelData.nome; sotto: modelData.custodia ? Lingua.t("%1 · c'è già una Custodia", modelData.spazio) : modelData.spazio || Lingua.t("Collegato")
                        tasto: modelData.custodia ? Lingua.t("Riapri") : Lingua.t("Usa questo")
                        onScelto: { if (modelData.custodia) { win.chiedi = modelData.uuid; campo.forceActiveFocus() } else { win.lavora = win.impegno = true; api.accendi(modelData.uuid, "") } } }
                }
                RowLayout { visible: win.chiedi !== ""; Layout.fillWidth: true; spacing: 10
                    Rectangle { Layout.fillWidth: true; height: 44; radius: 16; color: Qt.rgba(0, 0, 0, 0.25); border.width: 2; border.color: campo.activeFocus ? Theme.accent : "transparent"
                        TextInput { Destro {} id: campo; selectionColor: Theme.alpha(Theme.accent, 0.5); anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; verticalAlignment: TextInput.AlignVCenter; color: Theme.text; font.family: "JetBrains Mono"; font.pixelSize: Math.round(14 * Theme.testo); clip: true
                                    onAccepted: if (text) { win.lavora = win.impegno = true; api.accendi(win.chiedi, text) } }
                        Txt { visible: !campo.text; anchors.verticalCenter: parent.verticalCenter; x: 16; size: 14; alpha: 0.6; text: Lingua.t("La chiave del foglio di recupero") } }
                    Btn { text: Lingua.t("Apri"); primary: true; enabled: !win.lavora; onClicked: campo.accepted() } }
            }

            // ---- accesa, disco non collegato
            ColumnLayout {
                visible: win.s.accesa && !win.s.collegato && !win.chiave
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Item { Layout.fillHeight: true }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: Lingua.t("Collega «%1»", win.s.nome); size: 20; display: true; font.weight: Font.Bold }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.7; text: Lingua.t("Appena c'è, la copia parte da sola se l'ultima è di ieri o prima.") }
                Item { Layout.fillHeight: true }
            }

            // ---- versioni di un file
            ColumnLayout {
                visible: win.s.accesa && win.s.collegato && win.file !== "" && !win.chiave
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                Txt { visible: win.versioni.length === 0; Layout.fillWidth: true; size: 14; alpha: 0.65; text: win.lavora ? Lingua.t("Cerco nelle copie…") : Lingua.t("Nelle copie questo file non c'è.") }
                ListView { Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: contentHeight; clip: true; spacing: 8; model: win.versioni; boundsBehavior: Flickable.StopAtBounds
                    delegate: Riga { required property var modelData
                        icona: "text-x-generic"; titolo: Lingua.t("Modificato %1", win.quandoE(modelData.quando)); sotto: win.peso(modelData.peso); tasto: Lingua.t("Ripristina")
                        onScelto: { win.lavora = win.impegno = true; api.riprendi(modelData.id, win.file) } } }
            }

            // ---- giorni e contenuto
            RowLayout {
                visible: win.s.accesa && win.s.collegato && !win.file && !win.chiave
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 20
                ColumnLayout { Layout.preferredWidth: 220; Layout.maximumWidth: 220; Layout.fillHeight: true; spacing: 10
                    Txt { text: Lingua.t("Giorni"); size: 16; font.weight: Font.Bold }
                    Txt { visible: win.giorni.length === 0; Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.6; text: win.passo >= 0 ? Lingua.t("Faccio la prima copia…") : win.lavora ? Lingua.t("Leggo le copie…") : Lingua.t("Ancora nessuna copia. Premi «Copia adesso».") }
                    ListView { Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: contentHeight; clip: true; spacing: 4; model: win.giorni; boundsBehavior: Flickable.StopAtBounds
                        delegate: Rectangle { id: g; required property var modelData; readonly property bool qui: win.giorno === modelData.id
                            width: ListView.view.width; height: 40; radius: 16; color: qui ? Theme.alpha(Theme.accent, 0.24) : gm.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                            Txt { anchors.verticalCenter: parent.verticalCenter; x: 14; size: 13; font.weight: Font.DemiBold; text: win.quandoE(g.modelData.quando); color: g.qui ? Theme.accent : Theme.text }
                            Tocca { id: gm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.giorno = g.modelData.id; win.cartella = ""; win.voci = [] } } } }
                }
                ColumnLayout { Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                    RowLayout { Layout.fillWidth: true; spacing: 10
                        Btn { visible: win.cartella !== ""; text: Lingua.t("Indietro"); size: 13; onClicked: win.su() }
                        Txt { Layout.fillWidth: true; elide: Text.ElideMiddle; size: 16; font.weight: Font.Bold; text: win.cartella ? win.cartella.split("/").pop() : win.giorno ? Lingua.t("Cosa c'era") : "" } }
                    ListView { id: elencoVoci; Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: contentHeight; clip: true; spacing: 8; boundsBehavior: Flickable.StopAtBounds
                        model: win.cartella ? win.voci : win.radici().map(c => ({ nome: c.split("/").pop(), percorso: c, cartella: true, peso: 0, quando: "" }))
                        delegate: Riga { required property var modelData
                            icona: modelData.cartella ? "folder" : "text-x-generic"; titolo: modelData.nome; apribile: modelData.cartella && !win.lavora
                            sotto: modelData.cartella ? "" : win.peso(modelData.peso) + " · " + win.quandoE(modelData.quando); tasto: Lingua.t("Ripristina")
                            onAperto: win.entra(modelData.percorso); onScelto: { win.lavora = win.impegno = true; api.riprendi(win.giorno, modelData.percorso) } } }
                }
            }
            Item { visible: !win.pronto; Layout.fillWidth: true; Layout.fillHeight: true
                Txt { anchors.centerIn: parent; text: Lingua.t("Mi preparo…"); size: 14; alpha: 0.6 } }
            RowLayout { Layout.fillWidth: true; spacing: 10; Layout.preferredHeight: 40
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2; size: 13; color: win.avviso ? (win.bene ? Theme.green : Theme.peach) : Theme.text; opacity: win.avviso ? 1 : 0.6
                      text: win.avviso || (win.s.accesa && win.s.collegato && !win.chiave ? Lingua.t("Quello che riprendi arriva accanto all'originale. Non sovrascrive niente.") : "") }
                Btn { visible: win.s.accesa && !win.file && !win.chiave; text: Lingua.t("Rivedi la chiave"); size: 13; onClicked: api.rivediChiave() }
                Btn { visible: win.s.accesa && !win.file && !win.chiave; text: Lingua.t("Spegni"); size: 13; conferma: true; onClicked: api.spegni() } }
        }
    }
}
