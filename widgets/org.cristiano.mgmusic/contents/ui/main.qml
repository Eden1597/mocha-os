import QtQuick
import org.kde.kirigami as Kirigami
import QtCore
import QtQuick.Layouts
import QtQuick.Effects
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.private.mpris as Mpris
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Musica — si adatta allo spazio che gli dai:
//  - piccolo (forma classica): copertina, titolo, avanzamento e comandi; clic sulla copertina = testo in un pannello
//  - grande e alto: copertina grande in alto, sotto i comandi e, se c'e' spazio, il testo che scorre
//  - grande e largo: a sinistra copertina e comandi, a destra il testo sincronizzato
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgmusic #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    Plasmoid.contextualActions: [
        PlasmaCore.Action { text: Lingua.t("App per la musica…"); icon.name: "applications-multimedia"; onTriggered: root.scegliApp() }
    ]
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    Mpris.Mpris2Model { id: mpris }
    readonly property var player: mpris.currentPlayer
    readonly property bool has: !!player && (player.track || "") !== ""
    readonly property bool playing: !!player && player.playbackStatus === Mpris.PlaybackStatus.Playing
    readonly property string art: has ? (player.artUrl || "") : ""
    readonly property string codeDir: Qt.resolvedUrl("../code/").toString().replace("file://", "")
    // app musicale in uso, scelta in Mocha Studio (widget-musica.json) o automatica: ▶ la avvia in sottofondo quando non suona niente
    property string musicApp: ""
    property string musicAppName: ""
    property string dove: ""                // dove si apre un brano della ricerca
    property string confMusica: "?"
    property int giri: 0
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: giri = 59
    property string errore: ""
    property bool starting: false
    function sh(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'" }
    P5Support.DataSource {
        id: appRun; engine: "executable"
        onNewData: (s, d) => {
            if (s.indexOf(" attuale") >= 0) {
                try { const a = JSON.parse(d["stdout"] || "{}"); root.musicApp = a.id || ""; root.musicAppName = a.name || ""; root.dove = a.dove || "" } catch (e) {}
            } else root.starting = false
            disconnectSource(s)
        }
    }
    Timer {
        id: leggiScelta
        interval: 5000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            const x = new XMLHttpRequest()
            try {
                x.open("GET", StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.config/mochaglass/widget-musica.json", false); x.send()
            } catch (e) {}
            // si richiede quando cambia la scelta, e ogni 5 minuti: un'app installata nel frattempo si prende da sola
            const c = x.responseText || ""
            if (c !== root.confMusica || ++root.giri % 60 === 0) {
                root.confMusica = c
                appRun.connectSource("python3 " + root.sh(root.codeDir + "musica_app.py") + " attuale #" + Date.now())
            }
        }
    }
    // scelta dell'app predefinita, dal widget: elenco delle app installate, un clic e vale subito
    property var appMusicali: []
    readonly property string appScelta: { try { return String(JSON.parse(confMusica).app ?? "auto") } catch (e) { return "auto" } }
    P5Support.DataSource {
        id: appElenco; engine: "executable"
        onNewData: (s, d) => {
            if (s.indexOf(" elenco ") >= 0) { try { root.appMusicali = JSON.parse(d["stdout"] || "[]") } catch (e) {} }
            else leggiScelta.triggered()
            disconnectSource(s)
        }
    }
    function scegliApp() {
        searchWin.visible = false
        appElenco.connectSource("python3 " + sh(codeDir + "musica_app.py") + " elenco #" + Date.now())
        appsWin.visible = true
    }
    function usaApp(id) {
        appElenco.connectSource("python3 " + sh(codeDir + "musica_app.py") + " scegli " + sh(id) + " #" + Date.now())
        appsWin.visible = false
    }
    function startApp() { starting = true; appRun.connectSource("python3 " + sh(codeDir + "musica_app.py") + " avvia #" + Date.now()) }
    // ricerca: il widget interroga il catalogo e mostra i risultati; un clic li fa suonare nell'app, in sottofondo
    property string query: ""
    property bool cercando: false
    property var found: ({ brani: [], album: [], playlist: [], artisti: [] })
    property string tab: "brani"
    property string loadingId: ""
    function searchApp(t) {
        query = t; cercando = true; errore = ""; found = ({ brani: [], album: [], playlist: [], artisti: [] })
        searchWin.visible = true
        srch.connectSource("python3 " + sh(codeDir + "musica_app.py") + " risultati " + sh(t) + " #" + Date.now())
    }
    function playResult(x) {
        loadingId = (x.v || "") + (x.list || ""); errore = ""
        srch.connectSource("python3 " + sh(codeDir + "musica_app.py") + " suona " + sh(x.v || "") + " " + sh(x.list || "") + " " + sh(x.titolo || "") + " " + sh((x.sotto || "").split(" • ")[0]) + " #" + Date.now())
    }
    P5Support.DataSource {
        id: srch; engine: "executable"
        onNewData: (s, d) => {
            if (s.indexOf(" risultati ") >= 0) {
                try {
                    const r = JSON.parse(d["stdout"] || "{}")
                    root.found = r
                    if (!(r[root.tab] || []).length) root.tab = ["brani", "album", "playlist", "artisti"].find(k => (r[k] || []).length) || "brani"
                } catch (e) {}
                root.cercando = false
            } else {
                root.loadingId = ""
                let ok = false
                try { ok = !!JSON.parse(d["stdout"] || "{}").ok } catch (e) {}
                if (ok) searchWin.visible = false
                else root.errore = Lingua.t("%1 non ha risposto: riprova", root.musicAppName || Lingua.t("L'app"))
            }
            disconnectSource(s)
        }
    }
    function openApp() { appRun.connectSource("gtk-launch " + sh(musicApp) + " #" + Date.now()) }
    Timer { running: root.starting; interval: 25000; onTriggered: root.starting = false }

    property string coverHex: ""
    readonly property color tint: coverHex !== "" ? coverHex : acc.color
    P5Support.DataSource {
        id: cc; engine: "executable"
        onNewData: (s, d) => { root.coverHex = (d["stdout"] || "").trim(); disconnectSource(s) }
    }
    onArtChanged: {
        coverHex = ""
        if (art !== "") cc.connectSource("python3 '" + codeDir + "covercolor.py' '" + art.replace(/'/g, "'\\''") + "'")
    }
    // posizione: molte app (browser, app web) non la aggiornano mentre suonano, quindi la si calcola
    // dal tempo trascorso dall'ultimo valore noto, e ogni tanto la si richiede per riallinearsi
    property real basePos: 0
    property real baseAt: 0
    property real tick: 0
    function rebase() { basePos = has && player ? player.position : 0; baseAt = Date.now(); tick = baseAt }
    Connections { target: root.player; ignoreUnknownSignals: true; function onPositionChanged() { root.rebase() } }
    onPlayingChanged: { if (has) player.updatePosition(); rebase() }
    onPlayerChanged: rebase()
    Timer { interval: 250; running: root.playing; repeat: true; onTriggered: root.tick = Date.now() }
    Timer { interval: 5000; running: root.playing; repeat: true; onTriggered: if (root.player) root.player.updatePosition() }
    readonly property real pos: !has || !player ? 0 : !playing ? player.position
                                : Math.min(player.length > 0 ? player.length : Infinity, basePos + (tick - baseAt) * 1000 * (player.rate || 1))
    function fmt(us) { const s = Math.max(0, Math.floor(us / 1e6)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") }

    component Btn: Item {
        id: b
        property string icon
        property bool primary: false
        property real s: 1
        signal clicked()
        width: (primary ? 44 : 34) * s; height: width
        Rectangle {
            anchors.fill: parent; radius: width / 2
            color: b.primary ? "white" : Qt.rgba(1, 1, 1, ma.containsMouse ? 0.18 : 0)
            scale: ma.pressed ? 0.92 : (ma.containsMouse && b.primary ? 1.05 : 1)
            Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        }
        Glyph { anchors.centerIn: parent; name: b.icon; width: (b.primary ? 20 : 18) * b.s; height: width; tint: b.primary ? "#11111b" : "white" }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: b.clicked() }
        opacity: enabled ? 1 : 0.35
    }

    // copertina arrotondata; al passaggio mostra cosa fa il clic (testo o video)
    component Cover: Item {
        id: cv
        property real s: 1
        property real r: 14 * s
        property string hint: root.isVideo ? "view-fullscreen-symbolic" : "view-media-lyrics"
        signal clicked()
        Image { id: cimg; anchors.fill: parent; source: root.art; fillMode: Image.PreserveAspectCrop; visible: false; asynchronous: true
                sourceSize: Qt.size(Math.max(256, cv.width * 2), Math.max(256, cv.width * 2)) }
        Rectangle { id: cmask; anchors.fill: parent; radius: cv.r; visible: false; layer.enabled: true }
        // ombra sotto le copertine grandi (a parte: insieme alla maschera perderebbe gli angoli tondi)
        Rectangle { anchors.fill: parent; radius: cv.r; color: "black"; visible: cv.width > 120 && cimg.status === Image.Ready
                    layer.enabled: visible; layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#90000000"; shadowBlur: 1.0; shadowVerticalOffset: 8 * cv.s; autoPaddingEnabled: true } }
        MultiEffect { anchors.fill: parent; source: cimg; maskEnabled: true; maskSource: cmask; visible: cimg.status === Image.Ready }
        Rectangle {
            anchors.fill: parent; radius: cv.r; visible: cimg.status !== Image.Ready
            color: Qt.rgba(1, 1, 1, 0.08)
            Glyph { anchors.centerIn: parent; name: "media-optical-audio"; width: Math.min(30 * cv.s, cv.width * 0.4); height: width; tint: Qt.rgba(1, 1, 1, 0.55) }
        }
        Press { id: cpress; anchors.fill: parent; radius: cv.r; pad: 0; enabled: root.has && cv.hint !== ""; onClicked: cv.clicked() }
        Rectangle {
            anchors.fill: parent; radius: cv.r; color: Qt.rgba(0, 0, 0, 0.45); visible: cv.hint !== ""
            opacity: cpress.containsMouse ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            Glyph { anchors.centerIn: parent; width: Math.min(26 * cv.s, cv.width * 0.35); height: width; tint: "white"; name: cv.hint }
        }
    }

    // nome dell'app, titolo e artista
    component Info: Column {
        id: inf
        property real s: 1
        property int align: Text.AlignLeft
        property real titleSize: 16
        spacing: 2 * s
        Txt {
            id: appName
            width: parent.width; size: 12 * inf.s; font.weight: Font.Bold; font.letterSpacing: 0.8 * inf.s; horizontalAlignment: inf.align
            text: (root.has ? (root.player.identity || Lingua.t("In riproduzione")) + (root.isVideo ? " · " + Lingua.t("Video") : root.media.video ? " · " + Lingua.t("Brano") : "") : Lingua.t("Musica")).toUpperCase()
            color: Qt.lighter(root.tint, 1.25)
            // clic sul nome dell'app: la porta in primo piano
            Press { width: Math.min(parent.width, appName.contentWidth + 8 * inf.s); height: parent.height
                    x: inf.align === Text.AlignHCenter ? (parent.width - width) / 2 : -4 * inf.s; radius: 5 * inf.s; pad: 0
                    enabled: root.has && root.player.canRaise; onClicked: root.player.Raise() }
            // lente: cerca un brano anche mentre ne suona un altro
            Item {
                visible: root.has && inf.align === Text.AlignLeft
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                width: 22 * inf.s; height: width
                Glyph { anchors.centerIn: parent; name: "search"; width: 13 * inf.s; height: width; tint: "white"; opacity: lens.containsMouse ? 1 : 0.6 }
                Press { id: lens; anchors.fill: parent; radius: width / 2; pad: 0; onClicked: { searchWin.visible = true; searchWin.focusField() } }
            }
        }
        Txt { width: parent.width; size: inf.titleSize * inf.s; font.weight: Font.DemiBold; horizontalAlignment: inf.align
              text: root.has ? root.player.track : Lingua.t("Niente in riproduzione") }
        // niente in riproduzione: quale app parte con ▶; un clic per cambiarla
        Item {
            visible: !root.has && !root.starting && root.confMusica !== "?"
            width: parent.width; height: appRiga.height
            Row {
                id: appRiga; spacing: 4 * inf.s
                x: inf.align === Text.AlignHCenter ? (parent.width - width) / 2 : 0
                Txt { id: appTesto; size: 13 * inf.s; alpha: 0.72; width: Math.min(implicitWidth, inf.width - 20 * inf.s)
                      text: root.musicAppName ? Lingua.t("App: %1", root.musicAppName) : Lingua.t("Scegli l'app") }
                Glyph { anchors.verticalCenter: parent.verticalCenter; name: "arrow-down"; width: 12 * inf.s; height: width; opacity: 0.72 }
            }
            Press { anchors.fill: appRiga; radius: 5 * inf.s; pad: 3 * inf.s; onClicked: root.scegliApp()
                    Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Cambia l'app per la musica") }
        }
        Txt { visible: root.has || root.starting; width: parent.width; size: 13 * inf.s; alpha: 0.65; horizontalAlignment: inf.align
              text: root.has ? (root.player.artist || "") + (root.player.album && inf.titleSize > 16 ? " — " + root.player.album : "") : root.starting ? Lingua.t("Un attimo…") : "" }
    }

    // barra ondulata: la parte gia' ascoltata ondeggia mentre suona, torna dritta in pausa
    component Progress: Item {
        id: bar
        property real s: 1
        height: 18 * s; visible: root.has && root.player.length > 0
        readonly property real frac: dragging ? dragFrac : (root.has && root.player.length > 0 ? Math.min(1, root.pos / root.player.length) : 0)
        property bool dragging: false
        property real dragFrac: 0
        property real shown: frac
        Behavior on shown { enabled: !bar.dragging; NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        property real amp: root.playing ? 1 : 0
        Behavior on amp { NumberAnimation { duration: 500 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutQuad } }
        property real phase: 0
        NumberAnimation on phase { from: 0; to: Math.PI * 2; duration: 1300; loops: Animation.Infinite; running: root.playing && bar.visible }
        onShownChanged: wave.requestPaint(); onAmpChanged: wave.requestPaint(); onPhaseChanged: wave.requestPaint()
        Canvas {
            id: wave
            anchors.fill: parent
            onWidthChanged: requestPaint()
            onPaint: {
                const c = getContext("2d"), w = width, h = height, mid = h / 2, s = bar.s
                const lw = 3.2 * s, A = 2.6 * s * bar.amp, k = Math.PI * 2 / (22 * s)
                const x = Math.max(0, Math.min(w, w * bar.shown)), gap = 5 * s
                c.reset(); c.lineCap = "round"; c.lineWidth = lw
                if (x + gap < w - lw / 2) {
                    c.strokeStyle = Qt.rgba(1, 1, 1, 0.22)
                    c.beginPath(); c.moveTo(x + gap, mid); c.lineTo(w - lw / 2, mid); c.stroke()
                }
                if (x - gap > lw / 2) {
                    c.strokeStyle = "white"; c.beginPath()
                    for (let px = lw / 2; px <= x - gap; px += 1) {
                        const y = mid + A * Math.sin(px * k - bar.phase)
                        if (px === lw / 2) c.moveTo(px, y); else c.lineTo(px, y)
                    }
                    c.stroke()
                }
                c.fillStyle = "white"; c.beginPath()
                const tw = 4 * s, th = (bar.dragging ? 18 : 14) * s
                c.roundedRect(x - tw / 2, mid - th / 2, tw, th, tw / 2, tw / 2); c.fill()
            }
        }
        MouseArea {
            anchors.fill: parent; enabled: root.has && root.player.canSeek
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onPressed: m => { bar.dragging = true; bar.dragFrac = Math.max(0, Math.min(1, m.x / width)) }
            onPositionChanged: m => { if (pressed) { bar.dragFrac = Math.max(0, Math.min(1, m.x / width)); wave.requestPaint() } }
            onReleased: { root.player.position = root.player.length * bar.dragFrac; root.rebase(); bar.dragging = false }
            onCanceled: bar.dragging = false
        }
    }

    // tempo trascorso, indietro / play-pausa / avanti, durata.
    // Senza niente in riproduzione: cerca / avvia l'app musicale scelta (in sottofondo) / apri l'app
    component Controls: Item {
        id: ctl
        property real s: 1
        property bool searching: false
        height: 44 * s
        Txt { anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; size: 12 * ctl.s; alpha: 0.6; text: root.has ? root.fmt(root.pos) : ""; visible: !ctl.searching }
        Row {
            anchors.centerIn: parent; spacing: 14 * ctl.s
            visible: !ctl.searching
            Btn { s: ctl.s; icon: root.has ? "media-skip-backward" : "search"; anchors.verticalCenter: parent.verticalCenter
                  enabled: root.has ? root.player.canGoPrevious : true
                  onClicked: root.has ? root.player.Previous() : (searchWin.visible = true, searchWin.focusField()) }
            Btn { s: ctl.s; primary: true; icon: root.playing ? "media-playback-pause" : "media-playback-start"
                  onClicked: root.has ? root.player.PlayPause() : root.startApp() }
            Btn { s: ctl.s; icon: root.has ? "media-skip-forward" : "window-new"; anchors.verticalCenter: parent.verticalCenter
                  enabled: root.has ? root.player.canGoNext : root.musicApp !== ""
                  onClicked: root.has ? root.player.Next() : root.openApp() }
        }
        // ricerca nell'app (Invio cerca, Esc chiude)
        Rectangle {
            visible: ctl.searching
            anchors.fill: parent; anchors.topMargin: 4 * ctl.s; anchors.bottomMargin: 4 * ctl.s
            radius: height / 2; color: Qt.rgba(1, 1, 1, 0.14); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.22)
            Glyph { id: sIcon; anchors.left: parent.left; anchors.leftMargin: 12 * ctl.s; anchors.verticalCenter: parent.verticalCenter
                    name: "search"; width: 16 * ctl.s; height: width; tint: "white" }
            TextInput {
                id: field
                anchors.left: sIcon.right; anchors.leftMargin: 8 * ctl.s; anchors.right: parent.right; anchors.rightMargin: 14 * ctl.s
                anchors.verticalCenter: parent.verticalCenter
                color: "white"; font.pixelSize: 13 * ctl.s * Math.max(1, Math.min(1.3, Kirigami.Theme.defaultFont.pointSize / 10)); clip: true; selectByMouse: true
                Txt { anchors.verticalCenter: parent.verticalCenter; visible: !field.text; size: 13 * ctl.s; alpha: 0.6
                      text: Lingua.t("Cerca un brano, un album…") }
                Keys.onEscapePressed: { text = ""; ctl.searching = false }
                onAccepted: { if (text.trim()) root.searchApp(text.trim()); text = ""; ctl.searching = false }
                onActiveFocusChanged: if (!activeFocus && !text) ctl.searching = false
            }
        }
        Txt { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; size: 12 * ctl.s; alpha: 0.6; text: root.has && root.player.length > 0 ? root.fmt(root.player.length) : ""; visible: !ctl.searching }
    }

    // testo che scorre con la canzone; clic su una riga = salta li'
    component LyricsPane: Item {
        id: lp
        property real s: 1
        property int align: Text.AlignLeft
        Txt {
            anchors.centerIn: parent; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
            visible: !root.has || !root.lyrics || root.lyrics.lines.length === 0
            text: !root.has ? "" : !root.lyrics ? Lingua.t("Cerco il testo…") : (root.lyrics.error || Lingua.t("Testo non trovato")); size: 14 * lp.s; alpha: 0.6
        }
        ListView {
            id: lines
            anchors.fill: parent
            clip: true
            model: root.has && root.lyrics ? root.lyrics.lines : []
            // la riga cantata scivola a un terzo dell'altezza (scorrimento fatto a mano: piu' affidabile
            // dell'highlight della ListView, che si perde quando arriva un testo nuovo)
            function follow(animated) {
                if (!root.lyrics || !root.lyrics.synced || root.lineNow < 0 || count === 0 || height <= 0) return
                const from = contentY
                positionViewAtIndex(root.lineNow, ListView.Beginning)
                const to = Math.max(originY, Math.min(contentY - height * 0.33, originY + contentHeight - height))
                contentY = from
                if (animated) { glide.to = to; glide.restart() } else contentY = to
            }
            NumberAnimation { id: glide; target: lines; property: "contentY"; duration: 450 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
            onCountChanged: Qt.callLater(() => lines.follow(false))
            onHeightChanged: Qt.callLater(() => lines.follow(false))
            Connections { target: root; function onLineNowChanged() { lines.follow(true) } }
            spacing: 8 * lp.s
            layer.enabled: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: fadeMask; maskThresholdMin: 0.0; maskSpreadAtMin: 0.0 }
            delegate: Txt {
                required property var modelData
                required property int index
                readonly property bool sincro: !!root.lyrics && root.lyrics.synced === true      // al cambio di brano il testo sparisce prima delle sue righe
                readonly property bool sung: sincro && index === root.lineNow
                width: ListView.view.width; wrapMode: Text.WordWrap; horizontalAlignment: lp.align
                text: modelData.text === "" ? "♪" : modelData.text
                size: (sincro ? 19 : 15) * lp.s
                font.weight: sincro ? Font.Bold : Font.Normal
                alpha: !sincro ? 0.85 : sung ? 1 : (index < root.lineNow ? 0.35 : 0.5)
                scale: sung ? 1.04 : 1; transformOrigin: lp.align === Text.AlignHCenter ? Item.Center : Item.Left
                Behavior on alpha { NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250 } }
                Behavior on scale { NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                MouseArea {
                    anchors.fill: parent; enabled: sincro && !!root.player && root.player.canSeek
                    cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: { root.player.position = modelData.t * 1000; root.rebase() }
                }
            }
        }
        Item {
            id: fadeMask; anchors.fill: lines; visible: false; layer.enabled: true
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "transparent" }
                    GradientStop { position: 0.12; color: "white" }
                    GradientStop { position: 0.85; color: "white" }
                    GradientStop { position: 1.0; color: "transparent" }
                }
            }
        }
    }

    // audio o video? (code/media.py now): decide cosa fa il clic sulla copertina
    property var media: ({ kind: "audio" })
    function q(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'" }
    P5Support.DataSource {
        id: probe; engine: "executable"
        onNewData: (src, d) => { try { root.media = JSON.parse(d["stdout"] || "{}") } catch (e) { root.media = { kind: "audio" } } disconnectSource(src) }
    }
    readonly property string trackKey: has ? (player.track + "|" + (player.artist || "") + "|" + art) : ""
    onTrackKeyChanged: {
        media = { kind: "audio" }
        if (trackKey !== "") probe.connectSource("python3 " + q(codeDir + "media.py") + " now " + q(player.track))
        lyrics = null
        if (lyricsWin.visible || lyricsShown) loadLyrics()
    }
    // il widget grande mostra il testo da solo: lo carica appena c'e' spazio per farlo vedere
    property bool lyricsShown: false
    onLyricsShownChanged: if (lyricsShown && has && !lyrics) loadLyrics()
    readonly property bool isVideo: media.kind === "video"
    P5Support.DataSource { id: launcher; engine: "executable"; onNewData: s => disconnectSource(s) }
    function openVideo() {
        const start = Math.floor(pos / 1e6)
        const v = media.video || media          // una canzone di YouTube ha il video come alternativa
        if (v.source === "youtube" || v.source === "file") {
            const what = v.source === "youtube" ? "--youtube " + q(v.id) : "--file " + q(v.path)
            launcher.connectSource("setsid -f python3 " + q(codeDir + "videowin.py") + " " + what + " --start " + start
                                   + " --service " + q(media.service || "") + " # " + Date.now())
        } else if (player.canRaise) player.Raise()
    }
    function coverClicked() {
        if (!has) return
        if (isVideo) openVideo()
        else { lyricsWin.visible = !lyricsWin.visible; if (lyricsWin.visible && !lyrics) loadLyrics() }
    }

    // testi sincronizzati (code/media.py lyrics, da LRCLIB)
    property var lyrics: null            // {synced, lines:[{t,text}]} oppure null mentre si cerca
    P5Support.DataSource {
        id: lyr; engine: "executable"
        onNewData: (src, d) => { try { root.lyrics = JSON.parse(d["stdout"] || "{}") } catch (e) { root.lyrics = { synced: false, lines: [] } } disconnectSource(src) }
    }
    function loadLyrics() {
        lyrics = null
        if (has) lyr.connectSource("python3 " + q(codeDir + "media.py") + " lyrics " + q(player.artist || "") + " " + q(player.track)
                                   + " " + Math.round((player.length || 0) / 1e6))
    }
    readonly property int lineNow: {
        if (!lyrics || !lyrics.synced) return -1
        const ms = pos / 1000 + 250
        let i = -1
        for (let k = 0; k < lyrics.lines.length; k++) { if (lyrics.lines[k].t <= ms) i = k; else break }
        return i
    }

    // pannello del testo per il widget piccolo
    PlasmaCore.Dialog {
        id: lyricsWin
        visible: false
        visualParent: root.fullRepresentationItem
        location: PlasmaCore.Types.LeftEdge
        hideOnWindowDeactivate: true
        mainItem: Item {
            width: 380; height: 470
            Row {
                id: head
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                spacing: 14
                Cover { width: 84; height: 84; r: 16; hint: "" }
                Column {
                    width: parent.width - 98; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    Txt { width: parent.width; text: Lingua.t("TESTO"); size: 12; font.weight: Font.Bold; font.letterSpacing: 0.8; color: Qt.lighter(root.tint, 1.25) }
                    Txt { width: parent.width; text: root.has ? root.player.track : ""; size: 16; font.weight: Font.DemiBold; maximumLineCount: 2; wrapMode: Text.Wrap }
                    Txt { width: parent.width; text: root.has ? (root.player.artist || "") : ""; size: 13; alpha: 0.65 }
                    VideoChip { s: 1; onClicked: lyricsWin.visible = false }
                }
            }
            LyricsPane { anchors.left: parent.left; anchors.right: parent.right; anchors.top: head.bottom; anchors.bottom: parent.bottom; anchors.topMargin: 16 }
        }
    }

    // risultati della ricerca: si apre dal widget, schede per categoria, un clic fa suonare
    PlasmaCore.Dialog {
        id: searchWin
        visible: false
        visualParent: root.fullRepresentationItem
        location: PlasmaCore.Types.Floating
        hideOnWindowDeactivate: true
        flags: Qt.WindowStaysOnTopHint
        function focusField() { sField.forceActiveFocus(); sField.selectAll() }
        onVisibleChanged: if (visible) { sPanel.opacity = 0; sPanel.scale = 0.92; sOpen.restart(); focusField() }
        mainItem: Item {
            id: sPanel
            width: 420; height: 520
            transformOrigin: Item.Top
            ParallelAnimation {
                id: sOpen
                NumberAnimation { target: sPanel; property: "opacity"; to: 1; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
                NumberAnimation { target: sPanel; property: "scale"; to: 1; duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutBack; easing.overshoot: 1.3 }
            }
            // campo di ricerca
            Rectangle {
                id: sBox
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                height: 42; radius: 21
                color: Qt.rgba(1, 1, 1, 0.12); border.width: 1; border.color: sField.activeFocus ? Qt.lighter(root.tint, 1.3) : Qt.rgba(1, 1, 1, 0.18)
                Behavior on border.color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                Glyph { id: sIco; anchors.left: parent.left; anchors.leftMargin: 14; anchors.verticalCenter: parent.verticalCenter
                        name: "search"; width: 17; height: width; tint: "white" }
                TextInput {
                    id: sField
                    anchors.left: sIco.right; anchors.leftMargin: 10; anchors.right: parent.right; anchors.rightMargin: 16
                    anchors.verticalCenter: parent.verticalCenter
                    color: "white"; font.pixelSize: 15 * Math.max(1, Math.min(1.3, Kirigami.Theme.defaultFont.pointSize / 10)); clip: true; selectByMouse: true; selectionColor: Qt.alpha(root.tint, 0.6)
                    text: root.query
                    Txt { anchors.verticalCenter: parent.verticalCenter; visible: !sField.text; size: 15; alpha: 0.6; text: Lingua.t("Brani, album, artisti…") }
                    Keys.onEscapePressed: searchWin.visible = false
                    onAccepted: if (text.trim()) root.searchApp(text.trim())
                }
            }
            // schede
            Row {
                id: sTabs
                anchors.top: sBox.bottom; anchors.topMargin: 12; anchors.left: parent.left
                spacing: 6
                Repeater {
                    model: [["brani", Lingua.t("Brani")], ["album", Lingua.t("Album")], ["playlist", Lingua.t("Playlist")], ["artisti", Lingua.t("Artisti")]]
                    delegate: Item {
                        required property var modelData
                        readonly property bool on: root.tab === modelData[0]
                        width: tl.implicitWidth + 26; height: 30
                        Rectangle { anchors.fill: parent; radius: height / 2
                                    color: parent.on ? Qt.rgba(root.tint.r, root.tint.g, root.tint.b, 0.55) : Qt.rgba(1, 1, 1, tp.containsMouse ? 0.14 : 0.07)
                                    Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } } }
                        Txt { id: tl; anchors.centerIn: parent; size: 13; font.weight: parent.on ? Font.DemiBold : Font.Normal
                              text: modelData[1] }
                        Press { id: tp; anchors.fill: parent; radius: height / 2; pad: 0; onClicked: root.tab = parent.modelData[0] }
                    }
                }
            }
            // elenco
            ListView {
                id: sList
                anchors.top: sTabs.bottom; anchors.topMargin: 10; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: sPiede.top; anchors.bottomMargin: 6
                clip: true; spacing: 2
                model: root.found[root.tab] || []
                boundsBehavior: Flickable.StopAtBounds
                add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 180 * Kirigami.Units.longDuration / 250 } }
                populate: Transition { id: pop
                    SequentialAnimation {
                        PropertyAction { property: "opacity"; value: 0 }
                        PauseAnimation { duration: pop.ViewTransition.index * 35 }
                        ParallelAnimation {
                            NumberAnimation { property: "opacity"; to: 1; duration: 240 * Kirigami.Units.longDuration / 250 }
                            NumberAnimation { property: "x"; from: 18; to: 0; duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
                        }
                    }
                }
                delegate: Item {
                    id: rw
                    required property var modelData
                    readonly property bool tondo: root.tab === "artisti"
                    readonly property bool busy: root.loadingId !== "" && root.loadingId === (modelData.v || "") + (modelData.list || "")
                    width: sList.width; height: 60
                    Rectangle { anchors.fill: parent; radius: 12; color: Qt.rgba(1, 1, 1, rp.containsMouse ? 0.1 : 0)
                                Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } } }
                    Item {
                        id: th
                        anchors.left: parent.left; anchors.leftMargin: 8; anchors.verticalCenter: parent.verticalCenter
                        width: 46; height: 46
                        Image { id: thi; anchors.fill: parent; source: rw.modelData.img || ""; fillMode: Image.PreserveAspectCrop; sourceSize.width: 160; asynchronous: true; visible: false }
                        Rectangle { id: thm; anchors.fill: parent; radius: rw.tondo ? width / 2 : 9; visible: false; layer.enabled: true }
                        MultiEffect { anchors.fill: parent; source: thi; maskEnabled: true; maskSource: thm }
                        Rectangle { anchors.fill: parent; radius: thm.radius; color: Qt.rgba(0, 0, 0, 0.45); visible: rp.containsMouse || rw.busy
                            Glyph { anchors.centerIn: parent; width: 18; height: width; tint: "white"
                                    name: rw.busy ? "view-refresh" : "media-playback-start"
                                    RotationAnimation on rotation { running: rw.busy; from: 0; to: 360; duration: 900; loops: Animation.Infinite } } }
                    }
                    Column {
                        anchors.left: th.right; anchors.leftMargin: 12; anchors.right: parent.right; anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter; spacing: 2
                        Txt { width: parent.width; text: rw.modelData.titolo; size: 14; font.weight: Font.DemiBold; elide: Text.ElideRight }
                        Txt { width: parent.width; text: rw.modelData.sotto; size: 12; alpha: 0.6; elide: Text.ElideRight }
                    }
                    Press { id: rp; anchors.fill: parent; radius: 12; pad: 0; onClicked: root.playResult(rw.modelData) }
                }
            }
            Txt { id: sPiede; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; size: 12
                  alpha: root.errore ? 1 : 0.5; color: root.errore ? "#f38ba8" : "white"
                  text: root.errore || (root.dove ? Lingua.t("Si apre in %1 · Cambia", root.dove) : "")
                  Press { anchors.fill: parent; radius: 8; pad: 3; enabled: !root.errore && !!root.dove; onClicked: root.scegliApp() } }
            // stato: sta cercando / niente trovato
            Column {
                anchors.centerIn: sList; spacing: 10
                visible: root.cercando || (!sList.count && root.query !== "")
                Glyph { anchors.horizontalCenter: parent.horizontalCenter; width: 28; height: width; tint: "white"; opacity: 0.7
                        name: root.cercando ? "view-refresh" : "search"
                        RotationAnimation on rotation { running: root.cercando; from: 0; to: 360; duration: 900; loops: Animation.Infinite } }
                Txt { anchors.horizontalCenter: parent.horizontalCenter; size: 13; alpha: 0.6
                      text: root.cercando ? Lingua.t("Cerco «%1»…", root.query) : Lingua.t("Nessun risultato qui") }
            }
        }
    }

    // quale app per la musica
    PlasmaCore.Dialog {
        id: appsWin
        visible: false
        visualParent: root.fullRepresentationItem
        location: PlasmaCore.Types.Floating
        hideOnWindowDeactivate: true
        flags: Qt.WindowStaysOnTopHint
        onVisibleChanged: if (visible) { aPanel.opacity = 0; aOpen.restart(); aList.forceActiveFocus(); aList.currentIndex = -1 }
        mainItem: Item {
            id: aPanel
            width: 340; height: aTitolo.height + 12 + aList.height
            NumberAnimation { id: aOpen; target: aPanel; property: "opacity"; to: 1; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
            Column {
                id: aTitolo
                width: parent.width; spacing: 2; leftPadding: 10; rightPadding: 10; topPadding: 4
                Txt { width: parent.width - 20; text: Lingua.t("App per la musica"); size: 16; font.weight: Font.DemiBold }
                Txt { width: parent.width - 20; text: Lingua.t("Parte con ▶ quando non suona niente"); size: 13; alpha: 0.72 }
            }
            ListView {
                id: aList
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                height: Math.min(contentHeight, 420); clip: true; spacing: 2; boundsBehavior: Flickable.StopAtBounds
                keyNavigationEnabled: true; onModelChanged: currentIndex = -1
                model: [{ id: "auto", name: Lingua.t("Automatica"), icon: "", sotto: Lingua.t("Sceglie Mocha tra quelle installate") }]
                       .concat(root.appMusicali, [{ id: "", name: Lingua.t("Nessuna"), icon: "", sotto: Lingua.t("Comanda solo quello che già suona") }])
                Keys.onEscapePressed: appsWin.visible = false
                Keys.onReturnPressed: if (currentIndex >= 0) root.usaApp(model[currentIndex].id)
                delegate: Item {
                    id: ar
                    required property var modelData
                    required property int index
                    readonly property bool scelta: root.appScelta === modelData.id
                    width: aList.width; height: 52
                    Rectangle { anchors.fill: parent; radius: 12
                                color: Qt.rgba(1, 1, 1, ap.pressed ? 0.16 : ap.containsMouse || ar.ListView.isCurrentItem ? 0.1 : 0)
                                Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } } }
                    Kirigami.Icon { id: ai; visible: !!ar.modelData.icon; source: ar.modelData.icon || ""; anchors.left: parent.left; anchors.leftMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32 }
                    Glyph { visible: !ar.modelData.icon; anchors.centerIn: ai; width: 20; height: 20; name: ar.modelData.id === "auto" ? "view-refresh" : "dialog-cancel"; opacity: 0.8 }
                    Column {
                        anchors.left: ai.right; anchors.leftMargin: 12; anchors.right: aSi.left; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                        Txt { width: parent.width; text: ar.modelData.name; size: 14; font.weight: Font.DemiBold }
                        Txt { width: parent.width; visible: !!ar.modelData.sotto; text: ar.modelData.sotto || ""; size: 12; alpha: 0.72 }
                    }
                    Glyph { id: aSi; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                            width: 18; height: 18; name: "checkmark"; tint: Qt.lighter(root.tint, 1.35); opacity: ar.scelta ? 1 : 0 }
                    Press { id: ap; anchors.fill: parent; radius: 12; pad: 0; onClicked: root.usaApp(ar.modelData.id)
                            Accessible.role: Accessible.RadioButton; Accessible.name: ar.modelData.name; Accessible.checked: ar.scelta }
                }
            }
        }
    }

    // canzone da YouTube: si puo' passare al video
    component VideoChip: Item {
        id: vc
        property real s: 1
        signal clicked()
        visible: !!root.media.video; width: vidRow.width + 20 * s; height: 28 * s
        Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.rgba(1, 1, 1, vidPress.containsMouse ? 0.2 : 0.12) }
        Row {
            id: vidRow; anchors.centerIn: parent; spacing: 6 * vc.s
            Glyph { anchors.verticalCenter: parent.verticalCenter; name: "view-fullscreen-symbolic"; width: 14 * vc.s; height: width; tint: "white" }
            Txt { anchors.verticalCenter: parent.verticalCenter; text: Lingua.t("Guarda il video"); size: 12 * vc.s; font.weight: Font.DemiBold }
        }
        Press { id: vidPress; anchors.fill: parent; radius: height / 2; pad: 0; onClicked: { vc.clicked(); root.openVideo() } }
    }

    property real shownVol: -1
    Timer { id: volHide; interval: 1200; onTriggered: root.shownVol = -1 }
    function wheel(delta) {
        if (!has || !player.canControl) return
        const v = Math.max(0, Math.min(1, Math.round((player.volume + (delta > 0 ? 0.05 : -0.05)) * 100) / 100))
        player.changeVolume(v - player.volume, false)
        shownVol = v; volHide.restart()
    }

    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › Musica): volume alto, colore dalla copertina
        Hint { card: card; chiave: "music" }
        Layout.minimumWidth: 300; Layout.minimumHeight: 140
        Layout.preferredWidth: 382; Layout.preferredHeight: 188
        // sotto i 300 px di altezza e' il widget classico (che si ingrandisce in proporzione);
        // oltre diventa "grande" e cambia disposizione invece di ingrandire e basta
        readonly property bool big: height >= 300
        readonly property bool wide: big && width >= height * 1.2
        scale: big ? Math.max(1, Math.min(1.5, Math.min(width, height) / 420))
                   : Math.min((width - 18) / 364, (height - 18) / 170)
        tint: root.tint; strength: root.has ? 0.35 : 0.14
        readonly property real s: scale
        Binding { target: root; property: "lyricsShown"; value: card.big && (card.wide ? bigWide.lyricsOn : bigTall.lyricsOn) }

        backdrop: [
            Image {
                id: blurSrc; anchors.fill: parent; source: root.art; fillMode: Image.PreserveAspectCrop
                sourceSize: Qt.size(128, 128); visible: false; asynchronous: true
            },
            MultiEffect {
                anchors.fill: parent; source: blurSrc; visible: blurSrc.status === Image.Ready
                blurEnabled: true; blur: 1.0; blurMax: 64; brightness: card.big ? -0.45 : -0.38; saturation: 0.25
            }
        ]

        // ---- piccolo ----
        Item {
            anchors.fill: parent; visible: !card.big
            Cover { id: coverBox; anchors.left: parent.left; anchors.top: parent.top; width: 72 * card.s; height: width; s: card.s; onClicked: root.coverClicked() }
            Info {
                anchors.left: coverBox.right; anchors.leftMargin: 14 * card.s; anchors.right: parent.right
                anchors.verticalCenter: coverBox.verticalCenter; s: card.s
            }
            Progress { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: smallCtl.top; anchors.bottomMargin: 4 * card.s; s: card.s }
            Controls { id: smallCtl; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; s: card.s }
        }

        // ---- grande e alto: copertina in alto, comandi, testo sotto se c'e' posto ----
        Item {
            id: bigTall
            anchors.fill: parent; visible: card.big && !card.wide
            readonly property real s: card.s
            readonly property real fixedH: (78 + 18 + 44 + 3 * 12) * s          // titoli + barra + comandi + spazi
            // il testo compare quando, dopo una copertina di almeno meta' larghezza, restano 150 px
            readonly property bool lyricsOn: height - fixedH - width * 0.5 >= 150 * s
            readonly property real coverSize: Math.max(90 * s, Math.min(width, lyricsOn ? Math.min(width * 0.72, (height - fixedH) * 0.5)
                                                                                         : height - fixedH))
            Cover {
                id: tallCover; anchors.top: parent.top; anchors.horizontalCenter: parent.horizontalCenter
                width: bigTall.coverSize; height: width; s: bigTall.s; r: 22 * bigTall.s
                hint: root.isVideo ? "view-fullscreen-symbolic" : bigTall.lyricsOn ? "" : "view-media-lyrics"
                onClicked: root.coverClicked()
            }
            Info {
                id: tallInfo; anchors.top: tallCover.bottom; anchors.topMargin: 12 * bigTall.s
                anchors.left: parent.left; anchors.right: parent.right; s: bigTall.s; align: Text.AlignHCenter; titleSize: 19
            }
            Progress { id: tallBar; anchors.top: tallInfo.bottom; anchors.topMargin: 10 * bigTall.s; anchors.left: parent.left; anchors.right: parent.right; s: bigTall.s }
            Controls { id: tallCtl; anchors.top: tallBar.bottom; anchors.topMargin: 4 * bigTall.s; anchors.left: parent.left; anchors.right: parent.right; s: bigTall.s }
            LyricsPane {
                visible: bigTall.lyricsOn
                anchors.top: tallCtl.bottom; anchors.topMargin: 12 * bigTall.s; anchors.bottom: parent.bottom
                anchors.left: parent.left; anchors.right: parent.right; s: bigTall.s * 0.9; align: Text.AlignHCenter
            }
        }

        // ---- grande e largo: copertina e comandi a sinistra, testo a destra ----
        Item {
            id: bigWide
            anchors.fill: parent; visible: card.big && card.wide
            readonly property real s: card.s
            readonly property real fixedH: (78 + 18 + 44 + 3 * 12) * s
            readonly property real colW: Math.min(width * 0.5, Math.max(240 * s, height - fixedH))
            readonly property bool lyricsOn: width - colW >= 200 * s
            Item {
                id: wideCol
                anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                width: bigWide.lyricsOn ? bigWide.colW : parent.width
                Cover {
                    id: wideCover; anchors.horizontalCenter: parent.horizontalCenter; anchors.top: parent.top
                    width: Math.max(90 * bigWide.s, Math.min(parent.width, parent.height - bigWide.fixedH)); height: width
                    s: bigWide.s; r: 22 * bigWide.s
                    hint: root.isVideo ? "view-fullscreen-symbolic" : bigWide.lyricsOn ? "" : "view-media-lyrics"
                    onClicked: root.coverClicked()
                }
                Info {
                    id: wideInfo; anchors.top: wideCover.bottom; anchors.topMargin: 12 * bigWide.s
                    anchors.left: parent.left; anchors.right: parent.right; s: bigWide.s; align: Text.AlignHCenter; titleSize: 19
                }
                Progress { id: wideBar; anchors.top: wideInfo.bottom; anchors.topMargin: 10 * bigWide.s; anchors.left: parent.left; anchors.right: parent.right; s: bigWide.s }
                Controls { anchors.top: wideBar.bottom; anchors.topMargin: 4 * bigWide.s; anchors.left: parent.left; anchors.right: parent.right; s: bigWide.s }
            }
            Item {
                visible: bigWide.lyricsOn
                anchors.left: wideCol.right; anchors.leftMargin: 24 * bigWide.s
                anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                Row {
                    id: wideHead; spacing: 10 * bigWide.s
                    Txt { anchors.verticalCenter: parent.verticalCenter; text: Lingua.t("TESTO"); size: 12 * bigWide.s; font.weight: Font.Bold
                          font.letterSpacing: 0.8 * bigWide.s; color: Qt.lighter(root.tint, 1.25) }
                    VideoChip { s: bigWide.s * 0.9 }
                }
                LyricsPane {
                    anchors.top: wideHead.bottom; anchors.topMargin: 10 * bigWide.s; anchors.bottom: parent.bottom
                    anchors.left: parent.left; anchors.right: parent.right; s: bigWide.s
                }
            }
        }

        // grande, mentre suona qualcosa: la lente sta nell'angolo (nel piccolo è accanto al nome dell'app,
        // senza niente in riproduzione è tra i comandi)
        Item {
            id: lente
            visible: card.big && root.has
            anchors.right: parent.right; anchors.top: parent.top
            width: 34 * card.s; height: width
            Rectangle { anchors.fill: parent; radius: width / 2; color: Qt.rgba(0, 0, 0, 0.45) }      // si legge anche sopra la copertina
            Glyph { anchors.centerIn: parent; name: "search"; width: 18 * card.s; height: width; tint: "white" }
            Press { anchors.fill: parent; radius: width / 2; pad: 0; onClicked: { searchWin.visible = true; searchWin.focusField() }
                    Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Cerca un brano") }
        }

        // rotellina sopra il widget: volume del lettore
        WheelHandler { acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad; onWheel: e => root.wheel(e.angleDelta.y) }
        Rectangle {
            anchors.right: parent.right; anchors.top: parent.top
            anchors.rightMargin: lente.visible ? lente.width + 8 * card.s : 0; anchors.topMargin: lente.visible ? (lente.height - height) / 2 : 0
            visible: opacity > 0; opacity: root.shownVol >= 0 ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
            width: volRow.implicitWidth + 16 * card.s; height: 24 * card.s; radius: height / 2
            color: Qt.rgba(0, 0, 0, 0.45)
            Row {
                id: volRow; anchors.centerIn: parent; spacing: 6 * card.s
                Glyph { name: "audio-volume-high"; width: 12 * card.s; height: width; anchors.verticalCenter: parent.verticalCenter }
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter; width: 60 * card.s; height: 4 * card.s; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.25)
                    Rectangle { width: parent.width * Math.max(0, root.shownVol); height: parent.height; radius: height / 2; color: "white" }
                }
                Txt { text: Math.round(Math.max(0, root.shownVol) * 100) + "%"; size: 12 * card.s; font.weight: Font.DemiBold }
            }
        }
    }
}
