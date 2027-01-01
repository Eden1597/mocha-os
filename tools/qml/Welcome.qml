import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Mocha
import "Lingua.js" as Lingua

// Benvenuto in Mocha OS: intro animata, poi le prime scelte. Tutto si applica subito e si può saltare.
Window {
    id: win
    width: 1080; height: 660
    visible: true
    color: "transparent"
    title: Lingua.t("Benvenuto in Mocha OS")
    flags: Qt.Window | Qt.FramelessWindowHint
    property int page: 0
    readonly property var passi: [Lingua.t("Ciao"), Lingua.t("Sfondo"), Lingua.t("Scrivania"), Lingua.t("Funzioni"), Lingua.t("Programmi"), Lingua.t("Altre app"), Lingua.t("Scorciatoie"), Lingua.t("Fatto")]
    readonly property bool conColonna: page > 0 && page < pages - 1       // saluto e fine restano a tutto campo
    readonly property int pages: 8
    // sfondo
    property var sfondi: []
    property string sfondo: ""
    property int schermi: 1
    property bool estendibile: false
    property bool esteso: false
    // scrivania
    property string dock: "evita"
    property var widgetAccesi: ["orologio", "meteo", "musica"]
    // funzioni
    property var funzioni: { Lingua.lingua(); return api.funzioni() }      // si rilegge quando cambia la lingua
    property var accese: ({})
    property int funzione: 0
    // programmi
    property var categorie: []
    property bool videoManca: false
    property int categoria: 0
    property var scelti: []
    function mettiScelti() { api.installa(scelti); scelti = [] }
    property var lavori: ({})
    readonly property bool installando: Object.values(lavori).some(x => x === "attesa" || x === "installo")
    // ricerca
    property string catalogo: ""
    property bool scaricato: false
    property var trovati: []
    function alterna(lista, v) { return lista.indexOf(v) >= 0 ? lista.filter(x => x !== v) : lista.concat([v]) }
    function lavoro(id) { return lavori[id.toLowerCase()] || "" }
    function stato(app) { const l = lavoro(app.id)
        return l === "attesa" ? Lingua.t("In attesa") : l === "installo" ? Lingua.t("Installazione…") : l === "errore" ? Lingua.t("Non riuscito") : (l === "fatto" || app.presente) ? Lingua.t("Installato") : "" }
    Component.onCompleted: { page = api.start(); api.leggiSfondi(); api.leggiStato(); api.leggiFunzioni(); api.leggiProgrammi(); api.leggiVideo() }
    onPageChanged: { if (page >= 3) api.leggiCatalogo(); if (page === 4 && !videoManca) api.leggiVideo() }
    Connections { target: api
        function onSfondiPronti(r) { win.schermi = r.schermi; win.estendibile = r.estendibile; win.esteso = r.estendibile; win.sfondi = r.elenco
            const a = r.elenco.find(x => x.attuale); if (a) win.sfondo = a.file }
        function onColore(c) { Theme.accent = c }
        function onStatoPronto(s) { win.dock = s.dock; win.widgetAccesi = s.widget }
        function onFunzioniPronte(s) { win.accese = s }
        function onProgrammiPronti(l) { win.categorie = l }
        function onVideoManca(v) { win.videoManca = v }
        function onLavori(l) { win.lavori = l }
        function onCatalogo(s, n) { win.catalogo = s; if (s === "scarico") win.scaricato = true
            if (s === "pronto" && win.scaricato) { win.scaricato = false; api.leggiProgrammi() } }
        function onTrovati(t, l) { if (t === campo.text) win.trovati = l } }
    function go(i) { page = Math.max(0, Math.min(pages - 1, i)) }
    function done() { api.seen(); Qt.quit() }
    Shortcut { sequences: ["Right", "PgDown"]; onActivated: win.page === win.pages - 1 ? win.done() : win.go(win.page + 1) }
    Shortcut { sequences: ["Return", "Enter"]; autoRepeat: false; enabled: !(win.activeFocusItem instanceof TextInput)      // come il pulsante pieno
               onActivated: win.page === win.pages - 1 ? win.done() : win.scelti.length > 0 && !win.installando ? win.mettiScelti() : win.go(win.page + 1) }
    Shortcut { sequences: ["Left", "PgUp"]; onActivated: win.go(win.page - 1) }
    Shortcut { sequence: "Escape"; onActivated: win.done() }
    Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }

    component Key: Rectangle {
        property string k
        implicitWidth: kt.implicitWidth + 18; implicitHeight: 30; radius: 9
        color: Qt.rgba(1, 1, 1, 0.08); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
        Txt { id: kt; anchors.centerIn: parent; text: parent.k; size: 13; font.weight: Font.DemiBold; color: Theme.accent }
    }
    component Blocco: ColumnLayout {         // pezzo di pagina che entra in scena quando la pagina arriva
        id: bl
        property bool viva
        property int n: 0
        property real su: 26
        opacity: 0; spacing: 14
        transform: Translate { y: bl.su }
        onVivaChanged: { entra.stop(); if (viva) entra.start(); else { opacity = 0; su = 26 } }
        Component.onCompleted: if (viva) entra.start()
        SequentialAnimation { id: entra
            PauseAnimation { duration: Theme.ms(120 + bl.n * 90) }
            ParallelAnimation {
                NumberAnimation { target: bl; property: "opacity"; to: 1; duration: Theme.ms(300); easing.type: Easing.OutCubic }
                NumberAnimation { target: bl; property: "su"; to: 0; duration: Theme.ms(520); easing.type: Easing.OutBack; easing.overshoot: 0.9 } } }
    }
    component Spunta: Rectangle {
        id: sp
        property bool acceso
        width: 22; height: 22; radius: 8; color: acceso ? Theme.accent : "transparent"
        border.width: acceso ? 0 : 2; border.color: Theme.alpha(Theme.accent, 0.45)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Txt { anchors.centerIn: parent; text: "✓"; size: 13; font.weight: Font.Bold; color: Theme.crust; scale: sp.acceso ? 1 : 0
              Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } } }
    }
    component Segmenti: Rectangle {          // scelta fra poche voci, con la pillola che scorre
        id: sg
        property var voci: []
        property int scelta: 0
        signal cambiata(int i)
        implicitWidth: rs.implicitWidth + 8; implicitHeight: 38; radius: 19; color: win.riga
        Rectangle { readonly property Item v: rv.count > sg.scelta ? rv.itemAt(sg.scelta) : null
            x: v ? v.x + 4 : 4; y: 4; width: v ? v.width : 0; height: 30; radius: 15; color: Theme.accent
            Behavior on x { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } } Behavior on width { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } } }
        Row { id: rs; x: 4; y: 4
            Repeater { id: rv; model: sg.voci
                Item { required property var modelData; required property int index; width: vt.implicitWidth + 26; height: 30
                    Txt { id: vt; anchors.centerIn: parent; text: modelData; size: 13; font.weight: Font.DemiBold
                          color: index === sg.scelta ? Theme.crust : Theme.text; Behavior on color { ColorAnimation { duration: Theme.ms(180) } } }
                    Tocca { pieno: index === sg.scelta; raggio: 15; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: sg.cambiata(index) } } } }
    }
    // superfici piene, tinte d'accento
    readonly property color fondo: Qt.tint(Theme.mantle, Theme.alpha(Theme.accent, 0.07))
    readonly property color riga: Qt.tint(Theme.riga, Theme.alpha(Theme.accent, 0.07))
    readonly property color riga2: Qt.tint(Theme.rigaSopra, Theme.alpha(Theme.accent, 0.10))
    component Scelta: Rectangle {           // scheda selezionabile (una sola, o con la spunta)
        id: ch
        property string icona: ""
        property string titolo
        property string sotto
        property bool scelto: false
        property bool spunta: false
        property real alto: 82
        signal premuta()
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: alto; radius: 18
        color: scelto ? Qt.tint(win.riga, Theme.alpha(Theme.accent, 0.20)) : cm.containsMouse ? win.riga2 : win.riga
        border.width: 2; border.color: scelto ? Theme.accent : "transparent"
        scale: cm.pressed ? 0.97 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Behavior on border.color { ColorAnimation { duration: Theme.ms(120) } }
        RowLayout { anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 13
            Ico { visible: ch.icona !== ""; name: ch.icona; px: 38 }
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Txt { Layout.fillWidth: true; text: ch.titolo; size: 14.5; font.weight: Font.DemiBold; elide: Text.ElideRight }
                Txt { Layout.fillWidth: true; text: ch.sotto; size: 12; alpha: 0.65; wrapMode: Text.WordWrap; maximumLineCount: 2 } }
            Spunta { visible: ch.spunta; acceso: ch.scelto }
        }
        Tocca { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ch.premuta() }
    }
    component Intro: Item {                 // il segno di Mocha OS che si disegna da solo (circa 2,5 secondi)
        id: it
        property real tratto: 0
        property real emme: 0
        property real parola: 0
        property real capsula: 0
        property real saluto: 0
        readonly property real sinistra: (width - (150 + 20 + ot.implicitWidth + 16 + cap.width)) / 2
        onTrattoChanged: cv.requestPaint()
        SequentialAnimation { running: true
            PauseAnimation { duration: Theme.ms(300) }
            NumberAnimation { target: it; property: "tratto"; to: 1; duration: Theme.ms(900); easing.type: Easing.InOutCubic }
            ParallelAnimation {
                NumberAnimation { target: it; property: "emme"; to: 1; duration: Theme.ms(420); easing.type: Easing.OutBack }
                SequentialAnimation { PauseAnimation { duration: Theme.ms(180) }
                    NumberAnimation { target: it; property: "parola"; to: 1; duration: Theme.ms(480); easing.type: Easing.OutCubic } }
                SequentialAnimation { PauseAnimation { duration: Theme.ms(420) }
                    NumberAnimation { target: it; property: "capsula"; to: 1; duration: Theme.ms(460); easing.type: Easing.OutBack } } }
            NumberAnimation { target: it; property: "saluto"; to: 1; duration: Theme.ms(500); easing.type: Easing.OutCubic }
        }
        Connections { target: Theme; function onAccentChanged() { cv.requestPaint() } }
        Canvas { id: cv; x: it.sinistra; anchors.verticalCenter: parent.verticalCenter; width: 150; height: 150
            onPaint: { const c = getContext("2d"), R = 68, n = 4.2, m = Math.round(180 * it.tratto); c.reset(); if (m < 2) return; c.beginPath()
                for (let j = 0; j <= m; j++) { const a = -Math.PI / 2 + j / 180 * 2 * Math.PI, co = Math.cos(a), si = Math.sin(a)
                    const px = 75 + R * Math.sign(co) * Math.pow(Math.abs(co), 2 / n), py = 75 + R * Math.sign(si) * Math.pow(Math.abs(si), 2 / n)
                    j ? c.lineTo(px, py) : c.moveTo(px, py) }
                if (it.tratto >= 1) c.closePath()
                c.lineWidth = 7.5; c.lineJoin = "bevel"; c.lineCap = "round"; c.strokeStyle = Theme.accent; c.stroke() } }
        Text { anchors.centerIn: cv; text: "M"; color: Theme.text; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 86
               opacity: Math.min(1, it.emme); scale: 0.7 + 0.3 * it.emme }
        Text { id: ot; anchors.verticalCenter: parent.verticalCenter; x: it.sinistra + 170 - (1 - it.parola) * 26; text: "ocha"; color: Theme.text
               font.family: "Comfortaa"; font.bold: true; font.pixelSize: 62; opacity: it.parola }
        Rectangle { id: cap; anchors.verticalCenter: parent.verticalCenter; x: it.sinistra + 170 + ot.implicitWidth + 16
            width: os.implicitWidth + 42; height: 52; radius: 26; color: Theme.accent; opacity: Math.min(1, it.capsula); scale: 0.6 + 0.4 * it.capsula
            Text { id: os; anchors.centerIn: parent; text: "OS"; color: Theme.base; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 29 } }
    }
    component Head: ColumnLayout {
        property string title
        property string sub
        spacing: 6
        Txt { text: parent.title; size: 28; display: true; font.weight: Font.Bold }
        Txt { Layout.fillWidth: true; visible: text !== ""; text: parent.sub; size: 14.5; alpha: 0.7; wrapMode: Text.WordWrap }
    }
    component Alone: Canvas {                // due luci d'accento che si spostano con le pagine, dentro gli angoli tondi
        id: al
        property real p: win.page
        Behavior on p { NumberAnimation { duration: Theme.ms(1000); easing.type: Easing.OutCubic } }
        onPChanged: requestPaint()
        function luce(c, x, y, r, forza) { const a = Theme.accent, g = c.createRadialGradient(x, y, 0, x, y, r)
            g.addColorStop(0, Qt.rgba(a.r, a.g, a.b, forza)); g.addColorStop(1, Qt.rgba(a.r, a.g, a.b, 0)); c.fillStyle = g; c.fillRect(0, 0, width, height) }
        onPaint: { const c = getContext("2d"); c.reset(); c.beginPath(); c.roundedRect(0, 0, width, height, 27, 27); c.clip()
            luce(c, 40 + p * 140, -20, 420, 0.26); luce(c, width - p * 125, height + 40, 420, 0.18) }
        Connections { target: Theme; function onAccentChanged() { al.requestPaint() } }
    }

    Rectangle {
        id: glass
        anchors.fill: parent; radius: 28; color: vetri.attivo ? Theme.alpha(win.fondo, 0.76) : win.fondo      // sfondo sfocato da KWin
        border.width: 1; border.color: Qt.tint(win.riga2, Theme.alpha(Theme.accent, 0.3))
        Behavior on color { ColorAnimation { duration: Theme.ms(500) } }
        scale: 0.94; opacity: 0
        Component.onCompleted: { vetri.aggiungi(glass); apre.start() }
        ParallelAnimation { id: apre
            NumberAnimation { target: glass; property: "opacity"; to: 1; duration: Theme.ms(240) }
            NumberAnimation { target: glass; property: "scale"; to: 1; duration: Theme.ms(480); easing.type: Easing.OutBack } }

        Alone { anchors.fill: parent; anchors.margins: 1 }
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }

        // la colonna dei passi: a che punto sei, e un clic per tornarci
        Rectangle {
            id: colonna
            x: 1; y: 1; width: 236; height: parent.height - 2; topLeftRadius: 27; bottomLeftRadius: 27
            color: Theme.alpha(Theme.crust, 0.38)
            opacity: win.conColonna ? 1 : 0; visible: opacity > 0; enabled: win.conColonna
            Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } }
            RowLayout { x: 20; y: 26; width: parent.width - 40; spacing: 12
                Ico { name: "mochaglass-benvenuto"; px: 38 }
                ColumnLayout { Layout.fillWidth: true; spacing: 0
                    Txt { text: Lingua.t("Benvenuto"); size: 15; font.weight: Font.Bold }
                    Txt { text: Lingua.t("Primo avvio"); size: 12; alpha: 0.65 } } }
            Column { x: 14; y: 88; width: parent.width - 28; spacing: 4
                Repeater { model: win.passi
                    Rectangle {
                        id: ps
                        required property string modelData
                        required property int index
                        readonly property bool qui: index === win.page
                        width: parent.width; height: 42; radius: 14
                        color: qui ? Theme.alpha(Theme.accent, 0.22) : pm.containsMouse ? Theme.alpha(Theme.text, 0.07) : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
                        Rectangle { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 22; height: 22; radius: 11
                            color: ps.index < win.page ? Theme.alpha(Theme.accent, 0.28) : "transparent"; border.width: ps.index < win.page ? 0 : 2; border.color: ps.qui ? Theme.accent : Theme.alpha(Theme.text, 0.3)
                            Txt { anchors.centerIn: parent; text: ps.index < win.page ? "✓" : ps.index + 1; size: 12; font.weight: Font.Bold; color: ps.index <= win.page ? Theme.accent : Theme.text; alpha: ps.index <= win.page ? 1 : 0.65 } }
                        Txt { x: 46; anchors.verticalCenter: parent.verticalCenter; text: ps.modelData; size: 14; font.weight: ps.qui ? Font.DemiBold : Font.Medium; color: ps.qui ? Theme.accent : Theme.text }
                        Tocca { id: pm; nome: ps.modelData; raggio: 14; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(ps.index) }
                    } } }
        }

        // pagine
        Item {
            id: viewport
            anchors.fill: parent; anchors.margins: 36; anchors.topMargin: 36; anchors.bottomMargin: 88; anchors.leftMargin: win.conColonna ? 236 + 36 : 36
            Item {
                id: strip
                width: parent.width; height: parent.height

                component Pagina: Item {
                    property int i
                    readonly property bool viva: win.page === i
                    width: viewport.width; height: viewport.height
                    x: (i - win.page) * 90; opacity: viva ? 1 : 0; visible: opacity > 0; enabled: viva
                    Behavior on x { NumberAnimation { duration: Theme.ms(460); easing.type: Easing.OutCubic } }
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                }

                Pagina { i: 0                 // il segno si disegna, poi la parola, poi il saluto
                    ColumnLayout {
                        anchors.centerIn: parent; width: Math.min(parent.width, 660); spacing: 22
                        Intro { id: intro; Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 520; Layout.preferredHeight: 170 }
                        Txt { Layout.alignment: Qt.AlignHCenter; text: Lingua.t("Ciao, %1", api.name()); size: 32; display: true; font.weight: Font.DemiBold
                              opacity: intro.saluto; transform: Translate { y: (1 - intro.saluto) * 14 } }
                        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 15.5; alpha: 0.7
                              opacity: intro.saluto
                              text: Lingua.t("Sistemiamo un paio di cose prima di iniziare.") }
                        // le lingue di Mocha OS: la guida e gli strumenti cambiano subito, il resto del sistema dal prossimo accesso
                        Segmenti { readonly property var lingue: { Lingua.lingua(); return api.lingue() }
                            visible: lingue.length > 1; opacity: intro.saluto; enabled: opacity > 0.5
                            Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6
                            voci: lingue.map(l => l.nome); scelta: Math.max(0, lingue.findIndex(l => l.scelta))
                            onCambiata: i => { if (i !== scelta) api.cambiaLingua(lingue[i].id) } }
                    }
                }
                Pagina { id: pSfondo; i: 1
                    ColumnLayout {
                        anchors.fill: parent; spacing: 18
                        Blocco { viva: pSfondo.viva; Layout.fillWidth: true
                            RowLayout { Layout.fillWidth: true
                                Head { Layout.fillWidth: true; title: Lingua.t("Sfondo")
                                       sub: win.estendibile ? Lingua.t("Hai %1 schermi: lo sfondo può continuare da uno all'altro.", win.schermi === 2 ? Lingua.t("due") : win.schermi)
                                                            : Lingua.t("I colori del sistema cambiano insieme allo sfondo.") }
                                Segmenti { visible: win.estendibile; voci: [Lingua.t("Esteso"), Lingua.t("Ripetuto")]; scelta: win.esteso ? 0 : 1
                                    onCambiata: i => { win.esteso = i === 0; if (win.sfondo !== "") api.mettiSfondo(win.sfondo, win.esteso) } }
                            }
                        }
                        Blocco { viva: pSfondo.viva; n: 1; Layout.fillWidth: true
                            Rectangle { Layout.fillWidth: true; implicitHeight: 168; radius: 24; color: Theme.accent
                                Behavior on color { ColorAnimation { duration: Theme.ms(500) } }
                                readonly property var s: win.sfondi.find(x => x.file === win.sfondo) || null
                                id: gs
                                ColumnLayout { anchors { left: parent.left; right: fs.left; verticalCenter: parent.verticalCenter; margins: 22 } spacing: 4
                                    Txt { visible: !!gs.s; text: Lingua.t("Scelto"); size: 13; color: Theme.alpha(Theme.crust, 0.82) }
                                    Txt { Layout.fillWidth: true; text: gs.s ? gs.s.nome : Lingua.t("Scegline uno"); size: 26; display: true; font.weight: Font.Bold; color: Theme.crust }
                                    Txt { Layout.fillWidth: true; visible: win.estendibile; wrapMode: Text.WordWrap; text: Lingua.t("I colori del sistema cambiano insieme allo sfondo."); size: 14; color: Theme.alpha(Theme.crust, 0.86) } }
                                Image { id: fs; anchors { right: parent.right; top: parent.top; bottom: parent.bottom; margins: 12 } width: 256; asynchronous: true; sourceSize: Qt.size(512, 288)
                                        source: gs.s && gs.s.mini ? "image://round/" + gs.s.mini + "?r=0.07" : "" } } }
                        Blocco { viva: pSfondo.viva; n: 2; Layout.fillWidth: true
                            GridLayout {
                                Layout.fillWidth: true; columns: 6; columnSpacing: 12; rowSpacing: 14
                                Repeater {
                                    model: win.sfondi
                                    ColumnLayout {
                                        id: sf
                                        required property var modelData
                                        readonly property bool scelto: win.sfondo === modelData.file
                                        readonly property bool largo: win.esteso && modelData.larga !== ""
                                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 5
                                        Item {
                                            Layout.fillWidth: true; Layout.preferredHeight: 60
                                            scale: sm.pressed ? 0.96 : sm.containsMouse ? 1.04 : 1
                                            Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }
                                            Image { anchors.fill: parent; asynchronous: true; sourceSize.width: 240; sourceSize.height: 120
                                                    source: sf.modelData.mini ? "image://round/" + (sf.largo ? sf.modelData.larga : sf.modelData.mini) + "?r=0.07" : "" }
                                            Repeater { model: sf.largo ? win.schermi - 1 : 0        // il bordo fra un monitor e l'altro
                                                Rectangle { required property int index; x: parent.width * (index + 1) / win.schermi - 2; width: 4; height: parent.height; color: win.fondo } }
                                            Rectangle { anchors.fill: parent; anchors.margins: -2; radius: 15; color: "transparent"
                                                        border.width: 3; border.color: sf.scelto ? Theme.accent : "transparent"; Behavior on border.color { ColorAnimation { duration: Theme.ms(180) } } }
                                            Tocca { id: sm; nome: sf.modelData.nome; raggio: 15; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                        onClicked: { win.sfondo = sf.modelData.file; api.mettiSfondo(sf.modelData.file, win.esteso) } }
                                        }
                                        Txt { Layout.alignment: Qt.AlignHCenter; text: sf.modelData.nome; size: 12; alpha: sf.scelto ? 1 : 0.65 }
                                    }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
                Pagina { id: pScriv; i: 2
                    ColumnLayout {
                        anchors.fill: parent; spacing: 20
                        Blocco { viva: pScriv.viva; Layout.fillWidth: true; Head { Layout.fillWidth: true; title: Lingua.t("Scrivania"); sub: Lingua.t("Dock e widget. Puoi cambiarli quando vuoi.") } }
                        Blocco { viva: pScriv.viva; n: 1; Layout.fillWidth: true
                            Protagonista { Layout.fillWidth: true; sopra: "Dock"
                                titolo: ({ evita: Lingua.t("Si fa da parte"), sempre: Lingua.t("Sempre visibile") })[win.dock] || Lingua.t("Appare quando serve")
                                sotto: ({ evita: Lingua.t("Sta in basso e si nasconde sotto le finestre."), sempre: Lingua.t("Resta in basso, con le app che usi.") })[win.dock] || Lingua.t("Porta il mouse in basso per vederlo.") }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 12
                                Repeater {
                                    model: [["evita", Lingua.t("Automatico"), Lingua.t("Si nasconde sotto le finestre")], ["sempre", Lingua.t("Sempre visibile"), Lingua.t("Resta sempre in basso")],
                                            ["nascosto", Lingua.t("Nascosto"), Lingua.t("Appare col mouse in basso")]]
                                    Scelta { required property var modelData; titolo: modelData[1]; sotto: modelData[2]; scelto: win.dock === modelData[0]
                                             onPremuta: { win.dock = modelData[0]; api.mettiDock(modelData[0]) } }
                                }
                            }
                        }
                        Blocco { viva: pScriv.viva; n: 2; Layout.fillWidth: true
                            Txt { text: Lingua.t("Widget"); size: 14; font.weight: Font.DemiBold; color: Theme.accent }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 12
                                Repeater {
                                    model: [["orologio", Lingua.t("Orologio"), Lingua.t("Ora e data")], ["meteo", Lingua.t("Meteo"), Lingua.t("Dove ti trovi")], ["musica", Lingua.t("Musica"), Lingua.t("Brano in ascolto")]]
                                    Scelta { required property var modelData; titolo: modelData[1]; sotto: modelData[2]; spunta: true
                                             scelto: win.widgetAccesi.indexOf(modelData[0]) >= 0
                                             onPremuta: { win.widgetAccesi = win.alterna(win.widgetAccesi, modelData[0])
                                                          api.mettiWidget(modelData[0], win.widgetAccesi.indexOf(modelData[0]) >= 0) } }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
                Pagina { id: pFunz; i: 3      // a sinistra le funzioni, a destra cosa fanno
                    readonly property var f: win.funzioni[win.funzione]
                    property bool toccato: false
                    Timer { interval: 4200; repeat: true; running: pFunz.viva && !pFunz.toccato; onTriggered: win.funzione = (win.funzione + 1) % win.funzioni.length }
                    function scegli(n) { toccato = true; win.funzione = n }
                    RowLayout {
                        anchors.fill: parent; spacing: 34
                        Blocco { viva: pFunz.viva; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignTop; spacing: 6
                            Head { Layout.bottomMargin: 10; title: Lingua.t("Funzioni") }
                            Repeater {
                                model: win.funzioni
                                Rectangle {
                                    id: fr
                                    required property var modelData
                                    required property int index
                                    readonly property bool su: win.funzione === index
                                    Layout.fillWidth: true; implicitHeight: 47; radius: 15
                                    color: su ? Qt.tint(win.riga, Theme.alpha(Theme.accent, 0.20)) : fm.containsMouse ? win.riga2 : win.riga
                                    Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
                                    Tocca { id: fm; nome: fr.modelData.nome; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pFunz.scegli(fr.index) }
                                    Rectangle { x: 0; anchors.verticalCenter: parent.verticalCenter; width: 4; radius: 2; color: Theme.accent; height: fr.su ? 24 : 0
                                                Behavior on height { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } } }
                                    Txt { x: 18; anchors.verticalCenter: parent.verticalCenter; text: fr.modelData.nome; size: 14.5; font.weight: Font.DemiBold }
                                    Interruttore { visible: !fr.modelData.apri; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                                        on: !!win.accese[fr.modelData.id]; nome: fr.modelData.nome
                                        onToggled: v => { pFunz.scegli(fr.index); const o = Object.assign({}, win.accese); o[fr.modelData.id] = v; win.accese = o
                                                     api.cambiaFunzione(fr.modelData.id, v) } }
                                    Txt { visible: fr.modelData.apri; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
                                          text: Lingua.t("Configura"); size: 13; font.weight: Font.DemiBold; color: Theme.accent
                                          Tocca { nome: Lingua.t("Configura %1", fr.modelData.nome); anchors.fill: parent; anchors.margins: -10; cursorShape: Qt.PointingHandCursor
                                                      onClicked: { pFunz.scegli(fr.index); api.apriFunzione(fr.modelData.id) } } }
                                }
                            }
                        }
                        Blocco { viva: pFunz.viva; n: 2; Layout.preferredWidth: 400; Layout.maximumWidth: 400; Layout.alignment: Qt.AlignVCenter; spacing: 16
                            Rectangle { Layout.fillWidth: true; implicitHeight: 236; radius: 24; color: Qt.tint(Theme.crust, Theme.alpha(Theme.accent, 0.16))
                                border.width: 1; border.color: Theme.alpha(Theme.accent, 0.35)
                                Rectangle { id: sagoma; anchors.fill: parent; anchors.margins: 1; radius: 23; visible: false; layer.enabled: true }
                                Funzione { id: dis; anchors.fill: parent; anchors.margins: 1; viva: pFunz.viva; tipo: pFunz.f.id
                                    layer.enabled: typeof mtShot === "undefined" || !mtShot
                                    layer.effect: MultiEffect { maskEnabled: true; maskSource: sagoma; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
                                    onTipoChanged: cambia.restart()
                                    NumberAnimation { id: cambia; target: dis; property: "opacity"; from: 0; to: 1; duration: Theme.ms(420) } } }
                            Txt { text: pFunz.f.nome; size: 22; display: true; font.weight: Font.DemiBold }
                            Txt { Layout.fillWidth: true; Layout.preferredHeight: 44; text: pFunz.f.cosa; size: 14.5; alpha: 0.75; wrapMode: Text.WordWrap; verticalAlignment: Text.AlignTop }
                        }
                    }
                }
                Pagina { id: pProg; i: 4
                    ColumnLayout {
                        anchors.fill: parent; spacing: 18
                        Blocco { viva: pProg.viva; Layout.fillWidth: true
                            Head { Layout.fillWidth: true; title: Lingua.t("Programmi"); sub: Lingua.t("Scegli quelli che ti servono, oppure vai avanti.") } }
                        Blocco { viva: pProg.viva; n: 1; Layout.fillWidth: true
                            Segmenti { voci: win.categorie.map(c => c.nome); scelta: win.categoria; onCambiata: i => win.categoria = i } }
                        Blocco { viva: pProg.viva; n: 2; Layout.fillWidth: true
                            GridLayout {
                                id: gr
                                Layout.fillWidth: true; columns: 2; columnSpacing: 12; rowSpacing: 10
                                Connections { target: win; function onCategoriaChanged() { gira.restart() } }
                                NumberAnimation { id: gira; target: gr; property: "opacity"; from: 0; to: 1; duration: Theme.ms(300) }
                                Repeater {
                                    model: win.categorie.length ? win.categorie[win.categoria].app : []
                                    Scelta { required property var modelData; readonly property string st: win.stato(modelData)
                                             icona: modelData.icona; titolo: modelData.nome; sotto: st || modelData.cosa; spunta: st === "" || st === Lingua.t("Non riuscito"); alto: 70
                                             enabled: spunta
                                             scelto: spunta && win.scelti.indexOf(modelData.id) >= 0
                                             onPremuta: win.scelti = win.alterna(win.scelti, modelData.id) }
                                }
                                Item { visible: gr.visible && win.categorie.length > 0 && win.categorie[win.categoria].app.length === 1; Layout.fillWidth: true; Layout.preferredWidth: 1 }
                            }
                        }
                        Blocco { viva: pProg.viva; n: 3; Layout.fillWidth: true; visible: win.videoManca
                            Rectangle { id: cv
                                readonly property string st: win.stato({ id: "codec-video", presente: false })
                                Layout.fillWidth: true; implicitHeight: 70; radius: 18; color: win.riga
                                RowLayout { anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 13
                                    Ico { name: "video-x-generic"; px: 38 }
                                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                                        Txt { text: Lingua.t("Altri formati video e foto"); size: 14.5; font.weight: Font.DemiBold }
                                        Txt { Layout.fillWidth: true; size: 12; alpha: cv.st === Lingua.t("Non riuscito") ? 1 : 0.65; color: cv.st === Lingua.t("Non riuscito") ? Theme.peach : Theme.text
                                              text: cv.st === Lingua.t("Non riuscito") ? Lingua.t("Non riuscito. Controlla la rete e riprova.") : Lingua.t("Servono per la TV in streaming e le foto dell'iPhone. Arrivano da RPM Fusion."); elide: Text.ElideRight } }
                                    Txt { visible: cv.st !== "" && cv.st !== Lingua.t("Non riuscito"); text: cv.st; size: 13; font.weight: Font.DemiBold; color: Theme.accent }
                                    Btn { visible: cv.st === "" || cv.st === Lingua.t("Non riuscito"); text: cv.st === "" ? Lingua.t("Aggiungi") : Lingua.t("Riprova"); activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: text; onClicked: api.installaVideo() } } } }
                        Item { Layout.fillHeight: true }
                        RowLayout { spacing: 14; Layout.preferredHeight: 40
                            Btn { primary: true; visible: opacity > 0; opacity: win.scelti.length > 0 ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                                  text: win.scelti.length === 1 ? Lingua.t("Installa") : Lingua.t("Installa %1 programmi", win.scelti.length)
                                  onClicked: win.mettiScelti() }
                            Txt { visible: win.installando; text: Lingua.t("Installazione in corso. Puoi andare avanti."); size: 13.5; alpha: 0.75 }
                        }
                    }
                }
                Pagina { id: pCerca; i: 5
                    onVivaChanged: if (viva) campo.forceActiveFocus(); else campo.focus = false      // o Invio resterebbe al campo nascosto
                    ColumnLayout {
                        anchors.fill: parent; spacing: 18
                        Blocco { viva: pCerca.viva; Layout.fillWidth: true
                            Head { Layout.fillWidth: true; title: Lingua.t("Altre app"); sub: Lingua.t("Cerca nel Mocha Store.") } }
                        Blocco { viva: pCerca.viva; n: 1; Layout.fillWidth: true
                            Rectangle { Layout.fillWidth: true; implicitHeight: 50; radius: 25; color: win.riga; border.width: 2; border.color: campo.activeFocus ? Theme.accent : "transparent"
                                Behavior on border.color { ColorAnimation { duration: Theme.ms(180) } }
                                Ico { x: 18; anchors.verticalCenter: parent.verticalCenter; name: "search"; px: 20 }
                                Txt { x: 52; anchors.verticalCenter: parent.verticalCenter; visible: campo.text === ""; text: Lingua.t("Cerca un'app"); size: 15; alpha: 0.6 }
                                TextInput { Destro {} id: campo; objectName: "campo"; anchors.fill: parent; anchors.leftMargin: 52; anchors.rightMargin: 20; verticalAlignment: TextInput.AlignVCenter; clip: true
                                    color: Theme.text; selectionColor: Theme.accent; selectedTextColor: Theme.crust; font.family: "Inter"; font.pixelSize: Math.round(15 * Theme.testo)
                                    onAccepted: if (text.trim() === "") Qt.callLater(win.go, win.page + 1)      // vuoto: Invio va avanti. Un istante dopo, o il prossimo Invio va perso
                                    onTextChanged: aspetta.restart() }
                                Timer { id: aspetta; interval: 220; onTriggered: api.cerca(campo.text) } } }
                        Blocco { viva: pCerca.viva; n: 2; Layout.fillWidth: true; Layout.fillHeight: true
                            Item { Layout.fillWidth: true; Layout.fillHeight: true
                                ColumnLayout { anchors.centerIn: parent; spacing: 14; visible: win.trovati.length === 0
                                    Rectangle { Layout.alignment: Qt.AlignHCenter; visible: win.catalogo === "carico" || win.catalogo === "scarico"; width: 180; height: 6; radius: 3; color: win.riga2; clip: true
                                        Rectangle { width: 60; height: 6; radius: 3; color: Theme.accent
                                            SequentialAnimation on x { loops: Animation.Infinite; NumberAnimation { from: -60; to: 180; duration: 1100; easing.type: Easing.InOutSine } } } }
                                    Txt { Layout.alignment: Qt.AlignHCenter; size: 14; alpha: 0.65
                                          text: win.catalogo === "scarico" ? Lingua.t("Scarico l'elenco delle app") : win.catalogo === "carico" ? Lingua.t("Carico l'elenco delle app")
                                              : win.catalogo === "errore" ? Lingua.t("L'elenco non si carica. Controlla la connessione.") : campo.text.trim() !== "" && !aspetta.running ? Lingua.t("Nessun risultato") : "" }
                                    Btn { Layout.alignment: Qt.AlignHCenter; visible: win.catalogo === "errore"; text: Lingua.t("Riprova"); onClicked: api.leggiCatalogo() } }
                                ListView { anchors.fill: parent; clip: true; spacing: 8; model: win.trovati; boundsBehavior: Flickable.StopAtBounds
                                    populate: Transition { ParallelAnimation { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(240) } NumberAnimation { property: "x"; from: 24; to: 0; duration: Theme.ms(300); easing.type: Easing.OutCubic } } }
                                    delegate: Rectangle { id: ra; required property var modelData; readonly property string st: win.stato(modelData)
                                        width: ListView.view.width; height: 64; radius: 16; color: win.riga
                                        RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 14
                                            Ico { name: ra.modelData.icona; px: 38 }
                                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                                Txt { Layout.fillWidth: true; text: ra.modelData.nome; size: 14.5; font.weight: Font.DemiBold }
                                                Txt { Layout.fillWidth: true; text: ra.modelData.cosa; size: 12; alpha: 0.65 } }
                                            Txt { text: ra.modelData.da; size: 12; color: Theme.accent }
                                            Txt { visible: ra.st !== "" && ra.st !== Lingua.t("Non riuscito"); text: ra.st; size: 13; alpha: 0.75; Layout.leftMargin: 8 }
                                            Btn { visible: ra.st === "" || ra.st === Lingua.t("Non riuscito"); primary: true; text: ra.st === "" ? Lingua.t("Installa") : Lingua.t("Riprova"); onClicked: api.installaApp(ra.modelData.id) } } } }
                            }
                        }
                    }
                }
                Pagina { id: pTasti; i: 6
                    ColumnLayout {
                        anchors.fill: parent; spacing: 24
                        Blocco { viva: pTasti.viva; Head { title: Lingua.t("Scorciatoie") } }
                        Blocco { viva: pTasti.viva; n: 1; Layout.fillWidth: true
                            GridLayout {
                                Layout.fillWidth: true; columns: 2; columnSpacing: 14; rowSpacing: 12
                                Repeater {
                                    model: [[Lingua.t("Alt + Spazio"), Lingua.t("Cerca app e file")], ["Windows + /", Lingua.t("Tutte le scorciatoie")],
                                            ["Windows + Z", Lingua.t("Riapri quello che stavi facendo")],
                                            ["Windows + W", Lingua.t("Vedi tutte le finestre")], ["Windows + I", Lingua.t("Impostazioni")],
                                            ["Windows + Alt + O", Lingua.t("Meteo e impegni di oggi")]]
                                    Rectangle {
                                        required property var modelData
                                        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 92; radius: 18; color: win.riga
                                        ColumnLayout { anchors.fill: parent; anchors.margins: 16; spacing: 8
                                            Key { k: modelData[0] }
                                            Txt { Layout.fillWidth: true; text: modelData[1]; size: 13.5; alpha: 0.85 } }
                                    }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
                Pagina { id: pFine; i: 7
                    ColumnLayout {
                        anchors.centerIn: parent; width: Math.min(parent.width, 640); spacing: 20
                        Item { Layout.alignment: Qt.AlignHCenter; width: 120; height: 120
                            Rectangle { id: onda; anchors.centerIn: parent; width: 120; height: 120; radius: 60; color: "transparent"; border.width: 3; border.color: Theme.accent; opacity: 0
                                SequentialAnimation { running: pFine.viva; loops: Animation.Infinite
                                    PauseAnimation { duration: Theme.ms(500) }
                                    ParallelAnimation { NumberAnimation { target: onda; property: "scale"; from: 0.8; to: 1.9; duration: 1500; easing.type: Easing.OutCubic }
                                                        NumberAnimation { target: onda; property: "opacity"; from: 0.8; to: 0; duration: 1500 } } PauseAnimation { duration: 700 } } }
                            Rectangle { anchors.centerIn: parent; width: 104; height: 104; radius: 34; color: Theme.accent; scale: pFine.viva ? 1 : 0.3
                                Behavior on scale { NumberAnimation { duration: Theme.ms(520); easing.type: Easing.OutBack } }
                                Canvas { id: vis; anchors.fill: parent; property real t: pFine.viva ? 1 : 0; onTChanged: requestPaint()
                                    Behavior on t { SequentialAnimation { PauseAnimation { duration: Theme.ms(320) } NumberAnimation { duration: Theme.ms(420); easing.type: Easing.OutCubic } } }
                                    onPaint: { const c = getContext("2d"); c.reset(); if (t <= 0) return; c.lineWidth = 10; c.lineCap = "round"; c.lineJoin = "round"; c.strokeStyle = Theme.crust; c.beginPath(); c.moveTo(32, 54)
                                        const a = Math.min(1, t / 0.4), b = Math.max(0, (t - 0.4) / 0.6); c.lineTo(32 + 14 * a, 54 + 14 * a); if (b > 0) c.lineTo(46 + 28 * b, 68 - 30 * b); c.stroke() } } } }
                        Blocco { viva: pFine.viva; n: 2; Layout.fillWidth: true
                            Txt { Layout.alignment: Qt.AlignHCenter; text: Lingua.t("Fatto"); size: 34; display: true; font.weight: Font.DemiBold }
                            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 15; alpha: 0.7
                                  text: win.installando ? Lingua.t("I programmi continuano a installarsi anche se chiudi.") : Lingua.lingua() && api.linguaNuova() ? Lingua.t("Esci e rientra per avere tutto il sistema nella nuova lingua.") : Lingua.t("Puoi riaprire questa guida dal menu.") } }
                        Blocco { viva: pFine.viva; n: 3; Layout.alignment: Qt.AlignHCenter
                            RowLayout { spacing: 12
                                Btn { text: "Mocha Store"; icon: "mochaglass-store"; onClicked: api.open("store") }
                                Btn { text: Lingua.t("Impostazioni"); icon: "preferences-system"; onClicked: api.open("impostazioni") } } }
                    }
                }
            }
        }

        // barra in basso: pallini, indietro/avanti
        RowLayout {
            id: piede; spacing: 8
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            anchors.margins: 28; anchors.leftMargin: viewport.anchors.leftMargin; anchors.rightMargin: 36
            Txt { text: Lingua.t("Salta"); size: 13.5; alpha: 0.6; opacity: win.page < win.pages - 1 ? 1 : 0
                  Tocca { anchors.fill: parent; anchors.margins: -8; enabled: parent.opacity > 0; cursorShape: Qt.PointingHandCursor; onClicked: win.done() } }
            Item { Layout.fillWidth: true }
            Btn { visible: win.page > 0; text: Lingua.t("Indietro"); onClicked: win.go(win.page - 1) }
            Btn { primary: true; text: win.page === 0 ? Lingua.t("Inizia") : win.page === win.pages - 1 ? Lingua.t("Chiudi") : Lingua.t("Avanti")
                  onClicked: win.page === win.pages - 1 ? win.done() : win.go(win.page + 1) }
        }
    }
}
