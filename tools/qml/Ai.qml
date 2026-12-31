import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Mocha AI, col layout unico: nella colonna la conversazione e le azioni pronte per argomento, in basso (il Piede) si scrive.
// Le azioni pronte funzionano anche senza un'IA: senza, la finestra si apre sul loro elenco; con l'IA si apre con F1, dalla colonna o con «cosa sai fare».
Window {
    id: win
    width: 1120; height: 760
    minimumWidth: 640; minimumHeight: 480
    visible: true
    readonly property bool cornice: true
    color: "transparent"
    title: "Mocha AI"
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property bool ia: api.ia
    // dove siamo: "chat", "tutte" (le azioni pronte) o il nome di un loro gruppo
    property string vista: !ia && !image && !api.first ? "tutte" : "chat"
    onVistaChanged: azioniView.contentY = 0
    property bool bozza: false            // quello che c'è scritto in basso era lì da prima: non filtra finché non cambia
    readonly property bool cerca: cn.query.trim() !== ""
    readonly property bool elenco: vista !== "chat" || cerca
    function mostraElenco(si) { vai(si ? "tutte" : "chat") }
    function vai(id) {
        if (id === "impostazioni") { api.settings(); return }
        cn.query = ""; vista = id; bozza = true; field.forceActiveFocus()
    }
    readonly property var gruppi: JSON.parse(api.azioni(""))
    readonly property var segni: ({ [Lingua.t("Audio e musica")]: "audio-volume-high-symbolic", [Lingua.t("Schermo")]: "video-display-symbolic", [Lingua.t("Promemoria e tempo")]: "alarm-symbolic", [Lingua.t("Concentrazione")]: "notifications-disabled-symbolic",
                                    [Lingua.t("File")]: "folder-symbolic", [Lingua.t("App")]: "view-app-grid-symbolic", [Lingua.t("Rete e dispositivi")]: "network-wireless-symbolic", "Internet": "globe-symbolic", [Lingua.t("Conti e misure")]: "accessories-calculator-symbolic", [Lingua.t("Il PC")]: "computer-symbolic" })
    property bool busy: false
    onActiveChanged: if (active && !busy) api.aggiorna()          // forse nel frattempo si è collegata un'IA
    property string image: api.image
    ListModel { id: chat }       // {who: "me"|"ai"|"tool"|"err"|"scelta"|"forse", text, ok, dati}
    Shortcut { sequence: "Escape"; onActivated: win.indietro() }
    Shortcut { sequence: "F1"; onActivated: win.mostraElenco(!win.elenco) }
    Shortcut { sequence: "Ctrl+D"; onActivated: win.toggleVoice() }
    // chiudere a metà di un lavoro (una copia grande) lo interrompe: la prima volta si avvisa, la seconda si chiude
    property bool avvisato: false
    onBusyChanged: avvisato = false
    Timer { running: win.avvisato; interval: 4000; onTriggered: win.avvisato = false }
    onClosing: e => { if (busy && !avvisato) { e.accepted = false; avvisato = true } }
    function chiudi() { if (busy && !avvisato) avvisato = true; else Qt.quit() }
    function indietro() {
        const u = chat.count > 0 ? chat.get(chat.count - 1) : null
        if (listening) api.stopDictation()
        else if (cerca) cn.query = ""
        else if (elenco && (chat.count > 0 || ia || image)) mostraElenco(false)
        else if (elenco && vista !== "tutte") mostraElenco(true)
        else if (!elenco && !busy && u && u.who === "scelta") rispondi(chat.count - 1, JSON.parse(u.dati).id, -1, Lingua.t("Annulla"))
        else if (!elenco && !ia && !u && !image) { field.text = ""; mostraElenco(true) }
        else chiudi()
    }
    // dettatura vocale
    property string voiceState: ""      // "" | ascolto | trascrivo
    property real voiceLevel: 0
    property string voiceMsg: ""
    readonly property bool listening: voiceState !== ""
    function toggleVoice() {
        if (busy) return
        if (listening) { api.stopDictation(); return }
        voiceMsg = ""; voiceState = "ascolto"; api.sound("mocha-ai-start"); api.dictate()
    }
    Connections {
        target: api
        function onVoice(kind, value) {
            if (kind === "ascolto" || kind === "trascrivo") win.voiceState = kind
            else if (kind === "livello") win.voiceLevel = Number(value)
            else if (kind === "testo") {
                if (value) { field.text = (field.text.trim() ? field.text.trim() + " " : "") + value; field.cursorPosition = field.text.length; field.forceActiveFocus() }
                else win.voiceMsg = Lingua.t("Non ho capito: riprova")
            }
            else if (kind === "errore") win.voiceMsg = value
            else if (kind === "fine") { win.voiceState = ""; win.voiceLevel = 0 }
        }
    }

    function nuova() {                       // si ricomincia: l'IA dimentica quello che si è detto finora
        if (busy) return
        api.nuova(); image = api.image; chat.clear(); vai(ia || image ? "chat" : "tutte")
    }
    function ask(t, label) {
        t = t.trim()
        if (!t || busy) return
        cn.query = ""; vista = "chat"
        chat.append({ who: "me", text: label || t, ok: true, dati: "" })
        chat.append({ who: "ai", text: "", ok: true, dati: "" })
        busy = true; image = ""; field.text = ""
        api.send(t)
        list.positionViewAtEnd()
    }
    // una voce dell'elenco: parte subito, oppure va completata nel campo (finisce con uno spazio)
    function usa(voce) {
        if (voce[1].endsWith(" ")) { cn.query = ""; vista = "chat"; field.text = voce[1]; field.cursorPosition = field.text.length; field.forceActiveFocus() }
        else ask(voce[1])
    }
    function rispondi(riga, id, i, testo) {
        if (busy) return
        chat.set(riga, { who: "me", text: testo, ok: true, dati: "" })
        if (i < 0) { field.forceActiveFocus(); return }
        chat.append({ who: "ai", text: "", ok: true, dati: "" })
        busy = true; api.scegli(id, i); list.positionViewAtEnd()
    }
    function aggiungi(who, text, dati) {          // al posto dei puntini dell'attesa
        const i = chat.count - 1
        if (i >= 0 && chat.get(i).who === "ai" && chat.get(i).text === "") chat.remove(i)
        chat.append({ who: who, text: text, ok: true, dati: dati })
        list.positionViewAtEnd()
    }
    Connections {
        target: api
        function onScelta(domanda, dati) { win.aggiungi("scelta", domanda, dati) }
        function onNonSo(testo, voci) { win.aggiungi("forse", testo, voci) }
        function onIaCambiata() { if (chat.count > 0) win.aggiungi("ai", api.ia ? Lingua.t("Da qui risponde %1. Non conosce i messaggi di prima.", api.chi) : Lingua.t("Ora non c'è un'IA collegata. Le azioni pronte funzionano lo stesso."), "pc") }
        function onApriElenco() { chat.remove(chat.count - 2, 2); win.mostraElenco(true) }
        function onRisposta(t) { win.aggiungi("ai", t, "pc") }          // detta dal PC: testo semplice
        function onDelta(t) {
            const i = chat.count - 1
            if (i >= 0 && chat.get(i).who === "ai") chat.setProperty(i, "text", chat.get(i).text + t)
            else chat.append({ who: "ai", text: t, ok: true, dati: "" })
            list.positionViewAtEnd()
        }
        function onTool(name, ok, out) {
            // l'azione compare prima della risposta finale
            const i = chat.count - 1
            const empty = i >= 0 && chat.get(i).who === "ai" && chat.get(i).text === ""
            if (empty) chat.remove(i)
            chat.append({ who: "tool", text: name, ok: ok, dati: "" })
            chat.append({ who: "ai", text: "", ok: true, dati: "" })
            list.positionViewAtEnd()
        }
        function onDone(err) {
            win.busy = false
            const i = chat.count - 1
            if (err) { if (i >= 0 && chat.get(i).who === "ai" && chat.get(i).text === "") chat.remove(i); chat.append({ who: "err", text: err, ok: false, dati: "" }) }
            else { if (i >= 0 && chat.get(i).who === "ai" && chat.get(i).text.trim() === "") chat.remove(i); api.sound("mocha-ai-done") }
            // davanti a una domanda il fuoco resta su «Annulla»
            if (chat.count === 0 || chat.get(chat.count - 1).who !== "scelta") field.forceActiveFocus()
        }
    }
    Component.onCompleted: {
        // sui portatili piccoli nasce più piccola, invece di uscire dallo schermo
        if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 60) }
        field.forceActiveFocus()
        if (api.first) Qt.callLater(() => ask(api.first, api.firstLabel)) }

    component Pillola: Rectangle {
        id: pil
        property var voce: ["", ""]
        width: Math.min(ct.implicitWidth + 28, parent ? parent.width : 9999); height: 36; radius: 18
        color: cm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
        border.width: activeFocus ? 2 : 0; border.color: Theme.accent
        activeFocusOnTab: true; enabled: !win.busy; opacity: win.busy ? 0.45 : 1
        Accessible.role: Accessible.Button; Accessible.name: voce[0]; Accessible.onPressAction: win.usa(voce)
        Keys.onReturnPressed: win.usa(voce)
        Keys.onEnterPressed: win.usa(voce)
        Keys.onSpacePressed: win.usa(voce)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Txt { id: ct; anchors.centerIn: parent; width: Math.min(implicitWidth, pil.width - 24); text: pil.voce[0]; textFormat: Text.PlainText; size: 14 }
        MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.usa(pil.voce) }
    }

    // una voce delle azioni pronte; quelle con «…» si completano nel campo in basso
    component Azione: Rectangle {
        id: az
        property var voce: ["", ""]
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 48; radius: 16
        color: am.acceso ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05); opacity: win.busy ? 0.45 : 1
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Txt { anchors { left: parent.left; leftMargin: 16; right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } text: az.voce[0]; size: 14 }
        Tocca { id: am; enabled: !win.busy; nome: az.voce[0]; anchors.fill: parent; onClicked: win.usa(az.voce) }
    }
    component Sezione: Txt { Layout.fillWidth: true; size: 16; font.weight: Font.Bold }
    component Griglia: GridLayout {
        property alias voci: rip.model
        Layout.fillWidth: true; columns: width > 720 ? 3 : width > 440 ? 2 : 1; rowSpacing: 8; columnSpacing: 8
        Repeater { id: rip; Azione { required property var modelData; voce: modelData } }
    }

    Cornice {
        id: cn
        anchors.fill: parent
        nome: "Mocha AI"; cerca: Lingua.t("Cerca un'azione")
        voci: [{ id: "chat", title: win.image ? "Mocha Lens" : Lingua.t("Conversazione"), sym: "dialog-messages-symbolic" }, { id: "tutte", title: Lingua.t("Tutte le azioni"), sym: "view-list-symbolic" }]
              .concat(win.gruppi.map((g, i) => ({ id: g.nome, title: g.nome, sym: win.segni[g.nome] || "system-run-symbolic", gruppo: i === 0 ? Lingua.t("Azioni pronte") : "" })))
        scelta: win.cerca ? "" : win.vista
        fondo: ({ id: "impostazioni", title: Lingua.t("Impostazioni"), sym: "preferences-system-symbolic" })
        onVai: id => win.vai(id)
        onCasa: win.vai(win.ia || win.image ? "chat" : "tutte")
        onInvio: {                          // un risultato solo si esegue; altrimenti la frase passa nel campo in basso, e parte da lì
            const q = query.trim(), g = azioniView.trovati
            if (!q) return
            if (g.length === 1 && g[0].voci.length === 1) win.usa(g[0].voci[0])
            else { win.vai("tutte"); field.text = q; field.cursorPosition = q.length }
        }

        ColumnLayout {
            anchors.fill: parent; spacing: 16

            Testata {
                Layout.preferredHeight: 52
                icona: win.elenco ? "" : win.image ? "mochaglass-lens" : "mochaglass-ai"
                segno: win.cerca || (win.elenco && azioniView.filtro.trim() !== "") ? "system-search-symbolic" : !win.elenco ? "" : win.segni[win.vista] || "view-list-symbolic"
                titolo: win.cerca || (win.elenco && azioniView.filtro.trim() !== "") ? (azioniView.trovati.length ? Lingua.t("Risultati") : Lingua.t("Nessun risultato")) : win.vista === "tutte" ? Lingua.t("Tutte le azioni") : win.vista !== "chat" ? win.vista : win.image ? "Mocha Lens" : cn.stretta ? "Mocha AI" : Lingua.t("Conversazione")
                sotto: win.avvisato ? Lingua.t("Sto ancora lavorando. Premi di nuovo per chiudere.") : win.busy ? Lingua.t("Sto lavorando…")
                     : win.cerca ? Lingua.t("Per «%1»", cn.query.trim()) : win.elenco ? (azioniView.net ? Lingua.t("Serve Internet. Scegli un'azione o scrivila a parole tue") : Lingua.t("Scegli un'azione o scrivila a parole tue"))
                     : win.image ? (win.ia ? Lingua.t("Cosa vuoi sapere di questa parte dello schermo?") : Lingua.t("Posso copiare il testo di questa parte dello schermo")) : Lingua.t("Chiedi o dai un comando")
                onChiudi: win.chiudi()
                Btn { visible: chat.count > 0 && !win.elenco && !win.busy; text: Lingua.t("Ricomincia"); conferma: true; onClicked: win.nuova() }
            }

            // azioni pronte: mentre scrivi restano quelle che c'entrano
            Flickable {
                id: azioniView
                visible: win.elenco
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; boundsBehavior: Flickable.StopAtBounds
                contentHeight: gruppi.implicitHeight
                readonly property string filtro: win.cerca ? cn.query : win.bozza ? "" : field.text
                readonly property bool sola: filtro.trim() === "" && win.vista !== "tutte"          // un argomento solo
                readonly property bool net: sola && trovati.length > 0 && !!trovati[0].net
                readonly property var trovati: !win.elenco ? [] : sola ? win.gruppi.filter(g => g.nome === win.vista) : JSON.parse(api.azioni(filtro))
                onTrovatiChanged: contentY = 0
                Rectangle {                      // dice che sotto c'è altro
                    parent: azioniView; anchors.right: parent.right; width: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.25)
                    visible: azioniView.contentHeight > azioniView.height + 1
                    height: Math.max(32, azioniView.height * azioniView.height / Math.max(1, azioniView.contentHeight))
                    y: (azioniView.height - height) * azioniView.contentY / Math.max(1, azioniView.contentHeight - azioniView.height)
                }
                ColumnLayout {
                    id: gruppi
                    width: azioniView.width - (azioniView.contentHeight > azioniView.height + 1 ? 12 : 0); spacing: 16
                    Protagonista {
                        visible: win.vista === "tutte" && azioniView.filtro.trim() === ""
                        titolo: Lingua.t("Dimmi che cosa fare")
                        sotto: win.ia ? Lingua.t("Queste le fa il PC da solo, subito. Per tutto il resto c'è l'IA collegata.") : Lingua.t("Queste le fa il PC da solo, anche senza un'IA. Collegala se vuoi domande libere, riassunti e traduzioni.")
                        Btn { visible: !win.ia; inverso: true; primary: true; text: Lingua.t("Collega un'IA"); onClicked: win.vai("impostazioni") }
                    }
                    Rectangle {
                        visible: azioniView.trovati.length === 0; Layout.fillWidth: true; implicitHeight: vuoto.implicitHeight + 36; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
                        Txt { id: vuoto; x: 18; y: 18; width: parent.width - 36; size: 14; wrapMode: Text.WordWrap
                              text: !azioniView.visible ? "" : api.capisce(azioniView.filtro) ? Lingua.t("Premi Invio: lo faccio.") : win.ia ? Lingua.t("Nessuna azione pronta con queste parole. Premi Invio: ci pensa l'IA.") : Lingua.t("Nessuna azione pronta con queste parole. Prova a dirlo in un altro modo.") }
                    }
                    Repeater {
                        model: azioniView.trovati
                        ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true; spacing: 10
                            RowLayout { visible: !azioniView.sola; Layout.fillWidth: true; Layout.topMargin: 4; spacing: 12
                                Sezione { text: modelData.nome }
                                Txt { visible: !!modelData.net; text: Lingua.t("Serve Internet"); size: 12; alpha: 0.6 } }
                            Griglia { voci: modelData.voci }
                        }
                    }
                }
            }

            // niente ancora: da dove cominciare
            Flickable {
                visible: !win.elenco && chat.count === 0 && !win.image
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; boundsBehavior: Flickable.StopAtBounds; contentHeight: inizio.implicitHeight
                ColumnLayout {
                id: inizio
                width: parent.width; spacing: 16
                Protagonista {
                    visible: field.text.trim() === ""
                    sopra: win.ia ? Lingua.t("IA scelta: %1", api.chi) : ""
                    titolo: Lingua.t("Che cosa ti serve?")
                    sotto: win.ia ? Lingua.t("Fai una domanda, o di' al PC che cosa fare. Puoi anche trascinare qui un file.") : Lingua.t("Di' al PC che cosa fare. Puoi anche trascinare qui un file.")
                    Btn { inverso: true; primary: true; text: Lingua.t("Tutte le azioni"); onClicked: win.mostraElenco(true) }
                }
                Sezione { Layout.topMargin: 4; text: Lingua.t("Per cominciare") }
                Griglia { voci: api.chips }
                }
            }

            // conversazione
            ListView {
                id: list
                visible: !win.elenco && (chat.count > 0 || !!win.image)
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 10; boundsBehavior: Flickable.StopAtBounds
                onHeightChanged: Qt.callLater(positionViewAtEnd)          // gli allegati tolgono spazio in basso
                model: chat
                header: Item {
                    width: list.width; height: win.image ? shot.height + 12 : 0; visible: !!win.image
                    Image { id: shot; asynchronous: true; source: win.image ? "file://" + win.image.split("/").map(encodeURIComponent).join("/") : ""; fillMode: Image.PreserveAspectFit
                            width: Math.min(list.width, sourceSize.width); height: Math.min(300, Math.max(80, list.height - 12 - (chat.count === 0 ? lente.implicitHeight + 12 : 0)), sourceSize.height * width / Math.max(1, sourceSize.width))
                            anchors.horizontalCenter: parent.horizontalCenter }
                }
                delegate: Item {
                    id: row
                    required property string who
                    required property string text
                    required property bool ok
                    required property string dati
                    required property int index
                    readonly property bool chiede: who === "scelta" || who === "forse"
                    width: ListView.view.width
                    height: who === "tool" ? 30 : chiede ? domanda.height : bubble.height
                    // azione eseguita
                    Rectangle {
                        visible: row.who === "tool"
                        height: 28; width: tl.implicitWidth + 40; radius: 14
                        color: row.ok ? Theme.alpha(Theme.accent, 0.16) : Theme.alpha(Theme.peach, 0.18)
                        Txt { id: tl; anchors.centerIn: parent; text: (row.ok ? "✓  " : "!  ") + row.text; size: 12; font.weight: Font.DemiBold
                              color: row.ok ? Qt.lighter(Theme.accent, 1.2) : Theme.peach }
                    }
                    // una domanda del PC: quale file, se sostituire, se svuotare; oppure le azioni vicine a quello che hai scritto
                    Rectangle {
                        id: domanda
                        visible: row.chiede
                        width: Math.min(720, parent.width); height: visible ? dCol.implicitHeight + 28 : 0; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
                        readonly property var d: row.chiede && row.dati ? JSON.parse(row.dati) : null
                        readonly property var voci: row.who === "scelta" && d ? d.voci : []
                        // una sola risposta possibile: pulsanti; più di una: righe da scegliere
                        readonly property bool sola: voci.length === 1 && !d.righe
                        ColumnLayout {
                            id: dCol
                            x: 14; y: 14; width: parent.width - 28; spacing: 12
                            Txt { Layout.fillWidth: true; text: row.text; textFormat: Text.PlainText; size: 14; wrapMode: Text.Wrap; elide: Text.ElideNone }
                            Txt { Layout.fillWidth: true; visible: domanda.sola && !!domanda.voci[0].sotto; text: visible ? domanda.voci[0].sotto : ""; textFormat: Text.PlainText; size: 12; alpha: 0.6; elide: Text.ElideMiddle }
                            Repeater {
                                model: domanda.sola ? [] : domanda.voci
                                Rectangle {
                                    id: opz
                                    required property var modelData
                                    required property int index
                                    function scegli() { win.rispondi(row.index, domanda.d.id, index, modelData.testo) }
                                    Layout.fillWidth: true; implicitHeight: 56; radius: 16
                                    color: om.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                                    border.width: activeFocus ? 2 : 0; border.color: Theme.accent
                                    activeFocusOnTab: true
                                    Accessible.role: Accessible.Button; Accessible.name: modelData.testo + ". " + modelData.sotto; Accessible.onPressAction: scegli()
                                    Keys.onReturnPressed: scegli()
                                    Keys.onEnterPressed: scegli()
                                    Keys.onSpacePressed: scegli()
                                    Column { anchors.verticalCenter: parent.verticalCenter; x: 14; width: parent.width - 28; spacing: 2
                                        Txt { width: parent.width; text: opz.modelData.testo; textFormat: Text.PlainText; size: 14; font.weight: Font.DemiBold; elide: Text.ElideMiddle; color: opz.modelData.danger ? Theme.red : Theme.text }
                                        Txt { width: parent.width; text: opz.modelData.sotto; textFormat: Text.PlainText; size: 12; alpha: 0.6; elide: Text.ElideMiddle } }
                                    MouseArea { id: om; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: opz.scegli() }
                                }
                            }
                            Flow {
                                Layout.fillWidth: true; spacing: 8; visible: row.who === "forse" && !!domanda.d && domanda.d.length > 0
                                Repeater { model: row.who === "forse" ? domanda.d : []; Pillola { required property var modelData; voce: modelData } }
                            }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 8
                                Btn { visible: row.who === "forse"; text: Lingua.t("Tutte le azioni"); onClicked: win.mostraElenco(true) }
                                Btn { visible: row.who === "forse"; text: Lingua.t("Collega un'IA"); onClicked: win.vai("impostazioni") }
                                Btn { visible: domanda.sola; danger: domanda.sola && domanda.voci[0].danger; primary: danger; text: domanda.sola ? domanda.voci[0].testo : ""
                                      onClicked: win.rispondi(row.index, domanda.d.id, 0, domanda.voci[0].testo) }
                                Btn { visible: row.who === "scelta"; text: Lingua.t("Annulla"); onClicked: win.rispondi(row.index, domanda.d.id, -1, Lingua.t("Annulla"))
                                      Component.onCompleted: if (row.who === "scelta") forceActiveFocus() }
                                Item { Layout.fillWidth: true }
                            }
                        }
                    }
                    Rectangle {
                        id: bubble
                        visible: row.who !== "tool" && !row.chiede
                        readonly property bool me: row.who === "me"
                        anchors.right: me ? parent.right : undefined
                        width: Math.min(parent.width * (me ? 0.8 : 1), 720, body.implicitWidth + 32)
                        height: body.implicitHeight + 22; radius: 16
                        color: me ? Theme.alpha(Theme.accent, 0.22) : row.who === "err" ? Theme.alpha(Theme.red, 0.14) : Qt.rgba(1, 1, 1, 0.05)
                        Text {
                            id: body
                            x: 16; y: 11; width: Math.min(list.width * (bubble.me ? 0.8 : 1) - 32, 688, implicitWidth)
                            text: row.text === "" && row.who === "ai" ? "…" : row.text
                            textFormat: row.who === "ai" && row.dati !== "pc" ? Text.MarkdownText : Text.PlainText
                            wrapMode: Text.Wrap; color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); lineHeight: 1.15
                            onLinkActivated: l => Qt.openUrlExternally(l)
                        }
                        // copia la risposta
                        Txt {
                            visible: row.who === "ai" && !win.busy && row.text.length > 0; opacity: bh.hovered || copia.activeFocus ? 1 : 0      // invisibile non prenderebbe il Tab
                            anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8
                            text: Lingua.t("Copia"); size: 12; color: Theme.accent
                            Tocca { id: copia; nome: Lingua.t("Copia la risposta"); anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: api.copy(row.text) }
                        }
                        HoverHandler { id: bh }
                    }
                }
                // Mocha Lens: che cosa si può fare con l'immagine
                Griglia {
                    id: lente
                    visible: chat.count === 0 && !!win.image
                    anchors.bottom: parent.bottom; width: parent.width
                    voci: api.chips
                }
            }

            // file allegati: trascinati qui o incollati con Ctrl+V
            Flow {
                visible: api.allegati.length > 0
                Layout.fillWidth: true; spacing: 8
                Repeater {
                    model: api.allegati
                    Rectangle {
                        required property string modelData
                        required property int index
                        width: Math.min(an.implicitWidth, 260) + 72; height: 34; radius: 17; color: Theme.alpha(Theme.accent, 0.16)
                        Ico { x: 12; anchors.verticalCenter: parent.verticalCenter; name: "mail-attachment-symbolic"; px: 16; tinta: Theme.text }
                        Txt { id: an; x: 34; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, 260); text: modelData; textFormat: Text.PlainText; size: 13; elide: Text.ElideMiddle }
                        Chiudi { anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; lato: 24; Accessible.name: Lingua.t("Togli %1", modelData); onClicked: api.togliAllegato(index) }
                    }
                }
            }

            // il piede: qui si scrive, da qualunque pagina
            Rectangle {
                Layout.fillWidth: true; implicitHeight: Math.max(52, field.implicitHeight + 24); radius: 16
                color: Qt.rgba(0, 0, 0, 0.25); border.width: field.activeFocus ? 2 : 0; border.color: Theme.accent
                TextEdit {
                    Destro {}
                    id: field
                    onTextChanged: { win.bozza = false; if (win.vista !== "chat" && text.trim() !== "") win.vista = "tutte" }
                    anchors.left: parent.left; anchors.right: mic.left; anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 20; anchors.rightMargin: 10
                    color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); wrapMode: TextEdit.Wrap
                    selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5)
                    Keys.onPressed: e => { if (e.matches(StandardKey.Paste) && api.incollaFile()) e.accepted = true }
                    Keys.onTabPressed: nextItemInFocusChain().forceActiveFocus()
                    Keys.onBacktabPressed: nextItemInFocusChain(false).forceActiveFocus()
                    Keys.onReturnPressed: e => { if (e.modifiers & Qt.ShiftModifier) e.accepted = false; else win.ask(text) }
                    Keys.onEnterPressed: win.ask(text)
                    Txt { visible: field.text === ""; size: 14; alpha: win.voiceMsg ? 0.75 : 0.6
                          text: win.voiceState === "ascolto" ? Lingua.t("Ti ascolto… parla pure") : win.voiceState === "trascrivo" ? Lingua.t("Scrivo quello che hai detto…")
                              : win.voiceMsg ? win.voiceMsg : win.image && win.ia ? Lingua.t("Chiedi di questa immagine…") : !win.ia ? Lingua.t("Scrivi un comando, per esempio «alza il volume»…") : Lingua.t("Scrivi una domanda o un comando…") }
                }
                Rectangle {        // microfono: dettatura (Ctrl+D)
                    id: mic
                    anchors.right: send.left; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                    width: 36; height: 36; radius: 18
                    color: win.listening ? Theme.alpha(Theme.accent, 0.25) : micMa.containsMouse ? Qt.rgba(1, 1, 1, 0.1) : "transparent"
                    Rectangle {        // anello che segue la voce
                        anchors.centerIn: parent; visible: win.voiceState === "ascolto"
                        width: 36 + 18 * win.voiceLevel; height: width; radius: width / 2
                        color: "transparent"; border.width: 2; border.color: Theme.accent; opacity: 0.35 + 0.6 * win.voiceLevel
                        Behavior on width { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
                    }
                    Ico {
                        id: micIcon
                        anchors.centerIn: parent; name: "audio-input-microphone-symbolic"; px: 18; tinta: win.listening ? Theme.accent : Theme.text
                        RotationAnimation on rotation { running: win.voiceState === "trascrivo"; from: -8; to: 8; duration: Theme.ms(400); loops: Animation.Infinite; easing.type: Easing.InOutSine
                            onStopped: micIcon.rotation = 0 }
                    }
                    Tocca { id: micMa; nome: Lingua.t("Parla"); anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.toggleVoice() }
                }
                Rectangle {
                    id: send
                    anchors.right: parent.right; anchors.rightMargin: 7; anchors.verticalCenter: parent.verticalCenter
                    width: 36; height: 36; radius: 18; color: field.text.trim() && !win.busy ? Theme.accent : Qt.rgba(1, 1, 1, 0.1)
                    Txt { anchors.centerIn: parent; text: "↑"; size: 17; font.weight: Font.Bold; color: field.text.trim() && !win.busy ? Theme.crust : Theme.text }
                    Tocca { nome: Lingua.t("Invia"); enabled: field.text.trim() !== "" && !win.busy; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.ask(field.text) }
                }
            }
        }
        DropArea {
            id: drop
            anchors.fill: parent; anchors.margins: -16; z: 5; keys: ["text/uri-list"]
            onDropped: d => { api.allega(d.urls); d.accept(Qt.CopyAction); field.forceActiveFocus() }
            Rectangle { anchors.fill: parent; radius: 20; visible: drop.containsDrag; color: Theme.alpha(Theme.crust, 0.92); border.width: 2; border.color: Theme.accent
                Rectangle { anchors.fill: parent; radius: 20; color: Theme.alpha(Theme.accent, 0.16) }
                Txt { anchors.centerIn: parent; text: Lingua.t("Lascia qui il file"); size: 16; font.weight: Font.DemiBold } }
        }
    }
}
