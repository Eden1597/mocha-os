import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Dialogs
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

// Pagina Sfondi: tutti i monitor insieme. Uno per monitor, lo stesso ovunque o uno esteso.
Item {
    id: page
    readonly property color accent: win.accentNow
    property string mode: "per"                 // per | same | span
    property int sel: walls.screens.length ? walls.screens[0].id : 0
    property var picks: ({})                    // "0","1",... e "all": {path, file}
    property string group: walls.groups.length ? walls.groups[0] : ""
    readonly property bool onlineTab: group === "online"
    // risoluzione minima suggerita: quella di un monitor, o dell'intera area per lo sfondo esteso
    readonly property string fitRes: mode === "span" ? Math.round(bw) + "x" + Math.round(bh)
        : (walls.screens.length ? walls.screens[0].w + "x" + walls.screens[0].h : "2560x1440")
    function doSearch() {
        walls.search({ query: q.text, minRes: resBox.model[resBox.currentIndex].v === "fit" ? fitRes : resBox.model[resBox.currentIndex].v,
                       ratio: ratioBox.model[ratioBox.currentIndex].v, cats: catBox.model[catBox.currentIndex].v,
                       sort: sortBox.model[sortBox.currentIndex].v, color: page.color })
    }
    property string color: ""
    readonly property bool onlyWallhaven: color !== "" || ["010", "001"].indexOf(catBox.model[catBox.currentIndex].v) >= 0
    // immagine intera pronta: l'anteprima dei monitor passa dalla miniatura all'originale
    Connections {
        target: walls
        function onPrefetched(path, file) {
            const p = Object.assign({}, page.picks)
            let hit = false
            for (const k in p) if (p[k].path === path) { p[k] = { path: path, file: file }; hit = true }
            if (hit) page.picks = p
        }
    }
    QQC2.Dialog {
        id: keysDlg
        title: Lingua.t("Fonti e chiavi")
        modal: true; anchors.centerIn: parent
        width: Math.min(720, page.width - 40); height: Math.min(page.height - 40, 760)
        standardButtons: QQC2.Dialog.Close
        ColumnLayout {
            anchors.fill: parent; spacing: 10
            QQC2.Label {
                Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.text
                text: Lingua.t("Queste fonti si attivano con credenziali gratuite: le chiedi tu sul loro sito (il pulsante apre la pagina giusta) e le incolli qui. Non serve mai la tua password. Restano solo su questo PC, leggibili solo da te, e non vengono più mostrate.")
            }
            QQC2.ScrollView {
                id: keysScroll
                Layout.fillWidth: true; Layout.fillHeight: true
                contentWidth: availableWidth
                ColumnLayout {
                    width: keysScroll.availableWidth
                    spacing: 16
                    Repeater {
                        model: walls.keySources
                        delegate: ColumnLayout {
                            id: srcBlock
                            required property var modelData
                            readonly property bool on: !!walls.keys[modelData.id]
                            property var vals: ({})
                            Layout.fillWidth: true; spacing: 4
                            RowLayout {
                                Layout.fillWidth: true
                                QQC2.Label { text: srcBlock.modelData.label; font.weight: Font.DemiBold; color: Theme.text }
                                QQC2.Label { text: srcBlock.on ? Lingua.t("● attiva") : Lingua.t("○ non attiva"); color: srcBlock.on ? page.accent : Theme.text; opacity: srcBlock.on ? 1 : 0.5 }
                                Item { Layout.fillWidth: true }
                                QQC2.Button { text: Lingua.t("Ottieni le credenziali"); icon.name: "internet-services"; flat: true; onClicked: walls.openSignup(srcBlock.modelData.id) }
                            }
                            QQC2.Label { Layout.fillWidth: true; wrapMode: Text.WordWrap; text: srcBlock.modelData.help; color: Theme.text; opacity: 0.6; font.pointSize: 9 }
                            Repeater {
                                model: srcBlock.modelData.fields
                                delegate: RowLayout {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    QQC2.Label { text: modelData.label; color: Theme.text; opacity: 0.8; Layout.preferredWidth: 200; elide: Text.ElideRight }
                                    QQC2.TextField {
                                        Layout.fillWidth: true
                                        echoMode: modelData.secret ? TextInput.Password : TextInput.Normal
                                        color: Theme.text; leftPadding: 14
                                        background: Rectangle {
                                            radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                                            border.width: parent.activeFocus ? 2 : 0; border.color: page.accent
                                        }
                                        placeholderText: srcBlock.on ? Lingua.t("salvato (scrivi per sostituire)") : (modelData.optional ? Lingua.t("facoltativo") : Lingua.t("incolla qui"))
                                        onTextChanged: { const v = Object.assign({}, srcBlock.vals); v[modelData.f] = text; srcBlock.vals = v }
                                        Connections { target: walls; function onKeysChanged() { parent.text = "" } }
                                    }
                                }
                            }
                            RowLayout {
                                Item { Layout.fillWidth: true }
                                QQC2.Button {
                                    text: Lingua.t("Salva"); icon.name: "document-save"
                                    enabled: Object.keys(srcBlock.vals).some(k => (srcBlock.vals[k] || "").trim() !== "")
                                    onClicked: walls.saveKey(srcBlock.modelData.id, srcBlock.vals)
                                }
                                QQC2.Button { id: via; property bool sicuro: false; property double chiesto: 0; highlighted: sicuro; text: sicuro ? Lingua.t("Sicuro?") : Lingua.t("Rimuovi"); icon.name: "edit-delete"; visible: srcBlock.on;
                                              Timer { id: ripensa; interval: 3000; onTriggered: via.sicuro = false }
                                              Component.onCompleted: if ("pericolo" in this) pericolo = true; 
                                              onClicked: { if (sicuro && Date.now() - chiesto < 450) return
                                                           if (sicuro) { sicuro = false; walls.saveKey(srcBlock.modelData.id, {}) } else { sicuro = true; chiesto = Date.now(); ripensa.restart() } } }
                            }
                            Rectangle { Layout.fillWidth: true; height: 1; color: Qt.rgba(1, 1, 1, 0.08) }
                        }
                    }
                }
            }
            QQC2.Label {
                Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.text; opacity: 0.6; font.pointSize: 9
                text: walls.status
            }
        }
    }
    Component.onCompleted: if (walls.testQuery === "#chiavi") keysDlg.open(); else if (walls.testQuery.startsWith("#colori")) provaColori.start(); else if (walls.testQuery) { group = "online"; q.text = walls.testQuery; doSearch() }

    Timer { id: provaColori; interval: 1500         // collaudi: «#colori» o «#colori span»
            onTriggered: { if (walls.testQuery.endsWith("span")) page.mode = "span"
                           page.pick(walls.gallery.find(i => temi.momentoDi(i.path) !== "")); page.colora("oceano", "") } }
    function pick(item) {
        nonColorato = false
        const p = Object.assign({}, picks)
        const v = { path: item.path, file: item.file }
        // i nostri sfondi seguono giorno e notte: resta scelto questo monitor, così si vedono i colori
        if (!onlineTab && temi.momentoDi(item.path) !== "") {
            p[chiave] = v; picks = p
            colora("originale", "")
            return
        }
        if (mode === "per") {
            p[String(sel)] = v
            // passa da solo al monitor successivo
            const ids = walls.screens.map(s => s.id), i = ids.indexOf(sel)
            if (i >= 0 && i < ids.length - 1 && !p[String(ids[i + 1])]) sel = ids[i + 1]
        } else p["all"] = v
        picks = p
        if (onlineTab) walls.prefetch(item.path)
    }
    // ---- colorazioni dei nostri sfondi: {base, colore, momento} accanto a {path, file}
    readonly property string chiave: mode === "per" ? String(sel) : "all"
    readonly property var scelto: picks[chiave] || null
    readonly property string base: scelto ? scelto.base || scelto.path : ""
    readonly property string suo: base !== "" && !onlineTab ? temi.momentoDi(base) : ""
    property bool coloro: false
    property bool nonColorato: false
    function colora(colore, momento) {
        const p = Object.assign({}, picks)
        // momento "" = segue giorno e notte
        p[chiave] = { path: base, file: scelto.file, base: base, colore: colore, momento: momento, attesa: true }
        picks = p; coloro = true; nonColorato = false
        temi.colora(base, colore, momento)
    }
    Connections {
        target: temi
        function onColorato(path, colore, momento, file) {
            const p = Object.assign({}, page.picks)
            // non riuscita: si torna allo sfondo originale, e lo si dice
            if (!file) page.nonColorato = true
            for (const k in p) if (p[k].base === path && p[k].colore === colore && p[k].momento === momento)
                p[k] = file ? { path: momento === "" ? path : file, file: file, base: path, colore: colore, momento: momento }
                            : { path: path, file: path }
            page.picks = p
            page.coloro = Object.keys(p).some(k => p[k].attesa)
        }
    }
    function shownFor(s) {
        const k = mode === "per" ? String(s.id) : "all"
        return picks[k] ? picks[k].file : (mode === "per" ? s.file : "")
    }
    function chosen(item) {
        if (mode === "per") { const x = picks[String(sel)]; return !!x && (x.base || x.path) === item.path }
        return !!picks["all"] && (picks["all"].base || picks["all"].path) === item.path
    }
    function applyPicks() {
        const out = {}
        for (const k in picks) if ((mode === "per") === (k !== "all")) out[k] = picks[k].base && picks[k].momento === "" ? { path: picks[k].base, colore: picks[k].colore } : picks[k].path
        walls.apply(mode, out)
    }
    // un'immagine qualsiasi dal PC
    FileDialog {
        id: fromPc
        title: Lingua.t("Scegli uno sfondo dal PC")
        nameFilters: [Lingua.t("Immagini (*.jpg *.jpeg *.png *.webp *.avif *.jxl *.bmp)")]
        currentFolder: studio.homeUrl + "/Immagini"
        onAccepted: { const f = decodeURIComponent(selectedFile.toString().replace("file://", "")); page.pick({ path: f, file: f }) }
    }
    readonly property bool ready: mode === "per" ? Object.keys(picks).some(k => k !== "all") : !!picks["all"]

    // area complessiva dei monitor
    readonly property real bx: walls.screens.length ? Math.min(...walls.screens.map(s => s.x)) : 0
    readonly property real by: walls.screens.length ? Math.min(...walls.screens.map(s => s.y)) : 0
    readonly property real bw: walls.screens.length ? Math.max(...walls.screens.map(s => s.x + s.w)) - bx : 1
    readonly property real bh: walls.screens.length ? Math.max(...walls.screens.map(s => s.y + s.h)) - by : 1

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 22
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            QQC2.Button {
                icon.name: "document-open"; text: Lingua.t("Dal tuo PC…")
                onClicked: fromPc.open()
                QQC2.ToolTip.text: Lingua.t("Usa una tua immagine (va sul monitor scelto)"); QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                icon.name: "configure"; text: Lingua.t("Fonti e chiavi")
                onClicked: keysDlg.open()
                QQC2.ToolTip.text: Lingua.t("Attiva le fonti che richiedono una registrazione gratuita"); QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                icon.name: "view-refresh"; text: Lingua.t("Aggiorna")
                onClicked: { page.picks = ({}); walls.refresh() }
                QQC2.ToolTip.text: Lingua.t("Rilegge monitor e cartelle degli sfondi"); QQC2.ToolTip.visible: hovered
            }
        }

        // ---- i monitor come sulla scrivania
        Item {
            id: desk
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(page.onlineTab ? 170 : (page.height < 640 ? 110 : 260), width * page.bh / page.bw)
            Behavior on Layout.preferredHeight { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            readonly property real k: Math.min(width / page.bw, height / page.bh)
            readonly property real gap: 10
            Item {
                width: page.bw * desk.k; height: page.bh * desk.k
                anchors.centerIn: parent
                Repeater {
                    model: walls.screens
                    delegate: Rectangle {
                        id: mon
                        required property var modelData
                        readonly property bool cur: page.mode === "per" && page.sel === modelData.id
                        x: (modelData.x - page.bx) * desk.k + desk.gap / 2
                        y: (modelData.y - page.by) * desk.k + desk.gap / 2
                        width: modelData.w * desk.k - desk.gap; height: modelData.h * desk.k - desk.gap
                        radius: 12; color: Theme.crust; clip: true
                        border.width: cur ? 3 : 1
                        border.color: cur ? page.accent : Qt.rgba(1, 1, 1, 0.15)
                        Behavior on border.color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                        // uno per monitor / lo stesso: l'immagine riempie il monitor
                        Image {
                            anchors.fill: parent; anchors.margins: mon.border.width
                            visible: page.mode !== "span"
                            source: page.shownFor(mon.modelData) ? "file://" + page.shownFor(mon.modelData).split("/").map(encodeURIComponent).join("/") : ""
                            fillMode: Image.PreserveAspectCrop; asynchronous: true
                            sourceSize.width: 720
                        }
                        // esteso: ogni monitor mostra la sua parte di un'unica immagine
                        Item {
                            anchors.fill: parent; anchors.margins: mon.border.width
                            visible: page.mode === "span"; clip: true
                            Image {
                                x: -(mon.modelData.x - page.bx) * desk.k - desk.gap / 2
                                y: -(mon.modelData.y - page.by) * desk.k - desk.gap / 2
                                width: page.bw * desk.k; height: page.bh * desk.k
                                source: page.picks["all"] ? "file://" + page.picks["all"].file.split("/").map(encodeURIComponent).join("/") : ""
                                fillMode: Image.PreserveAspectCrop; asynchronous: true
                                sourceSize.width: 1400
                            }
                        }
                        QQC2.Button {
                            visible: !page.shownFor(mon.modelData) && !(page.mode === "span" && page.picks["all"])
                            anchors.centerIn: parent; z: 2
                            icon.name: "document-open"; text: Lingua.t("Scegli dal PC…")
                            onClicked: { if (page.mode === "per") page.sel = mon.modelData.id; fromPc.open() }
                        }
                        Rectangle {
                            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 10
                            radius: height / 2; height: 24; width: lbl.implicitWidth + 18
                            color: Qt.rgba(0.07, 0.07, 0.11, 0.75)
                            QQC2.Label {
                                id: lbl; anchors.centerIn: parent; color: Theme.text; font.pointSize: 9
                                text: (mon.modelData.w === page.bw ? Lingua.t("Schermo") : mon.modelData.x === page.bx ? Lingua.t("Sinistra") : mon.modelData.x + mon.modelData.w === page.bx + page.bw ? Lingua.t("Destra") : Lingua.t("Centro")) + " · " + mon.modelData.w + "×" + mon.modelData.h
                            }
                        }
                        MouseArea {
                            anchors.fill: parent; enabled: page.mode === "per"
                            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                            onClicked: page.sel = mon.modelData.id
                        }
                    }
                }
            }
        }

        // ---- modo
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: 8
            Repeater {
                model: [{ m: "per", t: Lingua.t("Uno per monitor"), i: "view-split-left-right" },
                        { m: "same", t: Lingua.t("Stesso su tutti"), i: "edit-copy" },
                        { m: "span", t: Lingua.t("Esteso su tutti"), i: "zoom-fit-width" }]
                delegate: QQC2.Button {
                    required property var modelData
                    text: modelData.t; icon.name: modelData.i
                    checkable: true; checked: page.mode === modelData.m
                    onClicked: page.mode = modelData.m
                }
            }
        }
        QQC2.Label {
            Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
            color: Theme.text; opacity: 0.6; font.pointSize: 9
            text: page.mode === "per" ? Lingua.t("Clicca un monitor, poi scegli il suo sfondo qui sotto.")
                : page.mode === "same" ? Lingua.t("Lo sfondo scelto va su tutti i monitor.")
                : Lingua.t("Un'unica immagine distribuita su tutti i monitor: ritagliata al centro, senza deformarla. Rende meglio con immagini molto larghe.")
        }

        // ---- galleria
        RowLayout {
            Layout.fillWidth: true
            QQC2.TabBar {
                id: tabs
                Repeater {
                    model: walls.groups.concat(["online"])
                    delegate: QQC2.TabButton {
                        required property string modelData
                        text: modelData === "online" ? Lingua.t("Cerca online") : modelData
                        icon.name: modelData === "online" ? "search" : ""
                        width: implicitWidth
                        checked: page.group === modelData
                        onClicked: { page.group = modelData; if (modelData === "online") q.forceActiveFocus() }
                    }
                }
            }
            Item { Layout.fillWidth: true }
            QQC2.Label {
                Layout.maximumWidth: page.width * 0.4; elide: Text.ElideRight
                color: Theme.text; opacity: 0.6; font.pointSize: 9
                text: page.onlineTab ? (walls.onlineBusy ? Lingua.t("Cerco…") : walls.onlineInfo)
                                     : Lingua.t("%1 immagini", walls.gallery.filter(i => i.group === page.group).length)
            }
        }
        ColumnLayout {
            visible: page.onlineTab
            Layout.fillWidth: true
            spacing: 8
            RowLayout {
                Layout.fillWidth: true
                Kirigami.SearchField {
                    id: q
                    Layout.fillWidth: true
                    placeholderText: Lingua.t("Parole chiave in inglese, es. mountains, zelda, cyberpunk city…")
                    onAccepted: page.doSearch()
                }
                QQC2.Button { text: Lingua.t("Cerca"); icon.name: "search"; highlighted: true; enabled: !walls.onlineBusy; onClicked: page.doSearch() }
                QQC2.Button {
                    icon.name: "list-add"; text: Lingua.t("Altre fonti")
                    onClicked: keysDlg.open()
                    QQC2.ToolTip.text: Lingua.t("Unsplash, Pexels, Reddit, Flickr, Europeana, Smithsonian: si attivano con credenziali gratuite"); QQC2.ToolTip.visible: hovered
                }
            }
            Flow {
                Layout.fillWidth: true
                spacing: 8
                QQC2.Label { text: Lingua.t("Risoluzione"); color: Theme.text; opacity: 0.7; font.pointSize: 9; height: 36; verticalAlignment: Text.AlignVCenter }
                QQC2.ComboBox {
                    id: resBox; textRole: "t"
                    model: [{ t: Lingua.t("Adatta ai monitor"), v: "fit" }, { t: Lingua.t("Almeno 1920×1080"), v: "1920x1080" },
                            { t: Lingua.t("Almeno 2560×1440"), v: "2560x1440" }, { t: Lingua.t("Almeno 3840×2160 (4K)"), v: "3840x2160" },
                            { t: Lingua.t("Almeno 5120×1440"), v: "5120x1440" }, { t: Lingua.t("Qualsiasi"), v: "" }]
                    onActivated: page.doSearch()
                }
                QQC2.Label { text: Lingua.t("Proporzioni"); color: Theme.text; opacity: 0.7; font.pointSize: 9; height: 36; verticalAlignment: Text.AlignVCenter }
                QQC2.ComboBox {
                    id: ratioBox; textRole: "t"
                    currentIndex: page.mode === "span" ? 1 : 0
                    model: [{ t: "16:9", v: "16x9" }, { t: "Ultrawide 32:9", v: "32x9" }, { t: "21:9", v: "21x9" },
                            { t: "16:10", v: "16x10" }, { t: Lingua.t("Tutte"), v: "" }]
                    onActivated: page.doSearch()
                }
                QQC2.Label { text: Lingua.t("Categoria"); color: Theme.text; opacity: 0.7; font.pointSize: 9; height: 36; verticalAlignment: Text.AlignVCenter }
                QQC2.ComboBox {
                    id: catBox; textRole: "t"
                    model: [{ t: Lingua.t("Tutte"), v: "111" }, { t: Lingua.t("Generale"), v: "100" }, { t: Lingua.t("Anime"), v: "010" }, { t: Lingua.t("Persone"), v: "001" }]
                    onActivated: page.doSearch()
                }
                QQC2.Label { text: Lingua.t("Ordine"); color: Theme.text; opacity: 0.7; font.pointSize: 9; height: 36; verticalAlignment: Text.AlignVCenter }
                QQC2.ComboBox {
                    id: sortBox; textRole: "t"
                    model: [{ t: Lingua.t("Pertinenza"), v: "relevance" }, { t: Lingua.t("I migliori"), v: "toplist" }, { t: Lingua.t("Più visti"), v: "views" },
                            { t: Lingua.t("Preferiti"), v: "favorites" }, { t: Lingua.t("Più recenti"), v: "date_added" }, { t: Lingua.t("Casuale"), v: "random" }]
                    onActivated: page.doSearch()
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 5
                QQC2.Label { text: Lingua.t("Colore"); color: Theme.text; opacity: 0.7; font.pointSize: 9; rightPadding: 4 }
                Repeater {
                    model: ["", "660000", "cc0000", "ea4c88", "993399", "663399", "333399", "0066cc", "0099cc", "66cccc",
                            "77cc33", "336600", "999900", "ffcc33", "ff9900", "ff6600", "996633", "000000", "999999", "ffffff"]
                    delegate: Rectangle {
                        required property string modelData
                        readonly property bool on: page.color === modelData
                        width: 20; height: 20; radius: 10
                        color: modelData ? "#" + modelData : "transparent"
                        border.width: on ? 2 : 1
                        border.color: on ? page.accent : Qt.rgba(1, 1, 1, 0.35)
                        QQC2.Label { visible: !parent.modelData; anchors.centerIn: parent; text: "✕"; color: Theme.text; font.pointSize: 9 }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { page.color = parent.modelData; page.doSearch() } }
                        QQC2.ToolTip.text: modelData ? Lingua.t("Colore dominante") : Lingua.t("Qualsiasi colore")
                        QQC2.ToolTip.visible: false
                    }
                }
                QQC2.Label {
                    Layout.fillWidth: true; elide: Text.ElideRight
                    color: Theme.text; opacity: 0.5; font.pointSize: 9
                    leftPadding: 12
                    text: page.onlyWallhaven ? Lingua.t("Colore e categorie Anime/Persone li sa filtrare solo Wallhaven: per ora cerco solo lì")
                        : Lingua.t("Wallhaven, Wikimedia, KDE Store, Rijksmuseum, Bing, Cleveland Museum, Met Museum, NASA%1 · ogni risultato è misurato: niente sotto la risoluzione scelta · crediti in Immagini/Sfondi/CREDITI.txt", walls.keySources.filter(s => walls.keys[s.id]).map(s => ", " + s.label).join(""))
                }
            }
        }
        GridView {
            id: grid
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true
            readonly property int cols: Math.max(2, Math.floor(width / 210))
            cellWidth: width / cols; cellHeight: cellWidth * 9 / 16 + 30
            model: page.onlineTab ? walls.online : walls.gallery.filter(i => i.group === page.group)
            // in fondo ai risultati online carica la pagina successiva
            onAtYEndChanged: if (atYEnd && page.onlineTab && walls.onlineMore) walls.searchMore()
            QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
            QQC2.Label {
                anchors.centerIn: parent
                visible: page.onlineTab && grid.count === 0 && !walls.onlineBusy
                color: Theme.text; opacity: 0.55
                text: walls.onlineInfo === "" ? Lingua.t("Scrivi cosa cerchi e premi Invio") : Lingua.t("Nessun risultato: prova altre parole o meno filtri")
            }
            delegate: Item {
                id: cell
                required property var modelData
                width: grid.cellWidth; height: grid.cellHeight
                readonly property bool on: page.chosen(modelData)
                Rectangle {
                    id: frame
                    x: 5; y: 5; width: parent.width - 10; height: width * 9 / 16
                    radius: 12; color: Theme.mantle; clip: true
                    border.width: cell.on ? 3 : (ma.containsMouse ? 1 : 0)
                    border.color: cell.on ? page.accent : Qt.rgba(1, 1, 1, 0.3)
                    Image {
                        anchors.fill: parent; anchors.margins: frame.border.width
                        source: cell.modelData.thumb ? "file://" + cell.modelData.thumb : ""
                        fillMode: Image.PreserveAspectCrop; asynchronous: true
                        opacity: status === Image.Ready ? 1 : 0
                        Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                    }
                    Rectangle {
                        visible: page.onlineTab && !!cell.modelData.source
                        anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 6
                        radius: height / 2; height: 20; width: srcLbl.implicitWidth + 14
                        color: Qt.rgba(0.07, 0.07, 0.11, 0.78)
                        QQC2.Label { id: srcLbl; anchors.centerIn: parent; text: cell.modelData.source || ""; color: Theme.text; font.pointSize: 9 }
                    }
                    Kirigami.Icon {
                        visible: cell.on; source: "checkmark"; color: page.accent
                        anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8
                        implicitWidth: 22; implicitHeight: 22
                    }
                }
                QQC2.Label {
                    anchors.top: frame.bottom; anchors.topMargin: 4
                    x: 8; width: parent.width - 16; elide: Text.ElideRight
                    text: !page.onlineTab ? cell.modelData.name
                        : [cell.modelData.res, cell.modelData.name].filter(x => !!x).join("  ·  ")
                    color: Theme.text; font.pointSize: 9
                    opacity: cell.on ? 1 : 0.7
                }
                MouseArea {
                    id: ma; anchors.fill: parent; hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                    onClicked: mouse => mouse.button === Qt.MiddleButton && page.onlineTab ? walls.openPage(cell.modelData.path) : page.pick(cell.modelData)
                }
                QQC2.ToolTip.text: page.onlineTab ? (cell.modelData.credit ? Lingua.t("Clic: scegli · clic centrale: apri la pagina originale\n%1", cell.modelData.credit) : Lingua.t("Clic: scegli · clic centrale: apri la pagina originale")) : cell.modelData.path; QQC2.ToolTip.visible: ma.containsMouse; QQC2.ToolTip.delay: 800
            }
        }

        // ---- colorazioni dello sfondo scelto
        Rectangle {
            visible: page.suo !== ""
            Layout.fillWidth: true
            implicitHeight: 56; radius: 20
            color: Qt.rgba(1, 1, 1, 0.05)
            RowLayout {
                anchors { fill: parent; leftMargin: 16; rightMargin: 8 }
                spacing: 8
                Txt { text: Lingua.t("Colori"); size: 14; font.weight: Font.DemiBold; rightPadding: 4 }
                Repeater {
                    model: temi.colori
                    Rectangle {
                        id: tinta
                        required property var modelData
                        readonly property bool on: (page.scelto && page.scelto.colore || "originale") === modelData.id
                        implicitWidth: 40; implicitHeight: 40; radius: 20
                        color: tocco.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : "transparent"
                        border.width: on || activeFocus ? 2 : 0; border.color: activeFocus ? Theme.text : page.accent
                        activeFocusOnTab: true
                        Accessible.role: Accessible.RadioButton; Accessible.name: modelData.nome; Accessible.checked: on
                        Accessible.onPressAction: prendi()
                        Keys.onReturnPressed: prendi()
                        Keys.onSpacePressed: prendi()
                        function prendi() { page.colora(modelData.id, page.scelto.momento ?? "") }
                        Rectangle {
                            anchors.centerIn: parent; width: 26; height: 26; radius: 13
                            color: tinta.modelData.tinta || Theme.surface0
                            // «Originale»: lo sfondo stesso in piccolo
                            Foto { anchors.fill: parent; raggio: 13; visible: !tinta.modelData.tinta
                                   source: { const i = tinta.modelData.tinta ? null : walls.gallery.find(g => g.path === page.base); return i && i.thumb ? "file://" + i.thumb : "" } }
                        }
                        MouseArea { id: tocco; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tinta.prendi() }
                        QQC2.ToolTip.text: modelData.nome; QQC2.ToolTip.visible: tocco.containsMouse
                    }
                }
                Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; leftPadding: 4
                      color: page.nonColorato ? Theme.peach : Theme.text
                      text: page.coloro ? Lingua.t("Coloro lo sfondo…")
                          : page.nonColorato ? Lingua.t("Colore non riuscito, resta l'originale. Riprova.")
                          : (temi.colori.find(c => c.id === (page.scelto && page.scelto.colore || "originale")) || {}).nome || "" }
                Repeater {
                    model: [["", Lingua.t("Giorno e notte")], ["giorno", Lingua.t("Solo giorno")], ["notte", Lingua.t("Solo notte")]]
                    Btn {
                        required property var modelData
                        text: modelData[1]
                        selected: !!page.scelto && (page.scelto.base ? page.scelto.momento === modelData[0] : page.suo === modelData[0])
                        activeFocusOnTab: true
                        Accessible.role: Accessible.RadioButton; Accessible.name: modelData[1]; Accessible.checked: selected
                        onClicked: page.colora(page.scelto.colore || "originale", modelData[0])
                    }
                }
            }
        }

        // ---- piede
        Flow {
            Layout.fillWidth: true
            spacing: 12
            QQC2.Switch {
                text: Lingua.t("Rotazione automatica ogni %1 min", walls.minutes)
                checked: walls.rotation
                onToggled: walls.setRotation(checked)
                QQC2.ToolTip.text: Lingua.t("Cambia da solo gli sfondi pescando da Immagini/Sfondi. Si spegne quando ne applichi uno a mano.")
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Switch {
                text: Lingua.t("Segui la giornata")
                checked: walls.dayOn
                onToggled: walls.setDay(checked)
                QQC2.ToolTip.text: Lingua.t("All'alba e al tramonto sfondi caldi, di giorno chiari, di notte scuri: le immagini si dividono da sole guardandone i colori. %1", walls.dayInfo || "")
                QQC2.ToolTip.visible: hovered
            }
            QQC2.ComboBox {
                visible: walls.dayOn
                model: [{t: Lingua.t("Momento: segue l'ora"), v: ""}, {t: Lingua.t("Sempre alba"), v: "alba"}, {t: Lingua.t("Sempre giorno"), v: "giorno"},
                        {t: Lingua.t("Sempre tramonto"), v: "tramonto"}, {t: Lingua.t("Sempre notte"), v: "notte"}]
                textRole: "t"; valueRole: "v"
                currentIndex: Math.max(0, ["", "alba", "giorno", "tramonto", "notte"].indexOf(walls.dayLock))
                onActivated: walls.setDayLock(currentValue)
            }
            QQC2.CheckBox {
                height: 36
                visible: walls.dayOn
                text: Lingua.t("Anche la luminosità")
                checked: walls.dayBright
                onToggled: walls.setDayBright(checked)
                QQC2.ToolTip.text: Lingua.t("Monitor all'85% di giorno, 60% ad alba e tramonto, 35% di notte. Il vetro segue sempre la giornata: chiaro di giorno, scuro di notte.")
                QQC2.ToolTip.visible: hovered
            }
            QQC2.ComboBox {
                visible: !walls.dayOn
                model: [{t: Lingua.t("Vetro scuro"), v: "scuro"}, {t: Lingua.t("Vetro chiaro"), v: "chiaro"}]
                textRole: "t"; valueRole: "v"
                currentIndex: walls.dayGlass === "chiaro" ? 1 : 0
                onActivated: walls.setGlass(currentValue)
                QQC2.ToolTip.text: Lingua.t("Trasparenza di pannelli, dock e popup quando la giornata è spenta")
                QQC2.ToolTip.visible: hovered
            }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            QQC2.Label {
                Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight        // cede lui il posto, non gli elenchi
                text: walls.status; color: Theme.text; opacity: 0.75; font.pointSize: 9
            }
            QQC2.Button {
                text: walls.busy ? Lingua.t("Applico…") : Lingua.t("Applica")
                icon.name: "dialog-ok-apply"
                highlighted: page.ready
                enabled: page.ready && !walls.busy && !page.coloro
                onClicked: page.applyPicks()
            }
        }
    }
}
