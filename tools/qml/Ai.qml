import QtQuick
import QtQuick.Layouts
import Mocha

// Mocha AI: una lastra di vetro con la conversazione; scrivi in basso, Invio per mandare, Esc per chiudere.
Window {
    id: win
    width: 784; height: 624
    visible: true
    color: "transparent"
    title: "Mocha AI"
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property var st: api.status
    readonly property bool ready: st.sdk && st.key
    property bool busy: false
    property string image: api.image
    ListModel { id: chat }       // {who: "me"|"ai"|"tool", text, ok}
    Shortcut { sequence: "Escape"; onActivated: win.listening ? api.stopDictation() : Qt.quit() }
    Shortcut { sequence: "Ctrl+D"; onActivated: win.toggleVoice() }
    // dettatura vocale
    property string voiceState: ""      // "" | ascolto | trascrivo
    property real voiceLevel: 0
    property string voiceMsg: ""
    readonly property bool listening: voiceState !== ""
    function toggleVoice() {
        if (!ready || busy) return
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
        if (!t || busy || !ready) return
        chat.append({ who: "me", text: label || t, ok: true })
        chat.append({ who: "ai", text: "", ok: true })
        busy = true; image = ""; field.text = ""
        api.send(t)
        list.positionViewAtEnd()
    }
    Connections {
        target: api
        function onDelta(t) {
            const i = chat.count - 1
            if (i >= 0 && chat.get(i).who === "ai") chat.setProperty(i, "text", chat.get(i).text + t)
            else chat.append({ who: "ai", text: t, ok: true })
            list.positionViewAtEnd()
        }
        function onTool(name, ok, out) {
            // l'azione compare prima della risposta finale
            const i = chat.count - 1
            const empty = i >= 0 && chat.get(i).who === "ai" && chat.get(i).text === ""
            if (empty) chat.remove(i)
            chat.append({ who: "tool", text: name, ok: ok })
            chat.append({ who: "ai", text: "", ok: true })
            list.positionViewAtEnd()
        }
        function onDone(err) {
            win.busy = false
            const i = chat.count - 1
            if (err) { if (i >= 0 && chat.get(i).who === "ai" && chat.get(i).text === "") chat.remove(i); chat.append({ who: "err", text: err, ok: false }) }
            else { if (i >= 0 && chat.get(i).who === "ai" && chat.get(i).text.trim() === "") chat.remove(i); api.sound("mocha-ai-done") }
            field.forceActiveFocus()
        }
    }
    Component.onCompleted: { field.forceActiveFocus(); if (api.first && ready) Qt.callLater(() => ask(api.first, api.firstLabel)) }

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
                    Txt { anchors.centerIn: parent; text: "✦"; size: 20; color: Theme.crust; font.weight: Font.Bold
                          SequentialAnimation on opacity { running: win.busy; loops: Animation.Infinite
                              NumberAnimation { to: 0.35; duration: Theme.ms(500) } NumberAnimation { to: 1; duration: Theme.ms(500) } } }
                }
                ColumnLayout { spacing: 0
                    Txt { text: win.image ? "Mocha Lens" : "Mocha AI"; size: 16; font.weight: Font.DemiBold }
                    Txt { text: win.busy ? "Sto lavorando…" : win.image ? "Cosa vuoi sapere di questa parte dello schermo?" : "Chiedi qualcosa o dai un comando al PC"; size: 12; alpha: 0.6 } }
                Item { Layout.fillWidth: true }
                Chiudi { onClicked: Qt.quit() }
            }

            // non configurato
            Rectangle {
                visible: !win.ready
                Layout.fillWidth: true; Layout.fillHeight: true; radius: 20; color: Qt.rgba(1, 1, 1, 0.04)
                ColumnLayout {
                    anchors.centerIn: parent; width: parent.width - 80; spacing: 12
                    Txt { Layout.alignment: Qt.AlignHCenter; text: "Mocha AI non è ancora pronta"; size: 20; font.weight: Font.DemiBold }
                    Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.65
                          text: !win.st.sdk ? "Manca un componente (la libreria di Claude). Si installa dalle Impostazioni, alla voce Mocha AI."
                                            : "Serve la chiave di " + (win.st.provider || "Claude") + ": incollala nelle Impostazioni, alla voce Mocha AI. Resta solo su questo PC." }
                    Btn { Layout.alignment: Qt.AlignHCenter; text: "Apri Impostazioni › Mocha AI"; icon: "preferences-system"; onClicked: { api.settings(); Qt.quit() } }
                }
            }

            // conversazione
            ListView {
                id: list
                visible: win.ready
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 10; boundsBehavior: Flickable.StopAtBounds
                model: chat
                header: Item {
                    width: list.width; height: win.image ? shot.height + 12 : 0; visible: !!win.image
                    Image { id: shot; source: win.image ? "file://" + win.image : ""; fillMode: Image.PreserveAspectFit
                            width: Math.min(list.width, sourceSize.width); height: Math.min(220, sourceSize.height * width / Math.max(1, sourceSize.width))
                            anchors.horizontalCenter: parent.horizontalCenter }
                }
                delegate: Item {
                    id: row
                    required property string who
                    required property string text
                    required property bool ok
                    width: ListView.view.width
                    height: who === "tool" ? 30 : bubble.height
                    // azione eseguita
                    Rectangle {
                        visible: row.who === "tool"
                        height: 28; width: tl.implicitWidth + 40; radius: 14
                        color: row.ok ? Theme.alpha(Theme.accent, 0.16) : Theme.alpha(Theme.red, 0.18)
                        Txt { id: tl; anchors.centerIn: parent; text: (row.ok ? "✓  " : "!  ") + row.text; size: 12; font.weight: Font.DemiBold
                              color: row.ok ? Qt.lighter(Theme.accent, 1.2) : Theme.red }
                    }
                    Rectangle {
                        id: bubble
                        visible: row.who !== "tool"
                        readonly property bool me: row.who === "me"
                        anchors.right: me ? parent.right : undefined
                        width: Math.min(parent.width * (me ? 0.8 : 1), body.implicitWidth + 32)
                        height: body.implicitHeight + 22; radius: 16
                        color: me ? Theme.alpha(Theme.accent, 0.22) : row.who === "err" ? Theme.alpha(Theme.red, 0.14) : Qt.rgba(1, 1, 1, 0.05)
                        Text {
                            id: body
                            x: 16; y: 11; width: Math.min(list.width * (bubble.me ? 0.8 : 1) - 32, implicitWidth)
                            text: row.text === "" && row.who === "ai" ? "…" : row.text
                            textFormat: row.who === "ai" ? Text.MarkdownText : Text.PlainText
                            wrapMode: Text.Wrap; color: Theme.text; font.family: "Inter"; font.pixelSize: 14; lineHeight: 1.15
                            onLinkActivated: l => Qt.openUrlExternally(l)
                        }
                        // copia la risposta
                        Txt {
                            visible: row.who === "ai" && !win.busy && row.text.length > 0 && bh.hovered
                            anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8
                            text: "Copia"; size: 12; color: Theme.accent
                            MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: api.copy(row.text) }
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
                        Rectangle {
                            required property var modelData
                            width: ct.implicitWidth + 28; height: 34; radius: 17
                            color: cm.containsMouse ? Theme.alpha(Theme.accent, 0.25) : Qt.rgba(1, 1, 1, 0.07)
                            Txt { id: ct; anchors.centerIn: parent; text: modelData[0]; size: 13 }
                            MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: modelData[1].endsWith(" ") ? (field.text = modelData[1], field.cursorPosition = field.text.length, field.forceActiveFocus())
                                                                      : win.ask(modelData[1]) }
                        }
                    }
                }
            }

            // campo di testo
            Rectangle {
                Layout.fillWidth: true; implicitHeight: Math.max(48, field.implicitHeight + 24); radius: 16
                color: Qt.rgba(0, 0, 0, 0.25); border.width: field.activeFocus ? 2 : 0; border.color: Theme.accent
                opacity: win.ready ? 1 : 0.4
                TextEdit {
                    Destro {}
                    id: field
                    anchors.left: parent.left; anchors.right: mic.left; anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 20; anchors.rightMargin: 10
                    color: Theme.text; font.family: "Inter"; font.pixelSize: 14; wrapMode: TextEdit.Wrap
                    enabled: win.ready; selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5)
                    Keys.onReturnPressed: e => { if (e.modifiers & Qt.ShiftModifier) e.accepted = false; else win.ask(text) }
                    Txt { visible: field.text === ""; size: 14; alpha: win.voiceMsg ? 0.75 : 0.6
                          text: win.voiceState === "ascolto" ? "Ti ascolto… parla pure" : win.voiceState === "trascrivo" ? "Scrivo quello che hai detto…"
                              : win.voiceMsg ? win.voiceMsg : win.image ? "Chiedi di questa immagine…" : "Scrivi una domanda o un comando…" }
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
                    MouseArea { id: micMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.toggleVoice() }
                }
                Rectangle {
                    id: send
                    anchors.right: parent.right; anchors.rightMargin: 7; anchors.verticalCenter: parent.verticalCenter
                    width: 36; height: 36; radius: 18; color: field.text.trim() && !win.busy ? Theme.accent : Qt.rgba(1, 1, 1, 0.1)
                    Txt { anchors.centerIn: parent; text: "↑"; size: 17; font.weight: Font.Bold; color: field.text.trim() && !win.busy ? Theme.crust : Theme.text }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.ask(field.text) }
                }
            }
        }
    }
}
