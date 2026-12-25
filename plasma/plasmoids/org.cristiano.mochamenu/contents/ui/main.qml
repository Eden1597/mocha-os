import QtQuick
import QtCore
import Qt5Compat.GraphicalEffects
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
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
    readonly property color accentFg: "#1e1e2e"
    // ---- stile da Mocha Studio (chiave studioStyle, JSON); ripieghi = aspetto originale
    readonly property var ms: { try { return JSON.parse(Plasmoid.configuration.studioStyle || "{}") || {} } catch (e) { return {} } }
    function sv(k, d) { const x = ms[k]; return (x === undefined || x === null) ? d : x }
    readonly property color fg: Kirigami.Theme.textColor
    property string page: "home"            // home | all
    readonly property bool searching: query.length > 0
    property string query: ""
    property int scelta: -1                 // app scelta con le frecce, -1 = nessuna
    onPageChanged: scelta = -1
    onQueryChanged: scelta = -1

    Plasmoid.icon: Plasmoid.configuration.icon
    toolTipMainText: "Applicazioni"
    toolTipSubText: "Cerca, apri e fissa le tue app"
    preferredRepresentation: compactRepresentation
    switchWidth: 0
    switchHeight: 0

    // ---- apertura come l'isola (IslandPopup al posto del riquadro di Plasma)
    property bool aperto: false
    signal aprendo()
    property Item compactItem: null
    property Item pillItem: null
    // scorciatoia (Alt+F1 ecc.): Plasma aprirebbe il suo riquadro; lo richiudo subito e apro quello a isola
    // scorciatoia: Plasma non deve creare il suo riquadro (costava tempo alla prima apertura): la gestiamo noi
    activationTogglesExpanded: false
    property real attivatoAt: 0
    Connections { target: Plasmoid; function onActivated() { root.attivatoAt = Date.now(); root.aperto = !root.aperto } }
    // se Plasma espande lo stesso: richiudo il suo riquadro (vuoto) senza contare due volte
    onExpandedChanged: if (root.expanded) { Qt.callLater(() => { root.expanded = false }); if (Date.now() - attivatoAt > 400) aperto = !aperto }
    onApertoChanged: {
        if (!aperto) { aggiornaApp.restart(); return }
        svegliaServizi()
        page = "home"; scelta = -1
        query = ""
        // l'elenco delle app NON si ricostruisce qui: bloccava la barra ~200 ms prima dell'animazione.
        // Si aggiorna da solo quando installi/togli app, e a menu chiuso (vedi aggiornaApp).
        recentDocs.refresh()
        momRun.connectSource("python3 " + StandardPaths.writableLocation(StandardPaths.HomeLocation).toString().replace("file://", "")
                             + "/.local/share/mochaglass-tools/tools/momenti.py #" + Date.now())
        aprendo()
    }
    // ricarica di sicurezza dell'elenco app: a menu chiuso, al massimo ogni 10 minuti
    property real appAggiornateAt: Date.now()
    property string momTesto: ""
    Timer {
        id: aggiornaApp; interval: 1500
        onTriggered: if (!root.aperto && Date.now() - root.appAggiornateAt > 600000) { root.appAggiornateAt = Date.now(); rootModel.refresh() }
    }
    IslandPopup {
        id: isl
        anchorItem: root.pillItem
        edge: Qt.alpha(root.accent, 0.35)
        fromRight: false
        open: root.aperto
        onClosed: root.aperto = false
        fullW: root.sv("width", 640)
        fullH: root.sv("height", 700)
        Loader { anchors.fill: parent; sourceComponent: root.pannello }
    }

    // ---- Momenti: cosa riprendere e le app di questa ora del giorno (tools/momenti.py)
    property var mom: ({})
    P5Support.DataSource {
        id: momRun; engine: "executable"
        onNewData: (src, d) => {
            disconnectSource(src)
            // si ricostruisce «Riprendi» solo se è cambiato qualcosa: arrivava a metà animazione e la faceva scattare
            const t = (d["stdout"] || "").trim()
            if (t === "" || t === root.momTesto) return
            try { root.mom = JSON.parse(t); root.momTesto = t } catch (e) {}
        }
    }

    // ---------------- modelli di sistema (gli stessi del menu di KDE)
    Kicker.RootModel {
        id: rootModel
        autoPopulate: false
        appletInterface: root
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        showAllApps: true
        showAllAppsCategorized: false
        showTopLevelItems: false
        showRecentApps: false
        showRecentDocs: false
        showRecentFolders: false
        showPowerSession: false
        showFavoritesPlaceholder: false
        Component.onCompleted: {
            if ("initForClient" in favoritesModel)
                favoritesModel.initForClient("org.cristiano.mochamenu.favorites.instance-" + Plasmoid.id)
            favoritesModel.maxFavorites = 18
            refresh()
        }
    }
    readonly property var favorites: rootModel.favoritesModel
    property var allApps: null
    Connections {
        target: rootModel
        function onCountChanged() { root.allApps = rootModel.count > 0 ? rootModel.modelForRow(0) : null }
        function onRefreshed() { root.allApps = rootModel.count > 0 ? rootModel.modelForRow(0) : null }
    }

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
        favoritesModel: rootModel.favoritesModel
        mergeResults: true
        runners: ["mochaglass-extra", "krunner_services", "krunner_sessions", "krunner_powerdevil",
                  "baloosearch", "calculator", "unitconverter", "locations", "krunner_recentdocuments"]
        query: root.cercaPronta ? root.query : ""
    }
    readonly property var results: runnerModel.count > 0 ? runnerModel.modelForRow(0) : null

    Kicker.RecentUsageModel {
        id: recentDocs
        shownItems: Kicker.RecentUsageModel.OnlyDocs
        ordering: Kicker.RecentUsageModel.Recent
    }

    KCoreAddons.KUser { id: kuser }

    P5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: source => disconnectSource(source)
    }
    function sh(cmd) { exec.connectSource(cmd) }
    function launch(model, index) {
        model.trigger(index, "", null)
        root.aperto = false
    }

    // ================= pulsante nel pannello =================
    compactRepresentation: MouseArea {
        id: compact
        Layout.minimumWidth: height
        Layout.preferredWidth: height
        hoverEnabled: true
        Component.onCompleted: { root.compactItem = compact; root.pillItem = menuPill }
        onClicked: if (root.aperto || Date.now() - isl.closedAt > 300) root.aperto = !root.aperto
        Rectangle {
            id: menuPill
            anchors.centerIn: parent
            // il pannello "isola" ha a destra due widget invisibili da 1 px: senza questo spostamento
            // il pulsante sembra fuori centro di 3 px
            anchors.horizontalCenterOffset: 3
            // la capsula e' il pannello intero (vetro dell'isola): qui solo un velo al passaggio
            height: Math.min(28, parent.height)
            width: height
            radius: height / 2
            color: compact.containsMouse && !root.aperto ? Qt.rgba(1, 1, 1, 0.10) : "transparent"
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            Kirigami.Icon {
                visible: Plasmoid.configuration.icon !== ""
                anchors.centerIn: parent
                width: Math.round(parent.height * 0.62); height: width
                source: Plasmoid.configuration.icon
                color: root.aperto ? ring.arc : compact.Kirigami.Theme.textColor
                isMask: true
                Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
            }
            // Anello di avvio (come la schermata di accensione): cerchio tenue con un arco nel colore
            // d'accento. Al passaggio l'arco fa un giro; a menu aperto si chiude in un anello pieno.
            Canvas {
                id: ring
                visible: Plasmoid.configuration.icon === ""
                anchors.centerIn: parent
                width: Math.round(parent.height * 0.62); height: width
                property real rot: -90
                property real sweep: root.aperto ? 360 : 100
                readonly property color segno: compact.Kirigami.Theme.textColor
                readonly property bool suChiaro: segno.hslLightness < 0.4          // barra su sfondo chiaro: accento più scuro
                property color arc: suChiaro ? Qt.hsla(root.accent.hslHue, root.accent.hslSaturation, 0.26, 1) : root.accent
                onSegnoChanged: requestPaint()
                Behavior on sweep { NumberAnimation { duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                onRotChanged: requestPaint(); onSweepChanged: requestPaint(); onArcChanged: requestPaint()
                NumberAnimation on rot { id: spin; running: false; from: -90; to: 270; duration: 900 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutCubic }
                Connections { target: compact; function onContainsMouseChanged() { if (compact.containsMouse && !spin.running) spin.start() } }
                onPaint: {
                    const c = getContext("2d"), w = width, lw = Math.max(2, w * 0.13), r = (w - lw) / 2 - 0.5
                    c.reset(); c.lineCap = "round"; c.lineWidth = lw
                    c.strokeStyle = Qt.alpha(segno, 0.32)
                    c.beginPath(); c.arc(w / 2, w / 2, r, 0, Math.PI * 2); c.stroke()
                    c.strokeStyle = arc
                    const a0 = rot * Math.PI / 180, a1 = (rot + Math.min(sweep, 359.9)) * Math.PI / 180
                    c.beginPath(); c.arc(w / 2, w / 2, r, a0, a1); c.stroke()
                }
            }
        }
    }

    // ================= componenti =================
    component AppTile: Item {
        id: tile
        property var srcModel
        property int idx
        property string label
        property var icon
        property string favId: ""
        property bool reorder: false
        property GridView grid
        width: GridView.view ? GridView.view.cellWidth : 96
        height: GridView.view ? GridView.view.cellHeight : 96

        scale: mfx.scaleV
        transform: Translate { y: mfx.liftY }
        readonly property bool hot: ma.containsMouse && mfx.style !== "none"
        readonly property bool scelto: root.scelta === idx && (root.page === "all") === !reorder && !root.searching
        readonly property bool on: ma.pressed || hot || scelto || tile.GridView.isCurrentItem && tile.grid && tile.grid.activeFocus
        readonly property string selStyle: root.sv("selStyle", "fill")
        HoverFx { id: mfx; anchors.margins: 3; style: root.sv("hoverFx", "lighten"); click: root.sv("clickFx", "none"); hovered: ma.containsMouse; accent: root.accent; radius: bg.radius }
        RectangularGlow {
            anchors.fill: bg; z: -1; visible: tile.on && tile.selStyle === "glow"
            glowRadius: 9; spread: 0.15; cornerRadius: bg.radius + glowRadius; color: Qt.alpha(root.accent, 0.55)
        }
        Rectangle {
            id: bg
            anchors.fill: parent
            anchors.margins: 3
            radius: root.sv("tileRadius", 16)
            color: !tile.on ? "transparent"
                 : tile.selStyle === "fill" ? (ma.pressed ? Qt.rgba(1, 1, 1, root.sv("hover", 0.09) + 0.07) : Qt.rgba(1, 1, 1, root.sv("hover", 0.09)))
                 : tile.selStyle === "glow" ? Qt.alpha(root.accent, 0.16) : tile.selStyle === "bar" ? Qt.rgba(1, 1, 1, 0.05) : "transparent"
            border.width: tile.scelto || tile.on && (tile.selStyle === "outline" || tile.selStyle === "glow") ? 2 : 0
            border.color: root.accent
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            Rectangle {
                visible: tile.on && tile.selStyle === "bar"
                width: 4; radius: 2; color: root.accent
                anchors.left: parent.left; anchors.leftMargin: 3
                anchors.verticalCenter: parent.verticalCenter; height: parent.height * 0.6
            }
        }
        ColumnLayout {
            anchors.top: parent.top
            anchors.topMargin: 12
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width - 12
            spacing: 6
            Kirigami.Icon {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: root.sv("iconSize", 48); Layout.preferredHeight: root.sv("iconSize", 48)
                source: tile.icon
                scale: ma.pressed ? 0.92 : (ma.containsMouse && mfx.style === "lighten" ? 1.06 : 1)
                Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            }
            PC3.Label {
                Layout.fillWidth: true
                text: tile.label
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                maximumLineCount: 2
                wrapMode: Text.Wrap
                font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize)
                color: root.fg
            }
        }
        MouseArea {
            id: ma
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            property point start
            property bool dragging: false
            onPressed: mouse => { start = Qt.point(mouse.x, mouse.y); dragging = false; mfx.trigger(mouse.x - 3, mouse.y - 3) }
            onPositionChanged: mouse => {
                if (!tile.reorder || !pressed || !tile.grid) return
                if (!dragging && Math.abs(mouse.x - start.x) + Math.abs(mouse.y - start.y) > 12) dragging = true
                if (!dragging) return
                const p = mapToItem(tile.grid.contentItem, mouse.x, mouse.y)
                const to = tile.grid.indexAt(p.x, p.y)
                if (to >= 0 && to !== tile.idx) root.favorites.moveRow(tile.idx, to)
            }
            onClicked: mouse => {
                if (dragging) return
                if (mouse.button === Qt.RightButton) { menu.popup() ; return }
                root.launch(tile.srcModel, tile.idx)
            }
        }
        PC3.Menu {
            id: menu
            PC3.MenuItem {
                visible: tile.favId !== ""
                text: root.favorites.isFavorite(tile.favId) ? "Rimuovi dalle fissate" : "Fissa nel menu"
                icon.name: root.favorites.isFavorite(tile.favId) ? "window-unpin" : "window-pin"
                onClicked: root.favorites.isFavorite(tile.favId) ? root.favorites.removeFavorite(tile.favId)
                                                                 : root.favorites.addFavorite(tile.favId, -1)
            }
            PC3.MenuItem {
                text: "Apri"
                icon.name: "system-run"
                onClicked: root.launch(tile.srcModel, tile.idx)
            }
            PC3.MenuItem {       // un programma Windows (le sue voci le scrive mochaglass-windows/win.py)
                readonly property string voce: { const m = /(mochawin-[A-Za-z0-9._-]+)\.desktop/.exec(tile.favId); return m ? m[1] : "" }
                visible: voce !== ""; height: visible ? implicitHeight : 0
                text: "Disinstalla"
                icon.name: "edit-delete"
                onClicked: mochaApri.connectSource("python3 \"$HOME/.local/share/mochaglass-windows/win.py\" disinstalla " + voce)
            }
        }
    }

    component Moment: Rectangle {
        id: mo
        property string kind
        property string title
        property string sub
        property var icon
        property string image: ""
        signal clicked()
        radius: 16
        color: moMa.containsMouse ? Qt.rgba(1, 1, 1, moMa.pressed ? 0.14 : 0.10) : Qt.rgba(1, 1, 1, 0.055)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        scale: moMa.pressed ? 0.98 : 1
        Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        clip: true
        RowLayout {
            anchors.fill: parent; anchors.margins: 10; spacing: 10
            Item {
                Layout.preferredWidth: mo.image !== "" ? 84 : 40; Layout.preferredHeight: mo.image !== "" ? 54 : 40
                Image { id: moImg; anchors.fill: parent; source: mo.image; fillMode: Image.PreserveAspectCrop; asynchronous: true; visible: false
                        sourceSize.width: 200 }
                Kirigami.ShadowedTexture { anchors.fill: parent; radius: 10; source: moImg; visible: mo.image !== "" && moImg.status === Image.Ready }
                Kirigami.Icon { anchors.fill: parent; source: mo.icon; visible: mo.image === "" || moImg.status !== Image.Ready }
            }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 1
                PC3.Label { Layout.fillWidth: true; text: mo.kind; elide: Text.ElideRight; color: root.accent; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); font.weight: Font.DemiBold }
                PC3.Label { Layout.fillWidth: true; text: mo.title; elide: Text.ElideRight; color: root.fg; font.weight: Font.DemiBold }
                PC3.Label { Layout.fillWidth: true; text: mo.sub; elide: Text.ElideRight; color: root.fg; opacity: 0.6; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); visible: text !== "" }
            }
        }
        MouseArea { id: moMa; anchors.fill: parent; hoverEnabled: true; onClicked: mo.clicked() }
        Premi { anchors.margins: 3; raggio: 13; nome: mo.kind + ", " + mo.title; tinta: root.accent; onPremuto: mo.clicked() }
    }

    component SectionTitle: RowLayout {
        id: stl
        property string text
        property string action: ""
        signal actionClicked()
        Layout.fillWidth: true
        PC3.Label { text: stl.text; font.weight: Font.DemiBold; font.pointSize: Kirigami.Theme.defaultFont.pointSize + 1; color: root.fg }
        Item { Layout.fillWidth: true }
        Rectangle {
            visible: stl.action !== ""
            implicitWidth: actRow.implicitWidth + 20; implicitHeight: 28; radius: 14
            color: actMa.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : Qt.rgba(1, 1, 1, 0.07)
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            RowLayout {
                id: actRow
                anchors.centerIn: parent
                spacing: 4
                PC3.Label { text: stl.action; color: root.fg; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) }
                Kirigami.Icon { implicitWidth: 12; implicitHeight: 12; source: "go-next-symbolic"; isMask: true; color: root.fg }
            }
            MouseArea { id: actMa; anchors.fill: parent; hoverEnabled: true; onClicked: stl.actionClicked() }
            Premi { nome: stl.action; tinta: root.accent; onPremuto: stl.actionClicked() }
        }
    }

    component RoundButton: Rectangle {
        id: rb
        property string icon
        property string tip
        property bool danger: false
        signal clicked()
        implicitWidth: root.sv("buttonSize", 38); implicitHeight: implicitWidth; radius: implicitWidth / 2
        color: rbMa.containsMouse ? (danger ? Qt.rgba(0.95, 0.55, 0.66, 0.28) : Qt.rgba(1, 1, 1, 0.15)) : Qt.rgba(1, 1, 1, 0.07)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        Kirigami.Icon { anchors.centerIn: parent; width: 18; height: 18; source: rb.icon; isMask: true; color: root.fg }
        MouseArea { id: rbMa; anchors.fill: parent; hoverEnabled: true; onClicked: rb.clicked() }
        Premi { nome: rb.tip || "Indietro"; tinta: root.accent; onPremuto: rb.clicked() }
        PC3.ToolTip { text: rb.tip; visible: rbMa.containsMouse && rb.tip !== ""; delay: 500 }
    }

    // ================= menu =================
    fullRepresentation: Item { implicitWidth: 1; implicitHeight: 1 }
    // contenuto del pannello a isola (non è il fullRepresentation di Plasma: niente doppione nascosto)
    property Component pannello: FocusScope {
        id: full
        Layout.preferredWidth: root.sv("width", 640)
        Layout.minimumWidth: root.sv("width", 640)
        Layout.preferredHeight: root.sv("height", 700)
        Layout.minimumHeight: root.sv("height", 700)
        focus: true

        Connections {
            target: root
            function onAprendo() {
                search.text = ""
                search.forceActiveFocus()
            }
        }

        // cambiata pagina, il pulsante premuto sparisce: si torna alla ricerca. Esc fa un passo alla volta anche dai pulsanti
        Connections { target: root; function onPageChanged() { search.forceActiveFocus() } }
        Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Escape && root.page !== "home"
        Keys.onEscapePressed: { if (root.page !== "home") root.page = "home"; else root.aperto = false }

        ColumnLayout {
            id: body
            anchors.fill: parent
            anchors.margins: 18
            spacing: 16
            // apertura: con "slide" (predefinito) è l'animazione originale; le altre vengono da OpenFx
            readonly property string openFx: root.sv("openFx", "isola")
            transform: [Scale { origin.x: 0; xScale: ofx.sx; yScale: ofx.sy }, Translate { id: shift; y: body.openFx === "slide" ? 0 : ofx.dy }]
            scale: body.openFx === "slide" ? 1 : ofx.sc
            OpenFx { id: ofx; style: body.openFx; duration: (root.sv("anim", 220) * Kirigami.Units.longDuration / 250) }
            readonly property var intro: QtObject { function restart() { if (body.openFx === "slide") introSlide.restart(); else if (body.openFx !== "none") introFx.restart() } }

            ParallelAnimation {
                id: introSlide
                NumberAnimation { target: body; property: "opacity"; from: 0; to: 1; duration: (root.sv("anim", 220) * Kirigami.Units.longDuration / 250); easing.type: Easing.OutCubic }
                NumberAnimation { target: shift; property: "y"; from: -14; to: 0; duration: (root.sv("anim", 220) * Kirigami.Units.longDuration / 250) * 1.27; easing.type: Easing.OutCubic }
            }
            SequentialAnimation {
                id: introFx
                ScriptAction { script: ofx.play() }
                NumberAnimation { target: body; property: "opacity"; from: 0; to: 1; duration: Math.max(1, (root.sv("anim", 220) * Kirigami.Units.longDuration / 250) * 0.8); easing.type: Easing.OutCubic }
            }

            // ---- contenuto
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                // HOME «Momenti»: saluto, cosa riprendere, le app di quest'ora, le fissate
                ColumnLayout {
                    id: homePage
                    anchors.fill: parent
                    spacing: 10
                    visible: opacity > 0
                    opacity: !root.searching && root.page === "home" ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        PC3.Label { text: (root.mom.saluto || "Ciao") + ", " + ((kuser.fullName || kuser.loginName).split(" ")[0])
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize + 6; font.weight: Font.DemiBold; color: root.fg }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            implicitWidth: momLbl.implicitWidth + 22; implicitHeight: 28; radius: 14
                            color: Qt.alpha(root.accent, 0.18); border.width: 1; border.color: Qt.alpha(root.accent, 0.4)
                            PC3.Label { id: momLbl; anchors.centerIn: parent; color: root.fg; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize)
                                        text: (root.mom.momento || "") + (root.mom.modo ? " · " + root.mom.modo : "") }
                        }
                    }

                    readonly property bool daRiprendere: recentDocs.count > 0 || !!root.mom.gioco || !!root.mom.musica
                    SectionTitle { visible: parent.daRiprendere; text: "Riprendi"; Layout.topMargin: 4 }
                    RowLayout {
                        visible: parent.daRiprendere
                        Layout.fillWidth: true
                        spacing: 8
                        // ultimo documento
                        Repeater {
                            model: recentDocs
                            delegate: Loader {
                                active: index === 0; visible: active
                                Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: 76
                                sourceComponent: Moment { kind: "Documento"; title: model.display; sub: model.description || ""; icon: model.decoration
                                                          onClicked: root.launch(recentDocs, index) }
                            }
                        }
                        Moment {
                            visible: !!root.mom.gioco
                            Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: 76
                            kind: "Gioco · " + (root.mom.gioco ? root.mom.gioco.quando : ""); title: root.mom.gioco ? root.mom.gioco.nome : ""
                            sub: "Steam"; image: root.mom.gioco && root.mom.gioco.img ? "file://" + root.mom.gioco.img : ""; icon: "steam"
                            onClicked: { root.sh("xdg-open steam://rungameid/" + root.mom.gioco.appid); root.aperto = false }
                        }
                        Moment {
                            visible: !!root.mom.musica
                            Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: 76
                            kind: "Musica · " + (root.mom.musica ? root.mom.musica.quando : ""); title: root.mom.musica ? root.mom.musica.titolo : ""
                            sub: root.mom.musica ? root.mom.musica.artista : ""; image: root.mom.musica ? (root.mom.musica.art || "") : ""; icon: "media-playback-start"
                            onClicked: { root.sh("python3 " + StandardPaths.writableLocation(StandardPaths.HomeLocation).toString().replace("file://", "")
                                                 + "/.local/share/mochaglass-widgets/code/musica_app.py avvia"); root.aperto = false }
                        }
                    }

                    SectionTitle { visible: (root.mom.app || []).length > 0; Layout.topMargin: 6
                                   text: root.mom.inizio ? "Per iniziare" : ({ "Mattina": "Per la mattina", "Pomeriggio": "Per il pomeriggio", "Sera": "Per la sera", "Notte": "Per la notte" })[root.mom.momento] || "Per adesso" }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Repeater {
                            model: root.mom.app || []
                            delegate: Item {
                                required property var modelData
                                Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 96
                                Rectangle { anchors.fill: parent; anchors.margins: 3; radius: root.sv("tileRadius", 16)
                                            color: amMa.containsMouse ? Qt.rgba(1, 1, 1, amMa.pressed ? 0.16 : 0.09) : "transparent"
                                            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } } }
                                Column {
                                    anchors.centerIn: parent; spacing: 6; width: parent.width - 10
                                    Kirigami.Icon { anchors.horizontalCenter: parent.horizontalCenter; width: 44; height: 44; source: modelData.icona
                                                    scale: amMa.pressed ? 0.92 : amMa.containsMouse ? 1.06 : 1
                                                    Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } } }
                                    PC3.Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; wrapMode: Text.WordWrap; maximumLineCount: 2; height: Math.ceil(font.pixelSize * 2.6); text: modelData.nome
                                                color: root.fg; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) }
                                }
                                MouseArea { id: amMa; anchors.fill: parent; hoverEnabled: true
                                            onClicked: premi.premuto() }
                                Premi { id: premi; anchors.margins: 6; raggio: 12; nome: modelData.nome || ""; tinta: root.accent
                                        onPremuto: { root.sh("gtk-launch " + modelData.id.replace(/\.desktop$/, "")); root.aperto = false } }
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Qt.rgba(1, 1, 1, 0.07); Layout.topMargin: 2; Layout.bottomMargin: 2 }
                    SectionTitle { text: "Fissate"; action: "Tutte le app"; onActionClicked: root.page = "all" }
                    GridView {
                        id: favGrid
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.min(2, Math.ceil(Math.max(1, count) / root.sv("columns", 6))) * cellHeight
                        interactive: false
                        cellWidth: Math.floor(width / root.sv("columns", 6))
                        cellHeight: root.sv("cellHeight", 108)
                        model: root.favorites
                        move: Transition { NumberAnimation { properties: "x,y"; duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                        displaced: Transition { NumberAnimation { properties: "x,y"; duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                        delegate: AppTile {
                            srcModel: root.favorites
                            idx: index
                            label: model.display
                            icon: model.decoration
                            favId: model.favoriteId || ""
                            reorder: true
                            grid: favGrid
                        }
                        PC3.Label {
                            anchors.centerIn: parent
                            visible: favGrid.count === 0
                            text: "Clic destro su un'app → «Fissa nel menu»"
                            opacity: 0.6
                        }
                    }

                    Item { Layout.fillHeight: true }
                }

                // TUTTE LE APP
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10
                    visible: opacity > 0
                    opacity: !root.searching && root.page === "all" ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                    RowLayout {
                        Layout.fillWidth: true
                        RoundButton { icon: "go-previous-symbolic"; implicitWidth: 30; implicitHeight: 30; radius: 15; onClicked: root.page = "home" }
                        PC3.Label { text: "Tutte le app"; font.weight: Font.DemiBold; font.pointSize: Kirigami.Theme.defaultFont.pointSize + 1; color: root.fg; Layout.leftMargin: 6 }
                        Item { Layout.fillWidth: true }
                    }
                    GridView {
                        id: allGrid
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        cellWidth: Math.floor(width / root.sv("columns", 6))
                        cellHeight: root.sv("cellHeight", 108)
                        model: root.allApps
                        boundsBehavior: Flickable.StopAtBounds
                        QQC2.ScrollBar.vertical: PC3.ScrollBar {}
                        delegate: AppTile {
                            srcModel: root.allApps
                            idx: index
                            label: model.display
                            icon: model.decoration
                            favId: model.favoriteId || ""
                        }
                    }
                }

                // RISULTATI DI RICERCA
                ListView {
                    id: resultList
                    anchors.fill: parent
                    visible: opacity > 0
                    opacity: root.searching ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                    clip: true
                    spacing: 2
                    model: root.results
                    currentIndex: 0
                    boundsBehavior: Flickable.StopAtBounds
                    // si parte da chi si chiama come hai scritto («wifi» è Wi-Fi, non la calcolatrice «scientifica»), poi decidono le frecce
                    property bool mossa: false
                    function piana(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[^a-z0-9]/g, "") }
                    function migliore() {
                        const q = piana(root.query), m = root.results
                        for (let i = 0; q.length > 1 && m && i < Math.min(count, 12); i++)
                            if (piana(m.data(m.index(i, 0), Qt.DisplayRole)).startsWith(q)) return i
                        return 0
                    }
                    function scegli() { if (!mossa && count > 0) currentIndex = migliore() }
                    onCountChanged: Qt.callLater(scegli)
                    Connections { target: runnerModel; function onQueryingChanged() { if (!runnerModel.querying) resultList.scegli() } }
                    QQC2.ScrollBar.vertical: PC3.ScrollBar {}
                    highlightMoveDuration: 120
                    highlight: Rectangle { radius: 14; color: Qt.alpha(root.accent, 0.22); border.width: 1; border.color: Qt.alpha(root.accent, 0.45) }
                    delegate: Item {
                        width: resultList.width
                        height: 54
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12
                            spacing: 12
                            Kirigami.Icon { Layout.preferredWidth: 32; Layout.preferredHeight: 32; source: model.decoration }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                PC3.Label { Layout.fillWidth: true; text: model.display; elide: Text.ElideRight; color: root.fg; font.weight: index === resultList.currentIndex ? Font.DemiBold : Font.Normal }
                                PC3.Label { Layout.fillWidth: true; text: model.description || ""; elide: Text.ElideRight; opacity: 0.6
                                            font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); visible: text !== ""; color: root.fg }
                            }
                        }
                        MouseArea {
                            anchors.fill: parent; hoverEnabled: true
                            onEntered: { resultList.mossa = true; resultList.currentIndex = index }
                            onClicked: root.launch(root.results, index)
                        }
                    }
                    PC3.Label {
                        anchors.centerIn: parent
                        visible: root.searching && resultList.count === 0 && root.cercaPronta && !runnerModel.querying
                        text: "Nessun risultato per «" + root.query + "»"
                        opacity: 0.6
                    }
                }
            }

            // ---- ricerca
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: root.sv("searchHeight", 48)
                radius: Math.min(height / 2, root.sv("searchRadius", 24))
                color: Qt.rgba(1, 1, 1, search.activeFocus ? root.sv("glass", 0.07) + 0.03 : root.sv("glass", 0.07))
                border.width: 1.5
                border.color: search.activeFocus ? Qt.alpha(root.accent, 0.75) : Qt.rgba(1, 1, 1, 0.08)
                Behavior on border.color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 16
                    anchors.rightMargin: 12
                    spacing: 10
                    Kirigami.Icon { implicitWidth: 18; implicitHeight: 18; source: "search"; isMask: true; color: search.activeFocus ? root.accent : root.fg; opacity: 0.9 }
                    QQC2.TextField {
                        id: search
                        Layout.fillWidth: true
                        background: null
                        color: root.fg
                        placeholderText: "Scrivi per cercare · Tab per tutte le app"
                        placeholderTextColor: Qt.alpha(root.fg, 0.5)
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize + 1.5
                        selectByMouse: true
                        onTextChanged: { resultList.mossa = false; root.query = text }
                        Keys.onEscapePressed: event => {
                            if (text !== "") text = ""
                            else if (root.page !== "home") root.page = "home"
                            else root.aperto = false
                        }
                        Keys.onEnterPressed: e => Keys.returnPressed(e)
                        Keys.onReturnPressed: {
                            if (root.searching && root.results && root.results.count > 0)
                                root.launch(root.results, Math.max(0, resultList.currentIndex))
                            else if (!root.searching && root.scelta >= 0)
                                root.launch(root.page === "all" ? root.allApps : root.favorites, root.scelta)
                        }
                        // le frecce girano tra le app senza lasciare la ricerca: appena scrivi, cerchi
                        function gira(d) {
                            const g = root.page === "all" ? allGrid : favGrid, col = root.sv("columns", 6)
                            const n = root.page === "all" ? g.count : Math.min(g.count, 2 * col)      // in casa si vedono due righe
                            if (n < 1) return
                            if (root.scelta < 0) root.scelta = 0
                            else if (root.scelta + d < 0) { if (d < -1) root.scelta = -1 }
                            else if (root.scelta + d < n) root.scelta += d
                            else if (d > 1 && Math.floor(root.scelta / col) < Math.floor((n - 1) / col)) root.scelta = n - 1
                            if (root.page === "all" && root.scelta >= 0) allGrid.positionViewAtIndex(root.scelta, GridView.Contain)
                        }
                        Keys.onLeftPressed: e => { if (!root.searching && root.scelta >= 0) gira(-1); else e.accepted = false }
                        Keys.onRightPressed: e => { if (!root.searching && root.scelta >= 0) gira(1); else e.accepted = false }
                        Keys.onBacktabPressed: { root.scelta = -1; const p = nextItemInFocusChain(false); if (p) p.forceActiveFocus(Qt.BacktabFocusReason) }
                        Keys.onTabPressed: root.page = root.page === "all" ? "home" : "all"
                        Keys.onDownPressed: if (root.searching) { resultList.mossa = true; resultList.incrementCurrentIndex() } else gira(root.sv("columns", 6))
                        Keys.onUpPressed: if (root.searching) { resultList.mossa = true; resultList.decrementCurrentIndex() } else if (root.scelta >= 0) gira(-root.sv("columns", 6))
                    }
                    Rectangle {
                        visible: search.text !== ""
                        implicitWidth: 24; implicitHeight: 24; radius: 12
                        color: clrMa.containsMouse ? Qt.rgba(1, 1, 1, 0.16) : "transparent"
                        Kirigami.Icon { anchors.centerIn: parent; width: 14; height: 14; source: "edit-clear-symbolic"; isMask: true; color: root.fg }
                        MouseArea { id: clrMa; anchors.fill: parent; hoverEnabled: true; onClicked: { search.text = ""; search.forceActiveFocus() } }
                        Premi { nome: "Cancella la ricerca"; tinta: root.accent; onPremuto: { search.text = ""; search.forceActiveFocus() } }
                    }
                }
            }

            // ---- piede: utente + sessione
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 60
                radius: 22
                color: Qt.rgba(1, 1, 1, 0.06)
                border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 10
                    anchors.rightMargin: 10
                    spacing: 10
                    Rectangle {
                        implicitWidth: 40; implicitHeight: 40; radius: 20
                        color: Qt.alpha(root.accent, 0.25)
                        border.width: 2; border.color: root.accent
                        clip: true
                        Image {
                            id: face
                            anchors.fill: parent; anchors.margins: 2
                            source: kuser.faceIconUrl
                            sourceSize: Qt.size(width * 2, height * 2)
                            fillMode: Image.PreserveAspectCrop
                            visible: false
                        }
                        Kirigami.ShadowedTexture {
                            anchors.fill: parent; anchors.margins: 2
                            radius: width / 2
                            source: face
                            visible: face.status === Image.Ready
                        }
                        PC3.Label {
                            anchors.centerIn: parent
                            visible: face.status !== Image.Ready
                            text: (kuser.fullName || kuser.loginName).charAt(0).toUpperCase()
                            font.weight: Font.Bold; color: root.fg
                        }
                        MouseArea { anchors.fill: parent; onClicked: { root.sh("setsid -f systemsettings kcm_users"); root.aperto = false } }
                        Premi { nome: "Il tuo account"; tinta: root.accent; onPremuto: { root.sh("setsid -f systemsettings kcm_users"); root.aperto = false } }
                    }
                    ColumnLayout { Layout.maximumWidth: 9999;
                        spacing: 0
                        Layout.fillWidth: true
                        PC3.Label { text: kuser.fullName || kuser.loginName; font.weight: Font.DemiBold; color: root.fg }
                        PC3.Label { text: kuser.host || ""; opacity: 0.6; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); color: root.fg; visible: text !== "" }
                    }
                    RoundButton { icon: "configure"; tip: "Impostazioni di sistema"; onClicked: { root.sh("setsid -f systemsettings"); root.aperto = false } }
                    RoundButton { icon: "system-lock-screen"; tip: "Blocca"; onClicked: { root.aperto = false; root.sh("loginctl lock-session") } }
                    RoundButton { icon: "system-log-out"; tip: "Esci"; onClicked: { root.aperto = false; root.sh("busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptLogout") } }
                    RoundButton { icon: "system-reboot"; tip: "Riavvia"; onClicked: { root.aperto = false; root.sh("busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptReboot") } }
                    RoundButton { icon: "system-shutdown"; tip: "Spegni"; danger: true; onClicked: { root.aperto = false; root.sh("busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptShutDown") } }
                }
            }
        }
    }
}
