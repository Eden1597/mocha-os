import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import Mocha

// «Programmi Windows»: cosa c'è, aprirlo, toglierlo, vedere la sua cartella; e un posto dove trascinare un exe o un msi.
Window {
    id: win
    width: 820; height: misura.alta
    visible: true
    color: "transparent"
    title: "Programmi Windows"
    flags: Qt.Window | Qt.FramelessWindowHint
    property var s: null                    // {wine, programmi, cartelle, aperti}
    property string vista: "elenco"         // elenco | file | togli | cartelle
    property var f: null                    // la scheda del file da aprire
    property var via: null                  // il programma da disinstallare
    property string lavoro: ""              // cosa sto facendo; vuoto: niente
    property real quanto: -1
    property bool attivo: false             // sto installando Wine
    property bool avvertito: false
    property var resti: null
    property bool cambiate: false           // cartelle cambiate con programmi aperti
    property string avviso: ""
    property bool bene: false
    readonly property bool primaPermetti: !!f && !f.errore && !f.visibile && !!f.vicini && !!f.permessa      // da solo il file non basta
    readonly property var programmi: s ? s.programmi : []
    readonly property bool wine: !!s && s.wine
    Component.onCompleted: { api.carica(); if (api.fileIniziale()) api.guarda(api.fileIniziale()) }
    function di(t, ok) { avviso = t; bene = ok; if (ok) pulito.restart(); else pulito.stop() }
    function chiedi(p) {
        if (p.tipo === "voce") { di("«" + p.nome + "» non ha un programma per disinstallarlo. Apri la sua cartella e sposta tutto nel Cestino.", false); return }
        via = p; resti = null; vista = "togli"; annulla.forceActiveFocus()
    }
    function esci() {
        if (attivo && !avvertito) { avvertito = true; di("Sto ancora installando. Chiudi di nuovo per nascondere la finestra e lasciar finire.", false); return }
        if (attivo) { win.visible = false; return }          // finisce da sola, poi si chiude
        Qt.quit()
    }
    function indietro() {
        if (vista === "elenco" || !wine || (lavoro && vista !== "cartelle")) esci()
        else if (vista === "cartelle") vista = "elenco"
        else { vista = "elenco"; f = null; via = null; resti = null }
    }
    Shortcut { sequence: "Escape"; onActivated: win.indietro() }
    Timer { id: pulito; interval: 5000; onTriggered: win.avviso = "" }
    Connections {
        target: api
        function onStato(m) {
            const prima = win.s, n = cc.count, y = cc.contentY, y2 = lista.contentY
            win.s = m
            // l'elenco nuovo riparte dall'alto: si torna dov'eri, o in fondo se c'è una cartella in più
            cc.forceLayout(); lista.forceLayout()
            if (prima && cc.count > n) cc.positionViewAtEnd(); else cc.contentY = Math.max(0, Math.min(y, cc.contentHeight - cc.height))
            lista.contentY = Math.max(0, Math.min(y2, lista.contentHeight - lista.height))
            win.cambiate = m.aperti > 0 && (win.cambiate || !!m.cambiate)
            if (!prima && api.daTogliere()) { const p = m.programmi.find(x => x.id === api.daTogliere() || x.voci.indexOf(api.daTogliere()) >= 0)
                if (p) win.chiedi(p); else win.di("Questo programma non è più installato.", false) }
        }
        function onScheda(m) { win.avviso = ""; win.f = m; win.vista = "file" }
        function onPasso(t, q) {
            win.quanto = q
            win.lavoro = t === "aperto" ? (win.f ? "«" + win.f.nome + "»" : "Il programma") + " è aperto. Segui la sua finestra: quando hai finito aggiorno l'elenco."
                : t === "segui" ? "Segui la finestra di disinstallazione di «" + (win.via ? win.via.nome : "") + "»." : t }
        function onAperto(m) {
            const installava = !!win.f && win.f.installa
            win.lavoro = ""; win.f = null; win.vista = "elenco"
            if (m.errore) win.di(m.errore, false)
            else if (m.nuovi.length === 1) win.di("«" + m.nuovi[0] + "» è installato: lo trovi qui e nel menu.", true)
            else if (m.nuovi.length) win.di(m.nuovi.length + " programmi installati: li trovi qui e nel menu.", true)
            else if (installava) win.di("Non risulta installato: forse hai annullato. Puoi riprovare.", false)
            else win.di("Il programma si è chiuso. Non ha installato niente di nuovo.", true)
        }
        function onTolto(m) {
            win.lavoro = ""
            if (m.errore) { win.di(m.errore, false); win.vista = "elenco"; return }
            if (!m.tolto) { win.di("«" + m.nome + "» c'è ancora: forse hai annullato. Puoi riprovare.", false); win.vista = "elenco"; return }
            if (m.resti) { win.resti = m; return }
            win.via = null; win.vista = "elenco"; win.di("«" + m.nome + "» non c'è più." + (m.cestino ? " I suoi file sono nel Cestino." : ""), true)
        }
        function onAttivato(ok, t) {
            win.attivo = false; win.lavoro = ""; win.quanto = -1
            if (!win.visible) { Qt.quit(); return }
            if (ok) win.di("I programmi Windows sono attivi.", true); else win.di(t, false)
        }
        function onEsito(t, ok) { win.di(t, ok) }
    }

    component Titolino: Txt { Layout.fillWidth: true; size: 16; font.weight: Font.Bold }
    component Testo: Txt { Layout.fillWidth: true; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; lineHeight: 1.2 }
    component Nota: Rectangle {      // un riquadro con un consiglio o un avvertimento
        property string icona: "dialog-information-symbolic"
        property string testo
        property color tinta: Theme.text
        Layout.fillWidth: true; implicitHeight: rn.implicitHeight + 24; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
        RowLayout { id: rn; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 14; rightMargin: 14 } spacing: 12
            Ico { name: parent.parent.icona; px: 18; tinta: parent.parent.tinta; Layout.alignment: Qt.AlignTop; Layout.topMargin: 1 }
            Txt { Layout.fillWidth: true; size: 13; alpha: 0.8; wrapMode: Text.WordWrap; lineHeight: 1.2; text: parent.parent.testo } }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 720; minima: 320; vistaScelta: win.vista + win.wine; serve: colonna.implicitHeight; pronta: !!win.s }
        ColumnLayout {
            id: colonna
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-windows"; titolo: "Programmi Windows"
                sotto: !win.s ? "Guardo cosa c'è…" : !win.wine ? "Non ancora attivi su questo PC"
                     : win.programmi.length === 0 ? "Ancora nessuno installato" : win.programmi.length === 1 ? "1 programma" : win.programmi.length + " programmi"
                onChiudi: win.esci()
                Btn { visible: win.wine && win.vista !== "elenco" && (!win.lavoro || win.vista === "cartelle"); text: "Indietro"; size: 13; onClicked: win.indietro() }
                Btn { visible: win.wine && win.vista === "elenco"; text: "Cartelle permesse"; size: 13; onClicked: win.vista = "cartelle" }
            }

            // ---- Wine non c'è ancora
            ColumnLayout {
                visible: !!win.s && !win.wine
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Item { Layout.fillHeight: true }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 20; display: true; font.weight: Font.Bold; text: "Attiva i programmi Windows" }
                Testo { horizontalAlignment: Text.AlignHCenter; Layout.maximumWidth: 560; Layout.alignment: Qt.AlignHCenter
                    text: "Per aprire i file .exe e .msi serve Wine, un programma libero che si scarica da Fedora: meno di 1 GB, una volta sola. Ti chiedo la password del PC." }
                Testo { visible: !!win.f; horizontalAlignment: Text.AlignHCenter; text: win.f ? "Poi torno a «" + win.f.file + "»." : "" }
                Btn { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 4; text: win.attivo ? "Attendi…" : "Attiva"; primary: true; enabled: !win.attivo; opacity: enabled ? 1 : 0.45
                      onClicked: { win.attivo = true; win.avvertito = false; win.avviso = ""; api.attiva() } }
                Item { Layout.fillHeight: true }
            }

            // ---- elenco
            ColumnLayout {
                visible: win.wine && win.vista === "elenco"
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 16
                ListView {
                    id: lista
                    visible: win.programmi.length > 0
                    Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: contentHeight; clip: true; spacing: 8; boundsBehavior: Flickable.StopAtBounds
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar { policy: QQC2.ScrollBar.AsNeeded }
                    model: win.programmi
                    delegate: Rectangle {
                        id: r
                        required property var modelData
                        width: lista.width - (lista.contentHeight > lista.height + 1 ? 10 : 0); height: 56; radius: 16
                        color: sopra.hovered ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                        HoverHandler { id: sopra }
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                            Ico { name: r.modelData.icona || "mochaglass-windows"; px: 26 }
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; elide: Text.ElideRight; size: 14; font.weight: Font.DemiBold; text: r.modelData.nome }
                                Txt { Layout.fillWidth: true; elide: Text.ElideRight; size: 12; alpha: 0.6; text: r.modelData.dettaglio } }
                            Btn { visible: !r.modelData.manca; text: "Apri"; size: 13; onClicked: api.avvia(r.modelData.id) }
                            Btn { visible: r.modelData.cartella !== "" && !r.modelData.manca; text: "Apri cartella"; size: 13; onClicked: api.cartella(r.modelData.cartella) }
                            Btn { visible: r.modelData.tipo !== "voce"; text: r.modelData.tipo === "portatile" && !r.modelData.copia ? "Togli" : "Disinstalla"; size: 13; danger: true
                                  enabled: !win.lavoro; opacity: enabled ? 1 : 0.45; onClicked: win.chiedi(r.modelData) } }
                    }
                }
                // dove si lascia un file
                Rectangle {
                    Layout.fillWidth: true; Layout.fillHeight: win.programmi.length === 0
                    implicitHeight: posa.implicitHeight + 40; radius: 20
                    color: lascia.containsDrag ? Theme.alpha(Theme.accent, 0.16) : Qt.rgba(0, 0, 0, 0.25)
                    border.width: lascia.containsDrag ? 2 : 1; border.color: lascia.containsDrag ? Theme.accent : Qt.rgba(1, 1, 1, 0.08)
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    GridLayout { id: posa; anchors.centerIn: parent; width: parent.width - 40; columns: win.programmi.length ? 2 : 1; columnSpacing: 16; rowSpacing: 16
                        ColumnLayout { Layout.fillWidth: true; spacing: 2
                            Txt { Layout.fillWidth: true; horizontalAlignment: win.programmi.length ? Text.AlignLeft : Text.AlignHCenter
                                  size: win.programmi.length ? 16 : 20; display: win.programmi.length === 0; font.weight: Font.Bold
                                  text: lascia.containsDrag ? "Lascialo qui" : "Trascina qui un programma" }
                            Txt { Layout.fillWidth: true; horizontalAlignment: win.programmi.length ? Text.AlignLeft : Text.AlignHCenter; size: 13; alpha: 0.72; wrapMode: Text.WordWrap
                                  text: "Un file .exe, .msi o .zip, da installare o da usare subito." } }
                        Btn { Layout.alignment: win.programmi.length ? Qt.AlignVCenter : Qt.AlignHCenter; primary: true; text: "Scegli un file"
                              enabled: !win.lavoro; opacity: enabled ? 1 : 0.45; onClicked: api.scegli() } }
                }
            }

            // ---- un file da aprire
            ColumnLayout {
                visible: win.wine && win.vista === "file" && !!win.f
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Titolino { elide: Text.ElideMiddle; text: win.f ? (win.f.errore ? "Non posso aprire «" + win.f.file + "»" : (win.f.installa ? "Installo" : "Apro") + " «" + win.f.nome + "»?") : "" }
                Testo { visible: !!win.f && !!win.f.errore; text: win.f && win.f.errore || "" }
                Rectangle { visible: !!win.f && !win.f.errore; Layout.fillWidth: true; implicitHeight: dati.implicitHeight + 28; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
                    GridLayout { id: dati; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 14 } columns: 2; columnSpacing: 16; rowSpacing: 8
                        Txt { text: "File"; size: 13; alpha: 0.72 }
                        Txt { Layout.fillWidth: true; elide: Text.ElideMiddle; size: 13; text: win.f ? win.f.file + (win.f.pesoTesto ? " · " + win.f.pesoTesto : "") : "" }
                        Txt { text: "Scaricato da"; size: 13; alpha: 0.72 }
                        Txt { Layout.fillWidth: true; elide: Text.ElideMiddle; size: 13; text: win.f && win.f.da || "Non si sa" }
                        Txt { text: "Dice di essere di"; size: 13; alpha: 0.72 }
                        Txt { Layout.fillWidth: true; elide: Text.ElideRight; size: 13; textFormat: Text.PlainText; text: win.f && win.f.dice || "Non lo dice" } } }
                Nota { visible: !!win.f && !win.f.errore && !!win.f.sconsigliato; icona: "dialog-warning-symbolic"; tinta: Theme.peach; testo: win.f && win.f.sconsigliato || "" }
                Nota { visible: !!win.f && !win.f.errore && !!win.f.alternativa; icona: "help-hint-symbolic"; tinta: Theme.accent; testo: win.f && win.f.alternativa || "" }
                Nota { visible: !!win.f && !win.f.errore && !win.f.visibile; testo: !win.f ? "" : win.f.vicini
                        ? "Sta in una cartella che i programmi Windows non vedono, e accanto ha altri file che gli servono. "
                          + (win.f.permessa ? "Permetti la cartella, poi aprilo." + (win.f.aperti ? " I programmi Windows aperti si chiudono." : "") : "Sposta la sua cartella in Documenti, poi aprilo da lì.")
                        : "Sta in una cartella che i programmi Windows non vedono: ne apro una copia." + (win.f.permessa && win.f.aperti ? " Se permetti la cartella, i programmi Windows aperti si chiudono." : "") }
                Testo { visible: !!win.f && !win.f.errore; size: 13
                    text: "Aprilo solo se sai da dove viene. Vede le cartelle permesse e lì può cambiare o cancellare file. Il resto della tua cartella personale non lo vede." }
                Item { Layout.fillHeight: true }
                RowLayout { Layout.fillWidth: true; spacing: 12
                    Btn { visible: !!win.f && !win.f.errore && !win.f.visibile && !!win.f.permessa; text: "Permetti la cartella"; primary: win.primaPermetti; conferma: !!win.f && win.f.aperti > 0
                          onClicked: api.permetti(win.f.percorso) }
                    Btn { visible: !!win.f && !win.f.errore && !!win.f.alternativa && win.f.alternativa.indexOf("Mocha Store") >= 0; text: "Apri Mocha Store"; onClicked: api.store() }
                    Item { Layout.fillWidth: true }
                    Btn { visible: !!win.f && !win.f.errore && !win.f.installa && win.f.visibile && win.f.tipo === "exe"; text: "Tieni nell'elenco"
                          onClicked: { api.tieni(win.f.percorso); win.vista = "elenco"; win.f = null } }
                    Btn { visible: !!win.f && !win.f.errore; primary: !win.primaPermetti; text: win.f && win.f.installa ? "Installa" : "Apri"; enabled: !win.lavoro; opacity: enabled ? 1 : 0.45
                          onClicked: {
                              if (!win.f.installa && win.f.visibile && api.avviaEChiudi(win.f.percorso)) { Qt.quit(); return }
                              win.lavoro = win.f.tipo === "zip" ? "Apro l'archivio…" : "Apro «" + win.f.nome + "»…"; api.apri(win.f.percorso); win.vista = "elenco" } } }
            }

            // ---- disinstallare
            ColumnLayout {
                visible: win.wine && win.vista === "togli" && !!win.via
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                RowLayout { Layout.fillWidth: true; spacing: 12
                    Ico { name: win.via && win.via.icona || "mochaglass-windows"; px: 26 }
                    Titolino { elide: Text.ElideRight; text: !win.via ? "" : win.resti ? "«" + win.via.nome + "» non c'è più" : win.via.tipo === "portatile" && !win.via.copia ? "Tolgo «" + win.via.nome + "» dall'elenco?" : "Disinstallo «" + win.via.nome + "»?" } }
                Testo { text: !win.via ? "" : win.resti ? "È rimasta la sua cartella" + (win.resti.pesoTesto ? " (" + win.resti.pesoTesto + ")" : "") + ". Di solito contiene impostazioni o file creati dal programma."
                    : win.via.tipo === "portatile" ? (win.via.copia ? "I suoi file vanno nel Cestino." : "Il file resta dov'è. Sparisce solo da qui e dal menu.")
                    : "Parte il suo programma di disinstallazione: può chiederti una conferma. I tuoi documenti restano al loro posto." }
                Item { Layout.fillHeight: true }
                RowLayout { visible: !win.lavoro; Layout.fillWidth: true; spacing: 12
                    Btn { visible: !!win.resti; text: "Apri cartella"; onClicked: api.cartella(win.resti.resti) }
                    Item { Layout.fillWidth: true }
                    Btn { id: annulla; text: win.resti ? "Lasciala" : "Annulla"; onClicked: win.indietro() }
                    Btn { visible: !win.resti; primary: true; danger: true; text: win.via && win.via.tipo === "portatile" && !win.via.copia ? "Togli" : "Disinstalla"
                          onClicked: { win.avviso = ""; win.lavoro = "Disinstallo «" + win.via.nome + "»…"; api.disinstalla(win.via.id) } }
                    Btn { visible: !!win.resti; primary: true; text: "Sposta nel Cestino"
                          onClicked: { api.cestina(win.resti.resti); win.resti = null; win.via = null; win.vista = "elenco" } } }
            }

            // ---- cartelle permesse
            ColumnLayout {
                visible: win.wine && win.vista === "cartelle"
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Titolino { text: "Cosa vedono i programmi Windows" }
                Testo { text: "Solo queste cartelle, e lì possono anche cambiare e cancellare file. Il resto della tua cartella personale e gli altri dischi per loro non esistono." }
                ListView {
                    id: cc
                    Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: contentHeight; clip: true; spacing: 8; boundsBehavior: Flickable.StopAtBounds
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar { policy: QQC2.ScrollBar.AsNeeded }
                    model: win.s ? win.s.cartelle : []
                    delegate: Rectangle {
                        id: c
                        required property var modelData
                        width: cc.width - (cc.contentHeight > cc.height + 1 ? 10 : 0); height: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                            Ico { name: c.modelData.icona; px: 26 }
                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                Txt { Layout.fillWidth: true; elide: Text.ElideRight; size: 14; font.weight: Font.DemiBold; text: c.modelData.nome }
                                Txt { visible: c.modelData.mia; Layout.fillWidth: true; elide: Text.ElideMiddle; size: 12; alpha: 0.6; text: c.modelData.manca ? "Adesso non c'è: forse il disco è scollegato" : c.modelData.percorso } }
                            Btn { visible: c.modelData.mia; text: "Togli"; size: 13; onClicked: api.dimentica(c.modelData.id) }
                            Interruttore { on: c.modelData.accesa; nome: c.modelData.nome; onToggled: v => api.cambia(c.modelData.id, v) } }
                    }
                }
                Testo { size: 13; text: "Non è una protezione completa: possono usare Internet e vedere le finestre di alcune app meno recenti. Installa solo programmi di cui ti fidi." }
                RowLayout { Layout.fillWidth: true; spacing: 12
                    Txt { visible: win.cambiate; Layout.fillWidth: true; size: 13; wrapMode: Text.WordWrap; color: Theme.peach; text: "I programmi già aperti vedono ancora le cartelle di prima." }
                    Item { visible: !win.cambiate; Layout.fillWidth: true }
                    Btn { visible: win.cambiate; text: "Chiudili adesso"; danger: true; conferma: true; onClicked: { win.cambiate = false; api.chiudiTutto() } }
                    Btn { icon: "folder-new"; text: "Aggiungi una cartella"; onClicked: api.scegliCartella() } }
            }

            Item { visible: !win.s; Layout.fillWidth: true; Layout.fillHeight: true
                Txt { anchors.centerIn: parent; text: "Guardo cosa c'è…"; size: 14; alpha: 0.72 } }

            // ---- lavoro in corso, esito, azioni secondarie
            Rectangle { visible: win.lavoro !== "" && win.quanto >= 0; Layout.fillWidth: true; height: 5; radius: 3; color: Qt.rgba(1, 1, 1, 0.08)
                Rectangle { height: parent.height; radius: 3; color: Theme.accent; width: parent.width * Math.max(0.02, Math.min(1, win.quanto))
                    Behavior on width { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } } } }
            RowLayout { visible: riga.text !== "" || (win.wine && win.vista === "elenco"); Layout.fillWidth: true; Layout.minimumHeight: 40; spacing: 12
                Txt { id: riga; Layout.fillWidth: true; size: 13; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
                      alpha: win.avviso ? 1 : 0.75; color: win.avviso ? (win.bene ? Theme.green : Theme.peach) : Theme.text; text: win.avviso || win.lavoro }
                Btn { visible: win.wine && win.vista === "elenco"; text: "Impostazioni di Wine"; size: 13; onClicked: api.configura() }
                Btn { visible: win.wine && win.vista === "elenco"; icon: "folder-open"; text: "Cartella dei programmi"; size: 13; onClicked: api.tutte() } }
        }
        DropArea { id: lascia; anchors.fill: parent; enabled: win.wine && !win.lavoro; onDropped: d => { if (d.hasUrls) { d.accept(Qt.CopyAction); api.guarda(d.urls[0].toString()) } } }
    }
}
