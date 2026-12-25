import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Dialogs
import org.kde.kirigami as Kirigami
import Mocha

QQC2.ApplicationWindow {
    id: win
    // valori letti una volta sola: ogni lettura di studio.values converte ~500 voci da Python a QML
    readonly property var v: JSON.parse(studio.valuesJson)
    readonly property var allParams: JSON.parse(studio.paramsJson)
    readonly property string accentNow: studio.accentColor
    readonly property string lockWall: studio.lockWallpaper
    visible: true
    width: 1500; height: 940
    minimumWidth: 1080; minimumHeight: Screen.height > 0 ? Math.min(640, Screen.height - 130) : 640      // 130: barra in alto, dock e barra del titolo
    title: "Mocha Studio" + (studio.activeProfile ? " — " + studio.activeProfile + (studio.dirty ? " •" : "") : "")
    readonly property bool sfocata: vetri.attivo
    readonly property bool stretta: width < 1320        // barra in alto: restano le icone
    color: sfocata ? Qt.alpha(Theme.crust, 0.76) : Theme.crust
    readonly property color barra: sfocata ? Qt.rgba(0, 0, 0, 0.16) : Theme.mantle      // barre in alto e di lato
    Component.onCompleted: { if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 130) }; if (sfocata) vetri.intera(win) }

    readonly property color accent: win.accentNow
    Binding { target: Theme; property: "accent"; value: win.accentNow }       // i pulsanti seguono l'accento anche mentre cambia
    property bool closeOk: false
    onClosing: close => {
        if (temi.salvo) { close.accepted = false; return }             // un tema tuo a metà del salvataggio: un attimo
        if (!closeOk && temi.modificata) { close.accepted = false; confirmTema.open(); return }
        if (!closeOk && studio.pendingCount > 0 && !studio.liveMode) { close.accepted = false; confirmClose.open() }
    }
    readonly property color glass: Qt.rgba(1, 1, 1, 0.05)
    readonly property color line: Qt.rgba(1, 1, 1, 0.08)
    property string section: studio.startSection || studio.sections[0]
    property string query: ""
    readonly property bool temiMode: query === "" && section === "Temi"
    readonly property bool wallsMode: query === "" && section === "Sfondi"
    readonly property bool sysMode: query === "" && section === "Store e avvio"
    readonly property bool chkMode: query === "" && section === "Check-up"
    readonly property bool sicMode: query === "" && section === "Sicurezza e rete"

    // parametri visibili: sezione scelta o ricerca
    readonly property var visibleParams: {
        const q = query.trim().toLowerCase()
        return win.allParams.filter(p => q !== ""
            ? (p.label + " " + p.group + " " + p.section + " " + p.id).toLowerCase().indexOf(q) >= 0
            : p.section === section)
    }
    function idsOf(list) { return list.map(p => p.id) }

    Shortcut { sequences: [StandardKey.Undo]; onActivated: studio.undo() }
    Shortcut { sequences: [StandardKey.Redo]; onActivated: studio.redo() }
    Shortcut { sequences: [StandardKey.Save]; enabled: temi.bozza.nome === undefined; onActivated: studio.activeProfile ? studio.saveProfile(studio.activeProfile) : saveAs.open() }
    Shortcut { sequences: ["Ctrl+Return", "Ctrl+Enter"]; onActivated: if (studio.pendingCount > 0) studio.applyDraft() }
    Shortcut { sequences: [StandardKey.Find]; onActivated: search.forceActiveFocus() }

    // ======================= barra in alto =======================
    header: Rectangle {
        height: 64
        color: win.barra
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: win.line }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16; anchors.rightMargin: 16
            spacing: 10

            Rectangle {
                width: 34; height: 34; radius: 17
                gradient: Gradient {
                    GradientStop { position: 0; color: win.accent }
                    GradientStop { position: 1; color: Theme.mauve }
                }
                Kirigami.Icon { anchors.centerIn: parent; width: 18; height: 18; source: "draw-brush"; isMask: true; color: Theme.crust }
            }
            ColumnLayout {
                spacing: 0; Layout.fillWidth: true; Layout.minimumWidth: 110; Layout.preferredWidth: 110      // lo stato cede il posto ai pulsanti
                QQC2.Label { text: "Mocha Studio"; font.weight: Font.DemiBold; font.pointSize: 12; color: Theme.text }
                QQC2.Label { text: studio.status; opacity: 0.6; font.pointSize: 9; color: Theme.text; elide: Text.ElideRight; Layout.fillWidth: true }
            }

            QQC2.Label { text: "Profilo"; color: Theme.subtext }
            QQC2.ComboBox {
                id: profileBox
                Layout.preferredWidth: win.stretta ? 180 : 220
                model: studio.profiles
                currentIndex: studio.profiles.indexOf(studio.activeProfile)
                displayText: studio.activeProfile ? studio.activeProfile + (studio.dirty ? " (modificato)" : "") : "Nessun profilo"
                onActivated: i => {
                    const n = studio.profiles[i]
                    if (studio.dirty) { confirmLoad.target = n; confirmLoad.open() } else studio.loadProfile(n)
                }
            }
            QQC2.Button { icon.name: "document-save"; text: "Salva"; display: win.stretta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon; enabled: studio.dirty || !studio.activeProfile
                          onClicked: studio.activeProfile ? studio.saveProfile(studio.activeProfile) : saveAs.open()
                          QQC2.ToolTip.text: "Salva"; QQC2.ToolTip.visible: hovered && win.stretta }
            QQC2.Button { icon.name: "document-save-as"; text: "Salva come…"; display: win.stretta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon; onClicked: saveAs.open()
                          QQC2.ToolTip.text: "Salva come…"; QQC2.ToolTip.visible: hovered && win.stretta }
            QQC2.ToolButton {
                icon.name: "overflow-menu"; onClicked: profMenu.popup()
                QQC2.ToolTip.text: "Altre azioni sui profili"; QQC2.ToolTip.visible: hovered
                QQC2.Menu {
                    id: profMenu
                    QQC2.MenuItem { text: "Duplica profilo…"; icon.name: "edit-copy"; enabled: !!studio.activeProfile; onTriggered: { nameDlg.mode = "dup"; nameDlg.open() } }
                    QQC2.MenuItem { text: "Rinomina profilo…"; icon.name: "edit-rename"; enabled: !!studio.activeProfile; onTriggered: { nameDlg.mode = "ren"; nameDlg.open() } }
                    QQC2.MenuItem { text: "Elimina profilo"; icon.name: "edit-delete"; enabled: !!studio.activeProfile; onTriggered: confirmDelete.open() }
                    QQC2.MenuSeparator {}
                    QQC2.MenuItem { text: "Esporta profilo…"; icon.name: "document-export"; enabled: !!studio.activeProfile && !studio.dirty; onTriggered: exportDlg.open() }
                    QQC2.MenuItem { text: "Importa profilo…"; icon.name: "document-import"; onTriggered: importDlg.open() }
                    QQC2.MenuSeparator {}
                    QQC2.MenuItem { text: "Annulla le modifiche non salvate"; icon.name: "edit-undo"; enabled: studio.dirty; onTriggered: studio.revert([]) }
                    QQC2.MenuItem { text: "Riapplica tutto"; icon.name: "view-refresh"; onTriggered: studio.applyAll() }
                    QQC2.MenuItem { text: "Ripristina Mocha OS originale…"; icon.name: "edit-reset"; onTriggered: confirmOriginal.open() }
                }
            }
            Rectangle { width: 1; height: 30; color: win.line }
            QQC2.ToolButton { icon.name: "edit-undo"; enabled: studio.canUndo; onClicked: studio.undo()
                              QQC2.ToolTip.text: "Annulla (Ctrl+Z)"; QQC2.ToolTip.visible: hovered }
            QQC2.ToolButton { icon.name: "edit-redo"; enabled: studio.canRedo; onClicked: studio.redo()
                              QQC2.ToolTip.text: "Ripeti (Ctrl+Shift+Z)"; QQC2.ToolTip.visible: hovered }
            Rectangle { width: 1; height: 30; color: win.line }
            QQC2.Switch {
                text: "Dal vivo"
                checked: studio.liveMode
                onToggled: studio.liveMode = checked
                QQC2.ToolTip.text: "Acceso: ogni modifica va subito sul desktop (più lento).\nSpento: regoli nell'anteprima e premi Applica."
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                visible: !studio.liveMode
                icon.name: "edit-clear-history"; text: "Scarta"; display: win.stretta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                enabled: studio.pendingCount > 0 && !studio.busy
                onClicked: studio.discardDraft()
                QQC2.ToolTip.text: "Torna a com'è ora il desktop (si può annullare)"; QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                id: applyBtn
                visible: !studio.liveMode
                enabled: studio.pendingCount > 0 && !studio.busy
                text: studio.busy ? "Applico…" : studio.pendingCount > 0 ? "Applica (" + studio.pendingCount + ")" : "Applicato"
                icon.name: studio.busy ? "view-refresh" : "dialog-ok-apply"
                highlighted: studio.pendingCount > 0
                onClicked: studio.applyDraft()
                QQC2.ToolTip.text: "Manda al desktop le modifiche (Ctrl+Invio)"; QQC2.ToolTip.visible: hovered
            }
        }
    }

    // ======================= corpo =======================
    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ---- sezioni
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: win.stretta ? 238 : 250
            color: win.barra
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: win.line }
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 4
                Kirigami.SearchField {
                    id: search
                    Layout.fillWidth: true
                    placeholderText: "Cerca un'impostazione…"
                    onTextChanged: win.query = text
                }
                Item { height: 6 }
                Repeater {
                    model: studio.sections
                    delegate: ColumnLayout {
                    id: voce
                    required property string modelData
                    readonly property string gruppo: ({ "Temi": "Aspetto", "Pannelli e dock": "Scrivania", "Modalità": "Sistema" })[modelData] || ""
                    Layout.fillWidth: true; spacing: 4
                    QQC2.Label { visible: voce.gruppo !== ""; text: voce.gruppo; color: Theme.subtext; font.pointSize: 9; font.weight: Font.DemiBold
                                 Layout.leftMargin: 14; Layout.topMargin: voce.gruppo === "Aspetto" ? 0 : 6 }
                    Rectangle {
                        readonly property string modelData: voce.modelData
                        readonly property bool cur: win.query === "" && win.section === modelData
                        Layout.fillWidth: true
                        implicitHeight: 38; radius: 19
                        color: cur ? Qt.alpha(win.accent, 0.22) : secMa.containsMouse ? win.glass : "transparent"
                        border.width: cur ? 1 : 0; border.color: Qt.alpha(win.accent, 0.6)
                        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10
                            spacing: 10
                            Kirigami.Icon {
                                implicitWidth: 18; implicitHeight: 18; isMask: true
                                color: parent.parent.cur ? win.accent : Theme.text
                                source: ({ "Temi": "preferences-desktop-appearance-symbolic", "Generale": "color-picker", "Schermata di blocco": "system-lock-screen",
                                           "Pannelli e dock": "user-desktop", "Impostazioni rapide": "configure-toolbars",
                                           "Menu e Hover": "view-app-grid-symbolic", "Modalità": "speedometer", "Widget del desktop": "widget-alternatives", "Tema e finestre": "window", "Sfondi": "viewimage", "Store e avvio": "package-symbolic", "Check-up": "kt-check-data", "Sicurezza e rete": "security-high-symbolic",
                                           "Isola": "notifications", "Orologio della scrivania": "clock", "Icone": "view-list-icons" })[modelData] || "configure"
                            }
                            QQC2.Label { Layout.fillWidth: true; text: modelData; color: Theme.text; font.weight: parent.parent.cur ? Font.DemiBold : Font.Normal }
                            QQC2.Label {
                                readonly property int n: studio.changedCounts[modelData] || 0
                                visible: n > 0; text: n; color: win.accent; font.pointSize: 9
                            }
                        }
                        MouseArea { id: secMa; anchors.fill: parent; hoverEnabled: true; onClicked: { search.text = ""; win.section = modelData } }
                    }
                    }
                }
                Item { Layout.fillHeight: true }
                QQC2.Label {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap; opacity: 0.55; font.pointSize: 9; color: Theme.text
                    text: studio.liveMode ? "Dal vivo: ogni modifica va subito sul desktop. Il numero accanto alla sezione conta i valori diversi da Mocha OS." : "Guarda l'anteprima, poi premi Applica (Ctrl+Invio). Il numero conta i valori diversi da Mocha OS."
                }
            }
        }

        // ---- pagina Temi (sfondo, colore, icone e suoni insieme)
        TemiPage {
            visible: win.temiMode
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
        // ---- pagina Sfondi (tutti i monitor insieme)
        WallsPage {
            visible: win.wallsMode
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
        // ---- pagina Store e avvio
        SystemPage {
            visible: win.sysMode
            Layout.fillWidth: true
            Layout.fillHeight: true
        }

        // ---- pagina Sicurezza e rete
        SicurezzaPage {
            visible: win.sicMode
            Layout.fillWidth: true
            Layout.fillHeight: true
        }

        // ---- pagina Check-up
        CheckupPage {
            visible: win.chkMode
            Layout.fillWidth: true
            Layout.fillHeight: true
        }

        // ---- regolazioni
        QQC2.ScrollView {
            id: scroller
            visible: !win.temiMode && !win.wallsMode && !win.sysMode && !win.chkMode && !win.sicMode
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

            ColumnLayout {
                width: scroller.availableWidth
                spacing: 0

                RowLayout {
                    Layout.fillWidth: true
                    Layout.margins: 22
                    Layout.bottomMargin: 6
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: win.query !== "" ? "Risultati per «" + win.query + "»" : win.section
                        font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; color: Theme.text; elide: Text.ElideRight
                    }
                    QQC2.Button {
                        visible: win.query === ""
                        icon.name: "edit-reset"; text: "Ripristina sezione"; display: win.stretta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                        onClicked: studio.reset(win.idsOf(win.visibleParams))
                        QQC2.ToolTip.text: "Riporta questa sezione ai valori di Mocha OS"; QQC2.ToolTip.visible: hovered
                    }
                }

                Repeater {
                    // un riquadro per gruppo
                    model: {
                        const g = []
                        win.visibleParams.forEach(p => { const k = p.section + " › " + p.group; if (g.indexOf(k) < 0) g.push(k) })
                        return g
                    }
                    delegate: Rectangle {
                        id: card
                        required property string modelData
                        readonly property var items: win.visibleParams.filter(p => p.section + " › " + p.group === modelData)
                        // con la ricerca si vede tutto; altrimenti prima le regolazioni essenziali
                        readonly property var basic: win.query !== "" ? items : items.filter(p => !p.adv)
                        readonly property var adv: win.query !== "" ? [] : items.filter(p => p.adv)
                        readonly property int advChanged: adv.filter(p => JSON.stringify(win.v[p.id]) !== JSON.stringify(p["default"])).length
                        property bool open: false
                        Layout.fillWidth: true
                        Layout.leftMargin: 22; Layout.rightMargin: 22; Layout.topMargin: 10
                        implicitHeight: cardCol.implicitHeight + 24
                        radius: 20
                        color: win.glass
                        border.width: 1; border.color: win.line
                        ColumnLayout {
                            id: cardCol
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12; leftMargin: 18; rightMargin: 12 }
                            spacing: 2
                            RowLayout {
                                Layout.fillWidth: true
                                Layout.bottomMargin: 4
                                QQC2.Label {
                                    Layout.fillWidth: true
                                    text: win.query !== "" ? card.modelData : card.modelData.split(" › ")[1]
                                    color: win.accent; font.weight: Font.DemiBold; font.pointSize: 10.5
                                }
                                QQC2.ToolButton {
                                    icon.name: "edit-reset"; display: QQC2.AbstractButton.IconOnly
                                    onClicked: studio.reset(win.idsOf(card.items))
                                    QQC2.ToolTip.text: "Ripristina questo gruppo"; QQC2.ToolTip.visible: hovered
                                }
                            }
                            Repeater {
                                model: card.basic
                                delegate: ParamRow { required property var modelData; p: modelData; Layout.fillWidth: true; onPickColor: q => { colorDlg.pid = q.id; colorDlg.title = q.label; colorDlg.selectedColor = studio.vals[q.id]; colorDlg.open() } }
                            }
                            // ---- opzioni avanzate del gruppo: chiuse, si creano solo quando le apri
                            Rectangle {
                                visible: card.adv.length > 0
                                Layout.fillWidth: true; Layout.topMargin: card.basic.length ? 6 : 0
                                implicitHeight: 34; radius: 17
                                color: advMa.containsMouse ? Qt.alpha(win.accent, 0.12) : "transparent"
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 4; anchors.rightMargin: 10; spacing: 8
                                    Kirigami.Icon { implicitWidth: 16; implicitHeight: 16; isMask: true; color: win.accent
                                                    source: card.open ? "arrow-down" : "arrow-right" }
                                    QQC2.Label { Layout.fillWidth: true; color: win.accent; font.pointSize: 9.5
                                                 text: "Opzioni avanzate (" + card.adv.length + ")" + (card.advChanged ? "  ·  " + card.advChanged + " cambiate" : "") }
                                }
                                MouseArea { id: advMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: card.open = !card.open }
                            }
                            Repeater {
                                model: card.open ? card.adv : []
                                delegate: ParamRow { required property var modelData; p: modelData; Layout.fillWidth: true; opacity: 0.92; onPickColor: q => { colorDlg.pid = q.id; colorDlg.title = q.label; colorDlg.selectedColor = studio.vals[q.id]; colorDlg.open() } }
                            }
                        }
                    }
                }
                Item { height: 30 }
            }
        }

        // ---- anteprima della sezione
        Rectangle {
            id: pvCol
            visible: !win.temiMode && !win.wallsMode && !win.sysMode && !win.chkMode && !win.sicMode && sec !== "Isola"
            Layout.fillHeight: true
            Layout.preferredWidth: win.stretta ? Math.max(sec === "Orologio della scrivania" ? 340 : 290, win.width * 0.29) : Math.min(700, win.width * 0.38)
            color: win.barra
            // con la ricerca si mostra l'anteprima della sezione del primo risultato
            readonly property string sec: win.query !== "" ? (win.visibleParams.length ? win.visibleParams[0].section : "") : win.section
            Rectangle { anchors.left: parent.left; width: 1; height: parent.height; color: win.line }
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 10
                RowLayout {
                    QQC2.Label { Layout.fillWidth: true; Layout.minimumWidth: 0; elide: Text.ElideRight; text: "Anteprima"; color: Theme.text; font.weight: Font.DemiBold }
                    QQC2.Switch { id: awake; visible: pvCol.sec === "Schermata di blocco"; text: "Al risveglio" }
                    QQC2.Button { visible: pvCol.sec === "Schermata di blocco"; icon.name: "system-lock-screen"; text: "Prova blocco"; display: win.stretta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon; onClicked: studio.testLock()
                                  QQC2.ToolTip.text: "Mostra la schermata di blocco vera con la bozza (si esce con la password)"; QQC2.ToolTip.visible: hovered }
                    QQC2.TabBar {
                        id: menuTabs
                        visible: pvCol.sec === "Menu e Hover"
                        QQC2.TabButton { text: "Menu"; width: implicitWidth }
                        QQC2.TabButton { text: "Hover"; width: implicitWidth }
                    }
                    QQC2.Button {
                        visible: ["Impostazioni rapide", "Menu e Hover", "Tema e finestre"].indexOf(pvCol.sec) >= 0
                        icon.name: "media-playback-start"; text: "Riproduci"
                        onClicked: pvCol.sec === "Tema e finestre" ? winPv.play("open") : pvCol.sec === "Impostazioni rapide" ? qtPv.play() : menuPv.play()
                        QQC2.ToolTip.text: "Rivedi l'animazione di apertura"; QQC2.ToolTip.visible: hovered
                    }
                }
                LockPreview {
                    visible: pvCol.sec === "Schermata di blocco"
                    Layout.fillWidth: true
                    Layout.preferredHeight: width * 1440 / 2560
                    awake: awake.checked
                }
                ModesPreview {
                    visible: pvCol.sec === "Modalità"
                    Layout.fillWidth: true
                    v: win.v
                }
                ClockPreview {
                    visible: pvCol.sec === "Orologio della scrivania"
                    Layout.fillWidth: true
                    Layout.preferredHeight: implicitHeight
                    v: win.v
                    acc: win.accentNow
                }
                IconePreview {
                    visible: pvCol.sec === "Icone"
                    Layout.fillWidth: true
                    Layout.preferredHeight: implicitHeight
                    v: win.v
                    acc: win.accentNow
                }
                WidgetPreview {
                    visible: pvCol.sec === "Widget del desktop"
                    Layout.fillWidth: true
                    Layout.preferredHeight: implicitHeight
                    v: win.v
                    acc: win.accentNow
                }
                PalettePreview {
                    visible: pvCol.sec === "Generale"
                    Layout.fillWidth: true
                }
                DesktopPreview {
                    id: desk
                    visible: ["Pannelli e dock", "Impostazioni rapide", "Menu e Hover", "Tema e finestre"].indexOf(pvCol.sec) >= 0
                    Layout.fillWidth: true
                    Layout.preferredHeight: implicitHeight
                    dimPanels: pvCol.sec === "Tema e finestre"
                    // ingrandisce la zona del pannello a comparsa
                    aspect: pvCol.sec === "Impostazioni rapide" ? 1.3 : pvCol.sec === "Menu e Hover" ? 1.05 : 800 / 1280
                    zoom: pvCol.sec === "Impostazioni rapide" ? 1.1 : pvCol.sec === "Menu e Hover" ? (menuTabs.currentIndex === 1 ? 1.15 : 1.0) : 1
                    ax: pvCol.sec === "Impostazioni rapide" ? 1 : pvCol.sec === "Menu e Hover" ? (menuTabs.currentIndex === 1 ? 0.5 : 0) : 0.5
                    ay: pvCol.sec === "Menu e Hover" && menuTabs.currentIndex === 1 ? 0.3 : 0
                    QuickPreview {
                        id: qtPv
                        visible: pvCol.sec === "Impostazioni rapide"
                        onVisibleChanged: if (visible) play()
                        x: 1280 - width - 16
                        y: win.v["top.height"] + 20
                    }
                    MenuPreview {
                        id: menuPv
                        kind: menuTabs.currentIndex === 1 ? "spot" : "menu"
                        onKindChanged: play()
                        visible: pvCol.sec === "Menu e Hover"
                        onVisibleChanged: if (visible) play()
                        x: kind === "menu" ? 16 : (1280 - width) / 2
                        y: kind === "menu" ? win.v["top.height"] + 20 : 160
                    }
                    WindowPreview {
                        id: winPv
                        visible: pvCol.sec === "Tema e finestre"
                        onVisibleChanged: if (visible) play("open")
                    }
                }
                QQC2.Label {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap; opacity: 0.6; color: Theme.text; font.pointSize: 9
                    text: ({
                        "Schermata di blocco": "Orologio, data, secondi e aurora sono disegnati con gli stessi file della schermata di blocco vera. Campo password e avatar sono un'imitazione: per vederli dal vero usa «Prova blocco».",
                        "Generale": "L'accento mostrato è quello che otterrai: con l'origine automatica dipende dallo sfondo del momento. Un colore fisso troppo scuro viene schiarito, così le scritte si leggono.",
                        "Impostazioni rapide": "Puoi passare col mouse e cliccare sui riquadri per provare gli effetti.",
                        "Menu e Hover": "Passa col mouse sulle icone per provare gli effetti; «Riproduci» mostra l'apertura.",
                        "Tema e finestre": "I pulsanti della finestra provano gli effetti: − riduce a icona, ✕ chiude, □ riapre. Trascina la barra del titolo per provare la trasparenza durante lo spostamento.",
                        "Pannelli e dock": "Passa col mouse sulle icone del dock per provare lo zoom.",
                        "Icone": "Scegli una forma: vale per tutte le app. Nel dock le icone passano da una forma all'altra.",
                        "Widget del desktop": "Così appariranno i widget sul tuo sfondo. Uno stile scelto in «Un widget diverso dagli altri» vale solo per quel widget.",
                        "Modalità": "Le modalità si accendono dalle Impostazioni rapide. Le modifiche valgono dalla prossima volta che ne accendi una."
                    })[pvCol.sec] || ""
                }
                Item { Layout.fillHeight: true }
            }
        }
    }

    // ======================= finestre di dialogo =======================
    function verbo(b, testo, pericolo) { b.text = testo; if ("pericolo" in b) b.pericolo = pericolo }      // con i controlli di KDE «pericolo» non c'è
    QQC2.Dialog {
        id: saveAs
        title: "Salva come nuovo profilo"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Save | QQC2.Dialog.Cancel
        onOpened: { saveName.text = studio.activeProfile ? studio.activeProfile + " (mio)" : "Il mio profilo"; saveName.selectAll(); saveName.forceActiveFocus() }
        onAccepted: if (saveName.text.trim() !== "") studio.saveProfile(saveName.text.trim())
        QQC2.TextField { id: saveName; implicitWidth: 320; onAccepted: saveAs.accept() }
    }
    QQC2.Dialog {
        id: nameDlg
        property string mode: "dup"
        title: mode === "dup" ? "Duplica «" + studio.activeProfile + "»" : "Rinomina «" + studio.activeProfile + "»"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Ok | QQC2.Dialog.Cancel
        // i pulsanti dicono cosa fanno
        onAboutToShow: standardButton(QQC2.Dialog.Ok).text = mode === "dup" ? "Duplica" : "Rinomina"
        onOpened: { newName.text = mode === "dup" ? studio.activeProfile + " (copia)" : studio.activeProfile; newName.selectAll(); newName.forceActiveFocus() }
        onAccepted: {
            const n = newName.text.trim(); if (n === "") return
            if (mode === "dup") studio.duplicateProfile(studio.activeProfile, n); else studio.renameProfile(studio.activeProfile, n)
        }
        QQC2.TextField { id: newName; implicitWidth: 320; onAccepted: nameDlg.accept() }
    }
    QQC2.Dialog {
        id: confirmLoad
        property string target
        title: "Modifiche non salvate"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Yes | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        QQC2.Label { text: "Il profilo «" + studio.activeProfile + "» ha modifiche non salvate.\nCaricando «" + confirmLoad.target + "» andranno perse (puoi sempre annullare con Ctrl+Z)." }
        Component.onCompleted: win.verbo(standardButton(QQC2.Dialog.Yes), "Carica e perdi le modifiche", true)
        onAccepted: studio.loadProfile(target)
        onRejected: profileBox.currentIndex = studio.profiles.indexOf(studio.activeProfile)
    }
    QQC2.Dialog {
        id: confirmClose
        title: "Modifiche non applicate"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Apply | QQC2.Dialog.Discard | QQC2.Dialog.Cancel
        QQC2.Label { text: "Ci sono " + studio.pendingCount + " modifiche che non hai ancora applicato al desktop.\nRestano comunque salvate nella bozza e le ritrovi alla prossima apertura." }
        onApplied: { studio.applyDraft(); waitApply.start(); close() }
        onDiscarded: { win.closeOk = true; close(); win.close() }
        Component.onCompleted: {
            standardButton(QQC2.Dialog.Apply).text = "Applica ed esci"
            standardButton(QQC2.Dialog.Discard).text = "Esci senza applicare"
        }
    }
    Timer {  // chiude la finestra quando l'applicazione è finita
        id: waitApply
        interval: 200; repeat: true
        onTriggered: if (!studio.busy) { stop(); win.closeOk = true; win.close() }
    }
    QQC2.Dialog {
        id: confirmTema
        title: "Il tema «" + (temi.bozza.nome || "senza nome") + "» non è salvato"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Discard | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        QQC2.Label { text: "Se esci adesso, le scelte fatte vanno perse." }
        onDiscarded: { close(); temi.chiudi(); win.close() }
        Component.onCompleted: {
            standardButton(QQC2.Dialog.Discard).text = "Esci senza salvare"
            standardButton(QQC2.Dialog.Cancel).text = "Torna al tema"
        }
    }
    QQC2.Dialog {
        id: confirmDelete
        title: "Eliminare il profilo?"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Yes | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        Component.onCompleted: win.verbo(standardButton(QQC2.Dialog.Yes), "Elimina", true)
        QQC2.Label { text: "Il profilo «" + studio.activeProfile + "» verrà eliminato. L'aspetto attuale non cambia." }
        onAccepted: studio.deleteProfile(studio.activeProfile)
    }
    QQC2.Dialog {
        id: confirmOriginal
        title: "Ripristinare Mocha OS originale?"
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Yes | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        Component.onCompleted: win.verbo(standardButton(QQC2.Dialog.Yes), "Ripristina", true)
        QQC2.Label { text: "Tutti i valori tornano a quelli di partenza e i file di tema, colori ed effetti\nvengono rimessi com'erano al primo avvio dello Studio. I profili salvati restano." }
        onAccepted: studio.restoreOriginal()
    }
    ColorDialog {
        id: colorDlg
        property string pid
        options: ColorDialog.ShowAlphaChannel
        onAccepted: {
            const c = selectedColor
            const h = x => ("0" + Math.round(x * 255).toString(16)).slice(-2)
            studio.set(pid, c.a >= 0.999 ? "#" + h(c.r) + h(c.g) + h(c.b) : "#" + h(c.a) + h(c.r) + h(c.g) + h(c.b))
            studio.release()
        }
    }
    FileDialog {
        id: exportDlg
        title: "Esporta profilo"
        fileMode: FileDialog.SaveFile
        nameFilters: ["Profili Mocha OS (*.json)"]
        currentFile: studio.homeUrl + "/" + studio.activeProfile + ".json"
        onAccepted: studio.exportProfile(studio.activeProfile, selectedFile.toString())
    }
    FileDialog {
        id: importDlg
        title: "Importa profilo"
        fileMode: FileDialog.OpenFile
        nameFilters: ["Profili Mocha OS (*.json)"]
        onAccepted: studio.importProfile(selectedFile.toString())
    }
}
