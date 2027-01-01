import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import org.kde.layershell as LayerShell
import Mocha
import "segni.js" as Segni
import "Lingua.js" as Lingua

// Mocha Island: un'unica isola nera in alto al centro che cambia forma con quello che succede,
// disegnata come nella presentazione di Mocha OS. A riposo e' l'orologio; poi musica, timer,
// notifiche (con i loro pulsanti), microfono, download... Passandoci sopra si apre con il mese,
// gli impegni e tutte le attivita'. Nello stesso processo: il "bordo di luce" delle notifiche.
QtObject {
    id: root
    property var st: ({})
    property var flash: null          // evento passeggero: {icon, text, sub, color, until, actions, progress}
    property var note: null           // notifica mostrata come scheda
    property bool notePaused: false   // il mouse e' sopra la scheda: non sparisce
    property bool replying: false     // stai scrivendo una risposta dentro l'isola
    property bool typing: false       // stai scrivendo un comando nella scheda Comandi
    // schede dell'isola aperta, scelte in Mocha Studio › Isola
    readonly property var pages: (st.isola && st.isola.schede) || ["calendario"]
    property string page: ""
    readonly property string curPage: pages.indexOf(page) >= 0 ? page : (pages.length ? pages[0] : "")
    readonly property var pageInfo: ({ calendario: [Lingua.t("Calendario"), "view-calendar"], meteo: [Lingua.t("Meteo"), "weather-few-clouds"],
        media: [Lingua.t("Media"), "media-playback-start"], scorciatoie: [Lingua.t("Scorciatoie"), "edit-paste"], comandi: [Lingua.t("Comandi"), "configure"] })
    property int hot: 0               // pulsanti sotto il mouse (il clic sull'isola non deve scattare)
    property bool open: false
    onOpenChanged: if (!open) { typing = false; hot = 0 }
    property real now: Date.now() / 1000       // avanza solo quando c'e' un conto alla rovescia da mostrare
    property Timer _tick: Timer { interval: 1000; repeat: true; triggeredOnStart: true
        running: !!(root.st.shutdown || root.st.recStart || (root.st.timers && root.st.timers.length))
        onTriggered: root.now = Date.now() / 1000 }
    readonly property color acc: st.accent || Theme.accent
    readonly property color ink: Theme.text
    readonly property color sub: Theme.subtext

    function fmt(s) {
        s = Math.max(0, Math.round(s))
        let h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60
        return h ? h + ":" + String(m).padStart(2, "0") + ":" + String(x).padStart(2, "0") : m + ":" + String(x).padStart(2, "0")
    }

    // preferenze (Mocha Studio › Isola)
    readonly property var show: (st.isola && st.isola.mostra) || ({})
    readonly property var rest: (st.isola && st.isola.riposo) || ({})
    readonly property var look: (st.isola && st.isola.aspetto) || ({})
    function on(k) { return root.show[k] !== false }
    // tutte le attivita' in corso, dalla piu' importante
    readonly property var items: {
        let out = [], s = Object.assign({}, root.st)
        if (!on("spegnimento")) s.shutdown = null
        if (!on("privacy")) { s.screen = []; s.mic = []; s.cam = [] }
        if (!on("timer")) s.timers = []
        if (!on("download")) { s.download = null; s.done = null }
        if (!on("musica")) s.music = null
        // un telefono sta usando mouse e tastiera: viene prima di tutto
        if (s.telecomando) out.push({ key: "tele", kind: "generic", icon: "smartphone", color: Theme.red, dot: true,
            text: s.telecomando, sub: Lingua.t("Comanda il PC"), short: "", actions: [{ label: Lingua.t("Scollega"), kind: "ponte-scollega", arg: "" }] })
        if (s.webcam) out.push({ key: "webcam", kind: "generic", icon: "camera-web", color: Theme.red, dot: true,
            text: s.webcam, sub: Lingua.t("Fa da webcam"), short: "", actions: [{ label: Lingua.t("Ferma"), kind: "ponte-webcam", arg: "" }] })
        if (s.shutdown) out.push({ key: "sd", kind: "timer", segno: "spegnimento", icon: "system-shutdown", color: Theme.red, label: s.shutdown.verb,
            text: Lingua.t("%1 tra %2", s.shutdown.verb, fmt(s.shutdown.end - root.now)), short: fmt(s.shutdown.end - root.now),
            actions: [{ label: Lingua.t("Annulla"), kind: "shutdown-cancel", arg: "" }] })
        // la tua registrazione (Spectacle): cronometro e «Ferma»; le altre app che vedono lo schermo restano un avviso
        const altri = (s.screen || []).filter(x => x.toLowerCase().indexOf("spectacle") < 0)
        if (s.recStart) out.push({ key: "myrec", kind: "timer", icon: "media-record", color: Theme.red, label: Lingua.t("Registrazione"),
            text: Lingua.t("Registrazione · %1", fmt(root.now - s.recStart)), short: fmt(root.now - s.recStart),
            actions: [{ label: Lingua.t("Ferma"), kind: "rec-stop", arg: "" }] })
        if (altri.length) out.push({ key: "rec", kind: "generic", icon: "media-record", color: Theme.red, dot: true,
            text: altri.join(", "), sub: Lingua.t("Sta vedendo lo schermo"), short: "", actions: [] })
        if ((s.mic && s.mic.length) || (s.cam && s.cam.length)) {
            let who = (s.cam || []).concat((s.mic || []).filter(a => (s.cam || []).indexOf(a) < 0))
            let what = s.cam.length && s.mic.length ? Lingua.t("Webcam e microfono") : s.cam.length ? "Webcam" : Lingua.t("Microfono")
            out.push({ key: "mic", kind: "generic", icon: s.cam.length ? "camera-web" : (s.muted ? "microphone-sensitivity-muted" : "audio-input-microphone"),
                color: s.cam.length ? Theme.green : (s.muted ? Theme.overlay : Theme.yellow), dot: !s.muted,
                text: who.slice(0, 2).join(", ") || Lingua.t("Un'app"), sub: what + (s.muted && s.mic.length ? Lingua.t(" · muto") : Lingua.t(" in uso")), short: "",
                actions: s.mic.length ? [{ label: s.muted ? Lingua.t("Riattiva") : Lingua.t("Silenzia"), kind: "mute", arg: "" }] : [] })
        }
        for (let t of (s.timers || [])) out.push({ key: "t" + t.unit, kind: "timer", segno: "timer", icon: "alarm-symbolic", color: root.acc, label: t.label,
            text: t.label + " · " + fmt(t.end - root.now), short: fmt(t.end - root.now), actions: [{ label: Lingua.t("Ferma"), kind: "timer-cancel", arg: t.unit }] })
        if (s.conv) out.push({ key: "conv", kind: "generic", icon: "view-refresh", color: root.acc, text: s.conv.text + (s.conv.p > 0 ? " → " + s.conv.sub : ""),
            sub: s.conv.p > 0 ? "" : s.conv.sub + "…", short: s.conv.p > 0 ? Math.round(s.conv.p * 100) + "%" : "", progress: s.conv.p > 0 ? s.conv.p : undefined,
            busy: !(s.conv.p > 0), actions: [{ label: Lingua.t("Annulla"), kind: "conv-stop", arg: "" }] })
        if (s.custodia) out.push({ key: "custodia", kind: "generic", icon: "mochaglass-custodia", color: root.acc, text: Lingua.t("Copio i tuoi file"), sub: Lingua.t("Custodia"),
            short: s.custodia.p > 0 ? Math.round(s.custodia.p * 100) + "%" : "", progress: s.custodia.p > 0 ? s.custodia.p : undefined, busy: !(s.custodia.p > 0),
            actions: [{ label: Lingua.t("Apri"), kind: "custodia-apri", arg: "" }] })
        if (s.download) out.push({ key: "dl", kind: "generic", icon: "folder-download", color: root.acc, busy: true,
            text: s.download.name, short: "", sub: Lingua.t("Download · %1", s.download.size) + (s.download.count > 1 ? Lingua.t(" · altri %1", s.download.count - 1) : ""), actions: [] })
        if (s.done) out.push({ key: "done", kind: "fatto", icon: "emblem-ok-symbolic", segno: "download", anima: true, color: Theme.green, text: Lingua.t("Download finito"), sub: s.done.name, short: "",
            actions: [{ label: Lingua.t("Apri"), kind: "open", arg: s.done.path }, { label: Lingua.t("Mostra"), kind: "show", arg: s.done.path }] })
        if (s.music) out.push({ key: "music", kind: "music", icon: "media-playback-start", art: s.music.art, color: root.acc, eq: s.music.playing,
            text: s.music.title, sub: s.music.artist, short: "", music: s.music,
            actions: [{ label: "", icon: "media-skip-backward", kind: "Previous", arg: s.music.bus },
                      { label: "", icon: s.music.playing ? "media-playback-pause" : "media-playback-start", kind: "PlayPause", arg: s.music.bus },
                      { label: "", icon: "media-skip-forward", kind: "Next", arg: s.music.bus }] })
        // la musica in pausa resta solo se apri l'isola
        return out.filter(i => i.key !== "music" || i.eq || (root.open && on("musicaPausa")))
    }
    // a riposo l'isola e' l'orologio (al posto di quello di KDE): ora e giorno, clic = mese e impegni
    property date clock: new Date()
    property Timer _clock: Timer { interval: 1000; repeat: true; running: true
        onTriggered: { const d = new Date(); if (root.rest.secondi || d.getMinutes() !== root.clock.getMinutes() || d.getDate() !== root.clock.getDate()) root.clock = d } }
    readonly property string hhmm: Qt.formatTime(clock, root.rest.secondi ? "HH:mm:ss" : "HH:mm")
    // il testo a riposo, come scelto in Studio
    property string nextEvent: ""
    function updateNextEvent() {
        if (!root.rest.impegno) { nextEvent = ""; return }
        let best = null; const now = Date.now(), end = new Date(root.clock.getFullYear(), root.clock.getMonth(), root.clock.getDate() + 1).getTime()
        try {
            for (const e of root.impegniDel(root.clock)) {
                if (e.isAllDay) continue
                const t = e.startDateTime.getTime()
                if (t >= now && (!best || t < best.at)) best = { at: t, title: e.title }
            }
        } catch (err) {}
        try { for (const r of api.reminders()) if (r.at >= now && r.at < end && (!best || r.at < best.at)) best = { at: r.at, title: r.title } } catch (err) {}
        nextEvent = best ? Qt.formatTime(new Date(best.at), "HH:mm") + " " + best.title : ""
    }
    onClockChanged: if (clock.getSeconds() === 0 || !rest.secondi) updateNextEvent()
    onRestChanged: updateNextEvent()
    readonly property string restText: {
        const st = root.rest.stile || "oragiorno"
        let parts = st === "punto" ? [] : [root.hhmm]
        if (st === "oragiorno") parts.push(root.clock.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("ddd d")))
        if (st === "oradata") parts.push(root.clock.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMM")))
        if (root.rest.meteo && root.st.isola && root.st.isola.meteo) parts.push(root.st.isola.meteo.temp + "°")
        if (root.st.isola && root.st.isola.modalita) parts.push(root.st.isola.modalita)
        if (root.nextEvent) parts.push(root.nextEvent.length > 28 ? root.nextEvent.slice(0, 27) + "…" : root.nextEvent)
        return parts.join("  ·  ")
    }
    readonly property var clockItem: ({ key: "clock", kind: "clock", icon: "", color: root.acc, text: hhmm, short: "", actions: [] })
    readonly property var cur: flash && flash.sopra ? flash : note ? note : flash ? flash : (items.length ? items[0] : clockItem)
    readonly property bool idle: cur.kind === "clock"

    // come nella presentazione: musica, timer e download arrivano grandi; dopo qualche secondo musica e timer
    // si fanno piccoli, ma solo se sotto c'è una finestra
    function lp(a, b) { return a + (b - a) * gr }
    property bool grande: false
    property real gr: grande ? 1 : 0
    Behavior on gr { enabled: !swapAnim.running; NumberAnimation { id: grAnim; duration: Theme.ms(460); easing.type: Easing.OutCubic } }
    readonly property string arrivo: view && ["music", "timer", "fatto"].indexOf(view.kind) >= 0 ? view.key + (view.kind === "timer" ? "" : view.text + view.sub) : ""
    property var arrivati: ({})       // l'ultimo già mostrato grande, per tipo: dopo un volume o un avviso non si rifà
    onArrivoChanged: {
        const nuovo = arrivo && (view.kind === "fatto" || arrivati[view.kind] !== arrivo)
        if (nuovo) { arrivati[view.kind] = arrivo; grande = true; rimpicciolisci.restart() } else grande = resta()
    }
    readonly property bool libera: !!st.libera
    function resta() { return !!view && (view.kind === "fatto" || (arrivo !== "" && libera)) }
    onLiberaChanged: if (!rimpicciolisci.running) grande = resta()
    onAccChanged: Theme.accent = acc  // segni e componenti seguono il tema anche a isola già aperta
    property Timer _piccola: Timer { id: rimpicciolisci; interval: 5000; onTriggered: root.grande = root.resta() }

    // quello che si vede: cambia a meta' della dissolvenza, cosi' forma e contenuto si muovono insieme
    property var view: clockItem
    property bool growing: true
    property int settle: 0            // attesa prima che il contenuto compaia: la forma deve quasi aver finito di crescere
    function rank(i) { return !i || i.kind === "clock" ? 0 : i.kind === "note" ? 2 : 1 }
    onCurChanged: {
        if (view && cur && view.key === cur.key && !swapAnim.running) { view = cur; return }
        growing = rank(cur) >= rank(view)
        settle = !growing ? 30 : rank(cur) === 2 ? 140 : rank(cur) > rank(view) ? 90 : 50
        swapAnim.restart()
    }
    property SequentialAnimation _swap: SequentialAnimation {
        id: swapAnim
        NumberAnimation { target: face; property: "opacity"; to: 0; duration: Theme.ms(80); easing.type: Easing.InQuad }
        ScriptAction { script: root.view = root.cur }
        PauseAnimation { duration: root.settle }
        ParallelAnimation {
            NumberAnimation { target: face; property: "opacity"; to: 1; duration: Theme.ms(240); easing.type: Easing.OutCubic }
            NumberAnimation { target: face; property: "scale"; from: 0.94; to: 1; duration: Theme.ms(300); easing.type: Easing.OutCubic }
        }
    }

    // icone animate: ogni avviso si anima una volta sola, anche se la sua scheda torna a vedersi
    property var animati: []
    function daAnimare(k) {
        if (animati.indexOf(k) >= 0) return false
        animati = animati.concat([k]).slice(-20)
        return true
    }

    // notifiche: scheda come nella presentazione, poi l'isola torna com'era
    property var urgenti: []          // avvisi in attesa: urgenti coperti da uno più nuovo, o arrivati mentre scrivi una risposta
    function showNote(n) {
        const v = root.note, stessa = v && v.id === n.id       // un avviso che si aggiorna (un avanzamento) non riparte da capo
        if (v && root.replying && !stessa) {       // stai scrivendo: la risposta deve andare a chi la stavi mandando
            root.urgenti = root.urgenti.filter(u => u.id !== n.id).concat([Object.assign({ key: "n" + n.id + "-" + Date.now(), kind: "note" }, n)]).slice(-20)
            return
        }
        root.open = false
        if (v && !stessa && (v.urgent || v.resta)) root.urgenti = root.urgenti.concat([v]).slice(-20)
        root.urgenti = root.urgenti.filter(u => u.id !== n.id)
        root.note = Object.assign({ key: stessa ? v.key : "n" + n.id + "-" + Date.now(), kind: "note" }, n)
        conta()
    }
    function conta() {               // quanto resta: urgenti e promemoria finché non li tocchi
        const n = root.note
        if (!n || n.urgent || n.resta) { noteEnd.stop(); return }
        noteEnd.interval = n.nostra && n.timeout > 0 ? Math.max(2500, Math.min(15000, n.timeout)) : 7000
        noteEnd.restart()
    }
    function dismissNote() {
        noteEnd.stop(); root.notePaused = false; root.hot = 0; root.replying = false
        const u = root.urgenti.length ? root.urgenti[root.urgenti.length - 1] : null
        if (u) root.urgenti = root.urgenti.slice(0, -1)
        root.note = u
        conta()
    }
    // risposta scritta nell'isola: la consegna il backend (risposta vera dove l'app la offre,
    // altrimenti apre la chat giusta e la scrive li')
    function sendReply(text) {
        const n = root.note
        if (!n || !text.trim()) { root.replying = false; return }
        api.notifReply(n.id, text)
        root.dismissNote()
        root.flash = { key: "reply" + Date.now(), kind: "generic", icon: "mail-reply-sender", anima: true, sopra: true, color: root.acc,
            text: Lingua.t("Risposta inviata"), sub: n.title || "", short: "", until: Date.now() + 2200, actions: [] }
        flashEnd.interval = 2300; flashEnd.restart()
    }
    property Timer _noteEnd: Timer { id: noteEnd; interval: 7000
        onTriggered: root.notePaused ? restart() : root.dismissNote() }

    // Con un'app ingrandita o a schermo intero l'isola si ritira, come le due barre. Avvisi, volume e attività nuove si
    // affacciano qualche secondo; portando il mouse sul bordo in alto torna (non a schermo intero: lì il bordo è dell'app).
    property string sopra: ""         // "", "finestra" o "intero"
    property bool affacciata: false
    property bool annuncio: false
    onSopraChanged: { affacciata = false; annuncio = false }
    readonly property string chi: { const i = items.find(x => x.key !== "music"); return i ? i.key : "" }
    onChiChanged: if (chi !== "" && sopra !== "") { annuncio = true; annuncioEnd.restart() }
    property Timer _annuncio: Timer { id: annuncioEnd; interval: 6000; onTriggered: root.annuncio = false }
    readonly property bool ritirata: sopra !== "" && !open && !note && !flash && !annuncio && !affacciata && !replying && !typing
    onRitirataChanged: win.updateMask()
    property real via: ritirata ? 1 : 0
    Behavior on via { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutCubic } }

    readonly property bool shown: true
    function sync() { if (root.shown) { win.visible = true; win.updateMask() } }
    Component.onCompleted: sync()

    property Connections _conn: Connections {
        target: api
        function onChanged(s) {
            root.st = s
            root.sopra = s.sopra || ""
            if (!s.done) root.animati = root.animati.filter(k => k.indexOf("done") !== 0)     // il prossimo download si anima di nuovo
            if (root.flash && Date.now() > root.flash.until) root.flash = null
            root.sync()
        }
        function onClip(c) {
            if (!c.sempre && !root.on("appunti")) return
            root.flash = { key: "clip" + Date.now(), kind: "generic", icon: c.icon, segno: c.segno || "", anima: true, color: c.color || root.acc, text: c.label, sub: c.sub !== undefined ? c.sub : c.detail, short: "",
                until: Date.now() + (c.durata || 7000), actions: c.actions.map(a => ({ label: a.label, kind: a.id,
                    arg: a.id === "copyresult" ? c.result : a.id === "copyrgb" ? c.detail : a.id === "copyclean" ? c.detail.replace(/[^\d+A-Z]/gi, "") : c.detail })) }
            flashEnd.interval = (c.durata || 7000) + 100; flashEnd.restart()
        }
        function onPosto(s) { root.sopra = s }
        function onVolume(v, muted, label) {
            if (!root.on("volume")) return
            root.flash = { key: "vol", kind: "generic", icon: muted || v === 0 ? "audio-volume-muted" : v < 34 ? "audio-volume-low" : v < 67 ? "audio-volume-medium" : "audio-volume-high",
                color: v > 100 ? Theme.yellow : root.acc, text: label, short: muted ? Lingua.t("Muto") : v + "%", progress: muted ? 0 : v / 100,
                until: Date.now() + 1600, actions: [] }
            flashEnd.interval = 1700; flashEnd.restart()
        }
        function onSaid(text, ok) {
            root.flash = { key: "said" + Date.now(), kind: "generic", icon: ok ? "emblem-ok-symbolic" : "dialog-warning", anima: true,
                color: ok ? root.acc : Theme.yellow, text: text, sub: "", short: "", until: Date.now() + 3500, actions: [] }
            flashEnd.interval = 3600; flashEnd.restart()
        }
        function onNotif(n) { root.showNote(n) }
        function onNotifGone(id) { root.urgenti = root.urgenti.filter(u => u.id !== id); if (root.note && root.note.id === id) root.dismissNote() }
        function onGlow(color, urgent) { for (let i = 0; i < glows.count; i++) glows.objectAt(i).fire(color, urgent) }
    }
    property Timer _flash: Timer { id: flashEnd; interval: 1700
        onTriggered: {
            if (!root.flash) return
            // con il mouse sopra, le schede con pulsanti aspettano che tu scelga
            if (hover.hovered && root.flash.actions && root.flash.actions.length) { root.flash.until = Date.now() + 2500; interval = 2600; restart(); return }
            if (Date.now() > root.flash.until - 50) root.flash = null } }

    // ---------------------------------------------------------------- isola
    property Window _win: Window {
        id: win
        width: 760; height: 660
        color: "transparent"
        title: "Mocha Island"
        visible: false
        LayerShell.Window.scope: "mochaglass-island"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop
        LayerShell.Window.margins.top: 0        // fino al bordo: è lì che il mouse la richiama
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: root.replying || root.typing ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                               : LayerShell.Window.KeyboardInteractivityNone

        // solo l'isola riceve i clic: il resto della finestra e' trasparente anche al mouse
        function updateMask() {
            if (scosta || (root.ritirata && root.sopra === "intero")) api.setMask(win, 0, 0, 1, 1)
            else if (root.ritirata) api.setMask(win, Math.round(win.width / 2) - 100, 0, 200, 2)
            else if (root.affacciata) api.setMask(win, pill.x - 2, 0, pill.width + 4, pill.height + 10)
            else api.setMask(win, pill.x - 2, 6, pill.width + 4, pill.height + 4)
        }
        // mentre scegli la zona di una foto l'isola si scosta: sotto ci sono gli strumenti per disegnare
        readonly property bool scosta: !!root.st.scosta
        onScostaChanged: updateMask()
        contentItem.opacity: scosta ? 0 : 1 - root.via
        // monitor: quello scelto (clic destro sull'isola lo cambia), altrimenti il principale di KDE
        function placeOn(name, force) {
            for (const s of Qt.application.screens) if (s.name === name) {
                if (!force && win.screen && win.screen.name === name && win.visible) return true
                const was = win.visible
                win.visible = false            // la superficie layer-shell va ricreata sul nuovo monitor
                win.screen = s
                win.visible = was
                return true
            }
            return false
        }
        function nextScreen() {
            const ss = Qt.application.screens
            if (ss.length < 2) return
            const i = ss.findIndex(s => s.name === win.screen.name)
            const next = ss[(i + 1) % ss.length].name
            root.open = false
            placeOn(next)
            api.setIslandScreen(next)
            segnaBlocco()
            updateMask()
        }
        // il monitor scelto, se c'e'; altrimenti il principale; altrimenti il primo acceso
        function relocate() {
            const want = api.islandScreen(), names = Qt.application.screens.map(s => s.name)
            const target = names.indexOf(want) >= 0 ? want : (names.indexOf(api.primaryScreen()) >= 0 ? api.primaryScreen() : names[0])
            if (target === undefined) return
            placeOn(target, true)
            win.visible = true
            console.log("isola sul monitor", win.screen.name)
            segnaBlocco()
            updateMask()
        }
        // la schermata di blocco sa dove finisce il suo orologio quando sblocchi
        readonly property string stileRiposo: root.rest.stile || ""
        onStileRiposoChanged: segnaBlocco()
        function segnaBlocco() { if (win.screen) api.segnaBlocco(win.screen.name, stileRiposo) }
        Component.onCompleted: relocate()
        // monitor spento o staccato (la finestra layer-shell sparisce con lui) e poi riacceso
        property Connections _screens: Connections { target: Qt.application
            function onScreensChanged() { relocateLater.restart() } }
        property Timer _relocate: Timer { id: relocateLater; interval: 800; onTriggered: win.relocate() }

        // ombra sfumata vera (prima erano due rettangoli scuri che su sfondi chiari facevano un alone a gradino)
        RectangularShadow { anchors.fill: pill; radius: pill.radius; blur: 16; spread: 0; offset.y: 4
            color: Qt.rgba(0, 0, 0, 0.32) }

        Rectangle {
            id: pill
            readonly property string kind: root.view ? root.view.kind : "clock"
            readonly property real wantW: root.open ? 600 + (root.pages.length > 1 ? 56 : 0)
                : kind === "clock" ? Math.max(140, face.implicitWidth + 44)
                : kind === "note" ? 520
                : kind === "music" || kind === "timer" || kind === "fatto" ? face.implicitWidth
                : Math.max(240, face.implicitWidth + 40)
            readonly property real wantH: root.open ? Math.max(root.pages.length > 1 ? root.pages.length * 46 + 24 : 44, list.implicitHeight + 24)
                : kind === "clock" ? 36 : kind === "note" ? face.implicitHeight + 36
                : kind === "music" ? root.lp(44, 64) : kind === "timer" ? root.lp(44, 52) : kind === "fatto" ? 66 : 50
            x: Math.round((win.width - width) / 2); y: 6 - 16 * root.via
            width: wantW; height: wantH
            radius: Math.min(26, height / 2)
            color: Qt.rgba(0.024, 0.024, 0.039, root.look.opacita !== undefined ? root.look.opacita : 0.97)
            border.width: root.look.bordo === "nessuno" ? 0 : 1.2
            border.color: root.look.bordo === "chiaro" ? Qt.rgba(1, 1, 1, 0.22)
                        : Theme.alpha(!root.open && root.view && root.view.color === Theme.red ? Theme.red : root.acc, 0.4)
            clip: true
            onXChanged: win.updateMask(); onWidthChanged: win.updateMask(); onHeightChanged: win.updateMask()
            Behavior on width { enabled: !grAnim.running; NumberAnimation { duration: Theme.ms(460); easing.type: root.growing ? Easing.OutBack : Easing.OutCubic; easing.overshoot: 1.2 } }
            Behavior on height { enabled: !grAnim.running; NumberAnimation { duration: Theme.ms(420); easing.type: root.growing ? Easing.OutBack : Easing.OutCubic; easing.overshoot: 1.2 } }
            Behavior on border.color { ColorAnimation { duration: Theme.ms(300) } }

            // ---- compatta: una vista per tipo di attivita'
            Item {
                anchors.fill: parent
                opacity: root.open ? 0 : 1
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(120) } }
                Loader {
                    id: face
                    anchors.centerIn: parent
                    sourceComponent: ({ clock: clockView, music: musicView, timer: timerView, fatto: fattoView, note: noteView })[pill.kind] || genericView
                }
            }

            // ---- aperta: la colonna delle schede (solo se ne hai scelte più d'una)
            Item {
                width: 56; height: parent.height
                visible: opacity > 0; opacity: root.open && root.pages.length > 1 ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Qt.rgba(1, 1, 1, 0.07) }
                Column {
                    anchors { top: parent.top; topMargin: 12; horizontalCenter: parent.horizontalCenter }
                    spacing: 6
                    Repeater {
                        model: root.pages
                        Rectangle {
                            required property string modelData
                            readonly property bool sel: root.curPage === modelData
                            readonly property var info: root.pageInfo[modelData] || [modelData, ""]
                            width: 40; height: 40; radius: 12
                            color: sel ? Theme.alpha(root.acc, 0.22) : tm.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                            Accessible.role: Accessible.PageTab; Accessible.name: info[0]; Accessible.onPressAction: root.page = modelData
                            Ico { anchors.centerIn: parent; name: parent.info[1]; px: 20; opacity: parent.sel ? 1 : 0.75 }
                            MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { root.page = modelData; root.typing = false }
                                onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) }
                        }
                    }
                }
            }

            // ---- aperta: mese, impegni e tutte le attivita' con i comandi
            ColumnLayout {
                id: list
                visible: opacity > 0; opacity: root.open ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                anchors.margins: 14; anchors.leftMargin: root.pages.length > 1 ? 56 + 14 : 14
                spacing: 10
                // testata: la scheda che guardi
                RowLayout {
                    visible: root.pages.length > 1; Layout.fillWidth: true; spacing: 10
                    Txt { text: (root.pageInfo[root.curPage] || [""])[0]; size: 20; display: true; font.weight: Font.Bold; color: root.ink }
                    Txt { Layout.fillWidth: true; Layout.alignment: Qt.AlignBottom; Layout.bottomMargin: 2; size: 13; color: root.sub; text: root.maiuscola(root.clock.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("dddd d MMMM"))) }
                }
                Agenda { Layout.fillWidth: true; active: root.open && root.curPage === "calendario"; visible: root.curPage === "calendario" }
                WeatherPage { Layout.fillWidth: true; visible: root.curPage === "meteo" }
                MediaPage { Layout.fillWidth: true; visible: root.curPage === "media" }
                ShortcutsPage { Layout.fillWidth: true; visible: root.curPage === "scorciatoie" }
                CommandsPage { Layout.fillWidth: true; visible: root.curPage === "comandi" }
                Rectangle { Layout.fillWidth: true; Layout.topMargin: 4; Layout.bottomMargin: 4; implicitHeight: 1; color: Qt.rgba(1, 1, 1, 0.08)
                            visible: root.items.length > 0 || !!root.flash }
                Repeater {
                    readonly property var voci: root.items.filter(i => !(root.curPage === "media" && i.key === "music"))   // il brano è già nella scheda
                    model: root.flash ? [root.flash].concat(voci) : voci
                    delegate: GridLayout {
                        id: voce
                        required property var modelData
                        // tanti pulsanti (le conversioni di un file) stringerebbero il testo: vanno su una riga loro
                        readonly property real serve: { let t = 0; for (let i = 0; i < tasti.count; i++) { const p = tasti.itemAt(i); if (p) t += p.implicitWidth + 12 } return Math.max(0, t - 12) }
                        readonly property bool sotto: width > 0 && serve > width * 0.55
                        Layout.fillWidth: true; columnSpacing: 12; rowSpacing: 10; columns: 3
                        Glyph { item: modelData; px: 36 }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 1
                            Txt { Layout.fillWidth: true; text: modelData.text; size: 14; font.weight: Font.Bold; color: root.ink; font.features: { "tnum": 1 } }
                            Txt { Layout.fillWidth: true; visible: !!modelData.sub; text: modelData.sub || ""; size: 12; color: root.sub }
                        }
                        Flow {
                            visible: tasti.count > 0; spacing: voce.sotto ? 8 : 12
                            Layout.row: voce.sotto ? 1 : 0; Layout.column: voce.sotto ? 1 : 2; Layout.columnSpan: voce.sotto ? 2 : 1
                            Layout.fillWidth: voce.sotto; Layout.preferredWidth: voce.sotto ? -1 : Math.ceil(voce.serve); Layout.alignment: Qt.AlignVCenter
                            Repeater {
                                id: tasti
                                model: voce.modelData.actions
                                delegate: Pill {
                                    required property var modelData
                                    label: modelData.label || ""; icon: modelData.icon || ""
                                    // prima chiudo la scheda, con tutto già da parte: chiudendosi porta via anche questo pulsante
                                    onClicked: { const m = modelData, r = root, a = api; if (r.flash && r.flash.kind === "generic" && r.flash.until) r.flash = null; a.action(m.kind, m.arg) }
                                }
                            }
                        }
                    }
                }
            }
            HoverHandler { id: hover
                onHoveredChanged: {
                    if (root.note) { root.notePaused = hovered; if (!hovered) root.conta(); return }
                    hovered ? openTimer.restart() : closeTimer.restart()
                } }
            TapHandler {
                onTapped: {
                    if (root.hot > 0) return
                    if (root.note) { if (root.note.hasDefault) api.notifAction(root.note.id, "default"); root.dismissNote(); return }
                    root.open = !root.open
                } }
            // file trascinati sull'isola: si convertono o si parcheggiano nello scaffale
            DropArea {
                id: dropZone
                anchors.fill: parent
                keys: ["text/uri-list"]
                onEntered: (drag) => { if (!drag.hasUrls) { drag.accepted = false; return }
                    root.open = false; if (root.note && !root.note.urgent && !root.note.resta) root.dismissNote()
                    root.flash = { key: "lascia", sopra: true, kind: "generic", icon: "document-import", color: root.acc, text: Lingua.t("Lascia qui"), sub: Lingua.t("Converti o tieni nello scaffale"),
                                   short: "", until: Date.now() + 60000, actions: [] } }
                onExited: if (root.flash && root.flash.key === "lascia") root.flash = null
                onDropped: (drop) => { root.flash = null; api.drop(drop.urls.map(u => u.toString())); drop.accept(Qt.CopyAction); root.open = true; closeTimer.interval = 6000; closeTimer.restart() }
            }
            TapHandler { acceptedButtons: Qt.RightButton; onTapped: win.nextScreen() }   // clic destro: sull'altro monitor
        }
        Item {                                    // il bordo in alto, sopra l'isola
            x: pill.x; width: pill.width; height: pill.height + 10
            HoverHandler { id: bordo; enabled: root.sopra === "finestra"
                onHoveredChanged: hovered ? (viaTimer.stop(), eccomi.restart()) : (eccomi.stop(), viaTimer.restart()) }
            DropArea { anchors.fill: parent; enabled: root.ritirata; onEntered: (drag) => { root.affacciata = true; viaTimer.interval = 4000; viaTimer.restart(); drag.accepted = false } }
        }
        Timer { id: eccomi; interval: 180; onTriggered: if (bordo.hovered) { root.affacciata = true; win.updateMask() } }
        Timer { id: viaTimer; interval: 700; onTriggered: { interval = 700; if (!bordo.hovered) { root.affacciata = false; win.updateMask() } } }
        Timer { id: openTimer; interval: 350; onTriggered: if (hover.hovered && !root.idle && !root.note && root.look.apriPassando !== false) root.open = true }
        Timer { id: closeTimer; interval: 600; onTriggered: { interval = 600; if (!hover.hovered && !root.typing) root.open = false } }

        // ---------------- viste compatte (come nella presentazione)
        Component { id: clockView
            Row { spacing: 8
                Rectangle { visible: (root.rest.stile || "") === "punto"; width: 8; height: 8; radius: 4; color: root.acc
                            anchors.verticalCenter: parent.verticalCenter }
                Ico { visible: !!(root.rest.meteo && root.st.isola && root.st.isola.meteo); name: (root.st.isola && root.st.isola.meteo) ? root.st.isola.meteo.icon : ""
                      px: 17; anchors.verticalCenter: parent.verticalCenter }
                Txt { visible: text !== ""; text: root.restText; display: true; size: 17; font.weight: Font.DemiBold
                      color: root.ink; font.features: { "tnum": 1 }; anchors.verticalCenter: parent.verticalCenter } } }

        Component { id: musicView
            Item {
                implicitWidth: root.lp(20 + 30 + 14 + testi.piccolo + 14 + 40 + (md.visible ? md.width + 14 : 0) + 20, 370)
                implicitHeight: root.lp(32, 44)
                Item { id: cop; x: root.lp(20, 10); width: root.lp(30, 44); height: width; anchors.verticalCenter: parent.verticalCenter
                    Rectangle { anchors.fill: parent; radius: width / 4; visible: cover.status !== Image.Ready
                        gradient: Gradient { GradientStop { position: 0; color: root.acc } GradientStop { position: 1; color: Theme.pink } } }
                    Image { id: cover; anchors.fill: parent; asynchronous: true; sourceSize.width: 192; sourceSize.height: 192; mipmap: true
                        source: root.view.art ? "image://round/" + root.view.art.replace("file://", "") + "?r=0.25" : "" } }
                Column { id: testi; x: cop.x + cop.width + root.lp(14, 14); anchors.verticalCenter: parent.verticalCenter; spacing: root.lp(0, 1)
                    readonly property real piccolo: Math.min(250, Math.max(mt0.advanceWidth, ma0.advanceWidth) + 2)
                    width: parent.width - x - bars.width - root.lp(34 + (md.visible ? md.width + 14 : 0), 34)
                    TextMetrics { id: mt0; text: root.view.text || ""; font.family: mt.font.family; font.pixelSize: 14; font.weight: Font.DemiBold }
                    TextMetrics { id: ma0; text: root.view.sub || ""; font.family: ma.font.family; font.pixelSize: 12 }
                    Txt { id: mt; width: parent.width; text: root.view.text || ""; display: true; size: root.lp(14, 16); font.weight: Font.DemiBold; color: root.ink }
                    Txt { id: ma; width: parent.width; visible: text !== ""; text: root.view.sub || ""; size: root.lp(12, 13); color: root.sub } }
                Bars { id: bars; playing: !!root.view.eq; anchors.verticalCenter: parent.verticalCenter
                    x: parent.width - width - root.lp(20 + (md.visible ? md.width + 14 : 0), 20) }
                Dots { id: md; anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: root.lp(20, 10); opacity: 1 - root.gr }
            } }

        Component { id: timerView
            Item {
                implicitWidth: root.lp(20 + 26 + 14 + tl.width + 16 + tt.implicitWidth + (td.visible ? td.width + 14 : 0) + 20, Math.max(280, 54 + tl.width + 20 + tt.implicitWidth + 20))
                implicitHeight: root.lp(26, 34)
                Avviso { x: root.lp(20, 10); px: Math.round(root.lp(26, 34)); anchors.verticalCenter: parent.verticalCenter }
                Txt { id: tl; x: root.lp(60, 54); width: Math.min(implicitWidth, 260); text: root.view.label || ""; display: true; size: root.lp(15, 16); font.weight: Font.DemiBold; color: root.ink; anchors.verticalCenter: parent.verticalCenter }
                Txt { id: tt; anchors.right: parent.right; anchors.rightMargin: root.lp(20 + (td.visible ? td.width + 14 : 0), 20)
                      text: root.view.short || ""; display: true; size: root.lp(18, 21); font.weight: Font.DemiBold; color: root.view.color
                      font.features: { "tnum": 1 }; anchors.verticalCenter: parent.verticalCenter }
                Dots { id: td; anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: root.lp(20, 10); opacity: 1 - root.gr }
            } }

        // qualcosa di finito: grande, con il segno animato
        Component { id: fattoView
            Item {
                implicitWidth: 390; implicitHeight: 46
                Avviso { x: 12; px: 46 }
                Column { x: 70; width: parent.width - 70 - 20; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                    Txt { width: parent.width; text: root.view.text || ""; display: true; size: 17; font.weight: Font.DemiBold; color: root.ink }
                    Txt { width: parent.width; text: root.view.sub || ""; size: 13; color: root.sub } }
            } }

        Component { id: genericView
            Row {
                spacing: 12
                Glyph { visible: !root.view.anima; item: root.view; px: 30; anchors.verticalCenter: parent.verticalCenter }
                Avviso { visible: !!root.view.anima; px: 30; anchors.verticalCenter: parent.verticalCenter }
                Column { anchors.verticalCenter: parent.verticalCenter; spacing: 1
                    width: Math.min(300, Math.max(root.view.progress !== undefined ? 170 : 0, gt.implicitWidth, gs.visible ? gs.implicitWidth : 0))
                    Txt { id: gt; width: parent.width; text: root.view.text || ""; size: 14; font.weight: Font.Bold; color: root.ink; font.features: { "tnum": 1 } }
                    Txt { id: gs; width: parent.width; visible: !!root.view.sub; text: root.view.sub || ""; size: 12; color: root.sub }
                    Item { visible: root.view.progress !== undefined; width: parent.width; height: 9
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.10)
                            Rectangle { height: parent.height; radius: 2; color: root.view.color
                                width: parent.width * Math.min(1, root.view.progress || 0)
                                Behavior on width { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } } } } } }
                Txt { visible: !!root.view.short; text: root.view.short || ""; display: true; size: 16; font.weight: Font.Bold
                      color: root.view.color; font.features: { "tnum": 1 }; anchors.verticalCenter: parent.verticalCenter }
                Dots { anchors.verticalCenter: parent.verticalCenter }
            } }

        Component { id: noteView
            Item {
                implicitWidth: 484
                implicitHeight: root.replying ? field.y + field.height
                              : buttons.visible ? buttons.y + buttons.height : Math.max(40, body.y + body.height)
                Avviso { px: 40 }
                Txt { id: title; x: 54; y: 0; width: parent.width - 54; text: root.view.title || ""; size: 16; font.weight: Font.Bold; color: root.ink }
                Txt { id: body; x: 54; y: 22; width: parent.width - 54; visible: text !== ""; text: root.view.body || ""; size: 14; color: root.sub
                      wrapMode: Text.WordWrap; maximumLineCount: 2 }
                Row {
                    id: buttons
                    x: 54; y: (body.visible ? body.y + body.height : title.y + title.height) + 16; spacing: 10
                    readonly property var model: {
                        const a = (root.view.actions || []).slice()
                        if (!a.length && root.view.hasDefault) a.push({ key: "default", label: Lingua.t("Apri") })
                        return a.length > 2 ? a : a.length ? a.concat([{ key: "dismiss", label: Lingua.t("Più tardi") }]) : []
                    }
                    visible: model.length > 0 && !root.replying
                    Repeater {
                        model: buttons.model
                        Pill {
                            required property var modelData
                            required property int index
                            label: modelData.label; strong: index === 0 && modelData.key !== "dismiss"; wide: true
                            onClicked: {
                                if (modelData.key === "mocha-rispondi" && root.view.canType) {   // scrivi qui
                                    root.replying = true; root.notePaused = true; noteEnd.stop()
                                    win.requestActivate(); input.forceActiveFocus()
                                    return
                                }
                                if (modelData.key !== "dismiss") api.notifAction(root.view.id, modelData.key)
                                root.dismissNote()
                            }
                        }
                    }
                }
                Rectangle {
                    id: field
                    visible: root.replying
                    x: 54; y: buttons.y; width: parent.width - 54; height: 36; radius: 18
                    color: Qt.rgba(1, 1, 1, 0.08); border.width: 1; border.color: Theme.alpha(root.acc, 0.6)
                    TextInput {
                        id: input
                        anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 44
                        verticalAlignment: TextInput.AlignVCenter
                        color: root.ink; font.pixelSize: 14; selectionColor: root.acc; clip: true
                        Txt { anchors.verticalCenter: parent.verticalCenter; visible: !input.text && !input.activeFocus
                              text: Lingua.t("Scrivi la risposta…"); size: 14; color: root.sub }
                        Keys.onReturnPressed: root.sendReply(text)
                        Keys.onEnterPressed: root.sendReply(text)
                        Keys.onEscapePressed: { root.replying = false; text = ""; root.notePaused = false; root.conta() }
                        onVisibleChanged: if (visible) { text = ""; forceActiveFocus() }
                    }
                    Pill { anchors.right: parent.right; anchors.rightMargin: 3; anchors.verticalCenter: parent.verticalCenter
                           icon: "document-send"; strong: true; implicitHeight: 30; implicitWidth: 30
                           onClicked: root.sendReply(input.text) }
                }
            } }
    }

    // ---------------------------------------------------------------- pezzi riusati
    // pulsante a pillola: pieno nell'accento (azione principale) o vetro chiaro
    component Pill: Rectangle {
        id: pb
        property string label: ""
        property string icon: ""
        property bool strong: false
        property bool wide: false
        signal clicked()
        implicitHeight: wide ? 30 : 32
        implicitWidth: label ? Math.max(wide ? 108 : 0, pl.implicitWidth + 32) : 32
        width: implicitWidth; height: implicitHeight
        radius: height / 2
        color: strong && !label ? Theme.alpha(root.acc, pm.containsMouse ? 0.5 : 0.36)      // l'icona chiara deve staccare
             : strong ? (pm.containsMouse ? Qt.lighter(root.acc, 1.08) : root.acc)
                      : (pm.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : Qt.rgba(1, 1, 1, 0.08))
        scale: pm.pressed ? 0.94 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Ico { visible: !pb.label; anchors.centerIn: parent; name: pb.icon; px: 16 }
        Txt { id: pl; visible: !!pb.label; anchors.centerIn: parent; text: pb.label; size: 14
              font.weight: pb.strong ? Font.Bold : Font.Normal; color: pb.strong ? Theme.crust : root.ink }
        MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1))
            onClicked: pb.clicked() }
    }

    // equalizzatore della musica: sette barre nell'accento
    component Bars: Item {
        id: bars
        property bool playing: true
        property real ph: 0
        implicitWidth: root.lp(39, 45); implicitHeight: 30
        width: implicitWidth; height: implicitHeight
        FrameAnimation { running: bars.playing && bars.visible && win.visible; onTriggered: bars.ph += frameTime }
        Row { anchors.centerIn: parent; spacing: root.lp(3, 4)
            Repeater { model: 7
                Rectangle { required property int index
                    width: 3; radius: width / 2; color: root.acc; anchors.verticalCenter: parent.verticalCenter
                    opacity: bars.playing ? 1 : 0.5
                    height: bars.playing ? 6 + root.lp(18, 22) * Math.abs(Math.sin(bars.ph * (3 + index * 0.7) + index * 2)) : 6 } } }
    }

    // icona di quello che è appena arrivato (notifica, avviso, conferma): si anima una volta sola
    component Avviso: Segno {
        id: av
        readonly property var v: root.view || ({})
        readonly property string chiave: v.kind === "note" || v.kind === "timer" || v.anima ? v.key + (v.kind === "note" || v.kind === "timer" ? "" : v.text + (v.kind === "fatto" ? v.sub : "")) : ""
        segno: Segni.scegli(v.segno, v.icon, v.image) || Segni.scegli("", v.iconaEvento, v.image)
        icona: v.icon || ""; immagine: v.image || ""; iniziale: v.title || "?"; tinta: v.color || root.acc
        livello: Segni.livello((v.title || "") + " " + (v.body || ""), v.iconaEvento || v.icon)
        function arriva() { if (chiave && root.daAnimare(chiave)) parti(root.settle + Theme.ms(120)) }
        onChiaveChanged: Qt.callLater(arriva)      // quando anche segno e colore sono quelli nuovi
    }

    // altre attivita' in corso (pallini dei loro colori)
    component Dots: Row {
        spacing: 4
        visible: root.items.length > 1 && !root.flash && !root.note
        Repeater { model: Math.max(0, Math.min(3, root.items.length - 1))
            Rectangle { required property int index
                width: 6; height: 6; radius: 3; opacity: 0.85
                color: root.items[index + 1] ? root.items[index + 1].color : "transparent" } }
    }

    // ---------------------------------------------------------------- mese e impegni (isola aperta)
    // il calendario di KDE si porta dietro mezza posta (28 MB): si carica solo se l'isola mostra il prossimo impegno o quando apri il mese
    property bool calServe: false
    property var _cal: Loader { id: cal; asynchronous: true; active: root.calServe || !!root.rest.impegno; source: "GiornataEventi.qml"
        onLoaded: root.updateNextEvent() }
    function maiuscola(s) { return s.charAt(0).toUpperCase() + s.slice(1) }
    function impegniDel(giorno, mostrato) {
        if (!cal.item) return []
        cal.item.mostra(mostrato || giorno)
        return cal.item.del(giorno)
    }

    // il riquadro pieno: la cosa che serve adesso, con i suoi pulsanti
    component Pieno: Rectangle {
        id: pi
        property string sopra: ""
        property string titolo: ""
        property string sotto: ""
        property string icona: ""
        property string immagine: ""
        property real quota: -1
        default property alias azioni: riga.data
        Layout.fillWidth: true
        implicitHeight: Math.max(corpo.implicitHeight, immagine !== "" ? 72 : 0) + 28; radius: 18; color: root.acc
        Behavior on color { ColorAnimation { duration: Theme.ms(240) } }
        Image { id: ima; visible: pi.immagine !== ""; x: 14; y: 14; width: 72; height: 72; asynchronous: true; sourceSize: Qt.size(144, 144)
                source: visible ? "image://round/" + pi.immagine.replace("file://", "") + "?r=0.18" : "" }
        Ico { id: ico; visible: pi.icona !== "" && !ima.visible; x: 14; anchors.verticalCenter: parent.verticalCenter; name: pi.icona; px: 48 }
        RowLayout {
            id: corpo
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: ima.visible ? 100 : ico.visible ? 76 : 18; rightMargin: 14 }
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true; spacing: 2
                Txt { visible: text !== ""; Layout.fillWidth: true; text: pi.sopra; size: 12; color: Theme.alpha(Theme.crust, 0.82); textFormat: Text.PlainText }
                Txt { Layout.fillWidth: true; text: pi.titolo; size: 20; display: true; font.weight: Font.Bold; color: Theme.crust; textFormat: Text.PlainText; font.features: { "tnum": 1 } }
                Txt { visible: text !== ""; Layout.fillWidth: true; text: pi.sotto; size: 13; color: Theme.alpha(Theme.crust, 0.86); textFormat: Text.PlainText }
            }
            Row { id: riga; spacing: 8 }
        }
    }
    component Tasto: Rectangle {
        id: ta
        property string testo: ""
        property string icona: ""
        property bool forte: false
        signal clicked()
        width: icona !== "" ? 38 : tt.implicitWidth + 28; height: 38; radius: 19
        color: forte ? Theme.crust : Theme.alpha(Theme.crust, tam.containsMouse ? 0.24 : 0.14)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Accessible.role: Accessible.Button; Accessible.name: testo; Accessible.onPressAction: clicked()
        Txt { id: tt; visible: ta.icona === ""; anchors.centerIn: parent; text: ta.testo; size: 13; font.weight: Font.DemiBold; color: ta.forte ? root.acc : Theme.crust }
        Ico { visible: ta.icona !== ""; anchors.centerIn: parent; name: ta.icona; px: 18; tinta: ta.forte ? root.acc : Theme.crust }
        MouseArea { id: tam; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ta.clicked()
            onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) }
    }

    component Agenda: ColumnLayout {
        id: ag
        property bool active: false
        property int shift: 0                         // mesi avanti/indietro
        property var events: []
        property var marks: ({})
        property var scelto: null                     // giorno cliccato (null: oggi e i prossimi)
        readonly property date guarda: scelto || root.clock
        readonly property date month: new Date(root.clock.getFullYear(), root.clock.getMonth() + shift, 1)
        spacing: 14
        function quando(e) { return (scelto ? (e.allDay ? Lingua.t("Tutto il giorno") : "") : e.day === 0 ? Lingua.t("Oggi") : e.day === 1 ? Lingua.t("Domani") : root.maiuscola(new Date(e.at).toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("dddd d"))))
                                    + (e.allDay ? "" : (scelto ? "" : Lingua.t(" alle ")) + Qt.formatTime(new Date(e.at), "HH:mm")) + (e.reminder ? Lingua.t(", promemoria") : "") }
        function key(d) { return d.getFullYear() + "-" + d.getMonth() + "-" + d.getDate() }
        function load() {
            if (!active) return
            const out = [], m = {}, today = new Date(guarda.getFullYear(), guarda.getMonth(), guarda.getDate())
            for (let i = 0; i < (scelto ? 1 : 7); i++) {
                const day = new Date(today.getFullYear(), today.getMonth(), today.getDate() + i)
                for (const e of root.impegniDel(day, month))
                    out.push({ day: i, at: e.isAllDay ? day.getTime() : e.startDateTime.getTime(), allDay: e.isAllDay,
                               title: e.title, color: e.eventColor || root.acc })
            }
            for (const r of api.reminders()) {
                const d = new Date(r.at), i = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - today) / 86400000)
                m[key(d)] = true
                if ((!scelto || i === 0) && !out.some(e => e.title === r.title)) out.push({ day: Math.max(0, i), at: r.at, allDay: false, title: r.title, color: Theme.yellow, reminder: true })
            }
            out.sort((a, b) => a.at - b.at)
            for (let i = 0; i < 42; i++) {
                const d = new Date(month.getFullYear(), month.getMonth(), 1 - ((month.getDay() + 6) % 7) + i)
                if (root.impegniDel(d, month).length) m[key(d)] = true
            }
            for (const e of out) m[key(new Date(e.at))] = true
            events = out.slice(0, 6); marks = m
        }
        onActiveChanged: { if (active) { root.calServe = true; shift = 0; scelto = null; Qt.callLater(load) } }
        onMonthChanged: Qt.callLater(load)
        onSceltoChanged: Qt.callLater(load)
        Timer { interval: 1500; running: ag.active; repeat: true; onTriggered: ag.load() }   // gli eventi arrivano da Akonadi con calma

        Pieno {
            readonly property var e: ag.events[0] || null
            sopra: e ? ag.quando(e) : ag.scelto ? root.maiuscola(ag.guarda.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("dddd d MMMM"))) : Lingua.t("Prossimi giorni")
            titolo: e ? e.title : ag.scelto ? Lingua.t("Niente in programma") : Lingua.t("Nessun impegno")
            Tasto { testo: Lingua.t("Apri il calendario"); forte: true; onClicked: { api.openCalendar(""); root.open = false } }
        }
        RowLayout {
        Layout.fillWidth: true; spacing: 18
        // mese
        ColumnLayout {
            Layout.alignment: Qt.AlignTop; Layout.fillWidth: false; Layout.rightMargin: 14; spacing: 6
            RowLayout {
                Layout.fillWidth: true
                Txt { Layout.fillWidth: true; text: ag.month.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("MMMM yyyy")); size: 14; font.weight: Font.DemiBold; font.capitalization: Font.Capitalize }
                Repeater { model: [["‹", -1], ["›", 1]]
                    Rectangle { required property var modelData; width: 26; height: 26; radius: 13
                        color: am.containsMouse ? Qt.rgba(1, 1, 1, 0.1) : "transparent"
                        Txt { anchors.centerIn: parent; text: modelData[0]; size: 16; alpha: 0.8 }
                        MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ag.shift += modelData[1]
                            onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) } } }
            }
            Grid {
                columns: 7; columnSpacing: 2; rowSpacing: 2
                Repeater { model: [1, 2, 3, 4, 5, 6, 0].map(g => Qt.locale(Lingua.regione()).dayName(g, Locale.NarrowFormat).toUpperCase())
                    Txt { required property string modelData; width: 38; horizontalAlignment: Text.AlignHCenter; text: modelData; size: 12; alpha: 0.6; font.weight: Font.DemiBold } }
                Repeater {
                    model: 42
                    Item {
                        required property int index
                        readonly property date d: new Date(ag.month.getFullYear(), ag.month.getMonth(), 1 - ((ag.month.getDay() + 6) % 7) + index)
                        readonly property bool inMonth: d.getMonth() === ag.month.getMonth()
                        readonly property bool today: ag.key(d) === ag.key(root.clock)
                        readonly property bool scelta: !!ag.scelto && ag.key(d) === ag.key(ag.scelto)
                        width: 38; height: 28
                        Rectangle { anchors.centerIn: parent; width: 26; height: 26; radius: 13
                            color: today ? root.acc : dm.containsMouse ? Qt.rgba(1, 1, 1, 0.1) : "transparent"
                            border.width: scelta ? 1.5 : 0; border.color: today ? Theme.text : root.acc }
                        MouseArea { id: dm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: ag.scelto = today || scelta ? null : d
                            onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) }
                        Txt { anchors.centerIn: parent; text: d.getDate(); size: 12; font.weight: today ? Font.Bold : Font.Normal
                              color: today ? Theme.crust : Theme.text; opacity: inMonth ? (d.getDay() === 0 ? 0.7 : 1) : 0.32 }
                        Rectangle { visible: !!ag.marks[ag.key(d)] && !today; width: 4; height: 4; radius: 2; color: root.acc
                                    anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 1 }
                    }
                }
            }
        }
        // giorno e prossimi impegni
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.alignment: Qt.AlignTop; spacing: 8
            Txt { text: ag.guarda.toLocaleDateString(Qt.locale(Lingua.regione()), "dddd"); size: 13; color: root.acc; font.weight: Font.DemiBold; font.capitalization: Font.Capitalize }
            Txt { text: ag.guarda.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMMM")); size: 26; font.weight: Font.Bold }
            Txt { visible: ag.events.length < 2; Layout.fillWidth: true; wrapMode: Text.WordWrap; text: ag.events.length === 1 ? Lingua.t("Poi sei libero") : ""; size: 12; alpha: 0.6 }
            Repeater {
                model: ag.events.slice(1)
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true; Layout.fillHeight: false; spacing: 10
                    Rectangle { implicitWidth: 3; implicitHeight: 32; radius: 2; color: modelData.color }
                    ColumnLayout { Layout.fillWidth: true; spacing: 0
                        Txt { Layout.fillWidth: true; text: modelData.title; size: 13; font.weight: Font.DemiBold }
                        Txt { size: 12; alpha: 0.6
                              text: (ag.scelto ? (modelData.allDay ? Lingua.t("Tutto il giorno") : "") : modelData.day === 0 ? Lingua.t("Oggi") : modelData.day === 1 ? Lingua.t("Domani") : root.maiuscola(new Date(modelData.at).toLocaleDateString(Qt.locale(Lingua.regione()), "dddd")))
                                    + (modelData.allDay ? "" : (ag.scelto ? "" : " · ") + Qt.formatTime(new Date(modelData.at), "HH:mm")) + (modelData.reminder ? Lingua.t(" · promemoria") : "") } }
                }
            }
            Item { Layout.fillHeight: true }
        }
        }
    }


    // ---------------------------------------------------------------- schede dell'isola aperta
    // tessera con icona e scritta (scorciatoie e comandi)
    component Tile: Rectangle {
        id: tile
        property string icon: ""
        property string label: ""
        property bool on: false
        signal clicked()
        implicitWidth: 132; implicitHeight: 62; radius: 16
        color: on ? Theme.alpha(root.acc, 0.25) : tma.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
        border.width: on ? 1 : 0; border.color: Theme.alpha(root.acc, 0.6)
        scale: tma.pressed ? 0.95 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
        Column { anchors.centerIn: parent; spacing: 4
            Ico { anchors.horizontalCenter: parent.horizontalCenter; name: tile.icon; px: 20 }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: tile.label; size: 12; color: tile.on ? root.ink : root.sub } }
        MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tile.clicked()
            onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) }
    }

    component WeatherPage: ColumnLayout {
        id: wp
        readonly property real basso: w && w.days && w.days.length ? Math.min(...w.days.map(d => d.min)) : 0
        readonly property real ampio: w && w.days && w.days.length ? Math.max(1, Math.max(...w.days.map(d => d.max)) - basso) : 1
        readonly property var w: (root.st.isola && root.st.isola.meteoPieno) || null
        spacing: 10
        Txt { visible: !parent.w; Layout.alignment: Qt.AlignHCenter; text: Lingua.t("Meteo non ancora disponibile"); size: 13; alpha: 0.6 }
        Pieno {
            visible: !!wp.w
            icona: wp.w ? wp.w.icon : ""; sopra: Lingua.t("Adesso"); titolo: wp.w ? wp.w.temp + "°, " + wp.w.text.toLowerCase() : ""
            sotto: wp.w ? Lingua.t("Percepita %1°, umidità %2%, vento %3 km/h", wp.w.feels, wp.w.humidity, wp.w.wind) : ""
        }
        Row { visible: !!parent.w; Layout.alignment: Qt.AlignHCenter; spacing: 4
            Repeater { model: parent.parent.w ? parent.parent.w.hours : []
                Column { required property var modelData; width: 64; spacing: 3
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.h; size: 12; alpha: 0.6 }
                    Ico { anchors.horizontalCenter: parent.horizontalCenter; name: modelData.icon; px: 22 }
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.temp + "°"; size: 12; font.weight: Font.DemiBold }
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; visible: modelData.rain > 0; text: modelData.rain + "%"; size: 12; color: Theme.blue } } } }
        Rectangle { visible: !!parent.w; Layout.fillWidth: true; implicitHeight: 1; color: Qt.rgba(1, 1, 1, 0.08) }
        Repeater { model: parent.w ? parent.w.days : []
            RowLayout { required property var modelData; Layout.fillWidth: true; spacing: 12
                Txt { Layout.preferredWidth: 72; text: modelData.name; size: 13 }
                Ico { name: modelData.icon; px: 20 }
                Txt { Layout.preferredWidth: 40; Layout.leftMargin: 8; horizontalAlignment: Text.AlignRight; text: modelData.min + "°"; size: 13; color: root.sub; font.features: { "tnum": 1 } }
                Rectangle { Layout.fillWidth: true; implicitHeight: 5; radius: 2.5; color: Qt.rgba(1, 1, 1, 0.08)
                    Rectangle { height: 5; radius: 2.5; color: root.acc; opacity: 0.85
                        x: parent.width * (modelData.min - wp.basso) / wp.ampio; width: Math.max(8, parent.width * (modelData.max - modelData.min) / wp.ampio) } }
                Txt { Layout.preferredWidth: 34; text: modelData.max + "°"; size: 13; font.weight: Font.DemiBold; font.features: { "tnum": 1 } } } }
    }

    component MediaPage: ColumnLayout {
        id: mp
        property real pos: 0                          // secondi
        property real fermo: 0                        // appena spostato: non farsi correggere dal lettore per un attimo
        function tempo(x) { x = Math.floor(x); const h = Math.floor(x / 3600), q = Math.floor(x / 60) % 60, z = x % 60
            return (h ? h + ":" + String(q).padStart(2, "0") : q) + ":" + String(z).padStart(2, "0") }
        onMChanged: if (m && m.pos !== undefined && !pm2.pressed && Date.now() > fermo) pos = m.pos
        Timer { interval: 1000; repeat: true; running: mp.visible && root.open && !!mp.m && mp.m.playing && !pm2.pressed; onTriggered: mp.pos = Math.min(mp.m.length || 0, mp.pos + 1) }
        readonly property var m: root.st.music || null
        spacing: 12
        Txt { visible: !parent.m; Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 8; Layout.bottomMargin: 8
              text: Lingua.t("Niente in riproduzione"); size: 13; alpha: 0.6 }
        Pieno {
            visible: !!mp.m
            icona: "media-playback-start"; immagine: mp.m && mp.m.art ? mp.m.art : ""
            sopra: mp.m && mp.m.playing ? Lingua.t("In riproduzione") : Lingua.t("In pausa"); titolo: mp.m ? mp.m.title : ""; sotto: mp.m ? mp.m.artist || "" : ""
            Tasto { testo: Lingua.t("Precedente"); icona: "media-skip-backward-symbolic"; onClicked: api.action("Previous", root.st.music.bus) }
            Tasto { testo: mp.m && mp.m.playing ? Lingua.t("Pausa") : Lingua.t("Riprendi"); forte: true; icona: mp.m && mp.m.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"; onClicked: api.action("PlayPause", root.st.music.bus) }
            Tasto { testo: Lingua.t("Successivo"); icona: "media-skip-forward-symbolic"; onClicked: api.action("Next", root.st.music.bus) }
        }
        RowLayout { visible: !!parent.m && parent.m.length > 0; Layout.fillWidth: true; spacing: 10
            Txt { Layout.preferredWidth: mp.m && mp.m.length >= 3600 ? 54 : 40; horizontalAlignment: Text.AlignRight; text: mp.tempo(mp.pos); size: 12; color: root.sub; font.features: { "tnum": 1 } }
            Item { Layout.fillWidth: true; implicitHeight: 16
                Rectangle { id: pista; anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: pm2.containsMouse || pm2.pressed ? 7 : 4; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.12)
                    Behavior on height { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
                    Rectangle { height: parent.height; radius: height / 2; color: root.acc; width: mp.m && mp.m.length ? parent.width * Math.min(1, mp.pos / mp.m.length) : 0 } }
                MouseArea { id: pm2; anchors.fill: parent; hoverEnabled: true; preventStealing: true; enabled: !!(mp.m && mp.m.seek); cursorShape: Qt.PointingHandCursor
                    function vai(x) { mp.pos = Math.max(0, Math.min(1, x / width)) * mp.m.length }
                    onPressed: (e) => vai(e.x)
                    onPositionChanged: (e) => { if (pressed) vai(e.x) }
                    onReleased: { mp.fermo = Date.now() + 1500; api.salta(mp.m.bus, mp.m.track, mp.pos) }
                    onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) } }
            Txt { Layout.preferredWidth: mp.m && mp.m.length >= 3600 ? 54 : 40; text: mp.m ? mp.tempo(mp.m.length || 0) : ""; size: 12; color: root.sub; font.features: { "tnum": 1 } } }
    }

    component ShortcutsPage: GridLayout {
        columns: 4; rowSpacing: 8; columnSpacing: 8
        Repeater {
            model: [["edit-copy", Lingua.t("Copia"), "key", "copia"], ["edit-paste-symbolic", Lingua.t("Incolla"), "key", "incolla"],
                    ["edit-cut", Lingua.t("Taglia"), "key", "taglia"], ["klipper-symbolic", Lingua.t("Appunti"), "appunti", ""],
                    ["view-refresh", Lingua.t("Converti copiato"), "converti", ""], ["edit-select-text", Lingua.t("Testo dallo schermo"), "ocr", ""],
                    ["camera-photo-symbolic", Lingua.t("Cattura"), "cattura", ""], ["media-record", Lingua.t("Registra schermo"), "registra", ""],
                    ["mochaglass-cattura-lunga", Lingua.t("Cattura lunga"), "mt", "cattura-lunga"], ["mochaglass-sottotitoli", Lingua.t("Sottotitoli"), "mt", "sottotitoli"],
                    ["zoom-select", "Mocha Lens", "lens", ""], ["edit-paste-in-place-symbolic", Lingua.t("Incolla come…"), "incolla", ""], ["insert-text", Lingua.t("Frasi pronte"), "frasi", ""],
                    ["smiley", "Emoji", "emoji", ""], ["view-pim-notes", Lingua.t("Note"), "note", ""],
                    ["color-picker-symbolic", Lingua.t("Contagocce"), "mt", "colore"], ["speedometer", Lingua.t("Perché è lento?"), "mt", "lento"], ["question", Lingua.t("Perché non si apre"), "mt", "perche"]]
            Tile { required property var modelData; Layout.fillWidth: true
                icon: modelData[0]; label: modelData[1]
                onClicked: { api.quick(modelData[2], modelData[3]); if (modelData[2] !== "converti") root.open = false } }
        }
    }

    // cursore con icona: si trascina, si clicca o si usa la rotellina
    component Cursore: Item {
        id: cur
        property string icon: ""
        property int valore: 0
        property bool prende: cm.pressed
        signal scelto(int v)
        implicitHeight: 38
        Rectangle { id: binario; anchors.fill: parent; radius: 19; color: Qt.rgba(1, 1, 1, 0.07); clip: true
            Rectangle { height: parent.height; radius: 19; width: Math.max(38, parent.width * cur.valore / 100); color: Theme.alpha(root.acc, cm.containsMouse || cm.pressed ? 0.55 : 0.42)
                Behavior on width { enabled: !cm.pressed; NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } } }
            Ico { anchors.left: parent.left; anchors.leftMargin: 11; anchors.verticalCenter: parent.verticalCenter; name: cur.icon; px: 17 }
            Txt { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; text: cur.valore + "%"; size: 12
                  color: root.ink; font.features: { "tnum": 1 } } }
        MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; preventStealing: true; cursorShape: Qt.PointingHandCursor
            function vai(x) { const v = Math.max(0, Math.min(100, Math.round(x / width * 100))); if (v !== cur.valore) { cur.valore = v; manda.restart() } }
            onPressed: (m) => vai(m.x)
            onPositionChanged: (m) => { if (pressed) vai(m.x) }
            onWheel: (w) => { cur.valore = Math.max(0, Math.min(100, cur.valore + (w.angleDelta.y > 0 ? 5 : -5))); manda.restart() }
            onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) }
        Timer { id: manda; interval: 60; onTriggered: cur.scelto(cur.valore) }
        readonly property bool fermo: !cm.pressed && !manda.running
    }

    component CommandsPage: ColumnLayout {
        id: com
        spacing: 8
        property int luce: -1
        onVisibleChanged: if (visible) luce = api.luminosita()
        RowLayout { Layout.fillWidth: true; spacing: 8
            Cursore { id: cv; Layout.fillWidth: true; visible: !!(root.st.isola && root.st.isola.volume >= 0)
                icon: root.st.isola && root.st.isola.muto ? "audio-volume-muted" : "audio-volume-high"; onScelto: (v) => api.cursore("volume", v)
                readonly property int vero: root.st.isola ? Math.min(100, root.st.isola.volume) : 0
                onVeroChanged: if (fermo) valore = vero
                Component.onCompleted: valore = vero }
            Cursore { Layout.fillWidth: true; visible: com.luce >= 0; icon: "brightness-high"; onScelto: (v) => api.cursore("luce", v)
                readonly property int vero: com.luce
                onVeroChanged: valore = Math.max(0, vero) }
        }
        GridLayout {
            Layout.fillWidth: true; columns: 4; rowSpacing: 8; columnSpacing: 8
            Tile { Layout.fillWidth: true; icon: "notifications-disabled"; label: Lingua.t("Non disturbare"); on: !!(root.st.isola && root.st.isola.dnd)
                   onClicked: api.quick("cmd", on ? "disattiva non disturbare" : "attiva non disturbare") }
            Tile { Layout.fillWidth: true; icon: "redshift-status-on"; label: Lingua.t("Luce notturna"); on: !!(root.st.isola && root.st.isola.notte)
                   onClicked: api.quick("cmd", on ? "spegni la luce notturna" : "accendi la luce notturna") }
            Tile { Layout.fillWidth: true; icon: "audio-volume-muted"; label: Lingua.t("Muto"); on: !!(root.st.isola && root.st.isola.muto)
                   onClicked: api.quick("cmd", on ? "togli il muto" : "muto") }
            Tile { Layout.fillWidth: true; icon: "system-lock-screen-symbolic"; label: Lingua.t("Blocca"); onClicked: { root.open = false; api.quick("cmd", "blocca lo schermo") } }
            Tile { Layout.fillWidth: true; icon: "chronometer-start"; label: Lingua.t("Timer 5 min"); onClicked: api.quick("cmd", "timer 5 minuti") }
            Tile { Layout.fillWidth: true; icon: "chronometer-start"; label: Lingua.t("Timer 25 min"); onClicked: api.quick("cmd", "timer 25 minuti") }
            Tile { Layout.fillWidth: true; icon: "system-suspend-symbolic"; label: Lingua.t("Sospendi"); onClicked: { root.open = false; api.quick("cmd", "sospendi") } }
            Tile { Layout.fillWidth: true; icon: "help-hint"; label: "Mocha AI"; onClicked: { root.open = false; api.quick("ai", "") } }
        }
        // scrivi un comando: lo fa subito se lo capisce, altrimenti lo chiede a Mocha AI
        Rectangle {
            Layout.fillWidth: true; implicitHeight: 38; radius: 19
            color: Qt.rgba(1, 1, 1, 0.07); border.width: 1; border.color: cmdIn.activeFocus ? Theme.alpha(root.acc, 0.7) : Qt.rgba(1, 1, 1, 0.12)
            TextInput {
                id: cmdIn
                anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
                verticalAlignment: TextInput.AlignVCenter; color: root.ink; font.pixelSize: 14; selectionColor: root.acc; clip: true
                Txt { anchors.verticalCenter: parent.verticalCenter; visible: !cmdIn.text && !cmdIn.activeFocus
                      text: Lingua.t("Scrivi: «timer 10 minuti», «20 dollari in euro», «5 miglia»"); size: 13; color: root.sub }
                function go() { if (text.trim()) api.quick("cmd", text.trim()); text = ""; root.typing = false; focus = false }
                Keys.onReturnPressed: go()
                Keys.onEnterPressed: go()
                Keys.onEscapePressed: { text = ""; root.typing = false; focus = false }
            }
            MouseArea { anchors.fill: parent; visible: !cmdIn.activeFocus; cursorShape: Qt.IBeamCursor
                onClicked: { root.typing = true; win.requestActivate(); cmdIn.forceActiveFocus() }
                hoverEnabled: true; onContainsMouseChanged: root.hot = Math.max(0, root.hot + (containsMouse ? 1 : -1)) }
        }
    }

    // ---------------------------------------------------------------- icona dell'attivita'
    component Glyph: Item {
        property var item
        property int px: 30
        implicitWidth: px; implicitHeight: px
        width: px; height: px
        Rectangle {
            anchors.fill: parent; radius: width / 2
            color: item ? Theme.alpha(item.color, 0.20) : "transparent"
            visible: !(item && item.art)
            Rectangle {   // anello che pulsa (registrazione, microfono)
                visible: !!(item && item.dot === true)
                anchors.fill: parent; radius: width / 2; color: "transparent"
                border.width: 2; border.color: item ? item.color : "transparent"
                SequentialAnimation on opacity { loops: Animation.Infinite; running: parent.visible && win.visible
                    NumberAnimation { to: 0.2; duration: 800 } NumberAnimation { to: 1; duration: 800 } }
            }
            Ico { anchors.centerIn: parent; name: item ? item.icon : ""; px: Math.round(parent.width * 0.53) }
            SequentialAnimation on scale { loops: Animation.Infinite; running: !!(item && item.busy) && win.visible
                NumberAnimation { to: 0.86; duration: 700; easing.type: Easing.InOutSine } NumberAnimation { to: 1; duration: 700; easing.type: Easing.InOutSine } }
        }
        Image {
            visible: !!(item && item.art)
            anchors.fill: parent
            source: item && item.art ? "image://round/" + item.art.replace("file://", "") + "?r=0.25" : ""
            sourceSize.width: 96; sourceSize.height: 96
            asynchronous: true
        }
    }

    // ---------------------------------------------------------------- bordo di luce
    property Window _shelf: Shelf {}

    property Instantiator _glows: Instantiator {
        id: glows
        model: Qt.application.screens
        delegate: Window {
            id: g
            required property var modelData
            screen: modelData
            color: "transparent"
            flags: Qt.WindowTransparentForInput | Qt.FramelessWindowHint
            visible: false
            title: "Mocha bordo di luce"
            LayerShell.Window.scope: "mochaglass-edgelight"
            LayerShell.Window.layer: LayerShell.Window.LayerOverlay
            LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
            LayerShell.Window.exclusionZone: -1
            LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
            property color tint: root.acc
            property int pulses: 1
            function fire(c, urgent) { tint = c; pulses = urgent ? 3 : 1; visible = true; anim.restart() }

            Item {
                id: edge
                anchors.fill: parent; opacity: 0
                readonly property int w: 34
                Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: edge.w
                    gradient: Gradient { GradientStop { position: 0; color: Theme.alpha(g.tint, 0.85) } GradientStop { position: 1; color: "transparent" } } }
                Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: edge.w
                    gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(g.tint, 0.85) } } }
                Rectangle { anchors { top: parent.top; bottom: parent.bottom; left: parent.left } width: edge.w
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Theme.alpha(g.tint, 0.85) } GradientStop { position: 1; color: "transparent" } } }
                Rectangle { anchors { top: parent.top; bottom: parent.bottom; right: parent.right } width: edge.w
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(g.tint, 0.85) } } }
                Rectangle { anchors.fill: parent; color: "transparent"; border.width: 2; border.color: Theme.alpha(g.tint, 0.9) }
            }
            SequentialAnimation {
                id: anim
                SequentialAnimation {
                    loops: g.pulses
                    NumberAnimation { target: edge; property: "opacity"; to: 1; duration: Theme.ms(260); easing.type: Easing.OutCubic }
                    PauseAnimation { duration: Math.max(260, Theme.ms(260)) }   // anche senza animazioni il lampo si deve vedere
                    NumberAnimation { target: edge; property: "opacity"; to: g.pulses > 1 ? 0.25 : 0; duration: Theme.ms(900); easing.type: Easing.InOutSine }
                }
                NumberAnimation { target: edge; property: "opacity"; to: 0; duration: Theme.ms(300) }
                ScriptAction { script: g.visible = false }
            }
        }
    }
}
