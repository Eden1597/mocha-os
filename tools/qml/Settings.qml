import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Mocha

// Impostazioni di Mocha OS: categorie semplici a sinistra; a destra comandi rapidi e pagine complete.
Window {
    id: win
    width: 1180; height: 780
    minimumWidth: 860; minimumHeight: 560
    visible: true
    readonly property bool sfocata: vetri.attivo
    color: sfocata ? Theme.alpha(Theme.crust, 0.76) : Theme.crust     // sfondo sfocato da KWin, come kitty
    // sui portatili piccoli nasce più piccola, invece di uscire dallo schermo
    Component.onCompleted: { if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 130) }; if (sfocata) vetri.intera(win); if (mocha.includes(evidenzia)) apriPagina(evidenzia) }
    title: "Impostazioni"

    readonly property var cats: JSON.parse(api.categories)
    property var st: JSON.parse(api.state)
    Connections { target: api; function onStateChanged() { win.st = JSON.parse(api.state) } }
    property string page: api.startPage.split(":")[0]            // "" = home
    property string evidenzia: api.startPage.split(":")[1] || ""      // modulo chiesto da un «Configura…» di KDE
    property string query: ""
    readonly property var results: query === "" ? [] : JSON.parse(api.results)
    readonly property var cat: cats.find(c => c.id === page) || null
    // pagine scritte da Mocha OS (tools/pagine): si aprono qui dentro
    readonly property var mocha: JSON.parse(api.pagineMocha)
    property var pag: JSON.parse(api.pagina)
    readonly property bool inPagina: query === "" && !!pag.id
    Connections { target: api
        function onPaginaCambiata() { win.pag = JSON.parse(api.pagina) }
        function onVaiPagina(id) { win.apriPagina(id) }
        function onAvviso(testo, bene) { avviso.mostra(testo, bene) }
        function onChiediRitorno(s) { ritorno.resta = s; ritorno.visible = true; vaBene.forceActiveFocus() } }
    function go(id) { evidenzia = ""; query = ""; search.text = ""; page = id; scroller.contentY = 0; if (pag.id) api.apriPagina("") }
    function apriPagina(id) {
        const c = cats.find(c => c.items.some(i => i.id === id))
        query = ""; search.text = ""; evidenzia = ""
        if (c) page = c.id
        api.apriPagina(id); scroller.contentY = 0
    }
    function indietro() { avviso.chiudi(); api.apriPagina(""); scroller.contentY = 0 }
    Timer { interval: 4000; repeat: true; running: win.active && !win.inPagina; onTriggered: api.refresh() }
    Timer { interval: (win.pag.ogni || 60) * 1000; repeat: true; running: win.active && win.inPagina && (win.pag.ogni || 0) > 0 && !foglio.scrive && !ritorno.visible; onTriggered: api.leggiPagina() }
    onActiveChanged: if (active && inPagina && !foglio.scrive && !ritorno.visible) api.leggiPagina()          // forse si è cambiato qualcosa nella pagina di KDE
    Shortcut { sequence: "Ctrl+F"; onActivated: search.forceActiveFocus() }
    Shortcut { sequence: "Escape"; enabled: !ritorno.visible; onActivated: { if (win.query !== "") { search.text = "" } else if (win.inPagina) win.indietro(); else if (win.page !== "") win.go("") } }

    // senza la sfocatura di KWin: lo sfondo del desktop, sfocato e scuro. Sopra, un velo d'accento
    Image { visible: !win.sfocata; anchors.fill: parent; source: win.sfocata ? "" : "image://blur/" + api.backdrop; fillMode: Image.PreserveAspectCrop; opacity: 0.9; asynchronous: true }
    Rectangle { visible: !win.sfocata; anchors.fill: parent; color: Qt.rgba(0.07, 0.07, 0.11, 0.62) }
    Rectangle { anchors.fill: parent; opacity: 0.10
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.accent } GradientStop { position: 0.6; color: "transparent" } } }

    // ================= componenti =================
    component Chip: Rectangle {            // icona in un quadratino tinto d'accento
        property string icon
        property int px: 20
        property bool strong: false
        width: px * 1.9; height: width; radius: width * 0.32
        color: strong ? Theme.accent : Theme.alpha(Theme.accent, 0.16)
        // le icone a linea prendono il colore d'accento (scuro se il fondo è già d'accento); quelle a colori restano com'erano
        Ico { anchors.centerIn: parent; name: parent.icon; px: parent.px; tinta: /-symbolic$/.test(parent.icon) ? (parent.strong ? Theme.crust : Theme.accent) : "transparent" }
    }
    component Level: Item {                // cursore orizzontale 0..max
        id: lv
        property real value: 0
        property real max: 100
        property string nome
        property real vista: value         // quello che si vede: si sposta subito, poi segue di nuovo il valore vero
        onValueChanged: if (!presa.pressed) vista = value
        signal moved(int v)
        height: 28
        activeFocusOnTab: true
        Accessible.role: Accessible.Slider; Accessible.name: nome
        function sposta(d) { if (d > 0 && lv.vista >= lv.max) return      // un volume oltre il 100% non scende di colpo
                             lv.vista = Math.max(0, d > 0 ? Math.min(lv.max, lv.vista + d) : lv.vista + d); lv.moved(lv.vista) }
        Keys.onLeftPressed: sposta(-Math.max(1, Math.round(lv.max / 20)))
        Keys.onRightPressed: sposta(Math.max(1, Math.round(lv.max / 20)))
        Rectangle { id: track; anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, 0.12) }
        Rectangle { anchors.verticalCenter: parent.verticalCenter; height: 8; radius: 4; color: Theme.accent
                    width: Math.max(8, track.width * Math.min(1, lv.vista / lv.max)) }
        Rectangle { width: 20; height: 20; radius: 10; color: "white"; anchors.verticalCenter: parent.verticalCenter
                    border.width: 3; border.color: Qt.darker(Theme.accent, 1.15)
                    x: Math.min(track.width - width, Math.max(0, track.width * Math.min(1, lv.vista / lv.max) - width / 2))
                    Rectangle { visible: lv.activeFocus; anchors.fill: parent; anchors.margins: -4; radius: 14; color: "transparent"; border.width: 2; border.color: Theme.accent } }
        MouseArea {
            id: presa
            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
            function at(x) { return Math.round(Math.max(0, Math.min(1, x / width)) * lv.max) }
            onPressed: m => { lv.vista = at(m.x); lv.moved(lv.vista) }
            onPositionChanged: m => { if (pressed) { lv.vista = at(m.x); lv.moved(lv.vista) } }
        }
        WheelHandler { enabled: lv.activeFocus; onWheel: e => lv.sposta(e.angleDelta.y > 0 ? 5 : -5) }
    }
    component Card: Rectangle {            // scheda di vetro della pagina
        default property alias content: cin.data
        property real pad: 18
        radius: 20
        color: Qt.rgba(0.11, 0.11, 0.17, 0.72)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
        implicitHeight: cin.childrenRect.height + pad * 2
        Item { id: cin; anchors.fill: parent; anchors.margins: parent.pad }
    }
    component ToggleCard: Card {           // comando rapido acceso/spento
        id: tc
        property string icon
        property string title
        property string status
        property bool on
        signal toggled(bool v)
        RowLayout {
            width: parent.width; spacing: 14
            Chip { icon: tc.icon; strong: tc.on }
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Txt { Layout.fillWidth: true; text: tc.title; size: 14; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; text: tc.status; size: 13; alpha: 0.6 } }
            Interruttore { nome: tc.title; on: tc.on; onToggled: v => tc.toggled(v) }
        }
    }
    component LevelCard: Card {            // comando rapido a livello (volume, luminosita')
        id: lc
        property string icon
        property string title
        property string status
        property real value
        property real max: 100
        property bool muted: false
        property bool canMute: false
        signal moved(int v)
        signal mute(bool m)
        ColumnLayout {
            width: parent.width; spacing: 10
            RowLayout { Layout.fillWidth: true; spacing: 14
                Chip { icon: lc.icon; strong: !lc.muted
                       Tocca { nome: (lc.muted ? "Riattiva " : "Silenzia ") + lc.title; anchors.fill: parent; enabled: lc.canMute; cursorShape: Qt.PointingHandCursor; onClicked: lc.mute(!lc.muted) } }
                ColumnLayout { Layout.fillWidth: true; spacing: 2
                    Txt { Layout.fillWidth: true; text: lc.title; size: 14; font.weight: Font.DemiBold }
                    Txt { Layout.fillWidth: true; text: lc.status; size: 13; alpha: 0.6 } }
                Txt { text: lc.muted ? "Muto" : Math.round(lc.value) + "%"; size: 14; font.weight: Font.DemiBold; color: lc.muted ? Theme.red : Theme.text }
            }
            Level { Layout.fillWidth: true; nome: lc.title; value: lc.value; max: lc.max; opacity: lc.muted ? 0.4 : 1; onMoved: v => lc.moved(v) }
        }
    }
    component Tile: Rectangle {            // pagina completa o strumento
        id: tl
        property var item
        property bool showCat: false
        radius: 16; implicitHeight: 76
        color: tma.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(0.11, 0.11, 0.17, 0.72)
        readonly property bool chiesta: win.evidenzia !== "" && !!item && item.id === win.evidenzia
        border.width: chiesta ? 2 : 1; border.color: chiesta ? Theme.accent : tma.containsMouse ? Theme.alpha(Theme.accent, 0.5) : Qt.rgba(1, 1, 1, 0.07)
        scale: tma.pressed ? 0.98 : 1
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
        RowLayout {
            anchors.fill: parent; anchors.margins: 14; spacing: 14
            Chip { icon: tl.item.icon; px: 20 }
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Txt { Layout.fillWidth: true; text: tl.item.title; size: 14; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; text: tl.showCat ? tl.item.cat + " · " + tl.item.sub : tl.item.sub; size: 12; alpha: 0.6 } }
            // freccia: apre una finestra (pagina KDE) o uno strumento Mocha
            readonly property bool fuori: tl.item.kind === "kcm" && !win.mocha.includes(tl.item.id)
            Txt { text: parent.fuori ? "↗" : "›"; size: parent.fuori ? 16 : 22; alpha: tma.containsMouse ? 0.9 : 0.6; color: Theme.accent }
        }
        Tocca { id: tma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: tl.item.kind === "page" ? win.go(tl.item.id) : api.open(tl.item.kind, tl.item.id) }
    }
    component SectionTitle: Txt { size: 12; font.weight: Font.Bold; font.letterSpacing: 1.0; color: Qt.lighter(Theme.accent, 1.15) }
    component Logo: Rectangle {            // la M di Mocha OS
        property real px: 40
        width: px; height: px; radius: px * 0.26; color: "transparent"
        border.width: Math.max(2, px * 0.07); border.color: Theme.accent
        Text { anchors.centerIn: parent; anchors.verticalCenterOffset: parent.px * 0.03; text: "M"; color: Theme.text
               font.family: "Comfortaa"; font.bold: true; font.pixelSize: parent.px * 0.55 }
    }

    // ================= barra laterale =================
    Rectangle {
        id: side
        anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
        width: 286
        color: Qt.rgba(0.07, 0.07, 0.11, 0.55)
        Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Qt.rgba(1, 1, 1, 0.06) }
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 18; anchors.topMargin: 22; spacing: 14
            // intestazione: clic = home
            Item {
                Layout.fillWidth: true; implicitHeight: 46
                RowLayout { anchors.fill: parent; spacing: 12
                    Logo { px: 42 }
                    ColumnLayout { Layout.fillWidth: true; Layout.maximumWidth: 9999; spacing: 0
                        Txt { text: "Impostazioni"; size: 20; display: true; font.weight: Font.DemiBold }
                        Txt { text: "Mocha OS"; size: 12; alpha: 0.6 } } }
                Tocca { nome: "Impostazioni, pagina iniziale"; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.go("") }
            }
            // ricerca
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 42; radius: 16
                color: Qt.rgba(0, 0, 0, 0.25)
                border.width: search.activeFocus ? 2 : 0; border.color: Theme.accent
                Ico { id: lens; name: "search"; px: 16; anchors.left: parent.left; anchors.leftMargin: 14; anchors.verticalCenter: parent.verticalCenter; opacity: 0.7 }
                TextInput {
                    Destro {}
                    id: search
                    anchors.left: lens.right; anchors.leftMargin: 10; anchors.right: parent.right; anchors.rightMargin: 14
                    height: parent.height; verticalAlignment: TextInput.AlignVCenter
                    color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); selectByMouse: true; clip: true
                    selectionColor: Theme.alpha(Theme.accent, 0.5)
                    onTextChanged: { win.query = text.trim(); api.find(win.query) }
                    Keys.onReturnPressed: if (win.results.length) { const r = win.results[0]; r.kind === "page" ? win.go(r.id) : api.open(r.kind, r.id) }
                    Txt { visible: search.text === ""; text: "Cerca un'impostazione"; size: 14; alpha: 0.6; anchors.verticalCenter: parent.verticalCenter }
                }
            }
            // categorie
            ListView {
                id: catList
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 2; boundsBehavior: Flickable.StopAtBounds
                model: win.cats
                delegate: Rectangle {
                    id: row
                    required property var modelData
                    readonly property bool sel: win.page === modelData.id && win.query === ""
                    width: ListView.view.width; height: 46; radius: 16
                    color: sel ? Theme.alpha(Theme.accent, 0.20) : (rma.containsMouse ? Qt.rgba(1, 1, 1, 0.06) : "transparent")
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 10; spacing: 12
                        Rectangle { width: 32; height: 32; radius: 12   // icone monocromatiche, tutte dello stesso stile
                                    color: row.sel ? Theme.accent : Qt.rgba(1, 1, 1, rma.containsMouse ? 0.11 : 0.07)
                                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                                    Ico { anchors.centerIn: parent; name: row.modelData.sym || row.modelData.icon; px: 16; tinta: row.sel ? Theme.crust : "transparent"; opacity: row.sel ? 1 : 0.85 } }
                        Txt { Layout.fillWidth: true; text: row.modelData.title; size: 14; font.weight: row.sel ? Font.DemiBold : Font.Normal }
                    }
                    Tocca { id: rma; pieno: row.sel; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(row.modelData.id) }
                }
            }
            // le impostazioni KDE di sempre, per tutto il resto
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 40; radius: 16
                color: kma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.03)
                RowLayout { anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; spacing: 10
                    Ico { name: "preferences-system-symbolic"; px: 16; tinta: Theme.text; opacity: 0.7 }
                    Txt { Layout.fillWidth: true; text: "Tutte le impostazioni KDE"; size: 13; alpha: 0.7 }
                    Txt { text: "↗"; size: 13; alpha: 0.6 } }
                Tocca { id: kma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: api.open("kde", "") }
            }
        }
    }

    // ================= contenuto =================
    Flickable {
        id: scroller
        anchors.left: side.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
        contentHeight: body.implicitHeight + 64
        clip: true; boundsBehavior: Flickable.StopAtBounds
        ColumnLayout {
            id: body
            x: 40; y: 34; width: scroller.width - 80
            spacing: 22

            // ---------- risultati della ricerca ----------
            ColumnLayout {
                visible: win.query !== ""; Layout.fillWidth: true; spacing: 12
                Txt { Layout.fillWidth: true; text: win.results.length ? "Risultati per «" + win.query + "»" : "Nessun risultato per «" + win.query + "»"; size: 28; display: true; font.weight: Font.Bold }
                Txt { visible: !win.results.length; text: "Prova con un'altra parola, oppure cerca nelle impostazioni KDE complete."; size: 14; alpha: 0.6 }
                GridLayout {
                    Layout.fillWidth: true; columns: body.width > 760 ? 2 : 1; rowSpacing: 10; columnSpacing: 10
                    Repeater { model: win.results; Tile { required property var modelData; item: modelData; showCat: true; Layout.fillWidth: true } }
                }
            }

            // ---------- home ----------
            ColumnLayout {
                visible: win.query === "" && win.page === ""; Layout.fillWidth: true; spacing: 22
                // eroe: logo, nome, utente
                Card {
                    Layout.fillWidth: true; pad: 26
                    RowLayout {
                        width: parent.width; spacing: 22
                        Logo { px: 84 }
                        ColumnLayout { Layout.maximumWidth: 9999; Layout.fillWidth: true; spacing: 4
                            Txt { text: "Ciao" + (win.st.user ? ", " + win.st.user.split(" ")[0] : ""); size: 28; display: true; font.weight: Font.Bold }
                            Txt { text: ((win.st.about || {}).name || "Mocha OS") + " · " + ((win.st.about || {}).base || ""); size: 14; alpha: 0.65 }
                            Txt { text: (win.st.about || {}).host ? "Questo PC si chiama " + win.st.about.host : ""; size: 13; alpha: 0.6 } }
                        Btn { text: "Sfondi e colori"; icon: "applications-graphics-symbolic"; onClicked: win.go("aspetto") }
                    }
                }
                // controlli rapidi
                SectionTitle { text: "RAPIDI" }
                GridLayout {
                    id: rapidi
                    readonly property int schede: 2 + (win.st.wific !== false) + (win.st.btc !== false)
                    Layout.fillWidth: true; columns: body.width > 820 ? 3 : 2; rowSpacing: 12; columnSpacing: 12
                    ToggleCard { visible: win.st.wific !== false; Layout.fillWidth: true; icon: "network-wireless-symbolic"; title: "Wi-Fi"; on: !!win.st.wifi
                                 status: win.st.wifi ? (win.st.net || "") : "Spento"; onToggled: v => api.toggle("wifi", v) }
                    ToggleCard { visible: win.st.btc !== false; Layout.fillWidth: true; icon: "network-bluetooth-symbolic"; title: "Bluetooth"; on: !!win.st.bt
                                 status: win.st.bt ? (win.st.btDevices ? win.st.btDevices + (win.st.btDevices === 1 ? " connesso" : " connessi") : "Acceso") : "Spento"; onToggled: v => api.toggle("bt", v) }
                    ToggleCard { Layout.fillWidth: true; icon: "night-light-symbolic"; title: "Luce notturna"; on: !!win.st.night
                                 status: win.st.night ? "Colori caldi la sera" : "Spenta"; onToggled: v => api.toggle("night", v) }
                    ToggleCard { Layout.fillWidth: true; icon: "notifications-disabled-symbolic"; title: "Non disturbare"; on: !!win.st.dnd
                                 status: win.st.dnd ? "Notifiche in silenzio" : "Spento"; onToggled: v => api.toggle("dnd", v) }
                    LevelCard { Layout.fillWidth: true; Layout.columnSpan: rapidi.columns - rapidi.schede % rapidi.columns; icon: "audio-volume-high-symbolic"; title: "Volume"
                                status: win.st.output || ""; value: win.st.volume || 0; muted: !!win.st.muted; canMute: true
                                onMoved: v => api.setLevel("volume", v); onMute: m => api.toggle("mute", m) }
                }
                // categorie a schede
                SectionTitle { text: "TUTTE LE IMPOSTAZIONI" }
                GridLayout {
                    Layout.fillWidth: true; columns: body.width > 820 ? 3 : 2; rowSpacing: 12; columnSpacing: 12
                    Repeater {
                        model: win.cats
                        Rectangle {
                            id: cc
                            required property var modelData
                            Layout.fillWidth: true; implicitHeight: 96; radius: 20
                            color: cma.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(0.11, 0.11, 0.17, 0.72)
                            border.width: 1; border.color: cma.containsMouse ? Theme.alpha(Theme.accent, 0.5) : Qt.rgba(1, 1, 1, 0.07)
                            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                            RowLayout { anchors.fill: parent; anchors.margins: 16; spacing: 14
                                Chip { icon: cc.modelData.sym || cc.modelData.icon; px: 22 }
                                ColumnLayout { Layout.fillWidth: true; spacing: 3
                                    Txt { Layout.fillWidth: true; text: cc.modelData.title; size: 14; font.weight: Font.DemiBold }
                                    Txt { Layout.fillWidth: true; text: cc.modelData.desc; size: 12; alpha: 0.6; wrapMode: Text.WordWrap; maximumLineCount: 2 } } }
                            Tocca { id: cma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(cc.modelData.id) }
                        }
                    }
                }
            }

            // ---------- una pagina di Mocha OS ----------
            Pagina { id: foglio; visible: win.inPagina; Layout.fillWidth: true; dati: win.pag; lavoro: api.lavoro; categoria: win.cat ? win.cat.title : ""; onIndietro: win.indietro() }

            // ---------- pagina di una categoria ----------
            ColumnLayout {
                visible: win.query === "" && win.cat !== null && !win.inPagina; Layout.fillWidth: true; spacing: 18
                RowLayout { spacing: 18
                    Chip { icon: win.cat ? win.cat.sym || win.cat.icon : ""; px: 28; strong: true }
                    ColumnLayout { spacing: 2
                        Txt { text: win.cat ? win.cat.title : ""; size: 28; display: true; font.weight: Font.Bold }
                        Txt { text: win.cat ? win.cat.desc : ""; size: 14; alpha: 0.6 } } }

                // comandi rapidi della categoria
                Repeater {
                    model: win.cat ? win.cat.quick : []
                    Loader {
                        required property string modelData
                        Layout.fillWidth: true
                        visible: modelData === "bright" ? (win.st.bright ?? -1) >= 0 : modelData === "wifi" ? win.st.wific !== false : modelData === "bt" ? win.st.btc !== false : true      // senza schermi regolabili non resta un vuoto
                        sourceComponent: ({ wifi: qWifi, bt: qBt, volume: qVolume, mic: qMic, bright: qBright, night: qNight,
                                            screens: qScreens, accent: qAccent, modes: qModes, dnd: qDnd, profile: qProfile,
                                            keys: qKeys, browser: qBrowser, user: qUser, about: qAbout, grafica: qGrafica, ai: qAi, vivi: qVivi, profili: qProfili, pronte: qPronte, isola: qIsola })[modelData] || null
                    }
                }
                SectionTitle { text: "ALTRE IMPOSTAZIONI"; visible: win.cat && win.cat.items.length; Layout.topMargin: 6 }
                GridLayout {
                    Layout.fillWidth: true; columns: body.width > 760 ? 2 : 1; rowSpacing: 10; columnSpacing: 10
                    Repeater { model: win.cat ? win.cat.items : []; Tile { required property var modelData; item: modelData; Layout.fillWidth: true } }
                }
            }
        }
    }

    // ================= com'è andata =================
    Rectangle {
        id: avviso
        property bool bene: true
        property bool su: false
        function mostra(t, b) { messaggio.text = t; bene = b; su = true; if (b) via.restart(); else via.stop() }
        function chiudi() { su = false }        // un errore resta fino all'azione successiva
        Connections { target: api; function onLavoroChanged() { if (api.lavoro !== "") avviso.chiudi() } }
        Connections { target: win; function onPageChanged() { avviso.chiudi() } }
        Timer { id: via; interval: 5000; onTriggered: avviso.su = false }
        anchors.horizontalCenter: scroller.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: su ? 24 : 8
        width: Math.min(scroller.width - 80, messaggio.implicitWidth + 74); height: messaggio.implicitHeight + 26; radius: 20
        color: Theme.mantle; border.width: 1; border.color: Theme.alpha(bene ? Theme.green : Theme.peach, 0.5)
        opacity: su ? 1 : 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Behavior on anchors.bottomMargin { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Txt { id: segno; anchors.left: parent.left; anchors.leftMargin: 18; anchors.verticalCenter: parent.verticalCenter; text: avviso.bene ? "✓" : "!"; size: 16; font.weight: Font.Bold; color: avviso.bene ? Theme.green : Theme.peach }
        TextEdit { Destro {} id: messaggio; anchors.left: segno.right; anchors.leftMargin: 12; anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter
                   readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; color: Theme.text; selectionColor: Theme.alpha(Theme.accent, 0.5); font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo) }
        HoverHandler { onHoveredChanged: if (avviso.bene) hovered ? via.stop() : via.restart() }
    }
    // schermi: senza risposta si torna com'era
    Rectangle {
        id: ritorno
        property int resta: 15
        visible: false; anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.55)
        function rispondi(v) { visible = false; api.rispondiRitorno(v) }
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: w => w.accepted = true }
        Timer { interval: 1000; repeat: true; running: ritorno.visible; onTriggered: if (--ritorno.resta <= 0) { ritorno.visible = false; api.ritornoScaduto(); rileggi.restart() } }
        Timer { id: rileggi; interval: 1500; onTriggered: api.leggiPagina() }
        Shortcut { sequence: "Escape"; enabled: ritorno.visible; onActivated: ritorno.rispondi(false) }
        Rectangle {
            anchors.centerIn: parent; width: 420; height: dentro.implicitHeight + 48; radius: 24; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
            ColumnLayout { id: dentro; anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; anchors.margins: 24; spacing: 8
                Txt { text: "Va bene così?"; size: 20; display: true; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14; alpha: 0.75; text: "Se non rispondi, fra " + ritorno.resta + (ritorno.resta === 1 ? " secondo" : " secondi") + " lo schermo torna com'era." }
                RowLayout { Layout.topMargin: 12; Layout.alignment: Qt.AlignRight; spacing: 8
                    Btn { id: comera; text: "Torna com'era"; activeFocusOnTab: true; KeyNavigation.tab: vaBene; KeyNavigation.backtab: vaBene; onClicked: ritorno.rispondi(false) }
                    Btn { id: vaBene; text: "Va bene"; primary: true; activeFocusOnTab: true; KeyNavigation.tab: comera; KeyNavigation.backtab: comera; onClicked: ritorno.rispondi(true) } } } }
    }

    // ================= comandi rapidi =================
    Component { id: qWifi
        ToggleCard { icon: "network-wireless-symbolic"; title: "Wi-Fi"; on: !!win.st.wifi; status: win.st.wifi ? (!win.st.net || win.st.net === "Non connesso" ? "Acceso, nessuna rete" : "Connesso a " + win.st.net) : "Spento"
                     onToggled: v => api.toggle("wifi", v) } }
    Component { id: qBt
        ToggleCard { icon: "network-bluetooth-symbolic"; title: "Bluetooth"; on: !!win.st.bt
                     status: win.st.bt ? (win.st.btDevices ? (win.st.btDevices === 1 ? "1 dispositivo connesso" : win.st.btDevices + " dispositivi connessi") : "Acceso, nessun dispositivo connesso") : "Spento"
                     onToggled: v => api.toggle("bt", v) } }
    Component { id: qVolume
        LevelCard { icon: "audio-volume-high-symbolic"; title: "Volume"; status: win.st.output || ""; value: win.st.volume || 0; max: 100
                    muted: !!win.st.muted; canMute: true; onMoved: v => api.setLevel("volume", v); onMute: m => api.toggle("mute", m) } }
    Component { id: qMic
        LevelCard { icon: "audio-input-microphone-symbolic"; title: "Microfono"; status: win.st.micMuted ? "Disattivato" : "Attivo"; value: win.st.mic || 0
                    muted: !!win.st.micMuted; canMute: true; onMoved: v => api.setLevel("mic", v); onMute: m => api.toggle("micMute", m) } }
    Component { id: qBright
        LevelCard { icon: "display-brightness-symbolic"; title: "Luminosità"; status: "Tutti gli schermi che la supportano"
                    value: Math.max(0, win.st.bright ?? 0); onMoved: v => api.setLevel("bright", v) } }
    Component { id: qNight
        ToggleCard { icon: "night-light-symbolic"; title: "Luce notturna"; on: !!win.st.night; status: win.st.night ? "Colori più caldi la sera" : "Spenta"
                     onToggled: v => api.toggle("night", v) } }
    Component { id: qDnd
        ToggleCard { icon: "notifications-disabled-symbolic"; title: "Non disturbare"; on: !!win.st.dnd
                     status: win.st.dnd ? "Le notifiche arrivano in silenzio" : "Le notifiche si vedono subito"; onToggled: v => api.toggle("dnd", v) } }
    Component { id: qIsola
        ToggleCard { icon: "preferences-desktop-notification-symbolic"; title: "Notifiche nell'isola"; on: win.st.isola !== false
                     status: win.st.isola !== false ? "Arrivano in Mocha Island, con i loro pulsanti" : "Usano i popup di Plasma"
                     onToggled: v => api.toggle("isola", v) } }
    Component { id: qScreens
        Card {
            ColumnLayout { width: parent.width; spacing: 12
                Txt { text: "Schermi collegati"; size: 16; font.weight: Font.DemiBold }
                RowLayout { Layout.fillWidth: true; spacing: 12
                    Repeater { model: win.st.screens || []
                        Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; implicitHeight: 92; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                            border.width: modelData.primary ? 1.5 : 0; border.color: Theme.accent
                            ColumnLayout { anchors.centerIn: parent; spacing: 3
                                Ico { name: "video-display-symbolic"; px: 26; tinta: Theme.accent; Layout.alignment: Qt.AlignHCenter }
                                Txt { Layout.alignment: Qt.AlignHCenter; text: modelData.name + (modelData.primary ? " · principale" : ""); size: 13; font.weight: Font.DemiBold }
                                Txt { Layout.alignment: Qt.AlignHCenter; text: modelData.res + " · " + modelData.hz + " Hz · " + modelData.scale + "%"; size: 12; alpha: 0.6 } }
                        } } } } } }
    Component { id: qAccent
        Card {
            ColumnLayout { width: parent.width; spacing: 14
                RowLayout { Layout.fillWidth: true; spacing: 16
                    ColumnLayout { Layout.maximumWidth: 9999; Layout.fillWidth: true; spacing: 2
                        Txt { text: "Colore d'accento"; size: 16; font.weight: Font.DemiBold }
                        Txt { text: win.st.accentMode === "fixed" ? "Scelto da te: " + (win.st.accent || "").toUpperCase()
                                                                  : "Di solito lo prende dallo sfondo. Puoi anche sceglierlo tu."; size: 13; alpha: 0.6 } }
                    Btn { text: "Sfondi e colori"; icon: "applications-graphics-symbolic"; onClicked: api.open("cmd", "studio") } }
                // i colori di Mocha, piu' «dallo sfondo»: un clic e cambia tutto il sistema
                Row { spacing: 12
                    Rectangle {
                        width: 34; height: 34; radius: 17
                        readonly property bool sel: win.st.accentMode !== "fixed"
                        gradient: Gradient { orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: Theme.peach } GradientStop { position: 0.5; color: Theme.mauve } GradientStop { position: 1; color: Theme.blue } }
                        border.width: sel ? 3 : 0; border.color: "white"
                        scale: am.containsMouse ? 1.1 : 1; Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
                        Txt { anchors.centerIn: parent; text: "A"; size: 13; font.weight: Font.Black; color: Theme.crust }
                        Tocca { id: am; nome: "Accento dallo sfondo"; pieno: true; raggio: 22; anchors.fill: parent; anchors.margins: -5; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: api.setAccent("auto") } }
                    Repeater { model: [Theme.peach, Theme.mauve, Theme.blue, Theme.green, Theme.pink, Theme.yellow].map(String)
                        Rectangle {
                            required property string modelData; required property int index
                            readonly property bool sel: win.st.accentMode === "fixed" && (win.st.accentColor || "").toLowerCase() === modelData
                            width: 34; height: 34; radius: 17; color: modelData
                            border.width: sel ? 3 : 0; border.color: "white"
                            scale: sm.containsMouse ? 1.1 : 1; Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
                            Tocca { id: sm; nome: "Accento " + ["pesca", "malva", "azzurro", "verde", "rosa", "giallo"][index]; pieno: true; raggio: 22; anchors.fill: parent; anchors.margins: -5; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: api.setAccent(modelData) } } } }
            } } }
    Component { id: qModes
        Card {
            ColumnLayout { width: parent.width; spacing: 12
                Txt { text: "Modalità"; size: 16; font.weight: Font.DemiBold }
                Txt { text: "Cambiano insieme notifiche, prestazioni e luci in un clic."; size: 13; alpha: 0.6 }
                Flow { Layout.fillWidth: true; spacing: 8
                    Repeater { model: win.st.modes || []
                        Btn { required property var modelData; text: modelData.title
                              icon: ({ gioco: "input-gaming-symbolic", relax: "weather-clear-night-symbolic", presentazione: "video-display-symbolic" })[modelData.id] || modelData.icon
                              selected: win.st.mode === modelData.id; onClicked: api.toggleMode(modelData.id) } } } } } }
    Component { id: qProfile
        Card {
            ColumnLayout { width: parent.width; spacing: 12
                Txt { text: "Prestazioni"; size: 16; font.weight: Font.DemiBold }
                RowLayout { Layout.fillWidth: true; spacing: 8
                    Repeater { model: [["power-saver", "Silenzioso", "Consuma poco, ventole basse"], ["balanced", "Bilanciato", "Per tutti i giorni"],
                                       ["performance", "Al massimo", "Giochi e lavori pesanti"]]
                        Rectangle {
                            required property var modelData
                            readonly property bool sel: win.st.profile === modelData[0]
                            Layout.fillWidth: true; implicitHeight: 70; radius: 16
                            color: sel ? Theme.alpha(Theme.accent, 0.25) : (pma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04))
                            border.width: sel ? 1.5 : 0; border.color: Theme.accent
                            ColumnLayout { anchors.centerIn: parent; spacing: 2
                                Txt { Layout.alignment: Qt.AlignHCenter; text: modelData[1]; size: 14; font.weight: Font.DemiBold }
                                Txt { Layout.alignment: Qt.AlignHCenter; text: modelData[2]; size: 12; alpha: 0.6 } }
                            Tocca { id: pma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: api.setProfile(modelData[0]) }
                        } } } } } }
    Component { id: qKeys
        Card {
            ColumnLayout { width: parent.width; spacing: 10
                Txt { text: "Scorciatoie di Mocha OS"; size: 16; font.weight: Font.DemiBold }
                GridLayout { columns: 2; columnSpacing: 24; rowSpacing: 6
                    Repeater { model: [["Windows + /", "Tutte le scorciatoie"], ["Alt + Spazio", "Hover"], ["Windows + Z", "Dove eravamo"],
                                       ["Windows + Alt + T", "Frasi pronte"], ["Windows + Esc", "Perché è lento?"], ["Windows + W", "Panoramica"],
                                       ["Windows + I", "Impostazioni"], ["Windows + Alt + O", "Oggi"]]
                        RowLayout { required property var modelData; spacing: 10
                            Rectangle { implicitWidth: kt.implicitWidth + 16; implicitHeight: 26; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.08)
                                Txt { id: kt; anchors.centerIn: parent; text: modelData[0]; size: 12; font.weight: Font.DemiBold; color: Theme.accent } }
                            Txt { text: modelData[1]; size: 13; alpha: 0.8 } } } } } } }
    Component { id: qProfili
        Card {
            pad: 20
            ColumnLayout {
                width: parent.width; spacing: 10
                Txt { text: "Profili per app"; size: 16; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.6
                      text: "Quando apri queste app la modalità giusta si accende da sola, e si spegne quando le chiudi. Se hai scelto tu una modalità, resta la tua." }
                Repeater {
                    model: win.st.profili || []
                    RowLayout {
                        required property var modelData
                        Layout.fillWidth: true; spacing: 12
                        ColumnLayout { Layout.fillWidth: true; spacing: 0
                            Txt { text: modelData.name; size: 14; font.weight: Font.DemiBold }
                            Txt { text: modelData.desc; size: 12; alpha: 0.6; Layout.fillWidth: true; elide: Text.ElideRight } }
                        Interruttore { nome: modelData.name; on: !!modelData.on; onToggled: v => api.toggle("profilo:" + modelData.id, v) }
                    }
                }
            }
        } }
    Component { id: qPronte
        ToggleCard { icon: "system-run-symbolic"; title: "App pronte dopo l'accesso"; on: !!win.st.pronte
                     status: win.st.pronte ? "Rileggo in anticipo le app della dock, senza avviarle" : "Spento, elenco cancellato"
                     onToggled: v => api.toggle("pronte", v) } }
    Component { id: qVivi
        ToggleCard { icon: "preferences-desktop-wallpaper-symbolic"; title: "Sfondi vivi"; on: !!win.st.vivi
                     status: win.st.vivi ? "Lo sfondo respira e segue il meteo (pausa in Gioco)" : "Sfondo fermo"
                     onToggled: v => api.toggle("vivi", v) } }
    Component { id: qAi
        Card {
            pad: 22
            readonly property var a: win.st.ai || ({ sdk: false, key: false })
            ColumnLayout {
                width: parent.width; spacing: 14
                RowLayout { spacing: 14
                    Rectangle { width: 46; height: 46; radius: 16
                        gradient: Gradient { orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: Theme.accent } GradientStop { position: 1; color: Qt.lighter(Theme.accent, 1.35) } }
                        Txt { anchors.centerIn: parent; text: "✦"; size: 22; color: Theme.crust; font.weight: Font.Bold } }
                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                        Txt { text: (win.st.ai || {}).sdk && (win.st.ai || {}).key ? "Mocha AI è pronta" : "Collega un'IA a Mocha AI"; size: 16; font.weight: Font.DemiBold }
                        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.6
                              text: "Le azioni pronte (volume, file, promemoria…) funzionano già così. Un'IA serve per le domande libere: scegli quella che preferisci. Le domande partono solo quando le fai tu; appunti e schermo solo se li chiedi." } }
                }
                // quale IA: Claude (abbonamento o chiave) oppure un'altra
                Txt { text: "Quale IA usi?"; size: 13; font.weight: Font.DemiBold; alpha: 0.75 }
                Flow { Layout.fillWidth: true; spacing: 8
                    Repeater { model: win.st.aiProviders || []
                        Rectangle {
                            required property var modelData
                            readonly property bool sel: (win.st.ai || {}).backend === modelData.id
                            width: pl.implicitWidth + 28; height: 34; radius: 17
                            color: sel ? Theme.accent : Qt.rgba(1, 1, 1, pm.containsMouse ? 0.12 : 0.07)
                            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                            Txt { id: pl; anchors.centerIn: parent; text: modelData.name; size: 13; font.weight: sel ? Font.Bold : Font.Normal
                                  color: sel ? Theme.crust : Theme.text }
                            Tocca { id: pm; pieno: sel; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: api.setAiBackend(modelData.id) } } } }
                // con Claude Code: niente da configurare
                RowLayout { visible: (win.st.ai || {}).backend === "code"; Layout.fillWidth: true; spacing: 12
                    Rectangle { width: 26; height: 26; radius: 13; color: Theme.green
                        Txt { anchors.centerIn: parent; text: "✓"; size: 12; font.weight: Font.Bold; color: Theme.crust } }
                    Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14
                          text: "Usa il tuo abbonamento a Claude tramite Claude Code: nessuna chiave e nessun costo in più (conta nei limiti d'uso dell'abbonamento)." } }
                // Claude con chiave: serve la libreria
                RowLayout { visible: (win.st.ai || {}).backend === "api"; Layout.fillWidth: true; spacing: 12
                    Rectangle { width: 26; height: 26; radius: 13; color: (win.st.ai || {}).sdk ? Theme.green : Qt.rgba(1, 1, 1, 0.1)
                        Txt { anchors.centerIn: parent; text: (win.st.ai || {}).sdk ? "✓" : "1"; size: 12; font.weight: Font.Bold; color: (win.st.ai || {}).sdk ? Theme.crust : Theme.text } }
                    Txt { Layout.fillWidth: true; text: (win.st.ai || {}).sdk ? "Libreria di Claude installata" : "Installa la libreria di Claude (python3-anthropic, chiede la password)"; size: 14; wrapMode: Text.WordWrap }
                    Btn { visible: !(win.st.ai || {}).sdk; text: "Installa"; onClicked: api.installAi() }
                }
                // IA sul PC: niente chiave
                RowLayout { visible: !!(win.st.ai || {}).local; Layout.fillWidth: true; spacing: 12
                    Rectangle { width: 26; height: 26; radius: 13; color: Theme.green
                        Txt { anchors.centerIn: parent; text: "✓"; size: 12; font.weight: Font.Bold; color: Theme.crust } }
                    Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14
                          text: (win.st.ai || {}).provider + " gira su questo PC: nessuna chiave, e le domande non escono dal computer. Tienilo aperto mentre usi Mocha AI." } }
                // indirizzo (solo «Altro»)
                RowLayout { visible: (win.st.ai || {}).backend === "custom"; Layout.fillWidth: true; spacing: 8
                    Rectangle { Layout.fillWidth: true; implicitHeight: 40; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                        border.width: baseIn.activeFocus ? 2 : 0; border.color: Theme.accent
                        TextInput { Destro {} id: baseIn; selectionColor: Theme.alpha(Theme.accent, 0.5); anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; verticalAlignment: TextInput.AlignVCenter
                            color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(13 * Theme.testo); clip: true; text: (win.st.ai || {}).base || ""
                            onAccepted: api.setAiBase(text)
                            Txt { visible: baseIn.text === ""; anchors.verticalCenter: parent.verticalCenter; text: "https://…/v1"; size: 13; alpha: 0.6 } } }
                    Btn { text: "Usa"; onClicked: api.setAiBase(baseIn.text) } }
                // chiave
                RowLayout { visible: (win.st.ai || {}).backend !== "code" && !(win.st.ai || {}).local; Layout.fillWidth: true; spacing: 12
                    Rectangle { width: 26; height: 26; radius: 13; color: (win.st.ai || {}).key ? Theme.green : Qt.rgba(1, 1, 1, 0.1)
                        Txt { anchors.centerIn: parent; text: (win.st.ai || {}).key ? "✓" : "2"; size: 12; font.weight: Font.Bold; color: (win.st.ai || {}).key ? Theme.crust : Theme.text } }
                    ColumnLayout { Layout.fillWidth: true; spacing: 6
                        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 14
                              text: (win.st.ai || {}).key ? "Chiave salvata su questo PC (puoi sostituirla)"
                                  : (win.st.ai || {}).backend === "api" ? "Incolla la tua chiave API di Claude (da console.anthropic.com › API Keys)"
                                  : "Incolla la tua chiave di " + ((win.st.ai || {}).provider || "") + ((win.st.ai || {}).where ? " (da " + (win.st.ai || {}).where + ")" : "") }
                        RowLayout { Layout.fillWidth: true; spacing: 8
                            Rectangle { Layout.fillWidth: true; implicitHeight: 40; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                                border.width: keyIn.activeFocus ? 2 : 0; border.color: Theme.accent
                                TextInput { Destro {} id: keyIn; selectionColor: Theme.alpha(Theme.accent, 0.5); anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; verticalAlignment: TextInput.AlignVCenter
                                    echoMode: TextInput.Password; color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(13 * Theme.testo); clip: true
                                    onAccepted: { api.saveAiKey(text); text = "" }
                                    Txt { visible: keyIn.text === ""; anchors.verticalCenter: parent.verticalCenter; text: (win.st.ai || {}).backend === "api" ? "sk-ant-…" : "Chiave API…"; size: 13; alpha: 0.6 } } }
                            Btn { text: "Salva"; enabled: keyIn.text.length > 10; onClicked: { api.saveAiKey(keyIn.text); keyIn.text = "" } }
                        }
                    }
                }
                // modello (le altre IA): quelli che l'IA offre davvero
                ColumnLayout { visible: !!(win.st.ai || {}).provider; Layout.fillWidth: true; spacing: 8
                    Component.onCompleted: api.loadAiModels()
                    Txt { text: "Modello" + ((win.st.ai || {}).model ? ": " + (win.st.ai || {}).model : " (scelto in automatico)"); size: 13; font.weight: Font.DemiBold; alpha: 0.75 }
                    Txt { visible: !(win.st.aiModels || []).length; Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.6
                          text: (win.st.ai || {}).key ? "Nessun modello trovato: controlla la chiave o che il programma sia aperto." : "Dopo la chiave compaiono qui i modelli disponibili." }
                    Flow { Layout.fillWidth: true; spacing: 6
                        Repeater { model: win.st.aiModels || []
                            Rectangle {
                                required property var modelData
                                readonly property bool sel: (win.st.ai || {}).model === modelData
                                width: ml.implicitWidth + 22; height: 30; radius: 15
                                color: sel ? Theme.alpha(Theme.accent, 0.3) : Qt.rgba(1, 1, 1, mm.containsMouse ? 0.12 : 0.06)
                                border.width: sel ? 1 : 0; border.color: Theme.accent
                                Txt { id: ml; anchors.centerIn: parent; text: modelData; size: 12 }
                                Tocca { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: api.setAiModel(modelData) } } } } }
                // dettatura vocale (sul PC, niente audio in rete)
                RowLayout { Layout.fillWidth: true; spacing: 12
                    Chip { icon: "audio-input-microphone-symbolic" }
                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                        Txt { text: "Dettatura vocale"; size: 14; font.weight: Font.DemiBold }
                        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.6
                              text: (win.st.voice || {}).pronta ? "Pronta, anche senza internet: Windows + Alt + D per dettare in qualunque app, Ctrl+D in Mocha AI e in Hover."
                                    : "Parli e Mocha scrive. Tutto resta sul PC: serve scaricare una volta il motore e il modello italiano (circa 500 MB)." } }
                    Btn { visible: !(win.st.voice || {}).pronta; text: "Attiva"; primary: true; onClicked: api.setupVoice() }
                    Txt { visible: !!(win.st.voice || {}).pronta; text: "✓"; size: 16; color: Theme.green }
                }
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.6
                      text: "Scorciatoie: Windows + X per chiedere, Windows + Shift + X per Mocha Lens. In Hover scrivi «?» e la domanda. Ctrl+D per dettare." }
            }
        } }
    Component { id: qBrowser
        Card {
            RowLayout { width: parent.width; spacing: 14
                Chip { icon: "internet-web-browser-symbolic" }
                ColumnLayout { Layout.maximumWidth: 9999; Layout.fillWidth: true; spacing: 2
                    Txt { text: "Browser predefinito"; size: 16; font.weight: Font.DemiBold }
                    Txt { text: win.st.browser || "—"; size: 13; alpha: 0.6 } }
                Btn { text: "Cambia"; onClicked: api.open("kcm", "kcm_componentchooser") } } } }
    Component { id: qGrafica
        Card {
            id: gm
            pad: 22
            visible: !!g.tipo
            readonly property var g: win.st.grafica || {}
            readonly property real gib: 1073741824
            property bool avanzate: false
            property int prova: g.scelto > 0 ? g.scelto : (g.meta || 7)
            property bool lavora: false
            function gb(b) { return (b / gib).toLocaleString(Qt.locale(), "f", b < 10 * gib ? 1 : 0).replace(/,0$/, "") + " GB" }
            function scegli(n) { lavora = true; api.setGrafica(n) }
            Connections { target: win; function onStChanged() { gm.lavora = false } }
            Timer { interval: 4000; repeat: true; running: !!gm.g.regolabile && !gm.g.attivo; onTriggered: api.rileggiGrafica() }
            readonly property int limite: g.scelto > 0 ? g.scelto : (g.meta || 0)
            readonly property var scelte: [[0, "Automatica", "Metà della RAM · " + (g.meta || 0) + " GB"],
                                           [Math.round(((g.meta || 0) + (g.massimo || 0)) / 2), "Più grafica", "Giochi pesanti · " + Math.round(((g.meta || 0) + (g.massimo || 0)) / 2) + " GB"],
                                           [g.massimo || 0, "Massima", "IA e grafica 3D · " + (g.massimo || 0) + " GB"]]
            ColumnLayout { width: parent.width; spacing: 14
                RowLayout { Layout.fillWidth: true; spacing: 14
                    Chip { icon: "video-display-symbolic"; strong: true }
                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                        Txt { text: "Memoria grafica"; size: 16; font.weight: Font.DemiBold }
                        Txt { Layout.fillWidth: true; size: 13; alpha: 0.6; wrapMode: Text.WordWrap
                              text: gm.g.tipo === "integrata" ? "La grafica integrata usa la RAM del PC: ora " + gm.gb(gm.g.inUso || 0) + " su " + gm.gb(gm.g.ram || 0)
                                  : gm.g.tipo === "dedicata" ? (gm.g.nome || "La scheda video") + " ha " + gm.gb(gm.g.riservata || 0) + " di memoria propria"
                                  : "La grafica Intel usa la RAM quanto le serve" } }
                    Txt { visible: gm.g.tipo === "integrata"; text: "fino a " + gm.gb(gm.g.condivisa || 0); size: 16; font.weight: Font.DemiBold } }

                // la RAM del PC: riservata dal BIOS, usata ora dalla grafica, quanto può prendere al massimo
                Item { visible: gm.g.tipo === "integrata"; Layout.fillWidth: true; implicitHeight: 14
                    Rectangle { id: barraRam; anchors.fill: parent; radius: 7; color: Qt.rgba(1, 1, 1, 0.08) }
                    Rectangle { height: parent.height; radius: 7; color: Theme.alpha(Theme.accent, 0.22); border.width: 1; border.color: Theme.alpha(Theme.accent, 0.5)
                                width: barraRam.width * Math.min(1, (gm.g.riservata + gm.g.condivisa) / Math.max(1, gm.g.ram)) }
                    Rectangle { height: parent.height; radius: 7; color: Theme.alpha(Theme.accent, 0.7)
                                width: Math.max(14, barraRam.width * Math.min(1, (gm.g.riservata + gm.g.inUso) / Math.max(1, gm.g.ram))) }
                    Rectangle { height: parent.height; radius: 7; color: Theme.accent
                                width: Math.max(10, barraRam.width * (gm.g.riservata / Math.max(1, gm.g.ram))) } }
                Flow { visible: gm.g.tipo === "integrata"; Layout.fillWidth: true; spacing: 16
                    Repeater { model: [[1, "Riservata dal BIOS · " + gm.gb(gm.g.riservata || 0)], [0.7, "Usata adesso"], [0.22, "Può prendere quando serve"]]
                        Row { required property var modelData; spacing: 6
                            Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: Theme.alpha(Theme.accent, modelData[0]) }
                            Txt { text: modelData[1]; size: 12; alpha: 0.6 } } } }

                // le tre scelte
                Txt { visible: !!gm.g.regolabile; Layout.fillWidth: true; Layout.topMargin: 4; size: 13; alpha: 0.75; wrapMode: Text.WordWrap
                      text: "Quanta RAM può prendere la grafica. Più spazio aiuta giochi pesanti e IA sul PC; la grafica la usa solo quando serve e poi la restituisce." }
                RowLayout { visible: !!gm.g.regolabile; Layout.fillWidth: true; spacing: 8; enabled: !!gm.g.attivo && !gm.lavora; opacity: enabled ? 1 : 0.45
                    Repeater { model: gm.scelte
                        Rectangle {
                            required property var modelData
                            readonly property bool sel: modelData[0] === 0 ? (gm.g.scelto || 0) === 0 : gm.g.scelto === modelData[0]
                            Layout.fillWidth: true; implicitHeight: 70; radius: 16
                            color: sel ? Theme.alpha(Theme.accent, 0.25) : (gma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04))
                            border.width: sel ? 1.5 : 0; border.color: Theme.accent
                            ColumnLayout { anchors.centerIn: parent; spacing: 2
                                Txt { Layout.alignment: Qt.AlignHCenter; text: modelData[1]; size: 14; font.weight: Font.DemiBold }
                                Txt { Layout.alignment: Qt.AlignHCenter; text: modelData[2]; size: 12; alpha: 0.6 } }
                            Tocca { id: gma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: if (!sel) gm.scegli(modelData[0]) } } } }

                // la prima volta: serve installare l'aiutante (password, una volta sola)
                RowLayout { visible: !!gm.g.regolabile && !gm.g.attivo; Layout.fillWidth: true; spacing: 12
                    Txt { Layout.fillWidth: true; size: 13; color: Theme.yellow; wrapMode: Text.WordWrap
                          text: "Per cambiarla serve attivare la regolazione, una volta sola, con la password." }
                    Btn { text: "Attiva"; primary: true; icon: "unlock"; onClicked: api.attivaGrafica() } }
                Txt { visible: gm.lavora; size: 13; alpha: 0.6; text: "Aspetto la password…" }
                Txt { visible: !!win.st.graficaErrore; size: 13; color: Theme.red; text: win.st.graficaErrore || "" }
                RowLayout { visible: !!gm.g.regolabile && !!gm.g.riavvio; Layout.fillWidth: true; spacing: 12
                    Txt { Layout.fillWidth: true; size: 13; color: Theme.yellow; wrapMode: Text.WordWrap
                          text: "Scelto: " + (gm.g.scelto > 0 ? gm.g.scelto + " GB" : "automatica") + ". Vale dal prossimo riavvio." }
                    Btn { text: "Riavvia ora"; icon: "system-reboot"; conferma: true; onClicked: api.riavvia() } }

                // opzioni avanzate: il valore preciso
                Txt { visible: !!gm.g.regolabile; text: (gm.avanzate ? "▾" : "▸") + "  Opzioni avanzate"; size: 13; color: Theme.accent
                      Tocca { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: gm.avanzate = !gm.avanzate } }
                ColumnLayout { visible: !!gm.g.regolabile && gm.avanzate; Layout.fillWidth: true; spacing: 10
                    RowLayout { Layout.fillWidth: true; spacing: 14
                        Level { Layout.fillWidth: true; max: (gm.g.massimo || 2) - (gm.g.minimo || 2); value: gm.prova - (gm.g.minimo || 2)
                                enabled: !!gm.g.attivo; onMoved: v => gm.prova = v + (gm.g.minimo || 2) }
                        Txt { text: gm.prova + " GB"; size: 14; font.weight: Font.DemiBold; Layout.preferredWidth: 56 }
                        Btn { text: "Applica"; enabled: !!gm.g.attivo && gm.prova !== gm.g.scelto; opacity: enabled ? 1 : 0.4; onClicked: gm.scegli(gm.prova) } }
                    Txt { Layout.fillWidth: true; size: 12; alpha: 0.6; wrapMode: Text.WordWrap
                          text: "Da " + (gm.g.minimo || 2) + " a " + (gm.g.massimo || 2) + " GB: almeno 4 GB restano sempre ai programmi. "
                              + "La parte riservata dal BIOS (" + gm.gb(gm.g.riservata || 0) + ") si cambia solo dal BIOS, alla voce «UMA Frame Buffer Size»: "
                              + "su Linux conta poco, perché la grafica usa soprattutto la memoria condivisa." } }
            } } }
    Component { id: qUser
        Card {
            RowLayout { width: parent.width; spacing: 16
                Rectangle { width: 56; height: 56; radius: 28; color: Theme.alpha(Theme.accent, 0.25); clip: true
                    Image { anchors.fill: parent; visible: !!win.st.face; source: win.st.face ? "image://round/" + win.st.face : ""; fillMode: Image.PreserveAspectCrop }
                    Txt { anchors.centerIn: parent; visible: !win.st.face; text: (win.st.user || "?").charAt(0); size: 24; font.weight: Font.DemiBold } }
                ColumnLayout { Layout.maximumWidth: 9999; Layout.fillWidth: true; spacing: 2
                    Txt { text: win.st.user || ""; size: 16; font.weight: Font.DemiBold }
                    Txt { text: "Amministratore di questo PC"; size: 13; alpha: 0.6 } }
                Btn { text: "Modifica"; onClicked: api.open("kcm", "kcm_users") } } } }
    Component { id: qAbout
        Card {
            pad: 24
            readonly property var a: win.st.about || {}
            ColumnLayout { width: parent.width; spacing: 18
                RowLayout { spacing: 18
                    Logo { px: 64 }
                    ColumnLayout { spacing: 2
                        Txt { text: (win.st.about || {}).name || "Mocha OS"; size: 28; display: true; font.weight: Font.Bold }
                        Txt { text: (win.st.about || {}).base || ""; size: 13; alpha: 0.6 } } }
                GridLayout {
                    Layout.fillWidth: true; columns: 2; columnSpacing: 12; rowSpacing: 10
                    Repeater {
                        model: { const a = win.st.about || {}
                                 return [["cpu-symbolic", "Processore", a.cpu], ["video-display-symbolic", "Grafica", a.gpu], ["media-memory-symbolic", "Memoria", a.ram],
                                         ["drive-harddisk-symbolic", "Disco", a.disk], ["computer-symbolic", "Nome del PC", a.host], ["chronometer-symbolic", "Acceso da", a.uptime],
                                         ["user-desktop-symbolic", "Desktop", "KDE Plasma " + (a.plasma || "")], ["system-run-symbolic", "Kernel", "Linux " + (a.kernel || "")]] }
                        Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; implicitHeight: 58; radius: 16; color: Qt.rgba(1, 1, 1, 0.04)
                            RowLayout { anchors.fill: parent; anchors.margins: 12; spacing: 12
                                Ico { name: modelData[0]; px: 20; tinta: Theme.accent }
                                ColumnLayout { Layout.fillWidth: true; spacing: 1
                                    Txt { text: modelData[1]; size: 12; alpha: 0.6 }
                                    Txt { Layout.fillWidth: true; text: modelData[2] || "—"; size: 14; font.weight: Font.DemiBold } } }
                        } } }
                // avviso chiesto da Fedora a chi distribuisce un sistema derivato
                Txt { Layout.fillWidth: true; size: 12; wrapMode: Text.WordWrap; color: Theme.subtext; textFormat: Text.StyledText; linkColor: Theme.accent
                      text: "Mocha OS non è fornito né assistito dal Progetto Fedora. Fedora originale: <a href='https://fedoraproject.org/'>fedoraproject.org</a>"
                      onLinkActivated: l => Qt.openUrlExternally(l)
                      HoverHandler { enabled: parent.hoveredLink !== ""; cursorShape: Qt.PointingHandCursor } } } } }
}
