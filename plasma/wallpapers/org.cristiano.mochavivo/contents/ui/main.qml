import QtQuick
import QtCore
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager

// Sfondo vivo di Mocha OS: la stessa immagine scelta da rotazione e Studio, con
//  - un movimento lento ma visibile (zoom e scivolamento), 15 passi al secondo: si sposta di 5-10 pixel al secondo, di più non si vede
//    e a piena frequenza (144-240 Hz) teneva occupati Plasma e KWin anche a computer fermo. Pioggia 60, neve 30: vedi «passo»
//  - si ferma quando una finestra a tutto schermo o ingrandita copre lo schermo
//  - un effetto per ogni tempo: pioggia, temporale, neve, nebbia, nuvole, stelle (sereno di notte), luce (sereno di giorno)
//  - si ferma anche se da 3 minuti non tocchi mouse e tastiera (lo scrive mochaglass-auto), e riparte da dov'era
//  - pausa automatica in modalità Gioco e Presentazione, e senza accelerazione grafica
//  - prova: vivi.py prova pioggia|neve|... (scrive ~/.cache/mochaglass-vivo-prova.json)
WallpaperItem {
    id: root
    readonly property string image: root.configuration.Image || ""
    readonly property string home: StandardPaths.writableLocation(StandardPaths.HomeLocation).toString()
    property string mood: "clear"         // rain / storm / snow / fog / cloudy / clear
    property bool night: false
    property bool paused: false
    property real t: 0                    // secondi di animazione

    function readFile(path) {
        const x = new XMLHttpRequest()
        try { x.open("GET", path, false); x.send(); return x.responseText || "" } catch (e) { return "" }
    }
    function moodOf(s) {
        return /storm|thunder/.test(s) ? "storm" : /snow/.test(s) ? "snow" : /(rain|shower|drizzle)/.test(s) ? "rain"
             : /fog|mist/.test(s) ? "fog" : /(cloud|overcast)/.test(s) ? "cloudy" : "clear"
    }
    function poll() {
        try {
            const w = JSON.parse(readFile(home + "/.cache/mochaglass-widgets/weather.json")).data
            mood = moodOf((w.mood || "") + " " + (w.icon || ""))
            night = w.day === false
        } catch (e) { mood = "clear" }
        try {   // prova a comando
            const p = JSON.parse(readFile(home + "/.cache/mochaglass-vivo-prova.json"))
            if (p.until * 1000 > Date.now()) { mood = p.mood; if (p.night !== undefined) night = p.night }
        } catch (e) {}
        try { const st = JSON.parse(readFile(home + "/.local/state/mochaglass-mode.json")); paused = st.mode === "gioco" || st.mode === "presentazione" }
        catch (e) { paused = false }
    }
    Timer { interval: 10000; running: true; repeat: true; triggeredOnStart: true; onTriggered: root.poll() }
    property bool assente: false
    readonly property bool fermo: coperto || assente
    Timer { interval: root.assente ? 1000 : 10000; running: true; repeat: true
            onTriggered: { const da = parseInt(root.readFile(root.home + "/.cache/mochaglass-assente")) || 0      // un segno vecchio: chi lo scrive si è fermato
                           root.assente = da > 0 && Date.now() / 1000 - da < 300 } }
    // senza accelerazione grafica (macchine virtuali, driver mancanti) disegnerebbe tutto il processore: sfondo fermo
    readonly property bool senzaScheda: !/DRIVER=(?!virtio|vmwgfx|qxl|bochs|vbox|hyperv|simple)/.test(readFile("file:///sys/class/drm/renderD128/device/uevent"))
    readonly property bool live: !paused && !senzaScheda
    readonly property bool moving: live && root.configuration.Movimento !== false
    readonly property bool weatherOn: root.configuration.Meteo !== false && live
    // coperto: su questo schermo c'è una finestra ingrandita o a tutto schermo, lo sfondo non si vede
    property bool coperto: false
    TaskManager.VirtualDesktopInfo { id: scrivanie }
    TaskManager.ActivityInfo { id: attivita }
    TaskManager.TasksModel {
        id: finestre
        filterByVirtualDesktop: true; virtualDesktop: scrivanie.currentDesktop
        filterByActivity: true; activity: attivita.currentActivity
        filterByScreen: true; screenGeometry: Qt.rect(root.Screen.virtualX, root.Screen.virtualY, root.Screen.width, root.Screen.height)
        filterMinimized: true
        groupMode: TaskManager.TasksModel.GroupDisabled
        onDataChanged: ricontrolla.restart()
        onCountChanged: ricontrolla.restart()
    }
    Timer { id: ricontrolla; interval: 400; onTriggered: {
        let c = false
        for (let i = 0; i < finestre.count && !c; i++) {
            const m = finestre.makeModelIndex(i)
            c = !!(finestre.data(m, TaskManager.AbstractTasksModel.IsMaximized) || finestre.data(m, TaskManager.AbstractTasksModel.IsFullScreen))
        }
        root.coperto = c
    } }
    // un solo orologio per tutto. Il passo è limitato: se Plasma è occupato per un attimo il movimento
    // rallenta e riprende da dov'era, senza saltare avanti.
    property real ultimo: 0
    // Ogni passo fa ridisegnare tutto lo schermo a Plasma e a KWin: si va veloci solo se c'è qualcosa di veloce da vedere.
    readonly property int passo: !weatherOn ? 66 : mood === "rain" || mood === "storm" ? 16 : mood === "snow" ? 33 : 66
    Timer { interval: root.passo; repeat: true
            running: !root.fermo && (root.moving || root.weatherOn)
            onRunningChanged: root.ultimo = 0
            onTriggered: { const o = Date.now(), p = root.passo / 1000
                           root.t += root.ultimo ? Math.min(p * 1.5, (o - root.ultimo) / 1000) : p; root.ultimo = o } }
    // Gocce e fiocchi stanno in pochi strati e si muove solo lo strato: una goccia alla volta, e alla frequenza dello schermo
    // (fino a 240 al secondo), la pioggia teneva occupato quasi un processore. Ogni strato è disegnato due volte, una sopra
    // l'altra: quando la prima copia esce in basso la seconda è già al suo posto.
    function caso(i, s) { const v = Math.sin(i * 12.9898 + s * 78.233) * 43758.5453; return v - Math.floor(v) }
    component Strato: Item {
        id: strato
        property int numero               // quante gocce
        property int quale                // strati diversi, gocce diverse
        property real secondi             // tempo per attraversare lo schermo
        property real dondola: 0
        property Component goccia
        width: root.width; height: root.height
        y: height * ((root.t / secondi + quale * 0.37) % 1)
        x: dondola * Math.sin(root.t * 0.7 + quale * 2)
        Repeater {
            model: strato.numero * 2
            Loader {
                required property int index
                readonly property int i: index % strato.numero
                readonly property real r: root.caso(i, strato.quale + 1)
                sourceComponent: strato.goccia
                x: root.caso(i, strato.quale + 11) * strato.width
                y: root.caso(i, strato.quale + 23) * strato.height - (index < strato.numero ? 0 : strato.height)
            }
        }
    }
    function wave(period, phase) { return Math.sin(2 * Math.PI * (t / period + (phase || 0))) }

    Rectangle { anchors.fill: parent; color: "#11111b" }

    // Due immagini: una si vede, l'altra è nascosta. Per cambiare si carica quella nascosta e, quando è pronta, entra
    // dietro un taglio di luce obliquo del colore d'accento, come nel video di presentazione (shader/luce.frag).
    property bool flip: true              // true: si vede b, o sta entrando
    property bool carica: false           // l'immagine nascosta si sta aprendo
    property string mostrata: ""
    property string inArrivo: ""
    property real k: 1                    // passaggio in corso: 0 si vede ancora la vecchia, 1 solo la nuova
    property color orlo: Kirigami.Theme.highlightColor
    readonly property bool senzaShader: GraphicsInfo.api === GraphicsInfo.Software     // lì dissolvenza semplice
    function leggiAccento() {
        // «arrivo» è scritto da accent.sh prima di toccare il desktop: il colore c'è già mentre passa la luce
        const cartella = home + "/.local/share/mochaglass-accent/"
        const v = (readFile(cartella + "arrivo") || readFile(cartella + "current")).trim()
        orlo = /^#[0-9a-fA-F]{6}$/.test(v) ? v : Kirigami.Theme.highlightColor
    }
    // l'accento del nuovo sfondo arriva a passaggio iniziato: il filo di luce ci passa sfumando
    Timer { interval: 150; repeat: true; running: passaggio.running; onTriggered: root.leggiAccento() }
    Behavior on orlo { enabled: passaggio.running; ColorAnimation { duration: 200 } }
    // giorno e notte dello stesso tema sono la stessa immagine con altri colori: la luce passa più piano
    function lenta(x, y) {
        const g = s => /\/span\/(tema\/[^\/]+|colori)\/(giorno|notte)\//.exec(s), p = g(x), q = g(y)
        if (p && q) return p[1] === q[1] && p[2] !== q[2]
        return !!(p || q) && /Mocha OS - /.test(p ? y : x)      // uno dei due momenti può essere l'originale
    }
    function cambia() {
        if (carica || passaggio.running || image === mostrata) return
        const n = flip ? a : b
        passaggio.duration = (lenta(mostrata, image) ? 2600 : 1150) * Kirigami.Units.longDuration / 250
        carica = true; inArrivo = image
        n.source = image
        if (n.status === Image.Ready) mostraNuova()      // già pronta: statusChanged non arriva
    }
    function mostraNuova() {
        if (!carica) return
        carica = false
        mostrata = inArrivo
        leggiAccento()
        k = 0
        flip = !flip
        passaggio.restart()
    }
    // all'accesso la firma «Mocha OS» resta finché lo sfondo non c'è (Plasma aspetta «loading»); mai più di 4 secondi
    function pronto() { if (b.status === Image.Ready || b.status === Image.Error) loading = false }
    Timer { interval: 4000; running: root.loading; onTriggered: root.loading = false }
    onImageChanged: if (mostrata !== "") cambia()
    // se l'immagine non si apre (file spostato o disco non ancora pronto) riprova ogni 20 s
    Timer { interval: 20000; repeat: true
            running: root.carica || (root.flip ? b.status : a.status) === Image.Error
            onTriggered: { const im = root.carica ? (root.flip ? a : b) : (root.flip ? b : a)
                           if (im.status !== Image.Error) return
                           if (root.carica) { root.carica = false; im.source = ""; root.cambia() } else { im.source = ""; im.source = root.image } } }
    NumberAnimation { id: passaggio; target: root; property: "k"; from: 0; to: 1; duration: 1150; easing.type: Easing.InOutCubic
                      onFinished: { if (root.flip) a.source = ""; else b.source = ""; root.cambia() } }
    Item {
        id: stage
        width: root.width; height: root.height
        transformOrigin: Item.Center
        // zoom e scivolamento lenti (periodi 80/130/110 s), con andamento sinusoidale; in pausa restano dove sono
        readonly property bool mosso: root.configuration.Movimento !== false && !root.senzaScheda
        // il margine (scala minima 1,06 = 3% per lato) deve restare più largo dello scivolamento (2,5%), o si scopre il bordo
        scale: mosso ? 1.11 - 0.05 * Math.cos(2 * Math.PI * root.t / 80) : 1
        x: mosso ? -root.width * 0.025 * Math.cos(2 * Math.PI * root.t / 130) : 0
        y: mosso ? -root.height * 0.012 * Math.cos(2 * Math.PI * root.t / 110) : 0
        component Foto: Image {
            property bool nuova           // è quella scelta: si vede da sola a passaggio finito
            anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false
            sourceSize: Qt.size(root.width * 1.16, root.height * 1.16)
            visible: !nuova ? root.k < 1 : root.k >= 1 || root.senzaShader
            opacity: nuova && root.senzaShader ? root.k : 1
            z: nuova ? 1 : 0
        }
        Foto { id: a; nuova: !root.flip; onStatusChanged: if (status === Image.Ready && root.flip) root.mostraNuova() }
        Foto { id: b; nuova: root.flip; onStatusChanged: { root.pronto(); if (status === Image.Ready && !root.flip) root.mostraNuova() } }
        ShaderEffect {
            anchors.fill: parent; z: 2
            visible: root.k < 1 && !root.senzaShader
            property Image source: root.flip ? b : a
            readonly property real k: root.k
            readonly property color orlo: root.orlo
            readonly property rect ritaglio: {
                const w = source.implicitWidth, h = source.implicitHeight
                if (!(w > 0 && h > 0 && width > 0 && height > 0)) return Qt.rect(0, 0, 1, 1)
                const s = Math.max(width / w, height / h), x = width / (w * s), y = height / (h * s)
                return Qt.rect((1 - x) / 2, (1 - y) / 2, x, y)
            }
            fragmentShader: "../shader/luce.frag.qsb"
        }
        Component.onCompleted: { root.loading = root.image !== ""; b.source = root.image; root.mostrata = root.image; root.pronto() }
    }

    // la sera un velo più scuro
    Rectangle { anchors.fill: parent; color: "#11111b"; opacity: root.night ? 0.14 : 0
                Behavior on opacity { NumberAnimation { duration: 4000 } } }

    // nuvole: ombre morbide disegnate una volta sola, poi solo spostate
    Loader {
        active: root.weatherOn && (root.mood === "cloudy" || root.mood === "rain" || root.mood === "storm")
        width: root.width * 2; height: root.height
        x: -root.width * (0.5 + 0.5 * ((root.t / 240) % 1))
        opacity: root.mood === "cloudy" ? 0.9 : 0.6
        sourceComponent: Canvas {
        id: clouds
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onPaint: {
            const g = getContext("2d"); g.reset()
            const blobs = [[0.06, 0.25, 0.32], [0.22, 0.62, 0.4], [0.38, 0.18, 0.3], [0.55, 0.55, 0.42], [0.7, 0.2, 0.33], [0.86, 0.6, 0.38], [0.97, 0.3, 0.3]]
            for (const [bx, by, br] of blobs) {
                for (const off of [0, 0.5]) {   // ripetute a metà larghezza: lo scorrimento non ha cuciture
                    const cx = (bx * 0.5 + off) * width, cy = by * height, r = br * height
                    const grd = g.createRadialGradient(cx, cy, 0, cx, cy, r)
                    grd.addColorStop(0, "rgba(17,17,27,0.30)"); grd.addColorStop(1, "rgba(17,17,27,0)")
                    g.fillStyle = grd; g.fillRect(cx - r, cy - r, 2 * r, 2 * r)
                }
            }
        }
    }
    }

    // sereno di giorno: una lama di luce che attraversa piano
    Rectangle {
        visible: root.weatherOn && root.mood === "clear" && !root.night
        width: root.width * 0.45; height: root.height * 2.2; rotation: 22
        y: -root.height * 0.6
        x: -width + (root.width + width * 2) * ((root.t / 45) % 1)
        opacity: 0.16
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" } GradientStop { position: 0.5; color: "#fff5e0" } GradientStop { position: 1; color: "transparent" } }
    }

    // sereno di notte: stelle che brillano nella parte alta
    Repeater {
        model: root.weatherOn && root.mood === "clear" && root.night ? 70 : 0
        Rectangle {
            required property int index
            readonly property real r: (index * 7919 % 1000) / 1000
            width: 1.5 + r * 2.5; height: width; radius: width / 2; color: "white"
            x: ((index * 4271) % 1000) / 1000 * root.width
            y: ((index * 6151) % 1000) / 1000 * root.height * 0.55
            opacity: 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(root.t * (0.8 + r * 1.6) + index))
        }
    }

    // pioggia e temporale
    Repeater {
        model: root.weatherOn && (root.mood === "rain" || root.mood === "storm") ? 5 : 0
        Strato {
            required property int index
            quale: index; numero: root.mood === "storm" ? 26 : 18; secondi: 0.75 + index * 0.13
            goccia: Rectangle {
                readonly property real r: parent ? parent.r : 0
                width: 1.6; height: 30 + r * 34; radius: 1
                color: "#cdd6f4"; opacity: 0.14 + r * 0.2; rotation: 12
            }
        }
    }
    Rectangle {
        anchors.fill: parent; color: "#ffffff"; opacity: 0
        SequentialAnimation on opacity {
            running: root.weatherOn && root.mood === "storm" && !root.fermo; loops: Animation.Infinite
            PauseAnimation { duration: 9000 + Math.random() * 12000 }
            NumberAnimation { to: 0.22; duration: 60 } NumberAnimation { to: 0; duration: 140 }
            NumberAnimation { to: 0.14; duration: 50 } NumberAnimation { to: 0; duration: 420 }
        }
    }
    // neve: gli strati lenti hanno i fiocchi piccoli, sembrano più lontani
    Repeater {
        model: root.weatherOn && root.mood === "snow" ? 6 : 0
        Strato {
            id: falda
            required property int index
            quale: index; numero: 18; secondi: 8 + index * 1.5; dondola: 30
            goccia: Rectangle {
                readonly property real r: Math.max(0, Math.min(1, (parent ? parent.r : 0) * 0.4 + 0.6 - falda.index * 0.12))
                width: 3 + r * 6; height: width; radius: width / 2
                color: "white"; opacity: 0.4 + r * 0.45
            }
        }
    }
    // nebbia
    Repeater {
        model: root.weatherOn && root.mood === "fog" ? 2 : 0
        Rectangle {
            required property int index
            width: root.width * 1.6; height: root.height * 0.6; y: root.height * (0.2 + index * 0.3)
            opacity: 0.3
            x: -root.width * 0.3 + root.width * 0.25 * root.wave(70 + index * 25, index * 0.3)
            gradient: Gradient { orientation: Gradient.Vertical
                GradientStop { position: 0; color: "transparent" } GradientStop { position: 0.5; color: "#bac2de" } GradientStop { position: 1; color: "transparent" } }
        }
    }
}
