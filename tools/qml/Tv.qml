import QtQuick
import QtQuick.Layouts
import QtWebEngine
import QtMultimedia
import Mocha
import "Lingua.js" as Lingua

// Mocha TV, come nella presentazione: titolo grande, righe di copertine; ↑↓ cambia riga, ←→ scorre,
// Invio apre, Esc esce, Home torna qui da un sito o da un video. Funziona anche con un controller.
Window {
    id: win
    visible: true
    visibility: Window.FullScreen
    color: Theme.notte
    title: "Mocha TV"

    readonly property real u: Math.min(width / 1920, height / 1080)      // il disegno e' pensato a 1920x1080
    readonly property color acc: Theme.accent
    readonly property color ink: Theme.text
    readonly property color sub: Theme.subtext
    property int row: 0
    readonly property var rows: api.rows
    property var cur: ({})
    property string curRow: ""
    property date now: new Date()
    Timer { interval: 10000; running: true; repeat: true; onTriggered: win.now = new Date() }

    readonly property bool busy: player.visible || video.visible || api.external !== "" || finder.visible || adder.visible || protezione.visible || telefono.visible
    Shortcut { sequences: ["Escape", "Back"]; enabled: !win.busy; onActivated: if (Date.now() - player.uscito > 1000) Qt.quit() }
    Shortcut { sequences: ["Home", "F10"]; enabled: player.visible; onActivated: player.close() }
    // Esc / tasto B del controller nei siti: prima chiude pannelli e tutto schermo, poi torna indietro, poi esce
    // (Backspace resta al sito: serve per scrivere nella ricerca)
    Shortcut { sequences: ["Escape", "Back"]; enabled: player.visible; onActivated: player.back() }
    Shortcut { sequences: ["Home", "F10"]; enabled: api.external !== ""; onActivated: api.closeExternal() }

    // tornati da Firefox: Mocha TV di nuovo davanti
    Connections { target: api
        function onExternalChanged() { if (api.external === "") { win.raise(); win.requestActivate(); rowsView.forceActiveFocus() } } }

    function subline(it, key) {
        if (!it) return ""
        const k = key === "recenti" ? it.row : key
        if (k === "giochi") return it.sub === Lingua.t("Da installare") ? Lingua.t("Da installare  ·  Invio per installare") : Lingua.t("Gioco  ·  Invio per giocare")
        if (k === "web" && it.custom) return win.daTogliere === it.id ? Lingua.t("Sicuro? Premi di nuovo %1 per toglierla", win.tastoTogli)
                                            : (win.pad === "telefono" ? Lingua.t("%1  ·  Invio o A per aprire", it.sub) : Lingua.t("%1  ·  Invio o A per aprire  ·  %2 per toglierla", it.sub, win.tastoTogli))
        if (k === "web") return Lingua.t("%1  ·  Invio o A per aprire", it.sub)
        if (k === "video") return (it.sub ? Lingua.t("%1  ·  Invio per guardare", it.sub) : Lingua.t("Invio per guardare"))
        return it.sub || ""
    }

    // togliere una piattaforma aggiunta da te: X (△ su PlayStation), Canc o clic destro, due volte
    property string daTogliere: ""
    property string pad: ""
    readonly property string tastoTogli: pad === "" ? Lingua.t("Canc") : tastiera.isPs(pad) ? "△" : "X"
    readonly property bool inCasa: !busy
    onInCasaChanged: api.schermataPrincipale(inCasa)
    Timer { id: ripensa; interval: 3000; onTriggered: win.daTogliere = "" }
    function togli() {
        const it = cur
        if (busy || !it || !it.custom) return
        if (daTogliere !== it.id) { daTogliere = it.id; ripensa.restart(); return }
        daTogliere = ""
        const riga = curRow, posto = rowsView.currentItem ? rowsView.currentItem.posto() : 0
        player.uscito = Date.now()               // una pressione di troppo non chiude Mocha TV
        api.rimuoviPiattaforma(it.id)
        const i = rows.findIndex(r => r.key === riga)
        row = Math.max(0, i >= 0 ? i : rows.findIndex(r => r.key === "web"))
        Qt.callLater(() => { if (i >= 0 && rowsView.currentItem) rowsView.currentItem.vai(posto) })
        toast.show(Lingua.t("«%1» tolta", it.name))
    }
    Connections { target: api
        function onTogliScelta(p) { win.pad = p; win.togli() }
        function onCampoPronto(si, p) { win.pad = p } }

    // ------------------------------------------------ sfondo: l'immagine grande dell'elemento scelto, nel buio
    property string hero: ""
    property bool flip: false
    onHeroChanged: { flip = !flip; (flip ? bgA : bgB).source = hero ? "file://" + hero : "" }
    Image { id: bgA; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
        opacity: win.flip && status === Image.Ready ? 0.45 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(500) } } }
    Image { id: bgB; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
        opacity: !win.flip && status === Image.Ready ? 0.45 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(500) } } }
    // senza immagine: un alone del colore dell'elemento scelto, come nella presentazione
    Rectangle {
        anchors.fill: parent
        opacity: win.hero ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(500) } }
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0.35; color: "transparent" }
            GradientStop { position: 1; color: Theme.alpha(Qt.color(win.cur.tint || String(win.acc)), 0.16) } }
    }
    Rectangle { anchors.fill: parent
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.alpha(Theme.notte, 0.93) } GradientStop { position: 0.65; color: Theme.alpha(Theme.notte, 0.33) } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.13) } } }
    Rectangle { anchors.fill: parent
        gradient: Gradient { GradientStop { position: 0.5; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.94) } } }

    // ------------------------------------------------ intestazione e titolo grande
    Txt { x: 96 * u; y: 64 * u; text: "Mocha TV"; display: true; size: 34 * u; font.weight: Font.Black; color: win.acc }
    Txt { anchors.right: parent.right; anchors.rightMargin: 96 * u; y: 66 * u; text: Qt.formatTime(win.now, "HH:mm")
          display: true; size: 34 * u; font.weight: Font.Medium; color: win.ink }
    Item {
        id: heroText
        x: 96 * u; y: 190 * u; width: parent.width - 192 * u; height: 220 * u
        Txt { id: bigTitle; width: Math.min(parent.width, 1500 * u); text: win.cur.name || ""; display: true; size: 96 * u
              font.weight: Font.Black; font.letterSpacing: -2 * u; color: "white"; elide: Text.ElideRight }
        Txt { y: 116 * u; width: parent.width; text: win.subline(win.cur, win.curRow); size: 26 * u
              color: win.daTogliere !== "" ? Theme.red : win.sub }
    }

    // ------------------------------------------------ righe (sotto il titolo, senza mai coprirlo)
    Item {
        id: rowsArea
        y: 440 * u; width: parent.width; height: parent.height - y
        clip: true
        ListView {
            id: rowsView
            anchors.fill: parent; anchors.topMargin: 30 * u
            interactive: false; spacing: 40 * u
            model: win.rows
            currentIndex: win.row
            highlightRangeMode: ListView.StrictlyEnforceRange
            preferredHighlightBegin: 0; preferredHighlightEnd: 0
            highlightMoveDuration: 360
            focus: true
            Keys.onUpPressed: if (win.row > 0) win.row--
            Keys.onDownPressed: if (win.row < win.rows.length - 1) win.row++
            Keys.onLeftPressed: currentItem && currentItem.step(-1)
            Keys.onRightPressed: currentItem && currentItem.step(1)
            Keys.onReturnPressed: currentItem && currentItem.enter()
            Keys.onEnterPressed: currentItem && currentItem.enter()
            Keys.onSpacePressed: currentItem && currentItem.enter()
            Keys.onDeletePressed: e => { if (e.isAutoRepeat) return; win.pad = ""; win.togli() }
            delegate: Item {
                id: rowItem
                required property var modelData
                required property int index
                readonly property bool active: index === win.row
                readonly property bool tall: modelData.key === "giochi"
                readonly property real tileW: (tall ? 230 : 330) * win.u
                readonly property real tileH: (tall ? 330 : 190) * win.u
                width: ListView.view.width; height: 50 * win.u + tileH
                opacity: active ? 1 : 0.45
                Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
                Txt { x: 96 * win.u; text: rowItem.modelData.title; size: 26 * win.u; font.weight: Font.Bold; color: win.ink }
                ListView {
                    id: items
                    x: 96 * win.u; y: 50 * win.u; width: parent.width - 96 * win.u; height: rowItem.tileH
                    orientation: ListView.Horizontal; spacing: 30 * win.u; clip: false; interactive: false
                    model: rowItem.modelData.items
                    highlightRangeMode: ListView.ApplyRange
                    preferredHighlightBegin: 0; preferredHighlightEnd: width * 0.55
                    highlightMoveDuration: 240
                    onCurrentIndexChanged: if (rowItem.active) win.pick(rowItem.modelData.items[currentIndex], rowItem.modelData.key)
                    Connections { target: win; function onRowChanged() { if (rowItem.active) win.pick(rowItem.modelData.items[items.currentIndex], rowItem.modelData.key) } }
                    Component.onCompleted: if (rowItem.active) win.pick(rowItem.modelData.items[0], rowItem.modelData.key)
                    delegate: Item {
                        id: tile
                        required property var modelData
                        required property int index
                        readonly property bool foc: rowItem.active && items.currentIndex === index
                        readonly property bool hasCover: rowItem.tall ? !!tile.modelData.cover : !!tile.modelData.hero
                        // giochi senza copertina verticale: si usa l'immagine grande, ritagliata, con il nome sopra
                        readonly property string pic: rowItem.tall ? (tile.modelData.cover || tile.modelData.hero || "") : (tile.modelData.hero || "")
                        width: rowItem.tileW; height: rowItem.tileH
                        scale: foc ? 1.08 : 1; z: foc ? 2 : 0
                        Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
                        Rectangle { anchors.fill: parent; anchors.margins: -6 * win.u; radius: 22 * win.u; color: "transparent"
                                    border.width: 4 * win.u; border.color: win.acc; visible: tile.foc }
                        Rectangle {
                            anchors.fill: parent; radius: 18 * win.u; clip: true; color: Theme.base
                            gradient: tile.pic ? null : grad
                            Gradient { id: grad
                                GradientStop { position: 0; color: Theme.alpha(Qt.color(tile.modelData.tint || String(win.acc)), 0.55) }
                                GradientStop { position: 1; color: Theme.base } }
                            Image {
                                anchors.fill: parent; visible: !!tile.pic; fillMode: Image.PreserveAspectCrop; asynchronous: true
                                source: tile.pic ? "file://" + tile.pic : ""
                                sourceSize.width: 480
                            }
                            Rectangle { visible: !!tile.pic && !(rowItem.tall && tile.hasCover); anchors.fill: parent
                                gradient: Gradient { GradientStop { position: 0.45; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.8) } } }
                            Txt {
                                visible: !tile.hasCover || !rowItem.tall
                                x: 22 * win.u; anchors.bottom: parent.bottom; anchors.bottomMargin: 18 * win.u; width: parent.width - 44 * win.u
                                text: tile.modelData.name; display: true; size: (rowItem.tall ? 24 : 30) * win.u; font.weight: Font.Bold; color: "white"
                                wrapMode: Text.WordWrap; maximumLineCount: 2
                            }
                            Rectangle { visible: (tile.modelData.row || rowItem.modelData.key) === "video"; x: 16 * win.u; y: 16 * win.u
                                width: 40 * win.u; height: width; radius: width / 2; color: Qt.rgba(0, 0, 0, 0.45)
                                Txt { anchors.centerIn: parent; anchors.horizontalCenterOffset: 2 * win.u; text: "▶"; size: 16 * win.u; color: "white" } }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onClicked: m => { win.row = rowItem.index; items.currentIndex = tile.index
                                              if (m.button === Qt.RightButton) win.togli(); else rowItem.enter() } }
                    }
                }
                function posto() { return items.currentIndex }
                function vai(i) { items.currentIndex = Math.max(0, Math.min(i, items.count - 1)) }
                function step(d) { if (d < 0) items.decrementCurrentIndex(); else items.incrementCurrentIndex() }
                function enter() { const it = modelData.items[items.currentIndex]; if (it) win.activate(it.row || modelData.key, it) }
            }
        }
    }

    function pick(it, key) {
        if (!it) return
        cur = it; curRow = key; daTogliere = ""
        hero = it.hero || (key === "giochi" ? it.cover || "" : "")
    }
    function activate(key, it) {
        if (it.cerca) { finder.show(); return }
        if (it.aggiungi) { adder.show(); return }
        if (it.telefono) { telefono.apri(); return }
        api.remember(key, it)
        if (key === "web" && it.drm && !it.embed) { protezione.chiedi(it); return }
        if (key === "web" && it.embed) { player.show(it); return }
        if (key === "video") { video.play(it); return }
        api.open(key, it.id)
        if (key !== "web") toast.show(Lingua.t("Apro %1…", it.name))
    }


    // stesso sito: stesso dominio principale (netflix.com, disneyplus.com, ...); i domini «di servizio» dei login
    // (accounts.google.com, login.disney.com, appleid...) restano permessi
    function baseDomain(u) {
        const h = String(u).replace(/^[a-z]+:\/\//, "").split(/[\/:?#]/)[0].toLowerCase()
        const p = h.split(".")
        const two = /^(co|com|net|org|gov|ac)$/.test(p[p.length - 2] || "") && p.length > 2
        return p.slice(two ? -3 : -2).join(".")
    }
    function sameSite(a, b) {
        const x = baseDomain(a), y = baseDomain(b)
        if (!x || x === y) return true
        return /^(google\.com|disney\.com|apple\.com|amazon\.[a-z.]+|microsoft\.com|live\.com|bamgrid\.com|twitch\.tv|youtube\.com|primevideo\.com|paramountplus\.com|nowtv\.it|raiplay\.it|mediasetinfinity\.it|mediaset\.it|mdst\.it|dazn\.com)$/.test(x)
            && String(a).startsWith("https://")
    }

    // ------------------------------------------------ cerca un film o una serie (dove guardarlo)
    TvCerca {
        id: finder
        anchors.fill: parent; z: 8; u: win.u; acc: win.acc
        onVisibleChanged: if (!visible && !player.visible) rowsView.forceActiveFocus()
        onApri: (p, film) => win.apriServizio(p, film)
    }
    TvAggiungi {
        id: adder
        anchors.fill: parent; z: 8; u: win.u; acc: win.acc
        onVisibleChanged: if (!visible) rowsView.forceActiveFocus()
    }
    function apriServizio(p, film) {
        const s = api.servizioWeb(p.url)
        if (!s.name) { s.name = p.name; if (p.chiave) s.ua = "chrome" }
        if (p.appunti && !p.chiave) { api.copia(p.appunti); toast.show(Lingua.t("«%1» copiato: incollalo nella ricerca del sito", p.appunti), 4000) }
        if (s.embed) { player.show(s); if (p.chiave) avvio.inizia(p, film) }
        else if (s.drm) protezione.chiedi(s)
        else { api.open("web", s.id); toast.show(Lingua.t("Apro %1…", s.name || p.name)) }
    }

    // ------------------------------------------------ siti di streaming dentro Mocha TV
    WebEngineProfile {
        id: tvProfile
        storageName: "mochatv"                  // accessi e preferenze restano tra una volta e l'altra
        // cartella fissa: non dipende dal nome dell'app (col cambio Mocha Glass -> Mocha OS si erano perse le login)
        persistentStoragePath: tvDataDir + "/web"
        cachePath: tvCacheDir + "/web"
        offTheRecord: false
        persistentCookiesPolicy: WebEngineProfile.ForcePersistentCookies
        property string defaultUA: ""
        // come Chrome (alcuni servizi rifiutano i browser che non conoscono)
        readonly property string chromeUA: defaultUA.replace(/QtWebEngine\/[\d.]+ /, "")
        Component.onCompleted: defaultUA = httpUserAgent
    }
    Item {
        id: player
        anchors.fill: parent; z: 10; visible: false
        property var site: ({})
        property bool nuovo: false              // il servizio si sta aprendo: la cronologia di quello prima va tolta
        property double uscito: 0               // una B di troppo uscendo dal servizio non deve chiudere anche Mocha TV
        property string tornatoDa: ""           // pagina lasciata con l'ultimo «indietro», e quando
        property double tornatoAlle: 0
        property bool rimbalzo: false
        property bool bloccato: false           // la pagina non ha risposto all'ultimo «indietro»
        function show(it) {
            avvio.basta()
            site = it
            nuovo = true; tornatoDa = ""; rimbalzo = bloccato = failMsg.chiusa = false; risposta.stop()
            tvProfile.httpUserAgent = it.ua === "chrome" ? tvProfile.chromeUA : (it.ua === "tv" ? "Mozilla/5.0 (SMART-TV; Linux; Tizen 6.0) AppleWebKit/537.36 (KHTML, like Gecko) 76.0.3809.146/6.0 TV Safari/537.36" : tvProfile.defaultUA)
            web.zoomFactor = (it.zoom || 1.0) * Math.max(1, win.u)
            failMsg.visible = false
            web.url = it.id
            visible = true
            web.forceActiveFocus()
            back.peek()
        }
        // indietro nel sito; se non c'è dove tornare si esce. Un sito che non risponde non trattiene nessuno: B di nuovo esce
        function back() {
            avvio.basta()
            if (risposta.running || bloccato) return close()
            risposta.start()
            web.runJavaScript("window.__mochaNav ? window.__mochaNav.back() : false", done => {
                if (!risposta.running) return
                risposta.stop()
                if (!done) indietro()
            })
        }
        function indietro() {
            // «nuovo»: dietro c'è ancora il servizio di prima. «rimbalzo»: il sito ha appena rimandato qui da solo
            if (nuovo || rimbalzo || !web.canGoBack) return close()
            tornatoDa = String(web.url); tornatoAlle = Date.now()
            web.goBack()
        }
        Connections { target: api
            function onPremutoOk() { player.tornatoDa = "" }
            function onPuntatoreClic() { player.tornatoDa = "" } }
        // il film scelto dalla ricerca parte da solo (tvavvia.js guarda la pagina e preme «Riproduci»)
        Timer {
            id: avvio
            property var p: ({})
            property var film: ({})
            property int premuti: 0
            property int giri: 0                    // secondi passati senza riuscirci (l'accesso non conta)
            property int attesa: 0
            property int ritorni: 0
            property bool accesso: false            // il servizio sta chiedendo accesso, profilo o PIN
            property bool detto: false
            property int secondi: 0
            property int inVolo: 0                  // si chiede una cosa alla volta: una pagina occupata non riceve clic in coda
            property int giro: 0                    // le risposte di un avvio precedente non contano
            interval: 1000; repeat: true
            function inizia(servizio, f) {
                p = servizio; film = f; premuti = giri = attesa = ritorni = secondi = inVolo = 0; giro++; accesso = detto = false
                start()
            }
            function basta() { stop() }
            function tocca() { if (!accesso) stop() }                // hai scelto tu: non ti si passa sopra
            function vai(u) { attesa = 3; giri = 0; web.url = u }
            onTriggered: {
                if (!player.visible || ++secondi > 900) return stop()
                if ((web.loading && giri < 8) || (player.nuovo && giri < 4)) { giri++; return }      // «nuovo»: c'è ancora la pagina di prima
                if (attesa > 0) { attesa--; return }
                if (inVolo > 0 && ++inVolo < 12) return
                inVolo = 1
                const n = giro
                web.runJavaScript("window.__mochaAvvia ? window.__mochaAvvia.guarda(" + JSON.stringify({
                    titoli: [film.name || "", film.originale || ""], chiave: p.chiave, serie: film.kind === "tv", premuti: premuti, premi: !!p.parte && !detto && premuti < 2 }) + ") : ''", r => { if (n !== avvio.giro) return; avvio.inVolo = 0; if (avvio.running) avvio.esito(r) })
            }
            function esito(r) {
                if (r === "parte") return stop()
                if (r === "accesso") { accesso = true; giri = 0; return }
                if (r === "manca") { stop(); if (p.appunti) api.copia(p.appunti)
                                    web.url = p.ripiego; toast.show(Lingua.t("%1 non ha più questa pagina: cercalo qui", p.name), 4000); return }
                if (r === "premuto") { premuti++; attesa = 4; giri = 0; return }
                if (r === "casa" && ritorni < 2 && (accesso || !detto)) { ritorni++; accesso = detto = false; return vai(p.url) }
                if (accesso && r === "pagina") { accesso = detto = false; giri = 0 }
                if (!p.parte && r === "pagina") return stop()               // noleggio o acquisto: decidi tu dalla pagina
                if (++giri === 12 && !detto) { detto = true; toast.show(Lingua.t("Non è partito da solo: scegli tu da qui"), 4000) }
            }
        }
        Timer { id: risposta; interval: 1500; onTriggered: { player.bloccato = true; player.indietro() } }
        function close() {
            risposta.stop()
            avvio.basta()
            uscito = Date.now()
            web.url = "about:blank"
            visible = false
            tastiera.chiudi()
            if (finder.visible) finder.refocus(); else rowsView.forceActiveFocus()
        }
        Rectangle { anchors.fill: parent; color: "black" }
        WebEngineView {
            id: web
            width: parent.width; height: parent.height
            // con la tastiera a schermo aperta la pagina sale quanto basta: il campo dove scrivi resta in vista
            y: -tastiera.alza
            Behavior on y { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
            profile: tvProfile
            settings.playbackRequiresUserGesture: false
            settings.fullScreenSupportEnabled: true
            onFullScreenRequested: r => r.accept()
            // niente finestre in più: tutto qui dentro. Ma le pagine nuove di ALTRI siti (pubblicità che si aprono
            // da sole o con un clic qualsiasi) vengono ignorate: si resta sul sito che stai guardando.
            onNewWindowRequested: r => { if (win.sameSite(r.requestedUrl, web.url)) web.url = r.requestedUrl
                                         else api.log("popup bloccato: " + String(r.requestedUrl).slice(0, 120)) }
            onUrlChanged: player.rimbalzo = player.tornatoDa !== "" && String(url) === player.tornatoDa && Date.now() - player.tornatoAlle < 2500
            onLoadingChanged: r => { if (r.status === WebEngineView.LoadSucceededStatus) { player.bloccato = false; failMsg.chiusa = false }
                                     if (r.status === WebEngineView.LoadFailedStatus && r.errorCode !== -3) failMsg.visible = true
                                     else if (r.status === WebEngineView.LoadSucceededStatus) {
                                         failMsg.visible = false
                                         if (player.nuovo && String(r.url) !== "about:blank") { web.history.clear(); player.nuovo = false }
                                         web.runJavaScript("window.__mochaNav && window.__mochaNav.setAccent('" + String(win.acc) + "')") } }
            // la pagina si è chiusa da sola: meglio un messaggio che uno schermo vuoto
            onRenderProcessTerminated: if (player.visible) failMsg.chiusa = failMsg.visible = true
            // «Vuoi uscire dal sito?»: chi preme Indietro o Home vuole uscire, non serve chiederlo
            onJavaScriptDialogRequested: r => { if (r.type === JavaScriptDialogRequest.DialogTypeBeforeUnload) { r.accepted = true; r.dialogAccept() } }
            // messaggi da tvnav.js: «mocha-tv:reveal» = muovi davvero il puntatore (mostra la barra del lettore)
            onJavaScriptConsoleMessage: (level, message, line, source) => {
                if (message === "MOCHA_VIDEO_NO") { toast.show(Lingua.t("Questo PC non riesce a leggere il video: apri Driver e installa «Video accelerato»"), 8000); return }
                if (message === "mocha-tv-avvio:tocca") { avvio.tocca(); return }
                if (message === "mocha-tv-avvio:accede") { avvio.accesso = true; return }
                if (message === "mocha-tv:reveal") api.nudge(web.width / 2, web.height * 0.75)
                else if (message.startsWith("mocha-tv:")) api.log(message.slice(9))
            }
            // frecce/controller dentro i siti: selezione che salta tra i riquadri (tvnav.js)
            Component.onCompleted: {
                // prima di tvnav.js: deve sentire i tasti prima che lui li fermi
                const av = WebEngine.script()
                av.name = "mocha-tv-avvia"
                av.sourceUrl = Qt.resolvedUrl("tvavvia.js")
                av.injectionPoint = WebEngineScript.DocumentReady
                av.worldId = WebEngineScript.MainWorld
                av.runsOnSubFrames = false
                web.userScripts.insert(av)
                const sc = WebEngine.script()
                sc.name = "mocha-tv-nav"
                sc.sourceUrl = Qt.resolvedUrl("tvnav.js")
                sc.injectionPoint = WebEngineScript.DocumentReady
                sc.worldId = WebEngineScript.MainWorld
                sc.runsOnSubFrames = false
                web.userScripts.insert(sc)
            }
        }
        Column {
            id: failMsg; visible: false; property bool chiusa: false      // chiusa: la pagina è caduta, la rete non c'entra
            anchors.centerIn: parent; spacing: 14 * win.u
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: (failMsg.chiusa ? Lingua.t("Si è chiusa la pagina di ") : Lingua.t("Non riesco ad aprire ")) + (player.site.name || Lingua.t("il sito")); display: true; size: 40 * win.u; font.weight: Font.Bold; color: "white" }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: failMsg.chiusa ? Lingua.t("Home per tornare a Mocha TV, poi riaprila") : Lingua.t("Controlla la connessione  ·  Home per tornare a Mocha TV"); size: 22 * win.u; color: win.sub }
        }
        HoverHandler { onPointChanged: back.peek() }
        BackPill { id: back; onClicked: player.close() }
    }

    // ------------------------------------------------ i tuoi video, dentro Mocha TV
    Item {
        id: video
        anchors.fill: parent; z: 11; visible: false
        property var item: ({})
        function play(it) {
            item = it
            mp.source = "file://" + it.id.split("/").map(encodeURIComponent).join("/")      // i nomi con # o ? sono comuni
            visible = true
            video.forceActiveFocus()
            mp.play()
            back2.peek(); bar.peek()
        }
        function close() { mp.stop(); mp.source = ""; visible = false; rowsView.forceActiveFocus() }
        function fmt(ms) { const s = Math.floor(ms / 1000); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60
            return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0") }
        Rectangle { anchors.fill: parent; color: "black" }
        MediaPlayer {
            id: mp
            audioOutput: AudioOutput { id: ao }
            videoOutput: vo
            // formato che il sistema non sa leggere: lo apre il lettore predefinito
            onErrorOccurred: (e, s) => { const id = video.item.id; video.close(); api.open("video", id); toast.show(Lingua.t("Apro %1 nel lettore…", video.item.name || Lingua.t("il video"))) }
        }
        VideoOutput { id: vo; anchors.fill: parent }
        Keys.onPressed: e => {
            if (e.key === Qt.Key_Space || e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { mp.playbackState === MediaPlayer.PlayingState ? mp.pause() : mp.play(); bar.peek() }
            else if (e.key === Qt.Key_Left) { mp.position = Math.max(0, mp.position - 10000); bar.peek() }
            else if (e.key === Qt.Key_Right) { mp.position = Math.min(mp.duration, mp.position + 30000); bar.peek() }
            else if (e.key === Qt.Key_Up) { ao.volume = Math.min(1, ao.volume + 0.1); bar.peek() }
            else if (e.key === Qt.Key_Down) { ao.volume = Math.max(0, ao.volume - 0.1); bar.peek() }
            else if (e.key === Qt.Key_Escape || e.key === Qt.Key_Home || e.key === Qt.Key_Back || e.key === Qt.Key_Backspace) video.close()
            else return
            e.accepted = true
        }
        HoverHandler { onPointChanged: { back2.peek(); bar.peek() } }
        BackPill { id: back2; onClicked: video.close() }
        // barra in basso: titolo, avanzamento e tempo
        Item {
            id: bar
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 180 * win.u
            opacity: 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
            function peek() { opacity = 1; hideBar.restart() }
            Timer { id: hideBar; interval: 3000; onTriggered: if (mp.playbackState === MediaPlayer.PlayingState) bar.opacity = 0 }
            Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.87) } } }
            Txt { x: 96 * win.u; y: 40 * win.u; width: parent.width - 192 * win.u; text: video.item.name || ""; display: true; size: 34 * win.u; font.weight: Font.Bold; color: "white" }
            Rectangle { x: 96 * win.u; y: 104 * win.u; width: parent.width - 192 * win.u - 220 * win.u; height: 6 * win.u; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.18)
                Rectangle { height: parent.height; radius: height / 2; color: win.acc; width: mp.duration > 0 ? parent.width * mp.position / mp.duration : 0 } }
            Txt { anchors.right: parent.right; anchors.rightMargin: 96 * win.u; y: 92 * win.u
                  text: video.fmt(mp.position) + " / " + video.fmt(mp.duration); size: 22 * win.u; color: win.ink; font.features: { "tnum": 1 } }
            Txt { x: 96 * win.u; y: 128 * win.u; text: (mp.playbackState === MediaPlayer.PlayingState ? Lingua.t("Invio pausa   ·   ← 10 s   → 30 s   ·   ↑↓ volume   ·   Home esci") : Lingua.t("Invio riprendi   ·   ← 10 s   → 30 s   ·   ↑↓ volume   ·   Home esci")); size: 18 * win.u; color: win.sub }
        }
    }

    // ------------------------------------------------ sito aperto nella finestra TV di Firefox
    Item {
        anchors.fill: parent; z: 12
        visible: opacity > 0; opacity: api.external !== "" ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
        Rectangle { anchors.fill: parent; color: Theme.alpha(Theme.notte, 0.93) }
        Column {
            anchors.centerIn: parent; spacing: 18 * win.u
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: api.external; display: true; size: 72 * win.u; font.weight: Font.Black; color: "white" }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: Lingua.t("è aperto nella finestra TV"); size: 26 * win.u; color: win.sub }
            Item { width: 1; height: 20 * win.u }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: Lingua.t("Per tornare a Mocha TV: Alt+F4, oppure il tasto Guida del controller"); size: 20 * win.u; color: win.sub }
        }
    }

    // ------------------------------------------------ Netflix & C. senza Widevine: si installa da qui, con un sì
    Item {
        id: protezione
        anchors.fill: parent; z: 13
        visible: opacity > 0; opacity: aperta ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        property bool aperta: false
        property var sito: ({})
        property string stato: ""            // "" | scarico | pronto | errore
        property string messaggio: ""
        property int scelta: 0
        function chiedi(it) { sito = it; stato = ""; messaggio = ""; scelta = 0; aperta = true; forceActiveFocus() }
        function chiudi() { aperta = false; if (finder.visible) finder.refocus(); else rowsView.forceActiveFocus() }
        function vai() {
            if (stato === "scarico" || stato === "pronto") return
            if (scelta === 0) api.installaWidevine()
            else { aperta = false; rowsView.forceActiveFocus(); api.open("web", sito.id) }
        }
        Keys.onPressed: e => {
            if (e.key === Qt.Key_Left) scelta = 0
            else if (e.key === Qt.Key_Right) scelta = 1
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space) vai()
            else if (e.key === Qt.Key_Escape || e.key === Qt.Key_Home || e.key === Qt.Key_Back) { if (stato !== "scarico") chiudi() }
            e.accepted = true
        }
        Connections { target: api
            function onWidevineStato(s, m) { protezione.stato = s; protezione.messaggio = m; if (s === "pronto") riapriTra.start() } }
        Timer { id: riapriTra; interval: 1200; onTriggered: api.riapri() }
        Rectangle { anchors.fill: parent; color: Theme.alpha(Theme.notte, 0.95) }
        MouseArea { anchors.fill: parent }
        Column {
            anchors.centerIn: parent; spacing: 24 * win.u; width: 1100 * win.u
            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: Lingua.t("Per guardare %1 serve Widevine", protezione.sito.name || "")
                  display: true; size: 52 * win.u; font.weight: Font.Black; color: "white"; wrapMode: Text.WordWrap }
            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 26 * win.u; lineHeight: 1.2
                  color: protezione.stato === "errore" ? Theme.red : win.sub
                  text: protezione.stato === "scarico" ? Lingua.t("Lo scarico…") : protezione.stato === "pronto" ? Lingua.t("Fatto. Mocha TV si riapre da sola.")
                        : protezione.stato === "errore" ? protezione.messaggio
                        : Lingua.t("È il modulo di Google che legge i video protetti: lo stesso che usa Firefox, scaricato dal servizio di Mozilla. Si installa una volta sola.") }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter; spacing: 24 * win.u; topPadding: 12 * win.u
                opacity: protezione.stato === "scarico" || protezione.stato === "pronto" ? 0.3 : 1
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Repeater {
                    model: [protezione.stato === "errore" ? Lingua.t("Riprova") : Lingua.t("Installa"), Lingua.t("Apri in Firefox")]
                    Rectangle {
                        id: scelta
                        required property string modelData
                        required property int index
                        readonly property bool foc: protezione.scelta === index
                        width: 320 * win.u; height: 84 * win.u; radius: height / 2
                        color: foc ? win.acc : Qt.rgba(1, 1, 1, 0.08)
                        scale: foc ? 1.05 : 1
                        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                        Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
                        Txt { anchors.centerIn: parent; text: scelta.modelData; size: 28 * win.u; font.weight: Font.Bold; color: scelta.foc ? Theme.crust : "white" }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { protezione.scelta = scelta.index; protezione.vai() } }
                    }
                }
            }
        }
    }

    // ------------------------------------------------ tastiera a schermo e puntatore, per il controller
    TvTastiera {
        id: tastiera; anchors.fill: parent; z: 30; u: win.u; acc: win.acc; onTelefono: telefono.apri()
        property real alza: 0
        onApertaChanged: if (!aperta) alza = 0
        // il campo può cambiare mentre scrivi (da email a password): si ricontrolla finché è aperta
        Timer { interval: 300; repeat: true; triggeredOnStart: true; running: tastiera.aperta && player.visible
            onTriggered: { const f = api.campoFondo(); if (!isNaN(f) && Math.abs(web.y + tastiera.alza) < 1) tastiera.alza = Math.max(0, f - web.y + 40 * win.u - tastiera.cima) } }
    }
    // la selezione è su un campo: dice con quale tasto si apre la tastiera
    Rectangle {
        id: consiglio
        property bool mostra: false
        property bool ps: false
        z: 29; visible: opacity > 0; opacity: mostra && !tastiera.aperta && !punta.attivo ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        anchors.horizontalCenter: parent.horizontalCenter; y: player.visible ? parent.height - height - 56 * win.u : 56 * win.u     // nella ricerca in basso ci sono le locandine
        Timer { running: consiglio.mostra; interval: 6000; onTriggered: consiglio.mostra = false }
        width: ct.implicitWidth + 56 * win.u; height: 64 * win.u; radius: height / 2
        color: Theme.alpha(Theme.mantle, 0.95); border.width: 1; border.color: Theme.alpha(win.acc, 0.35)
        Txt { id: ct; anchors.centerIn: parent; text: (consiglio.ps ? Lingua.t("✕ per scrivere") : Lingua.t("A per scrivere")); size: 24 * win.u; font.weight: Font.DemiBold; color: win.ink }
        Connections { target: api
            function onCampoPronto(si, pad) { consiglio.mostra = si; if (si) consiglio.ps = tastiera.isPs(pad) } }
    }
    TvTelefono { id: telefono; anchors.fill: parent; z: 32; u: win.u; acc: win.acc
        onChiuso: { if (player.visible) web.forceActiveFocus(); else if (video.visible) video.forceActiveFocus(); else if (finder.visible) finder.refocus(); else rowsView.forceActiveFocus() } }
    readonly property string titoloAdesso: video.visible ? (video.item.name || "") : player.visible ? (player.site.name || "") : finder.visible ? Lingua.t("Cerca") : (cur.name || "")
    onTitoloAdessoChanged: { api.telTitolo(titoloAdesso); consiglio.mostra = false }
    Component.onCompleted: api.telInizio()
    Item {
        id: punta
        z: 31; visible: opacity > 0; opacity: attivo ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        property bool attivo: false
        onAttivoChanged: api.puntatoreAttivo = attivo
        property real resto: 0
        x: win.width / 2; y: win.height / 2
        Timer { id: riposo; interval: 5000; onTriggered: punta.attivo = false }
        Connections {
            target: api
            function onPuntatore(dx, dy) {
                if (!punta.attivo) punta.attivo = true
                riposo.restart()
                // curva dolce: piano per mirare, veloce a fondo corsa
                const v = 26 * win.u, ny = punta.y + dy * Math.abs(dy) * v
                punta.x = Math.max(0, Math.min(win.width - 2, punta.x + dx * Math.abs(dx) * v))
                punta.y = Math.max(0, Math.min(win.height - 2, ny))
                if (ny < 0) api.mouse(punta.x, punta.y + 4, "su")           // oltre il bordo: la pagina scorre
                else if (ny > win.height) api.mouse(punta.x, punta.y - 4, "giu")
                else api.mouse(punta.x, punta.y, "")
            }
            function onPuntatoreSposta(dx, dy) {            // piano tattile del telefono
                if (!punta.attivo) punta.attivo = true
                riposo.restart()
                const v = (1.6 + Math.min(3, Math.hypot(dx, dy) / 12)) * win.u
                punta.x = Math.max(0, Math.min(win.width - 2, punta.x + dx * v))
                punta.y = Math.max(0, Math.min(win.height - 2, punta.y + dy * v))
                api.mouse(punta.x, punta.y, "")
            }
            function onPuntatoreScorri(d) { if (!punta.attivo) punta.attivo = true; riposo.restart(); punta.resto += d
                while (Math.abs(punta.resto) >= 14) { api.mouse(punta.x, punta.y, punta.resto > 0 ? "su" : "giu"); punta.resto -= Math.sign(punta.resto) * 14 } }
            function onPuntatoreClic() { if (!punta.attivo) punta.attivo = true; riposo.restart(); clicAnim.restart(); api.mouse(punta.x, punta.y, "clic") }
            function onPuntatoreVia() { punta.attivo = false }
        }
        Rectangle {
            id: pallino
            width: 34 * win.u; height: width; radius: width / 2; x: -width / 2; y: -height / 2
            color: Theme.alpha(win.acc, 0.35); border.width: 3 * win.u; border.color: "white"
            SequentialAnimation { id: clicAnim
                NumberAnimation { target: pallino; property: "scale"; to: 0.7; duration: Theme.ms(80); easing.type: Easing.OutCubic }
                NumberAnimation { target: pallino; property: "scale"; to: 1; duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        }
    }

    // ------------------------------------------------ pezzi riusati
    // «← Mocha TV»: compare quando muovi il mouse o apri qualcosa, poi sparisce
    component BackPill: Rectangle {
        id: bp
        signal clicked()
        x: 48 * win.u; y: 40 * win.u; z: 2
        width: bpt.implicitWidth + 44 * win.u; height: 52 * win.u; radius: height / 2
        color: Qt.rgba(0.024, 0.024, 0.039, 0.92); border.width: 1; border.color: Theme.alpha(win.acc, 0.35)
        opacity: 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
        function peek() { opacity = 1; hideBp.restart() }
        Timer { id: hideBp; interval: 2600; onTriggered: bp.opacity = 0 }
        Txt { id: bpt; anchors.centerIn: parent; text: Lingua.t("←  Mocha TV   ·   tasto Home"); size: 17 * win.u; font.weight: Font.DemiBold; color: win.ink }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: bp.clicked() }
    }
    // piccolo riscontro quando si apre qualcosa fuori da Mocha TV
    Rectangle {
        id: toast
        z: 20
        anchors.horizontalCenter: parent.horizontalCenter; y: 56 * u
        width: tt.implicitWidth + 56 * u; height: 56 * u; radius: height / 2; color: win.acc; opacity: 0
        function show(t, ms) { tt.text = t; pausa.duration = ms || 1500; flash.restart() }
        Txt { id: tt; anchors.centerIn: parent; size: 19 * win.u; font.weight: Font.Bold; color: Theme.crust }
        SequentialAnimation { id: flash
            NumberAnimation { target: toast; property: "opacity"; to: 1; duration: Theme.ms(120) }
            PauseAnimation { id: pausa; duration: 1500 }
            NumberAnimation { target: toast; property: "opacity"; to: 0; duration: Theme.ms(300) } }
    }
}
