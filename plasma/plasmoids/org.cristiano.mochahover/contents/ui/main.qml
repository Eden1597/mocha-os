import QtQuick
import QtCore
import Qt5Compat.GraphicalEffects
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root
    // clic destro › Personalizza: prende il posto di «Configura…» di Plasma
    PlasmaCore.Action { id: mochaConfigura; text: "Personalizza…"; icon.name: "configure"; onTriggered: mochaApri.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Menu e Hover\" #" + Date.now()) }
    P5Support.DataSource { id: mochaApri; engine: "executable"; onNewData: (s) => disconnectSource(s) }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mochaConfigura) }

    // accento esatto di Mocha OS (scritto da accent.sh), riletto ogni secondo:
    // non dipende dalla cache dei colori di Plasma, che non sempre si aggiorna da sola
    property string mgAccent: ""
    // accento esatto di Mocha OS: letto direttamente dal file, senza lanciare processi
    Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            // prima l'accento "dal vivo" (musica), altrimenti quello degli sfondi
            const dir = StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.local/share/mochaglass-accent/"
            const rd = n => { const x = new XMLHttpRequest(); x.open("GET", dir + n, false); x.send(); return (x.responseText || "").trim() }
            let v = rd("live")
            if (!/^#[0-9a-fA-F]{6}$/.test(v)) v = rd("current")
            // Mocha OS: l'accento "respira" verso il caldo quando il PC lavora sodo (file "calore", da 0 a 1)
            const heat = Math.min(1, Math.max(0, parseFloat(rd("calore")) || 0))
            if (heat > 0.02 && /^#[0-9a-fA-F]{6}$/.test(v)) v = Qt.tint(v, Qt.rgba(0.953, 0.545, 0.659, heat * 0.55)).toString()
            if (/^#[0-9a-fA-F]{6}$/.test(v)) root.mgAccent = v
        }
    }
    readonly property color accent: mgAccent !== "" ? mgAccent : Kirigami.Theme.highlightColor
    readonly property color fg: Kirigami.Theme.textColor
    readonly property int rowH: sv("rowHeight", 0) > 0 ? sv("rowHeight", 58) : 58
    // ---- stile da Mocha Studio (chiave studioStyle, JSON); ripieghi = aspetto originale
    readonly property var ms: { try { return JSON.parse(Plasmoid.configuration.studioStyle || "{}") || {} } catch (e) { return {} } }
    function sv(k, d) { const x = ms[k]; return (x === undefined || x === null) ? d : x }
    readonly property int maxRows: 7
    property bool closing: false

    preferredRepresentation: compactRepresentation
    toolTipMainText: "Cerca"
    toolTipSubText: "Alt+Spazio"
    Plasmoid.icon: "search"

    // la scorciatoia globale "espande" il widget: lo intercettiamo e apriamo la finestra centrale
    onExpandedChanged: {
        if (root.expanded) {
            root.expanded = false
            toggle()
        }
    }

    // nel pannello occupa 1px ed è invisibile
    compactRepresentation: Item {
        Layout.minimumWidth: 1
        Layout.preferredWidth: 1
        Layout.maximumWidth: 1
    }
    fullRepresentation: Item {}

    Kicker.RunnerModel {
        id: runnerModel
        appletInterface: root
        mergeResults: true
        runners: ["mochaglass-modes", "mochaglass-extra", "krunner_services", "krunner_systemsettings", "krunner_sessions", "krunner_powerdevil",
                  "baloosearch", "calculator", "unitconverter", "locations", "krunner_recentdocuments",
                  "krunner_shell", "krunner_webshortcuts", "windows", "krunner_placesrunner"]
        query: field.text
    }
    readonly property var results: runnerModel.count > 0 ? runnerModel.modelForRow(0) : null

    P5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            root.place((data["stdout"] || "").trim())
        }
    }

    // «? domanda» + Invio: Mocha AI risponde qui dentro, come nella presentazione
    property string aiQ: ""
    property string aiAnswer: ""
    property bool aiBusy: false
    readonly property bool aiMode: field.text.trim().startsWith("?")
    P5Support.DataSource {
        id: aiRun
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            if (source.indexOf(root.aiTag) < 0) return            // risposta a una domanda vecchia
            root.aiAnswer = ((data["stdout"] || "").trim() || (data["stderr"] || "").trim() || "Nessuna risposta.")
                .replace(/^\[[^\]]+\]$/mg, "").trim()
            root.aiBusy = false
        }
    }
    property string aiTag: ""

    // dettatura (microfono o Ctrl+D): voce.py ascolta, tutto sul PC
    property string voiceState: ""     // "" | ascolto
    property string voiceHint: ""
    property string voiceTag: ""
    P5Support.DataSource {
        id: voiceRun
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            if (source.indexOf(root.voiceTag) < 0) return
            root.voiceState = ""
            const t = (data["stdout"] || "").trim()
            if (data["exit code"] === 2) { root.voiceHint = "Dettatura da attivare: vedi Impostazioni › Mocha AI"; hintTimer.restart(); return }
            if (!t) { root.voiceHint = "Non ho sentito niente"; hintTimer.restart(); return }
            if (/\?$/.test(t)) { field.text = "? " + t; root.askInline() }      // una domanda: risponde Mocha AI
            else field.text = t
            field.forceActiveFocus(); field.cursorPosition = field.text.length
        }
    }
    P5Support.DataSource { id: voiceStop; engine: "executable"; connectedSources: []
        onNewData: (source, data) => disconnectSource(source) }
    Timer { id: hintTimer; interval: 3500; onTriggered: root.voiceHint = "" }
    function toggleVoice() {
        if (voiceState !== "") { voiceStop.connectSource("python3 \"$HOME/.local/share/mochaglass-ai/voce.py\" ferma #" + Date.now()); return }
        voiceHint = ""; voiceState = "ascolto"; field.text = ""
        voiceTag = "#voce" + Date.now()
        voiceRun.connectSource("python3 \"$HOME/.local/share/mochaglass-ai/voce.py\" ascolta --testo " + voiceTag)
    }

    function askInline() {
        const q = field.text.trim().replace(/^\?\s*/, "")
        if (!q) return
        if (aiQ === q && !aiBusy && aiAnswer !== "") { root.launch(list.currentIndex); return }  // seconda volta: apre Mocha AI
        aiQ = q; aiAnswer = ""; aiBusy = true
        aiTag = "#mai" + Date.now()
        aiRun.connectSource("python3 \"$HOME/.local/share/mochaglass-ai/ai.py\" '" + q.replace(/'/g, "'\\''") + "' " + aiTag)
    }

    function toggle() {
        if (win.visible && !closing) { close(); return }
        // chiediamo a KWin qual è lo schermo attivo, poi apriamo lì
        exec.connectSource("gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.activeOutputName #" + Date.now())
    }
    function place(out) {
        const m = out.match(/'([^']+)'/)
        const name = m ? m[1] : ""
        let s = Qt.application.screens[0]
        for (let i = 0; i < Qt.application.screens.length; i++)
            if (Qt.application.screens[i].name === name) s = Qt.application.screens[i]
        field.text = ""
        list.currentIndex = 0
        closing = false
        root.scr = s
        root.center()
        // apertura e chiusura le anima l'effetto di KWin "mochahover" sulla finestra intera
        // (vetro, ombra e contenuto insieme): animare qui il solo contenuto dava gli scatti
        content.opacity = 1
        win.visible = true
        win.requestActivate()
        field.forceActiveFocus()
    }
    // centra sullo schermo scelto. Alla prima apertura la finestra non e' ancora disegnata e
    // win.width vale 0: si usa la larghezza del contenuto, e si ricentra appena e' nota
    property var scr: null
    function center() {
        if (!scr) return
        const w = win.width > 0 ? win.width : content.width + win.margins.left + win.margins.right
        win.x = scr.virtualX + Math.round((scr.width - w) / 2)
        win.y = scr.virtualY + Math.round(scr.height * 0.24)
    }
    function close() {
        if (!win.visible) return
        win.visible = false
        closing = false
    }
    // ---- percorso dei risultati che sono file o cartelle (file, documenti recenti, luoghi)
    function indirizzo(i) {
        if (!root.results || i < 0 || i >= root.results.count) return ""
        const riga = list.itemAtIndex(i)
        const t = riga ? riga.indirizzo : ""
        return t.startsWith("file://") ? t : ""
    }
    function percorso(i) {
        const t = indirizzo(i)
        return t ? decodeURIComponent(t.substring(7)) : ""
    }
    function q(t) { return "'" + t.replace(/'/g, "'\\''") + "'" }
    P5Support.DataSource { id: cmd; engine: "executable"; connectedSources: []
        onNewData: (source, data) => disconnectSource(source) }
    function mostraInCartella(i) {
        const u = indirizzo(i)
        if (!u) return false
        // la via standard del desktop (FileManager1): Dolphin apre la cartella che lo contiene e lo seleziona,
        // in primo piano. Lanciare dolphin direttamente da qui lo faceva aprire ridotto a icona.
        const dbus = "gdbus call --session --dest org.freedesktop.FileManager1 --object-path /org/freedesktop/FileManager1 "
                   + "--method org.freedesktop.FileManager1.ShowItems " + q("['" + u.replace(/'/g, "%27") + "']") + " ''"
        cmd.connectSource("sh -c " + q(dbus + " || setsid -f dolphin --new-window --select " + q(percorso(i))) + " #" + Date.now())
        root.close()
        return true
    }
    function copiaPercorso(i) {
        const p = percorso(i)
        if (!p) return
        cmd.connectSource("sh -c " + q("printf %s " + q(p) + " | wl-copy") + " #" + Date.now())
        root.close()
    }
    function launch(i) {
        if (!root.results || i < 0 || i >= root.results.count) return
        root.results.trigger(i, "", null)
        win.visible = false
        closing = false
    }

    PlasmaCore.Dialog {
        id: win
        // l'effetto di KWin "mochahover" riconosce la finestra da qui e ne legge stile e durata
        title: "Mocha Hover [" + root.sv("openFx", root.sv("bounce", true) ? "bounce" : "zoom") + " " + root.sv("anim", 260) + "]"
        location: PlasmaCore.Types.Floating
        type: PlasmaCore.Dialog.Normal
        flags: Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint
        hideOnWindowDeactivate: true
        visible: false
        onActiveChanged: if (!active && visible) root.close()
        onWidthChanged: if (visible) root.center()

        mainItem: Item {
            id: content
            width: root.sv("width", 680)
            height: col.implicitHeight

            ColumnLayout {
                id: col
                width: parent.width
                spacing: 0

                // ---- campo di ricerca grande
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.sv("fieldHeight", 64)
                    Layout.leftMargin: 18
                    Layout.rightMargin: 14
                    spacing: 14
                    Kirigami.Icon {
                        implicitWidth: 26; implicitHeight: 26
                        Layout.preferredWidth: 26; Layout.preferredHeight: 26
                        source: "search-symbolic"; isMask: true
                        color: field.text !== "" ? root.accent : root.fg
                        opacity: 0.9
                        Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                    }
                    QQC2.TextField {
                        id: field
                        Layout.fillWidth: true
                        background: null
                        color: root.fg
                        font.pointSize: root.sv("fontSize", 20)
                        font.weight: Font.Light
                        placeholderText: root.voiceState ? "Ti ascolto… parla pure" : root.voiceHint || "Cerca app, file, risposte…"
                        placeholderTextColor: Qt.alpha(root.fg, 0.45)
                        selectByMouse: true
                        onTextChanged: { list.currentIndex = 0; if (root.aiQ && text.trim().replace(/^\?\s*/, "") !== root.aiQ) { root.aiQ = ""; root.aiAnswer = "" } }
                        Keys.onEscapePressed: root.close()
                        Keys.onReturnPressed: e => {
                            if ((e.modifiers & Qt.ControlModifier) && root.mostraInCartella(list.currentIndex)) return
                            root.aiMode ? root.askInline() : root.launch(list.currentIndex)
                        }
                        Keys.onEnterPressed: root.aiMode ? root.askInline() : root.launch(list.currentIndex)
                        Keys.onDownPressed: list.incrementCurrentIndex()
                        Keys.onUpPressed: list.decrementCurrentIndex()
                        Keys.onTabPressed: list.incrementCurrentIndex()
                        Keys.onPressed: e => { if (e.key === Qt.Key_D && (e.modifiers & Qt.ControlModifier)) { root.toggleVoice(); e.accepted = true } }
                    }
                    PC3.BusyIndicator {
                        Layout.preferredWidth: 22; Layout.preferredHeight: 22
                        running: runnerModel.querying
                        opacity: running ? 0.8 : 0
                        Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                    }
                    Item {             // microfono: dettatura
                        Layout.preferredWidth: 34; Layout.preferredHeight: 34
                        Rectangle {
                            anchors.fill: parent; radius: 17
                            color: root.voiceState ? Qt.alpha(root.accent, 0.22) : micMa.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                            Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                        }
                        Rectangle {        // respiro mentre ascolta
                            anchors.centerIn: parent; width: 34; height: 34; radius: 17
                            color: "transparent"; border.width: 2; border.color: root.accent
                            visible: root.voiceState !== ""
                            SequentialAnimation on scale { running: root.voiceState !== ""; loops: Animation.Infinite
                                NumberAnimation { from: 1; to: 1.35; duration: 700; easing.type: Easing.OutSine }
                                NumberAnimation { from: 1.35; to: 1; duration: 700; easing.type: Easing.InSine } }
                            opacity: 1.6 - scale
                        }
                        Kirigami.Icon {
                            anchors.centerIn: parent; width: 20; height: 20
                            source: "audio-input-microphone-symbolic"; isMask: true
                            color: root.voiceState ? root.accent : root.fg; opacity: root.voiceState ? 1 : 0.7
                        }
                        MouseArea { id: micMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: root.toggleVoice() }
                        QQC2.ToolTip.visible: micMa.containsMouse && !root.voiceState
                        QQC2.ToolTip.text: "Detta (Ctrl+D)"
                        QQC2.ToolTip.delay: 600
                    }
                }

                // ---- risultati
                Item {
                    id: resultsBox
                    Layout.fillWidth: true
                    // altezza fissa durante la ricerca: se seguisse il numero di risultati
                    // (che si azzera e risale a ogni tasto) la finestra verrebbe ridimensionata
                    // di continuo e tremerebbe
                    Layout.preferredHeight: field.text === "" ? 0 : root.maxRows * root.rowH + 22
                    clip: true

                    Rectangle {
                        anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: 18; rightMargin: 18 }
                        height: 1
                        color: Qt.rgba(1, 1, 1, 0.08)
                    }
                    ListView {
                        id: list
                        anchors.fill: parent
                        anchors.margins: 10
                        anchors.topMargin: 12
                        model: root.results
                        clip: true
                        currentIndex: 0
                        boundsBehavior: Flickable.StopAtBounds
                        highlightMoveDuration: 140
                        highlightResizeDuration: 0
                        // risultati nuovi: entrano scalati di poco, uno dopo l'altro
                        populate: Transition { id: pop
                            SequentialAnimation {
                                PropertyAction { property: "opacity"; value: 0 }
                                PauseAnimation { duration: Math.min(pop.ViewTransition.index, 8) * 22 }
                                ParallelAnimation {
                                    NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
                                    NumberAnimation { property: "y"; from: pop.ViewTransition.destination.y + 8; to: pop.ViewTransition.destination.y; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } } } }
                        displaced: Transition { NumberAnimation { properties: "y"; duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                        QQC2.ScrollBar.vertical: PC3.ScrollBar {}
                        highlight: Rectangle {
                            readonly property string st: root.sv("selStyle", "fill")
                            radius: root.sv("radius", 16)
                            color: st === "fill" ? Qt.alpha(root.accent, root.sv("selAlpha", 0.24))
                                 : st === "glow" ? Qt.alpha(root.accent, 0.16) : st === "bar" ? Qt.rgba(1, 1, 1, 0.06) : "transparent"
                            border.width: st === "bar" ? 0 : st === "fill" ? 1 : 2
                            border.color: st === "fill" ? Qt.alpha(root.accent, 0.5) : root.accent
                            RectangularGlow {
                                z: -1; anchors.fill: parent; visible: parent.st === "glow"
                                glowRadius: 9; spread: 0.15; cornerRadius: parent.radius + glowRadius; color: Qt.alpha(root.accent, 0.5)
                            }
                            Rectangle {
                                visible: parent.st === "bar"
                                width: 4; radius: 2; color: root.accent
                                anchors.left: parent.left; anchors.leftMargin: 4
                                anchors.verticalCenter: parent.verticalCenter; height: parent.height * 0.6
                            }
                        }
                        delegate: Item {
                            id: row
                            width: list.width
                            height: root.rowH
                            readonly property bool current: ListView.isCurrentItem
                            readonly property string indirizzo: model.url ? model.url.toString() : ""
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 12
                                anchors.rightMargin: 14
                                spacing: 14
                                Kirigami.Icon {
                                    Layout.preferredWidth: root.sv("iconSize", 36); Layout.preferredHeight: root.sv("iconSize", 36)
                                    source: model.decoration
                                    scale: row.current ? 1.06 : 1
                                    Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    PC3.Label {
                                        Layout.fillWidth: true
                                        text: model.display
                                        elide: Text.ElideRight
                                        color: root.fg
                                        font.pointSize: Kirigami.Theme.defaultFont.pointSize + 2
                                        font.weight: row.current ? Font.DemiBold : Font.Normal
                                    }
                                    PC3.Label {
                                        Layout.fillWidth: true
                                        text: model.description || ""
                                        visible: text !== ""
                                        elide: Text.ElideRight
                                        color: root.fg
                                        opacity: 0.6
                                    }
                                }
                                PC3.Label {
                                    visible: row.current
                                    text: "↵"
                                    color: root.accent
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize + 3
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton | Qt.RightButton
                                onEntered: list.currentIndex = index
                                onClicked: mouse => {
                                    if (mouse.button !== Qt.RightButton) { root.launch(index); return }
                                    list.currentIndex = index
                                    menuRisultato.riga = index
                                    menuRisultato.haPercorso = root.percorso(index) !== ""
                                    menuRisultato.popup()
                                }
                            }
                        }
                        // menu col tasto destro su un risultato
                        QQC2.Menu {
                            id: menuRisultato
                            property int riga: -1
                            property bool haPercorso: false
                            padding: 6
                            background: Rectangle {
                                implicitWidth: 250
                                radius: 14
                                color: Qt.rgba(0.07, 0.07, 0.11, 0.97)
                                border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.10)
                            }
                            delegate: QQC2.MenuItem {
                                id: voce
                                implicitHeight: visible ? 38 : 0
                                contentItem: RowLayout {
                                    spacing: 10
                                    Kirigami.Icon { Layout.preferredWidth: 18; Layout.preferredHeight: 18; source: voce.icon.name; color: root.fg; isMask: true }
                                    PC3.Label { Layout.fillWidth: true; text: voce.text; color: root.fg }
                                    PC3.Label { text: voce.action ? (voce.action.tasti || "") : ""; color: root.fg; opacity: 0.45 }
                                }
                                background: Rectangle {
                                    radius: 9
                                    color: voce.highlighted ? Qt.alpha(root.accent, 0.24) : "transparent"
                                }
                            }
                            QQC2.Action { text: "Apri"; icon.name: "document-open-symbolic"; property string tasti: "Invio"
                                onTriggered: root.launch(menuRisultato.riga) }
                            QQC2.Action { text: "Mostra nella cartella"; icon.name: "folder-open-symbolic"; property string tasti: "Ctrl+Invio"
                                enabled: menuRisultato.haPercorso; onTriggered: root.mostraInCartella(menuRisultato.riga) }
                            QQC2.Action { text: "Copia percorso"; icon.name: "edit-copy-symbolic"; property string tasti: ""
                                enabled: menuRisultato.haPercorso; onTriggered: root.copiaPercorso(menuRisultato.riga) }
                        }
                        // risposta di Mocha AI al posto dei risultati
                        Rectangle {
                            id: aiCard
                            z: 5
                            anchors.fill: parent
                            visible: root.aiQ !== ""
                            radius: root.sv("radius", 16)
                            color: Qt.alpha(root.accent, 0.12)
                            border.width: 1; border.color: Qt.alpha(root.accent, 0.3)
                            opacity: visible ? 1 : 0
                            Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                            PC3.Label {
                                id: aiHead
                                x: 18; y: 14
                                text: "✦  Mocha AI"
                                color: root.accent
                                font.weight: Font.Bold
                                font.pointSize: Kirigami.Theme.defaultFont.pointSize + 1
                            }
                            Flickable {
                                anchors { left: parent.left; right: parent.right; top: aiHead.bottom; bottom: aiFoot.top; margins: 18; topMargin: 10 }
                                contentHeight: aiText.implicitHeight
                                clip: true
                                boundsBehavior: Flickable.StopAtBounds
                                PC3.Label {
                                    id: aiText
                                    width: parent.width
                                    wrapMode: Text.WordWrap
                                    text: root.aiBusy ? "Sto pensando…" : root.aiAnswer
                                    opacity: root.aiBusy ? 0.6 : 1
                                    color: root.fg
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize + 3
                                    lineHeight: 1.12
                                }
                            }
                            PC3.Label {
                                id: aiFoot
                                anchors { left: parent.left; bottom: parent.bottom; leftMargin: 18; bottomMargin: 10 }
                                text: root.aiBusy ? "" : "Invio: continua la conversazione in Mocha AI"
                                opacity: 0.5
                                color: root.fg
                            }
                        }
                        PC3.Label {
                            anchors.centerIn: parent
                            visible: field.text !== "" && list.count === 0 && !runnerModel.querying
                            text: "Nessun risultato per «" + field.text + "»"
                            opacity: 0.6
                            color: root.fg
                        }
                    }
                }
            }
        }
    }
}
