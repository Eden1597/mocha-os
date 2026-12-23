import QtQuick
import QtCore
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

// Sfondo vivo di Mocha OS: la stessa immagine scelta da rotazione e Studio, con
//  - un movimento lento ma visibile (zoom e scivolamento), 30 passi al secondo: si sposta di pochi pixel al secondo, di più non si vede
//    e a piena frequenza (144-240 Hz) teneva occupati Plasma e KWin anche a computer fermo
//  - si ferma quando una finestra a tutto schermo o ingrandita copre lo schermo
//  - un effetto per ogni tempo: pioggia, temporale, neve, nebbia, nuvole, stelle (sereno di notte), luce (sereno di giorno)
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
    Timer { interval: 33; repeat: true
            running: !root.coperto && (root.moving || (root.weatherOn && root.mood !== "snow"))
            onRunningChanged: root.ultimo = 0
            onTriggered: { const o = Date.now(); root.t += root.ultimo ? Math.min(0.05, (o - root.ultimo) / 1000) : 0.033; root.ultimo = o } }
    function wave(period, phase) { return Math.sin(2 * Math.PI * (t / period + (phase || 0))) }

    Rectangle { anchors.fill: parent; color: "#11111b" }

    // Due immagini, una sopra l'altra: «a» sotto e sempre piena, «b» sopra. Per cambiare si carica quella nascosta e,
    // quando è pronta, sfuma solo «b»: così a metà passaggio non si intravede il fondo scuro.
    property bool flip: true              // true: si vede b
    property bool carica: false           // l'immagine nascosta si sta aprendo
    property string mostrata: ""
    property string inArrivo: ""
    // giorno e notte dello stesso tema sono la stessa immagine con altri colori: passano piano dall'uno all'altro
    function lenta(x, y) { const t = s => { const m = /\/span\/tema\/([^\/]+)\/|Mocha OS - /.exec(s); return m ? m[1] || "originale" : "" }
                           const p = t(x), q = t(y); return p !== "" && q !== "" && (p === q || p === "originale" || q === "originale") }
    function cambia() {
        if (carica || drop.running || image === mostrata) return
        const n = flip ? a : b
        passaggio.duration = lenta(mostrata, image) ? 6000 : 1200
        carica = true; inArrivo = image
        n.source = image
        if (n.status === Image.Ready) mostraNuova()      // già pronta: statusChanged non arriva
    }
    function mostraNuova() {
        if (!carica) return
        carica = false
        mostrata = inArrivo
        flip = !flip
        drop.restart()
    }
    onImageChanged: if (mostrata !== "") cambia()
    // se l'immagine non si apre (file spostato o disco non ancora pronto) riprova ogni 20 s
    Timer { interval: 20000; repeat: true
            running: root.carica || (root.flip ? b.status : a.status) === Image.Error
            onTriggered: { const im = root.carica ? (root.flip ? a : b) : (root.flip ? b : a)
                           if (im.status !== Image.Error) return
                           if (root.carica) { root.carica = false; im.source = ""; root.cambia() } else { im.source = ""; im.source = root.image } } }
    Timer { id: drop; interval: passaggio.duration + 300
            onTriggered: { if (root.flip) a.source = ""; else b.source = ""; root.cambia() } }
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
        Image { id: a; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false
                sourceSize: Qt.size(root.width * 1.16, root.height * 1.16)
                onStatusChanged: if (status === Image.Ready && root.flip) root.mostraNuova() }
        Image { id: b; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false
                sourceSize: Qt.size(root.width * 1.16, root.height * 1.16); opacity: root.flip ? 1 : 0
                onStatusChanged: if (status === Image.Ready && !root.flip) root.mostraNuova()
                Behavior on opacity { NumberAnimation { id: passaggio; duration: 1200; easing.type: Easing.InOutSine } } }
        Component.onCompleted: { b.source = root.image; root.mostrata = root.image }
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
        model: root.weatherOn && (root.mood === "rain" || root.mood === "storm") ? (root.mood === "storm" ? 130 : 90) : 0
        Rectangle {
            readonly property real r: Math.random()
            width: 1.6; height: 30 + r * 34; radius: 1
            color: "#cdd6f4"; opacity: 0.14 + r * 0.2; rotation: 12
            x: Math.random() * root.width
            NumberAnimation on y { from: -90 - Math.random() * root.height; to: root.height + 90
                                   duration: 850 + Math.random() * 650; loops: Animation.Infinite; running: root.live; paused: running && root.coperto }
        }
    }
    Rectangle {
        anchors.fill: parent; color: "#ffffff"; opacity: 0
        SequentialAnimation on opacity {
            running: root.weatherOn && root.mood === "storm" && !root.coperto; loops: Animation.Infinite
            PauseAnimation { duration: 9000 + Math.random() * 12000 }
            NumberAnimation { to: 0.22; duration: 60 } NumberAnimation { to: 0; duration: 140 }
            NumberAnimation { to: 0.14; duration: 50 } NumberAnimation { to: 0; duration: 420 }
        }
    }
    // neve
    Repeater {
        model: root.weatherOn && root.mood === "snow" ? 110 : 0
        Rectangle {
            readonly property real r: Math.random()
            width: 3 + r * 6; height: width; radius: width / 2
            color: "white"; opacity: 0.4 + r * 0.45
            property real x0: Math.random() * root.width
            x: x0 + Math.sin(y / 90 + r * 6) * 30
            NumberAnimation on y { from: -20 - Math.random() * root.height; to: root.height + 20
                                   duration: 8000 + Math.random() * 8000; loops: Animation.Infinite; running: root.live; paused: running && root.coperto }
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
