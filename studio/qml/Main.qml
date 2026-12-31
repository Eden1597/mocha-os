import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Dialogs
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

QQC2.ApplicationWindow {
    id: win
    // valori letti una volta sola: ogni lettura di studio.values converte ~500 voci da Python a QML
    readonly property var v: JSON.parse(studio.valuesJson)
    readonly property var allParams: JSON.parse(studio.paramsJson)
    readonly property string accentNow: studio.accentColor
    readonly property string lockWall: studio.lockWallpaper
    visible: true
    width: 1320; height: 880
    minimumWidth: 860; minimumHeight: Screen.height > 0 ? Math.min(600, Screen.height - 60) : 600
    title: "Mocha Studio" + (studio.activeProfile ? " — " + studio.activeProfile + (studio.dirty ? " •" : "") : "")
    readonly property bool cornice: true
    readonly property bool stretta: width < 1160        // nel piede restano le icone
    color: "transparent"
    flags: Qt.Window | Qt.FramelessWindowHint
    Component.onCompleted: if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 60) }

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
            ? (p.label + " " + p.group + " " + Lingua.t(p.section) + " " + p.id).toLowerCase().indexOf(q) >= 0
            : p.section === section)
    }
    function idsOf(list) { return list.map(p => p.id) }

    Shortcut { sequences: [StandardKey.Undo]; onActivated: studio.undo() }
    Shortcut { sequences: [StandardKey.Redo]; onActivated: studio.redo() }
    Shortcut { sequences: [StandardKey.Save]; enabled: temi.bozza.nome === undefined; onActivated: studio.activeProfile ? studio.saveProfile(studio.activeProfile) : saveAs.open() }
    Shortcut { sequences: ["Ctrl+Return", "Ctrl+Enter"]; onActivated: if (studio.pendingCount > 0) studio.applyDraft() }
    Shortcut { sequences: ["Escape"]; enabled: cn.query !== ""; onActivated: cn.query = "" }

    // ======================= la finestra =======================
    readonly property var segni: ({ "Temi": "preferences-desktop-appearance-symbolic", "Sfondi": "viewimage-symbolic", "Generale": "color-picker-symbolic", "Schermata di blocco": "system-lock-screen-symbolic",
        "Pannelli e dock": "user-desktop-symbolic", "Impostazioni rapide": "configure-toolbars-symbolic", "Menu e Hover": "view-app-grid-symbolic", "Modalità": "speedometer-symbolic",
        "Widget del desktop": "widget-alternatives-symbolic", "Tema e finestre": "window-symbolic", "Isola": "notifications-symbolic", "Orologio della scrivania": "chronometer-symbolic", "Icone": "view-list-icons-symbolic",
        "Store e avvio": "update-none-symbolic", "Sicurezza e rete": "security-high-symbolic", "Check-up": "checkmark-symbolic" })
    readonly property var gruppi: ({ "Temi": "Aspetto", "Pannelli e dock": "Scrivania", "Modalità": "Sistema" })
    readonly property bool regolazioni: !temiMode && !wallsMode && !sysMode && !chkMode && !sicMode
    readonly property bool inTesta: anteprima.visible        // Applica e Scarta stanno sull'anteprima quando c'è, altrimenti nel piede

    Cornice {
        id: cn
        anchors.fill: parent
        nome: "Mocha Studio"; cerca: Lingua.t("Cerca una regolazione")
        voci: studio.sections.map(s => ({ id: s, title: s === "Orologio della scrivania" ? Lingua.t("Orologio") : Lingua.t(s), sym: win.segni[s] || "configure-symbolic", gruppo: Lingua.t(win.gruppi[s] || ""), conto: studio.changedCounts[s] || 0 }))
        scelta: win.query === "" ? win.section : ""
        onQueryChanged: win.query = query
        onVai: id => { query = ""; win.section = id }
        onCasa: { query = ""; win.section = studio.sections[0] }

    Testata {
        id: testa
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: 52
        segno: win.query !== "" ? "search-symbolic" : win.segni[win.section] || "configure-symbolic"
        titolo: win.query !== "" ? (win.visibleParams.length ? Lingua.t("Risultati") : Lingua.t("Nessun risultato")) : Lingua.t(win.section)
        sotto: win.query !== "" ? Lingua.t("Per «%1»", win.query) : win.regolazioni ? studio.status
             : ({ "Temi": Lingua.t("Sfondo, colore, forma delle icone e suoni, tutti insieme"), "Sfondi": Lingua.t("Uno per tutti gli schermi, o uno per ciascuno"), "Store e avvio": Lingua.t("Aggiornamenti, copie del sistema e aspetto dell'avvio"),
                  "Sicurezza e rete": Lingua.t("Ogni cambio chiede la password, poi per qualche minuto non la richiede"), "Check-up": Lingua.t("Disco, aggiornamenti, servizi, firewall e Mocha OS") })[win.section] || ""
        onChiudi: win.close()
        QQC2.ToolButton { icon.name: "edit-undo"; enabled: studio.canUndo; onClicked: studio.undo()
                          Accessible.name: Lingua.t("Annulla"); QQC2.ToolTip.text: Lingua.t("Annulla (Ctrl+Z)"); QQC2.ToolTip.visible: hovered }
        QQC2.ToolButton { icon.name: "edit-redo"; enabled: studio.canRedo; onClicked: studio.redo()
                          Accessible.name: Lingua.t("Ripeti"); QQC2.ToolTip.text: Lingua.t("Ripeti (Ctrl+Shift+Z)"); QQC2.ToolTip.visible: hovered }
    }

    // ---- l'anteprima, nel posto del protagonista
    Rectangle {
        id: anteprima
        // con la ricerca si mostra l'anteprima della sezione del primo risultato
        readonly property string sec: win.query !== "" ? (win.visibleParams.length ? win.visibleParams[0].section : "") : win.section
        visible: win.regolazioni && sec !== "" && sec !== "Isola"
        anchors { left: parent.left; right: parent.right; top: testa.bottom; topMargin: 16 }
        height: visible ? Math.max(210, Math.min(cn.height * 0.42, Math.max(diLato.implicitHeight, quadro.alta + 16) + 32)) : 0
        radius: 20; color: Theme.accent
        ColumnLayout {
            id: diLato
            anchors { left: parent.left; leftMargin: 22; top: parent.top; topMargin: 20; bottom: parent.bottom; bottomMargin: 20 }
            width: Math.max(230, parent.width * 0.34); spacing: 8
            Txt { Layout.fillWidth: true; text: Lingua.t("Anteprima"); size: 13; color: Theme.alpha(Theme.crust, 0.82) }
            Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 2; size: 28; display: true; font.weight: Font.Bold; color: Theme.crust
                  text: studio.busy ? Lingua.t("Applico…") : studio.liveMode ? Lingua.t("Dal vivo") : studio.pendingCount === 0 ? Lingua.t("Tutto applicato") : studio.pendingCount === 1 ? Lingua.t("1 modifica da applicare") : Lingua.t("%1 modifiche da applicare", studio.pendingCount) }
            Txt { Layout.fillWidth: true; Layout.fillHeight: true; verticalAlignment: Text.AlignTop; wrapMode: Text.WordWrap; size: 13; color: Theme.alpha(Theme.crust, 0.86)
                  text: aiuti[anteprima.sec] || ""
                  readonly property var aiuti: ({
                      "Schermata di blocco": Lingua.t("Orologio, data, secondi e aurora sono disegnati con gli stessi file della schermata di blocco vera. Campo password e avatar sono un'imitazione: per vederli dal vero usa «Prova blocco»: si esce con la tua password."),
                      "Generale": Lingua.t("Il numero accanto a ogni sezione conta i valori diversi da Mocha OS. L'accento mostrato è quello che otterrai: con l'origine automatica dipende dallo sfondo del momento. Un colore fisso troppo scuro viene schiarito, così le scritte si leggono."),
                      "Impostazioni rapide": Lingua.t("Puoi passare col mouse e cliccare sui riquadri per provare gli effetti."),
                      "Menu e Hover": Lingua.t("Passa col mouse sulle icone per provare gli effetti; «Riproduci» mostra l'apertura."),
                      "Tema e finestre": Lingua.t("I pulsanti della finestra provano gli effetti: − riduce a icona, ✕ chiude, □ riapre. Trascina la barra del titolo per provare la trasparenza durante lo spostamento."),
                      "Pannelli e dock": Lingua.t("Passa col mouse sulle icone del dock per provare lo zoom."),
                      "Icone": Lingua.t("Scegli una forma: vale per tutte le app. Nel dock le icone passano da una forma all'altra."),
                      "Widget del desktop": Lingua.t("Così appariranno i widget sul tuo sfondo. Uno stile scelto in «Un widget diverso dagli altri» vale solo per quel widget."),
                      "Modalità": Lingua.t("Le modalità si accendono dalle Impostazioni rapide. Le modifiche valgono dalla prossima volta che ne accendi una.")
                  }) }
            Flow {
                Layout.fillWidth: true; spacing: 8
                Btn { visible: !studio.liveMode && studio.pendingCount > 0; inverso: true; primary: true; text: Lingua.t("Applica"); enabled: !studio.busy; opacity: enabled ? 1 : 0.45; onClicked: studio.applyDraft() }
                Btn { visible: !studio.liveMode && studio.pendingCount > 0; inverso: true; text: Lingua.t("Scarta"); enabled: !studio.busy; opacity: enabled ? 1 : 0.45; onClicked: studio.discardDraft() }
                Btn { visible: ["Impostazioni rapide", "Menu e Hover", "Tema e finestre"].includes(anteprima.sec); inverso: true; text: Lingua.t("Riproduci")
                      onClicked: anteprima.sec === "Tema e finestre" ? winPv.play("open") : anteprima.sec === "Impostazioni rapide" ? qtPv.play() : menuPv.play() }
                Btn { visible: anteprima.sec === "Menu e Hover"; inverso: true; text: menuTabs.currentIndex === 1 ? Lingua.t("Guarda il menu") : Lingua.t("Guarda Hover"); onClicked: menuTabs.currentIndex = 1 - menuTabs.currentIndex }
                Btn { visible: anteprima.sec === "Schermata di blocco"; inverso: true; text: awake.checked ? Lingua.t("Guarda a riposo") : Lingua.t("Guarda al risveglio"); onClicked: awake.checked = !awake.checked }
                Btn { visible: anteprima.sec === "Schermata di blocco"; inverso: true; text: Lingua.t("Prova blocco"); onClicked: studio.testLock() }
            }
        }
        QtObject { id: menuTabs; property int currentIndex: 0 }
        QtObject { id: awake; property bool checked: false }
        Rectangle {
            id: quadro
            readonly property alias alta: pvCol.implicitHeight
            anchors { left: diLato.right; leftMargin: 22; right: parent.right; rightMargin: 16; top: parent.top; topMargin: 16; bottom: parent.bottom; bottomMargin: 16 }
            radius: 12; color: Theme.crust; clip: true
            Flickable {
                anchors.fill: parent; anchors.margins: 8; contentHeight: pvCol.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds; interactive: contentHeight > height
                ColumnLayout {
                    id: pvCol
                    readonly property string sec: anteprima.sec
                    y: Math.max(0, (quadro.height - 16 - implicitHeight) / 2)
                    // le anteprime sono larghe quanto il riquadro, ma mai tanto da non starci in altezza
                    width: Math.min(quadro.width - 16, sec === "Schermata di blocco" ? (cn.height * 0.42 - 48) * 16 / 9 : sec === "Pannelli e dock" || sec === "Tema e finestre" ? (cn.height * 0.42 - 48) * 1.6 : sec === "Impostazioni rapide" ? (cn.height * 0.42 - 48) / 1.3 * 1 : 640); x: (quadro.width - 16 - width) / 2
                    spacing: 0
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
                    id: orologioSu; parte: "vetrina"
                    visible: pvCol.sec === "Orologio della scrivania"
                    Layout.fillWidth: true
                    Layout.preferredHeight: implicitHeight
                    v: win.v
                    acc: win.accentNow
                }
                IconePreview {
                    parte: "vetrina"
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
                }
            }
        }
    }

    // ---- il corpo: le pagine hanno già i loro 22 px ai lati
    ColumnLayout {
        anchors { left: parent.left; right: parent.right; leftMargin: -22; rightMargin: -22; top: anteprima.visible ? anteprima.bottom : testa.bottom; topMargin: anteprima.visible ? 12 : 16; bottom: piede.top; bottomMargin: piede.visible ? 12 : -18 }
        spacing: 0
        TemiPage { visible: win.temiMode; Layout.fillWidth: true; Layout.fillHeight: true }
        WallsPage { visible: win.wallsMode; Layout.fillWidth: true; Layout.fillHeight: true }
        SystemPage { visible: win.sysMode; Layout.fillWidth: true; Layout.fillHeight: true }
        SicurezzaPage { visible: win.sicMode; Layout.fillWidth: true; Layout.fillHeight: true }
        CheckupPage { visible: win.chkMode; Layout.fillWidth: true; Layout.fillHeight: true }
        // ---- regolazioni
        QQC2.ScrollView {
            id: scroller
            visible: !win.temiMode && !win.wallsMode && !win.sysMode && !win.chkMode && !win.sicMode
            Layout.fillWidth: true; Layout.fillHeight: true
            contentWidth: availableWidth; rightPadding: 0
            QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

            ColumnLayout {
                width: scroller.availableWidth
                spacing: 0

                // ---- i modelli e le forme si scelgono qui sotto, con lo spazio che serve
                ClockPreview {
                    visible: win.query === "" && win.section === "Orologio della scrivania"; parte: "scelte"
                    Layout.fillWidth: true; Layout.leftMargin: 22; Layout.rightMargin: 22; Layout.bottomMargin: 12
                    v: win.v; acc: win.accentNow; onProvato: orologioSu.prova()
                }
                IconePreview {
                    visible: win.query === "" && win.section === "Icone"; parte: "scelte"
                    Layout.fillWidth: true; Layout.leftMargin: 22; Layout.rightMargin: 22; Layout.bottomMargin: 12
                    v: win.v; acc: win.accentNow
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
                        Layout.leftMargin: 22; Layout.rightMargin: 22; Layout.bottomMargin: 10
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
                                    text: win.query !== "" ? Lingua.t(card.modelData.split(" › ")[0]) + " › " + card.modelData.split(" › ")[1] : card.modelData.split(" › ")[1]
                                    color: win.accent; font.weight: Font.DemiBold; font.pointSize: 10.5
                                }
                                QQC2.ToolButton {
                                    icon.name: "edit-reset"; display: QQC2.AbstractButton.IconOnly
                                    onClicked: studio.reset(win.idsOf(card.items))
                                    QQC2.ToolTip.text: Lingua.t("Ripristina questo gruppo"); QQC2.ToolTip.visible: hovered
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
                                                 text: (card.advChanged ? Lingua.t("Opzioni avanzate (%1)  ·  %2 cambiate", card.adv.length, card.advChanged) : Lingua.t("Opzioni avanzate (%1)", card.adv.length)) }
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

    }

    // ---- il piede: a sinistra il profilo, a destra cosa si può fare
    RowLayout {
        id: piede
        // quanto spazio chiedono i pulsanti di destra, che cambiano con la lingua: prima si stringe la sinistra, poi si toglie «Rimetti la sezione». «Applica» si vede sempre
        readonly property bool sospese: !win.inTesta && !studio.liveMode && studio.pendingCount > 0
        readonly property real fissi: dalVivo.implicitWidth + (sospese ? scarta.implicitWidth + applica.implicitWidth + 16 : 0)
        readonly property bool rimettibile: win.regolazioni && win.query === ""
        readonly property bool strette: win.stretta || fissi + (rimettibile ? rimetti.implicitWidth + 8 : 0) + 620 > width
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: -6 }
        visible: win.regolazioni || win.temiMode || studio.pendingCount > 0      // le altre pagine hanno i loro pulsanti
        height: visible ? 40 : 0
        spacing: 8
            QQC2.Label { visible: !piede.strette; text: Lingua.t("Profilo"); color: Theme.subtext }
            QQC2.ComboBox {
                id: profileBox
                Layout.fillWidth: true; Layout.minimumWidth: 110; Layout.preferredWidth: piede.strette ? 180 : 220; Layout.maximumWidth: Layout.preferredWidth
                model: studio.profiles
                currentIndex: studio.profiles.indexOf(studio.activeProfile)
                displayText: studio.activeProfile ? studio.activeProfile + (studio.dirty ? Lingua.t(" (modificato)") : "") : Lingua.t("Nessun profilo")
                onActivated: i => {
                    const n = studio.profiles[i]
                    if (studio.dirty) { confirmLoad.target = n; confirmLoad.open() } else studio.loadProfile(n)
                }
            }
            QQC2.Button { icon.name: "document-save"; text: Lingua.t("Salva"); display: piede.strette ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon; Layout.preferredWidth: piede.strette ? 40 : implicitWidth; enabled: studio.dirty || !studio.activeProfile
                          onClicked: studio.activeProfile ? studio.saveProfile(studio.activeProfile) : saveAs.open()
                          QQC2.ToolTip.text: Lingua.t("Salva"); QQC2.ToolTip.visible: hovered && piede.strette }
            QQC2.Button { icon.name: "document-save-as"; text: Lingua.t("Salva come…"); display: piede.strette ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon; Layout.preferredWidth: piede.strette ? 40 : implicitWidth; onClicked: saveAs.open()
                          QQC2.ToolTip.text: Lingua.t("Salva come…"); QQC2.ToolTip.visible: hovered && piede.strette }
            QQC2.ToolButton {
                icon.name: "overflow-menu"; onClicked: profMenu.popup()
                QQC2.ToolTip.text: Lingua.t("Altre azioni sui profili"); QQC2.ToolTip.visible: hovered
                QQC2.Menu {
                    id: profMenu
                    QQC2.MenuItem { text: Lingua.t("Duplica profilo…"); icon.name: "edit-copy"; enabled: !!studio.activeProfile; onTriggered: { nameDlg.mode = "dup"; nameDlg.open() } }
                    QQC2.MenuItem { text: Lingua.t("Rinomina profilo…"); icon.name: "edit-rename"; enabled: !!studio.activeProfile; onTriggered: { nameDlg.mode = "ren"; nameDlg.open() } }
                    QQC2.MenuItem { text: Lingua.t("Elimina profilo"); icon.name: "edit-delete"; enabled: !!studio.activeProfile; onTriggered: confirmDelete.open() }
                    QQC2.MenuSeparator {}
                    QQC2.MenuItem { text: Lingua.t("Esporta profilo…"); icon.name: "document-export"; enabled: !!studio.activeProfile && !studio.dirty; onTriggered: exportDlg.open() }
                    QQC2.MenuItem { text: Lingua.t("Importa profilo…"); icon.name: "document-import"; onTriggered: importDlg.open() }
                    QQC2.MenuSeparator {}
                    QQC2.MenuItem { text: Lingua.t("Annulla le modifiche non salvate"); icon.name: "edit-undo"; enabled: studio.dirty; onTriggered: studio.revert([]) }
                    QQC2.MenuItem { text: Lingua.t("Rimetti la sezione"); icon.name: "edit-reset"; enabled: piede.rimettibile; onTriggered: studio.reset(win.idsOf(win.visibleParams)) }
                    QQC2.MenuItem { text: Lingua.t("Riapplica tutto"); icon.name: "view-refresh"; onTriggered: studio.applyAll() }
                    QQC2.MenuItem { text: Lingua.t("Ripristina Mocha OS originale…"); icon.name: "edit-reset"; onTriggered: confirmOriginal.open() }
                }
            }
            Item { Layout.fillWidth: true }
            QQC2.Switch {
                id: dalVivo
                text: Lingua.t("Dal vivo")
                checked: studio.liveMode
                onToggled: studio.liveMode = checked
                QQC2.ToolTip.text: Lingua.t("Acceso: ogni modifica va subito sul desktop (più lento).\nSpento: regoli nell'anteprima e premi Applica.")
                QQC2.ToolTip.visible: hovered
            }
            Btn { id: rimetti; visible: piede.rimettibile && piede.fissi + implicitWidth + 8 + 330 <= piede.width; text: Lingua.t("Rimetti la sezione"); onClicked: studio.reset(win.idsOf(win.visibleParams)) }
            Btn { id: scarta; visible: piede.sospese; text: Lingua.t("Scarta"); enabled: !studio.busy; opacity: enabled ? 1 : 0.45; onClicked: studio.discardDraft() }
            Btn { id: applica; visible: piede.sospese; primary: !win.wallsMode; text: studio.busy ? Lingua.t("Applico…") : Lingua.t("Applica (%1)", studio.pendingCount); enabled: !studio.busy; opacity: enabled ? 1 : 0.45; onClicked: studio.applyDraft() }
    }
    }

    // ======================= finestre di dialogo =======================
    function verbo(b, testo, pericolo) { b.text = testo; if ("pericolo" in b) b.pericolo = pericolo }      // con i controlli di KDE «pericolo» non c'è
    QQC2.Dialog {
        id: saveAs
        title: Lingua.t("Salva come nuovo profilo")
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Save | QQC2.Dialog.Cancel
        onOpened: { saveName.text = studio.activeProfile ? Lingua.t("%1 (mio)", studio.activeProfile) : Lingua.t("Il mio profilo"); saveName.selectAll(); saveName.forceActiveFocus() }
        onAccepted: if (saveName.text.trim() !== "") studio.saveProfile(saveName.text.trim())
        QQC2.TextField { id: saveName; implicitWidth: 320; onAccepted: saveAs.accept() }
    }
    QQC2.Dialog {
        id: nameDlg
        property string mode: "dup"
        title: mode === "dup" ? Lingua.t("Duplica «%1»", studio.activeProfile) : Lingua.t("Rinomina «%1»", studio.activeProfile)
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Ok | QQC2.Dialog.Cancel
        // i pulsanti dicono cosa fanno
        onAboutToShow: standardButton(QQC2.Dialog.Ok).text = mode === "dup" ? Lingua.t("Duplica") : Lingua.t("Rinomina")
        onOpened: { newName.text = mode === "dup" ? Lingua.t("%1 (copia)", studio.activeProfile) : studio.activeProfile; newName.selectAll(); newName.forceActiveFocus() }
        onAccepted: {
            const n = newName.text.trim(); if (n === "") return
            if (mode === "dup") studio.duplicateProfile(studio.activeProfile, n); else studio.renameProfile(studio.activeProfile, n)
        }
        QQC2.TextField { id: newName; implicitWidth: 320; onAccepted: nameDlg.accept() }
    }
    QQC2.Dialog {
        id: confirmLoad
        property string target
        title: Lingua.t("Modifiche non salvate")
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Yes | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        QQC2.Label { text: Lingua.t("Il profilo «%1» ha modifiche non salvate.\nCaricando «%2» andranno perse (puoi sempre annullare con Ctrl+Z).", studio.activeProfile, confirmLoad.target) }
        Component.onCompleted: win.verbo(standardButton(QQC2.Dialog.Yes), Lingua.t("Carica e perdi le modifiche"), true)
        onAccepted: studio.loadProfile(target)
        onRejected: profileBox.currentIndex = studio.profiles.indexOf(studio.activeProfile)
    }
    QQC2.Dialog {
        id: confirmClose
        title: Lingua.t("Modifiche non applicate")
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Apply | QQC2.Dialog.Discard | QQC2.Dialog.Cancel
        QQC2.Label { text: Lingua.t("Ci sono %1 modifiche che non hai ancora applicato al desktop.\nRestano comunque salvate nella bozza e le ritrovi alla prossima apertura.", studio.pendingCount) }
        onApplied: { studio.applyDraft(); waitApply.start(); close() }
        onDiscarded: { win.closeOk = true; close(); win.close() }
        Component.onCompleted: {
            standardButton(QQC2.Dialog.Apply).text = Lingua.t("Applica ed esci")
            standardButton(QQC2.Dialog.Discard).text = Lingua.t("Esci senza applicare")
        }
    }
    Timer {  // chiude la finestra quando l'applicazione è finita
        id: waitApply
        interval: 200; repeat: true
        onTriggered: if (!studio.busy) { stop(); win.closeOk = true; win.close() }
    }
    QQC2.Dialog {
        id: confirmTema
        title: Lingua.t("Il tema «%1» non è salvato", temi.bozza.nome || Lingua.t("senza nome"))
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Discard | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        QQC2.Label { text: Lingua.t("Se esci adesso, le scelte fatte vanno perse.") }
        onDiscarded: { close(); temi.chiudi(); win.close() }
        Component.onCompleted: {
            standardButton(QQC2.Dialog.Discard).text = Lingua.t("Esci senza salvare")
            standardButton(QQC2.Dialog.Cancel).text = Lingua.t("Torna al tema")
        }
    }
    QQC2.Dialog {
        id: confirmDelete
        title: Lingua.t("Eliminare il profilo?")
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Yes | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        Component.onCompleted: win.verbo(standardButton(QQC2.Dialog.Yes), Lingua.t("Elimina"), true)
        QQC2.Label { text: Lingua.t("Il profilo «%1» verrà eliminato. L'aspetto attuale non cambia.", studio.activeProfile) }
        onAccepted: studio.deleteProfile(studio.activeProfile)
    }
    QQC2.Dialog {
        id: confirmOriginal
        title: Lingua.t("Ripristinare Mocha OS originale?")
        anchors.centerIn: parent; modal: true
        standardButtons: QQC2.Dialog.Yes | QQC2.Dialog.Cancel
        onOpened: standardButton(QQC2.Dialog.Cancel).forceActiveFocus(Qt.TabFocusReason)
        Component.onCompleted: win.verbo(standardButton(QQC2.Dialog.Yes), Lingua.t("Ripristina"), true)
        QQC2.Label { text: Lingua.t("Tutti i valori tornano a quelli di partenza e i file di tema, colori ed effetti\nvengono rimessi com'erano al primo avvio dello Studio. I profili salvati restano.") }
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
        title: Lingua.t("Esporta profilo")
        fileMode: FileDialog.SaveFile
        nameFilters: [Lingua.t("Profili Mocha OS (*.json)")]
        currentFile: studio.homeUrl + "/" + studio.activeProfile + ".json"
        onAccepted: studio.exportProfile(studio.activeProfile, selectedFile.toString())
    }
    FileDialog {
        id: importDlg
        title: Lingua.t("Importa profilo")
        fileMode: FileDialog.OpenFile
        nameFilters: [Lingua.t("Profili Mocha OS (*.json)")]
        onAccepted: studio.importProfile(selectedFile.toString())
    }
}
