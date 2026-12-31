import QtQuick
import QtCore
import Qt5Compat.GraphicalEffects
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.layershell as LayerShell
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.private.kicker as Kicker
import "Lingua.js" as Lingua

PlasmoidItem {
    id: root
    // clic destro › Personalizza: prende il posto di «Configura…» di Plasma
    PlasmaCore.Action { id: mochaConfigura; text: Lingua.t("Personalizza…"); icon.name: "configure"; onTriggered: mochaApri.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Menu e Hover\" #" + Date.now()) }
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
    // il colore del testo a finestra attiva, sempre: Kirigami.Theme seguirebbe la finestra che ospita il widget e, con
    // quella non attiva, i testi uscivano spenti
    SystemPalette { id: tavolozza; colorGroup: SystemPalette.Active }
    readonly property color fg: tavolozza.windowText
    // ---- colonna dei filtri: sta a sinistra, con la lente in cima; i filtri si vedono quando c'è un elenco
    readonly property int colonna: 64
    property string filtro: "tutto"
    readonly property var filtri: [{ id: "tutto", nome: Lingua.t("Tutto (Ctrl+1)"), icona: "view-grid-symbolic" }, { id: "app", nome: Lingua.t("App (Ctrl+2)"), icona: "view-app-grid-symbolic" },
                                   { id: "file", nome: Lingua.t("File (Ctrl+3)"), icona: "folder-symbolic" }, { id: "impostazioni", nome: Lingua.t("Impostazioni (Ctrl+4)"), icona: "configure" }]
    // righe tutte alte uguali: con la prima più alta, quando i risultati si riordinavano ListView lasciava righe vecchie sovrapposte
    readonly property int piedeH: 30
    function alta(n) { return n ? n * rowH + 10 + piedeH : 0 }
    onFiltroChanged: { list.mossa = false; list.currentIndex = 0; if (field.text !== "") rifai.restart() }
    readonly property int rowH: sv("rowHeight", 0) > 0 ? sv("rowHeight", 62) : sv("iconSize", 38) + 24
    readonly property string caratteri: Qt.fontFamilies().indexOf("Inter Display") >= 0 ? "Inter Display" : Kirigami.Theme.defaultFont.family
    // ---- stile da Mocha Studio (chiave studioStyle, JSON); ripieghi = aspetto originale
    readonly property var ms: { try { return JSON.parse(Plasmoid.configuration.studioStyle || "{}") || {} } catch (e) { return {} } }
    function sv(k, d) { const x = ms[k]; return (x === undefined || x === null) ? d : x }
    // quante righe stanno sullo schermo scelto (la finestra parte a 0.24 dell'altezza)
    readonly property int maxRows: Math.max(3, Math.min(6, Math.floor(((scr ? scr.height : 1080) * 0.7 - sv("fieldHeight", 64) - 66) / rowH)))
    // la finestra è alta quanto i risultati. Non segue ogni tasto (il numero si azzera e risale: tremerebbe):
    // si allarga appena servono righe, si accorcia solo quando la ricerca si è fermata
    property int righe: 0
    readonly property int servono: field.text === "" ? 0 : aiQ !== "" ? maxRows : Math.max(3, Math.min(maxRows, trovati))
    readonly property int trovati: results ? results.count : 0
    onServonoChanged: servono === 0 ? (cala.stop(), cresci.stop(), righe = 0)
                    : servono > righe && (trovati > 0 || aiQ !== "") ? (cala.stop(), cresci.running || cresci.start()) : cala.restart()
    Timer { id: cresci; interval: 20; onTriggered: root.righe = root.servono }
    Timer { id: cala; interval: 260; onTriggered: runnerModel.querying ? restart() : root.righe = root.servono }
    // la rotellina solo se la ricerca dura: comparendo a ogni tasto teneva la finestra in movimento
    property bool lenta: false
    Timer { interval: 200; running: runnerModel.querying; onRunningChanged: if (running) root.lenta = false; onTriggered: root.lenta = true }
    property double menuChiuso: 0
    property bool closing: false

    preferredRepresentation: compactRepresentation
    toolTipMainText: Lingua.t("Cerca")
    toolTipSubText: Lingua.t("Alt+Spazio")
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

    // la primissima ricerca si perdeva: KRunner non aspetta i servizi di Mocha OS se sono ancora spenti. Alla prima apertura si
    // accendono, e la ricerca parte appena hanno risposto (al più dopo un secondo e mezzo)
    property bool cercaPronta: false
    P5Support.DataSource { id: sveglia; engine: "executable"; onNewData: s => { disconnectSource(s); root.cercaPronta = true } }
    Timer { id: svegliaMax; interval: 1500; onTriggered: root.cercaPronta = true }
    function svegliaServizi() {
        if (cercaPronta || svegliaMax.running) return
        svegliaMax.start()
        sveglia.connectSource("for s in extra modes; do gdbus call --session --timeout 2 --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus --method org.freedesktop.DBus.StartServiceByName org.cristiano.mochaglass.$s 0 & done; wait")
    }
    Kicker.RunnerModel {
        id: runnerModel
        appletInterface: root
        mergeResults: true
        runners: root.filtro === "app" ? ["krunner_services", "windows"]
               : root.filtro === "file" ? ["baloosearch", "krunner_recentdocuments", "locations", "krunner_placesrunner"]
               : root.filtro === "impostazioni" ? ["krunner_systemsettings", "mochaglass-modes", "mochaglass-extra", "krunner_powerdevil"]
               : ["mochaglass-modes", "mochaglass-extra", "krunner_services", "krunner_sessions", "krunner_powerdevil",
                  "baloosearch", "calculator", "unitconverter", "locations", "krunner_recentdocuments",
                  "krunner_shell", "krunner_webshortcuts", "windows", "krunner_placesrunner"]
        query: root.cercaPronta && !rifai.running ? field.text : ""
    }
    // cambiato filtro KRunner non rifà la ricerca da solo: la domanda si svuota un istante e torna
    Timer { id: rifai; interval: 40 }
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
            root.aiAnswer = ((data["stdout"] || "").trim() || (data["stderr"] || "").trim() || Lingua.t("Nessuna risposta."))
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
            if (data["exit code"] === 2) { root.voiceHint = Lingua.t("Dettatura da attivare: vedi Impostazioni › Mocha AI"); hintTimer.restart(); return }
            if (!t) { root.voiceHint = Lingua.t("Non ho sentito niente"); hintTimer.restart(); return }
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
        svegliaServizi()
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
        filtro = "tutto"
        list.currentIndex = 0
        closing = false
        win.apri(s)
        field.forceActiveFocus()
    }
    property var scr: null
    property var mouseEra: null        // dov'era il mouse sull'elenco (azzerato a ogni apertura)
    function close() {
        if (!win.visible || closing) return
        closing = true
        win.chiudi()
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
        if (closing) return
        i = Math.max(0, i)                // Invio prima che l'elenco si veda: vale il primo risultato
        if (!root.results || i >= root.results.count) return
        const p = percorso(i)
        // i file di Windows vanno a «Programmi Windows», come da Dolphin: KDE da qui li rifiuta. La conferma la chiede lui
        if (/\.(exe|msi|lnk)$/i.test(p))
            cmd.connectSource("sh -c " + q("setsid -f python3 \"$HOME/.local/share/mochaglass-windows/win.py\" run " + q(p) + " >/dev/null 2>&1") + " #" + Date.now())
        else root.results.trigger(i, "", null)
        close()
    }

    // Stessa forma del menu e dell'isola: fondo quasi pieno, angoli da 26, bordo d'accento leggero. La finestra è
    // trasparente e grande da subito quanto il massimo dei risultati: dentro si muove solo la forma. Così KWin non deve
    // ingrandire, stirare o sfocare niente mentre si apre: la sfocatura arrivava di colpo alla fine e si vedeva un lampo.
    Window {
        id: win
        title: "Mocha Hover"
        color: "transparent"
        flags: Qt.FramelessWindowHint
        visible: false
        readonly property int bordo: 20
        readonly property real piena: root.sv("width", 680) + root.colonna
        width: piena + 2 * bordo
        height: root.sv("fieldHeight", 64) + root.alta(root.maxRows) + 2 * bordo
        LayerShell.Window.scope: "mochaglass-popup"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop        // solo in alto: al centro ci pensa KWin
        LayerShell.Window.margins.top: root.scr ? Math.round(root.scr.height * 0.24) - bordo : 0
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: root.closing ? LayerShell.Window.KeyboardInteractivityNone : LayerShell.Window.KeyboardInteractivityOnDemand   // mentre si chiude, i tasti vanno già alla finestra di prima
        LayerShell.Window.activateOnShow: true

        readonly property string fx: root.sv("openFx", root.sv("bounce", true) ? "bounce" : "zoom")
        readonly property real tempo: fx === "none" ? 0 : root.sv("anim", 260) * Kirigami.Units.longDuration / 250
        property bool parte: false
        function apri(s) {
            sparisce.stop(); compare.stop()
            parte = true
            forma.chiusa = 0
            root.scr = s; root.mouseEra = null
            screen = s; x = s.virtualX; y = s.virtualY
            if (!visible || tempo === 0) {          // richiamata mentre si chiude: riparte da dov'è, senza sparire
                forma.width = fx === "bounce" ? piena * 0.6 : piena
                forma.scale = fx === "zoom" ? 0.96 : 1
                forma.dy = fx === "slide" ? -16 : 0
                forma.opacity = tempo > 0 ? 0 : 1
                content.opacity = tempo > 0 ? 0 : 1
            }
            visible = true
            requestActivate()
            partenza.restart()
        }
        // l'animazione parte dal primo fotogramma arrivato davvero: preparare la finestra se ne mangiava l'inizio
        function via() { if (parte) { parte = false; partenza.stop(); compare.restart() } }
        onFrameSwapped: if (parte) via()
        Timer { id: partenza; interval: 150; onTriggered: win.via() }
        function chiudi() { parte = false; partenza.stop(); compare.stop(); sparisce.restart() }
        ParallelAnimation {
            id: compare
            NumberAnimation { target: forma; property: "opacity"; to: 1; duration: win.tempo * 0.4; easing.type: Easing.OutCubic }
            NumberAnimation { target: forma; property: "width"; to: win.piena; duration: win.tempo * 1.6; easing.type: Easing.OutQuint }
            NumberAnimation { target: forma; property: "scale"; to: 1; duration: win.tempo; easing.type: Easing.OutCubic }
            NumberAnimation { target: forma; property: "dy"; to: 0; duration: win.tempo; easing.type: Easing.OutCubic }
            SequentialAnimation {
                PauseAnimation { duration: win.tempo * 0.3 }
                NumberAnimation { target: content; property: "opacity"; to: 1; duration: win.tempo * 0.7; easing.type: Easing.OutCubic }
            }
        }
        // la chiusura è l'apertura al contrario: via il contenuto, la forma torna barra e si stringe, e solo alla fine svanisce.
        // Se svanisse da subito, il movimento non si vedrebbe
        SequentialAnimation {
            id: sparisce
            ParallelAnimation {
                NumberAnimation { target: content; property: "opacity"; to: 0; duration: win.tempo * 0.45; easing.type: Easing.OutCubic }
                NumberAnimation { target: forma; property: "chiusa"; to: win.fx === "bounce" ? 1 : 0; duration: win.tempo * 0.9; easing.type: Easing.InOutCubic }
                NumberAnimation { target: forma; property: "width"; to: win.fx === "bounce" ? win.piena * 0.6 : win.piena; duration: win.tempo * 1.1; easing.type: Easing.InOutCubic }
                NumberAnimation { target: forma; property: "scale"; to: win.fx === "zoom" ? 0.96 : 1; duration: win.tempo * 0.8; easing.type: Easing.InOutCubic }
                NumberAnimation { target: forma; property: "dy"; to: win.fx === "slide" ? -16 : 0; duration: win.tempo * 0.8; easing.type: Easing.InOutCubic }
                SequentialAnimation {
                    PauseAnimation { duration: win.tempo * (win.fx === "bounce" ? 0.65 : 0.2) }
                    NumberAnimation { target: forma; property: "opacity"; to: 0; duration: win.tempo * (win.fx === "bounce" ? 0.45 : 0.6); easing.type: Easing.InOutCubic }
                }
            }
            ScriptAction { script: { win.visible = false; root.closing = false } }
        }
        onActiveChanged: if (!active && visible) root.close()
        // comunque si chiuda (Esc, Invio, un clic fuori), il menu del tasto destro non resta aperto per la volta dopo
        onVisibleChanged: if (!visible) menuRisultato.close()

        MouseArea { anchors.fill: parent; onPressed: root.close() }     // la parte trasparente vale come «fuori»

        Rectangle {
            id: forma
            property real dy: 0
            property real chiusa: 0        // 1 = tornata alta quanto il solo campo di ricerca
            x: (win.width - width) / 2
            y: win.bordo + dy
            height: content.height + (root.sv("fieldHeight", 64) - content.height) * chiusa
            radius: Math.min(26, height / 2)
            color: Qt.rgba(0.024, 0.024, 0.039, 0.97)
            border.width: 1; border.color: Qt.alpha(root.accent, 0.35)
            clip: true
            Behavior on height { enabled: win.visible && !root.closing && !win.parte; NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }

        Item {
            id: content
            x: (parent.width - width) / 2
            width: win.piena
            height: root.sv("fieldHeight", 64) + (root.righe ? root.alta(root.righe) : 0)

            Item {
                width: root.colonna; height: parent.height; clip: true
                Kirigami.Icon { x: 20; y: (root.sv("fieldHeight", 64) - height) / 2; width: 24; height: 24; source: "search"; isMask: true; color: root.accent }
                Colonnina {
                    y: root.sv("fieldHeight", 64) - 12; width: parent.width; height: Math.max(0, parent.height - y)
                    visible: root.righe > 0; accent: root.accent; fg: root.fg; scelta: root.filtro; voci: root.filtri
                    onPremuta: id => { root.filtro = id; field.forceActiveFocus() }
                }
            }
            ColumnLayout {
                id: col
                x: root.colonna
                width: parent.width - x
                spacing: 0

                // ---- campo di ricerca grande
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.sv("fieldHeight", 64)
                    Layout.leftMargin: 4
                    Layout.rightMargin: 18
                    spacing: 14
                    QQC2.TextField {
                        id: field
                        enabled: !root.closing
                        Layout.fillWidth: true
                        background: null
                        color: root.fg
                        font.family: root.caratteri
                        font.pointSize: root.sv("fontSize", 20)
                        font.weight: text === "" ? Font.Normal : Font.DemiBold
                        placeholderText: root.voiceState ? Lingua.t("Ti ascolto… parla pure") : root.voiceHint || Lingua.t("Cerca app, file, risposte…")
                        placeholderTextColor: Qt.alpha(root.fg, 0.45)
                        selectByMouse: true
                        onTextChanged: { list.mossa = false; list.currentIndex = 0; if (root.aiQ && text.trim().replace(/^\?\s*/, "") !== root.aiQ) { root.aiQ = ""; root.aiAnswer = "" } }
                        Keys.onEscapePressed: root.close()
                        Keys.onReturnPressed: e => {
                            if ((e.modifiers & Qt.ControlModifier) && root.mostraInCartella(list.currentIndex)) return
                            root.aiMode ? root.askInline() : root.launch(list.currentIndex)
                        }
                        Keys.onEnterPressed: root.aiMode ? root.askInline() : root.launch(list.currentIndex)
                        Keys.onDownPressed: { list.mossa = true; list.incrementCurrentIndex() }
                        Keys.onUpPressed: { list.mossa = true; list.decrementCurrentIndex() }
                        Keys.onTabPressed: { list.mossa = true; list.incrementCurrentIndex() }
                        Keys.onPressed: e => { if (!(e.modifiers & Qt.ControlModifier)) return
                                                 if (e.key === Qt.Key_D) { root.toggleVoice(); e.accepted = true }
                                                 else if (e.key >= Qt.Key_1 && e.key <= Qt.Key_4) { root.filtro = root.filtri[e.key - Qt.Key_1].id; e.accepted = true } }
                    }
                    PC3.BusyIndicator {
                        Layout.preferredWidth: 22; Layout.preferredHeight: 22
                        running: root.lenta && runnerModel.querying
                        opacity: running ? 0.6 : 0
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
                            color: root.voiceState ? root.accent : root.fg; opacity: root.voiceState ? 1 : micMa.containsMouse ? 0.8 : 0.45
                        }
                        MouseArea { id: micMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: root.toggleVoice() }
                        QQC2.ToolTip.visible: micMa.containsMouse && !root.voiceState
                        QQC2.ToolTip.text: Lingua.t("Detta (Ctrl+D)")
                        QQC2.ToolTip.delay: 600
                    }
                }

                // ---- risultati
                Item {
                    id: resultsBox
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.righe ? root.alta(root.righe) : 0
                    clip: true

                    PC3.Label {
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 22; rightMargin: 22; bottomMargin: 10 }
                        visible: root.righe > 0 && root.aiQ === ""; elide: Text.ElideRight; color: root.fg; opacity: 0.6; font.pixelSize: 12
                        text: (list.currentItem && /^file:/.test(list.currentItem.indirizzo) && !list.currentItem.indirizzo.endsWith(".desktop") ? Lingua.t("Frecce per scegliere, Invio per aprire, Ctrl+Invio per la cartella") : Lingua.t("Frecce per scegliere, Invio per aprire"))
                    }
                    ListView {
                        id: list
                        anchors.fill: parent
                        anchors.leftMargin: 10; anchors.rightMargin: 10; anchors.bottomMargin: 10 + root.piedeH
                        model: root.righe > 0 ? root.results : null      // l'elenco entra a finestra già aperta
                        clip: true
                        currentIndex: 0
                        // si parte da chi si chiama come hai scritto («wifi» è Wi-Fi, non la calcolatrice «scientifica»), poi decidono le frecce: come nel menu
                        property bool mossa: false
                        function piana(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[^a-z0-9]/g, "") }
                        function migliore() {
                            const q = piana(field.text), m = root.results
                            for (let i = 0; q.length > 1 && m && i < Math.min(count, 12); i++)
                                if (piana(m.data(m.index(i, 0), Qt.DisplayRole)).startsWith(q)) return i
                            return 0
                        }
                        function scegli() { if (!mossa && count > 0) currentIndex = migliore() }
                        onCountChanged: Qt.callLater(scegli)
                        Connections { target: runnerModel; function onQueryingChanged() { if (!runnerModel.querying) list.scegli() } }
                        boundsBehavior: Flickable.StopAtBounds
                        highlightMoveDuration: 140
                        highlightResizeDuration: 0
                        // niente animazioni sulle singole righe: i risultati cambiano a ogni tasto e quelle interrotte a metà
                        // restavano sovrapposte in cima all'elenco
                        QQC2.ScrollBar.vertical: QQC2.ScrollBar {       // sottile e di lato: non copre il risultato scelto
                            parent: resultsBox; x: parent.width - 7; width: 4; height: list.height; padding: 0
                            policy: list.contentHeight > list.height + 1 ? QQC2.ScrollBar.AlwaysOn : QQC2.ScrollBar.AlwaysOff
                            contentItem: Rectangle { radius: 2; color: Qt.alpha(root.fg, 0.3) }
                            background: null
                        }
                        highlight: Rectangle {
                            visible: root.aiQ === ""         // sopra c'è la risposta di Mocha AI
                            readonly property string st: root.sv("selStyle", "fill")
                            radius: root.sv("radius", 16)
                            color: st === "fill" ? root.accent
                                 : st === "glow" ? Qt.alpha(root.accent, 0.16) : st === "bar" ? Qt.rgba(1, 1, 1, 0.06) : "transparent"
                            border.width: st === "bar" || st === "fill" ? 0 : 2
                            border.color: root.accent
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
                            width: list.width; visible: root.aiQ === ""
                            height: root.rowH
                            readonly property bool current: ListView.isCurrentItem
                            readonly property bool piena: current && root.sv("selStyle", "fill") === "fill"
                            readonly property color tinta: piena ? "#11111b" : root.fg
                            readonly property string indirizzo: model.url ? model.url.toString() : ""
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 12
                                anchors.rightMargin: 22
                                spacing: 14
                                Kirigami.Icon {
                                    Layout.preferredWidth: root.sv("iconSize", 38); Layout.preferredHeight: root.sv("iconSize", 38)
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
                                        color: row.tinta
                                        font.family: root.caratteri
                                        font.pointSize: Kirigami.Theme.defaultFont.pointSize + (index === 0 ? 5 : 3)
                                        font.weight: Font.DemiBold
                                    }
                                    PC3.Label {
                                        Layout.fillWidth: true
                                        text: model.description || ""
                                        visible: text !== ""
                                        elide: Text.ElideRight
                                        color: row.tinta
                                        font.pointSize: Kirigami.Theme.defaultFont.pointSize
                                        opacity: row.piena ? 0.86 : 0.72
                                    }
                                }
                                Rectangle {
                                    visible: row.piena
                                    implicitWidth: inv.implicitWidth + 24; implicitHeight: 30; radius: 15; color: "#11111b"
                                    PC3.Label { id: inv; anchors.centerIn: parent; text: root.aiMode ? Lingua.t("Chiedi") : Lingua.t("Apri"); color: root.accent; font.weight: Font.DemiBold; font.pixelSize: 13 }
                                }
                            }
                            MouseArea {
                                id: tocco
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton | Qt.RightButton
                                property bool ignora: false       // il clic che chiude il menu non apre anche il risultato sotto
                                onPressed: ignora = menuRisultato.visible || Date.now() - root.menuChiuso < 50
                                // solo se il mouse si muove davvero: da fermo, le righe che gli arrivavano sotto si prendevano la scelta
                                onPositionChanged: mouse => {
                                    const p = mapToItem(null, mouse.x, mouse.y), prima = root.mouseEra
                                    root.mouseEra = p
                                    if (!prima || Math.abs(p.x - prima.x) + Math.abs(p.y - prima.y) < 2) return
                                    list.mossa = true; list.currentIndex = index
                                }
                                onClicked: mouse => {
                                    if (ignora && mouse.button !== Qt.RightButton) return
                                    if (mouse.button !== Qt.RightButton) { root.launch(index); return }
                                    list.currentIndex = index
                                    menuRisultato.riga = index
                                    menuRisultato.haPercorso = root.percorso(index) !== ""
                                    menuRisultato.popup(tocco, mouse.x, mouse.y)
                                }
                            }
                        }
                        // menu col tasto destro su un risultato
                        QQC2.Menu {
                            id: menuRisultato
                            popupType: QQC2.Popup.Window        // finestra sua: con pochi risultati Hover è basso e il menu restava tagliato
                            property int riga: -1
                            onAboutToHide: root.menuChiuso = Date.now()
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
                                leftPadding: 12; rightPadding: 12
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
                            QQC2.Action { text: Lingua.t("Apri"); icon.name: "document-open-symbolic"; property string tasti: Lingua.t("Invio")
                                onTriggered: root.launch(menuRisultato.riga) }
                            QQC2.Action { text: Lingua.t("Mostra nella cartella"); icon.name: "folder-open-symbolic"; property string tasti: Lingua.t("Ctrl+Invio")
                                enabled: menuRisultato.haPercorso; onTriggered: root.mostraInCartella(menuRisultato.riga) }
                            QQC2.Action { text: Lingua.t("Copia percorso"); icon.name: "edit-copy-symbolic"; property string tasti: ""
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
                                    text: root.aiBusy ? Lingua.t("Sto pensando…") : root.aiAnswer
                                    opacity: root.aiBusy ? 0.6 : 1
                                    color: root.fg
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize + 3
                                    lineHeight: 1.12
                                }
                            }
                            PC3.Label {
                                id: aiFoot
                                anchors { left: parent.left; bottom: parent.bottom; leftMargin: 18; bottomMargin: 10 }
                                text: root.aiBusy ? "" : Lingua.t("Invio: continua la conversazione in Mocha AI")
                                opacity: 0.5
                                color: root.fg
                            }
                        }
                        PC3.Label {
                            anchors.centerIn: parent
                            visible: field.text !== "" && root.trovati === 0 && root.cercaPronta && !runnerModel.querying
                            text: Lingua.t("Nessun risultato per «%1»", field.text)
                            opacity: 0.6
                            color: root.fg
                        }
                    }
                }
            }
        }
        }
    }
}
