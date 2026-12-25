import QtQuick
import QtQuick.Layouts
import Mocha

// Mocha AI: una lastra di vetro con la conversazione; scrivi in basso, Invio per mandare, Esc per chiudere.
// Le azioni pronte funzionano anche senza un'IA: senza, la finestra si apre sul loro elenco; con l'IA si apre con F1, dalla stellina o con «cosa sai fare».
Window {
    id: win
    width: 784; height: 624
    visible: true
    color: "transparent"
    title: "Mocha AI"
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property bool ia: api.ia
    property bool elenco: !ia && !image && !api.first
    onElencoChanged: if (elenco) azioniView.contentY = 0
    function mostraElenco(si) { elenco = si; field.forceActiveFocus() }
    property bool busy: false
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
        else if (elenco && chat.count > 0) mostraElenco(false)
        else if (!elenco && !busy && u && u.who === "scelta") rispondi(chat.count - 1, JSON.parse(u.dati).id, -1, "Annulla")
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
                else win.voiceMsg = "Non ho capito: riprova"
            }
            else if (kind === "errore") win.voiceMsg = value
            else if (kind === "fine") { win.voiceState = ""; win.voiceLevel = 0 }
        }
    }

    function ask(t, label) {
        t = t.trim()
        if (!t || busy) return
        elenco = false
        chat.append({ who: "me", text: label || t, ok: true, dati: "" })
        chat.append({ who: "ai", text: "", ok: true, dati: "" })
        busy = true; image = ""; field.text = ""
        api.send(t)
        list.positionViewAtEnd()
    }
    // una voce dell'elenco: parte subito, oppure va completata nel campo (finisce con uno spazio)
    function usa(voce) {
        if (voce[1].endsWith(" ")) { elenco = false; field.text = voce[1]; field.cursorPosition = field.text.length; field.forceActiveFocus() }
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
        function onApriElenco() { chat.remove(chat.count - 2, 2); win.elenco = true }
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
    Component.onCompleted: { field.forceActiveFocus(); if (api.first) Qt.callLater(() => ask(api.first, api.firstLabel)) }

    component Pillola: Rectangle {
        id: pil
        property var voce: ["", ""]
        width: Math.min(ct.implicitWidth + 28, parent ? parent.width : 9999); height: 34; radius: 17
        color: cm.containsMouse || activeFocus ? Theme.alpha(Theme.accent, 0.25) : Qt.rgba(1, 1, 1, 0.07)
        border.width: activeFocus ? 2 : 0; border.color: Theme.accent
        activeFocusOnTab: true; enabled: !win.busy; opacity: win.busy ? 0.45 : 1
        onActiveFocusChanged: if (activeFocus && win.elenco) azioniView.mostra(pil)
        Accessible.role: Accessible.Button; Accessible.name: voce[0]; Accessible.onPressAction: win.usa(voce)
        Keys.onReturnPressed: win.usa(voce)
        Keys.onEnterPressed: win.usa(voce)
        Keys.onSpacePressed: win.usa(voce)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Txt { id: ct; anchors.centerIn: parent; width: Math.min(implicitWidth, pil.width - 24); text: pil.voce[0]; textFormat: Text.PlainText; size: 13 }
        MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.usa(pil.voce) }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12; radius: 32; opacityLevel: 0.95; padding: 0
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }

        ColumnLayout {
            anchors.fill: parent; anchors.margins: 22; spacing: 14

            // intestazione
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Rectangle {
                    width: 38; height: 38; radius: 12
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Theme.accent } GradientStop { position: 1; color: Qt.lighter(Theme.accent, 1.35) } }
                    border.width: activeFocus ? 2 : 0; border.color: Theme.text
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Button; Accessible.name: "Azioni pronte"; Accessible.onPressAction: win.mostraElenco(!win.elenco)
                    Keys.onReturnPressed: win.mostraElenco(!win.elenco)
                    Keys.onSpacePressed: win.mostraElenco(!win.elenco)
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.mostraElenco(!win.elenco) }
                    Txt { anchors.centerIn: parent; text: "✦"; size: 20; color: Theme.crust; font.weight: Font.Bold
                          SequentialAnimation on opacity { running: win.busy; loops: Animation.Infinite
                              NumberAnimation { to: 0.35; duration: Theme.ms(500) } NumberAnimation { to: 1; duration: Theme.ms(500) } } }
                }
                ColumnLayout { spacing: 0
                    Txt { text: win.image ? "Mocha Lens" : "Mocha AI"; size: 16; font.weight: Font.DemiBold }
                    Txt { text: win.avvisato ? "Sto ancora lavorando. Premi di nuovo per chiudere." : win.busy ? "Sto lavorando…" : win.elenco ? "Scegli un'azione o scrivila a parole tue" : win.image ? (win.ia ? "Cosa vuoi sapere di questa parte dello schermo?" : "Posso copiare il testo di questa parte dello schermo") : "Chiedi qualcosa o dai un comando al PC"; size: 12; alpha: 0.6 } }
                Item { Layout.fillWidth: true }
                Chiudi { onClicked: win.chiudi() }
            }

            // azioni pronte: mentre scrivi restano quelle che c'entrano
            Flickable {
                id: azioniView
                visible: win.elenco
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; boundsBehavior: Flickable.StopAtBounds
                contentHeight: gruppi.implicitHeight
                readonly property var trovati: win.elenco ? JSON.parse(api.azioni(field.text)) : []
                onTrovatiChanged: contentY = 0
                function mostra(cosa) {          // col Tab la voce scelta resta in vista
                    const y = cosa.mapToItem(gruppi, 0, 0).y, max = Math.max(0, contentHeight - height)
                    if (y - 32 < contentY) contentY = Math.max(0, y - 32)
                    else if (y + cosa.height + 12 > contentY + height) contentY = Math.min(max, y + cosa.height + 12 - height)
                }
                Rectangle {                      // dice che sotto c'è altro
                    parent: azioniView; anchors.right: parent.right; width: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.25)
                    visible: azioniView.contentHeight > azioniView.height + 1
                    height: Math.max(32, azioniView.height * azioniView.height / Math.max(1, azioniView.contentHeight))
                    y: (azioniView.height - height) * azioniView.contentY / Math.max(1, azioniView.contentHeight - azioniView.height)
                }
                Column {
                    id: gruppi
                    width: parent.width; spacing: 16
                    Txt { visible: azioniView.trovati.length === 0; width: parent.width; size: 14; alpha: 0.75; wrapMode: Text.WordWrap
                          text: visible && api.capisce(field.text) ? "Premi Invio: lo faccio." : win.ia ? "Nessuna azione pronta con queste parole. Premi Invio: ci pensa l'IA." : "Nessuna azione pronta con queste parole. Prova a dirlo in un altro modo." }
                    Repeater {
                        model: azioniView.trovati
                        Column {
                            required property var modelData
                            width: gruppi.width; spacing: 8
                            Txt { text: modelData.nome + (modelData.net ? "  ·  serve Internet" : ""); size: 12; alpha: 0.75; font.weight: Font.DemiBold }
                            Flow {
                                width: parent.width; spacing: 8
                                Repeater { model: modelData.voci; Pillola { required property var modelData; voce: modelData } }
                            }
                        }
                    }
                    RowLayout {
                        visible: !win.ia; width: parent.width; spacing: 12
                        Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; wrapMode: Text.WordWrap
                              text: "Per le domande libere, i riassunti e le traduzioni puoi collegare un'IA. Non è obbligatorio." }
                        Btn { id: collega; text: "Collega un'IA"; onActiveFocusChanged: if (activeFocus) azioniView.mostra(collega); onClicked: { api.settings(); win.chiudi() } }
                    }
                }
            }

            // conversazione
            ListView {
                id: list
                visible: !win.elenco
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 10; boundsBehavior: Flickable.StopAtBounds
                onHeightChanged: Qt.callLater(positionViewAtEnd)          // gli allegati tolgono spazio in basso
                model: chat
                header: Item {
                    width: list.width; height: win.image ? shot.height + 12 : 0; visible: !!win.image
                    Image { id: shot; source: win.image ? "file://" + win.image.split("/").map(encodeURIComponent).join("/") : ""; fillMode: Image.PreserveAspectFit
                            width: Math.min(list.width, sourceSize.width); height: Math.min(220, sourceSize.height * width / Math.max(1, sourceSize.width))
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
                        width: parent.width; height: visible ? dCol.implicitHeight + 28 : 0; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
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
                                Btn { visible: row.who === "forse"; text: "Tutte le azioni"; onClicked: win.mostraElenco(true) }
                                Btn { visible: row.who === "forse"; text: "Collega un'IA"; onClicked: { api.settings(); win.chiudi() } }
                                Btn { visible: domanda.sola; danger: domanda.sola && domanda.voci[0].danger; primary: danger; text: domanda.sola ? domanda.voci[0].testo : ""
                                      onClicked: win.rispondi(row.index, domanda.d.id, 0, domanda.voci[0].testo) }
                                Btn { visible: row.who === "scelta"; text: "Annulla"; onClicked: win.rispondi(row.index, domanda.d.id, -1, "Annulla")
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
                        width: Math.min(parent.width * (me ? 0.8 : 1), body.implicitWidth + 32)
                        height: body.implicitHeight + 22; radius: 16
                        color: me ? Theme.alpha(Theme.accent, 0.22) : row.who === "err" ? Theme.alpha(Theme.red, 0.14) : Qt.rgba(1, 1, 1, 0.05)
                        Text {
                            id: body
                            x: 16; y: 11; width: Math.min(list.width * (bubble.me ? 0.8 : 1) - 32, implicitWidth)
                            text: row.text === "" && row.who === "ai" ? "…" : row.text
                            textFormat: row.who === "ai" && row.dati !== "pc" ? Text.MarkdownText : Text.PlainText
                            wrapMode: Text.Wrap; color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); lineHeight: 1.15
                            onLinkActivated: l => Qt.openUrlExternally(l)
                        }
                        // copia la risposta
                        Txt {
                            visible: row.who === "ai" && !win.busy && row.text.length > 0; opacity: bh.hovered || copia.activeFocus ? 1 : 0      // invisibile non prenderebbe il Tab
                            anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8
                            text: "Copia"; size: 12; color: Theme.accent
                            Tocca { id: copia; nome: "Copia la risposta"; anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: api.copy(row.text) }
                        }
                        HoverHandler { id: bh }
                    }
                }
                // suggerimenti iniziali
                Flow {
                    visible: chat.count === 0
                    anchors.bottom: parent.bottom; width: parent.width; spacing: 8
                    Repeater {
                        model: api.chips
                        Pillola { required property var modelData; voce: modelData }
                    }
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
                        Chiudi { anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; lato: 24; Accessible.name: "Togli " + modelData; onClicked: api.togliAllegato(index) }
                    }
                }
            }

            // campo di testo
            Rectangle {
                Layout.fillWidth: true; implicitHeight: Math.max(48, field.implicitHeight + 24); radius: 16
                color: Qt.rgba(0, 0, 0, 0.25); border.width: field.activeFocus ? 2 : 0; border.color: Theme.accent
                TextEdit {
                    Destro {}
                    id: field
                    anchors.left: parent.left; anchors.right: mic.left; anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 20; anchors.rightMargin: 10
                    color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); wrapMode: TextEdit.Wrap
                    selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5)
                    Keys.onPressed: e => { if (e.matches(StandardKey.Paste) && api.incollaFile()) e.accepted = true }
                    Keys.onTabPressed: nextItemInFocusChain().forceActiveFocus()
                    Keys.onBacktabPressed: nextItemInFocusChain(false).forceActiveFocus()
                    Keys.onReturnPressed: e => { if (e.modifiers & Qt.ShiftModifier) e.accepted = false; else win.ask(text) }
                    Txt { visible: field.text === ""; size: 14; alpha: win.voiceMsg ? 0.75 : 0.6
                          text: win.voiceState === "ascolto" ? "Ti ascolto… parla pure" : win.voiceState === "trascrivo" ? "Scrivo quello che hai detto…"
                              : win.voiceMsg ? win.voiceMsg : win.image && win.ia ? "Chiedi di questa immagine…" : !win.ia ? "Scrivi un comando, per esempio «alza il volume»…" : "Scrivi una domanda o un comando…" }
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
                    Canvas {
                        id: micIcon
                        anchors.centerIn: parent; width: 18; height: 20
                        property color c: win.listening ? Theme.accent : Theme.text
                        onCChanged: requestPaint()
                        onPaint: {
                            const g = getContext("2d"); g.reset(); g.strokeStyle = c; g.fillStyle = c; g.lineWidth = 1.8; g.lineCap = "round"
                            g.beginPath(); g.roundedRect(5.5, 1, 7, 11, 3.5, 3.5); g.fill()
                            g.beginPath(); g.arc(9, 9, 6.5, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke()
                            g.beginPath(); g.moveTo(9, 15.5); g.lineTo(9, 19); g.stroke()
                        }
                        RotationAnimation on rotation { running: win.voiceState === "trascrivo"; from: -8; to: 8; duration: 400; loops: Animation.Infinite; easing.type: Easing.InOutSine
                            onStopped: micIcon.rotation = 0 }
                    }
                    Tocca { id: micMa; nome: "Parla"; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.toggleVoice() }
                }
                Rectangle {
                    id: send
                    anchors.right: parent.right; anchors.rightMargin: 7; anchors.verticalCenter: parent.verticalCenter
                    width: 36; height: 36; radius: 18; color: field.text.trim() && !win.busy ? Theme.accent : Qt.rgba(1, 1, 1, 0.1)
                    Txt { anchors.centerIn: parent; text: "↑"; size: 17; font.weight: Font.Bold; color: field.text.trim() && !win.busy ? Theme.crust : Theme.text }
                    Tocca { nome: "Invia"; enabled: field.text.trim() !== "" && !win.busy; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.ask(field.text) }
                }
            }
        }
        DropArea {
            id: drop
            anchors.fill: parent; keys: ["text/uri-list"]
            onDropped: d => { api.allega(d.urls); d.accept(Qt.CopyAction); field.forceActiveFocus() }
            Rectangle { anchors.fill: parent; anchors.margins: 8; radius: 24; visible: drop.containsDrag; color: Theme.alpha(Theme.crust, 0.92); border.width: 2; border.color: Theme.accent
                Rectangle { anchors.fill: parent; radius: 24; color: Theme.alpha(Theme.accent, 0.16) }
                Txt { anchors.centerIn: parent; text: "Lascia qui il file"; size: 16; font.weight: Font.DemiBold } }
        }
    }
}
