import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha as Comune
import "."
import "Lingua.js" as Lingua

QQC2.ApplicationWindow {
    id: win
    visible: true
    width: 1280; height: 860
    minimumWidth: 800; minimumHeight: Screen.height > 0 ? Math.min(600, Screen.height - 60) : 600
    title: "Mocha Store"
    readonly property bool cornice: true
    color: "transparent"
    flags: Qt.Window | Qt.FramelessWindowHint

    readonly property color accent: store.accent
    Binding { target: Comune.Theme; property: "accent"; value: win.accent }        // lo usano i controlli di MochaStile
    property string page: store.startPage
    property string query: ""
    property string exploreCat: "games"
    property string openApp: ""
    Component.onCompleted: { if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 60) }; if (store.startQuery) { cn.query = store.startQuery; query = store.startQuery }; if (store.startApp) openApp = store.startApp }

    readonly property var pages: [
        { key: "home", label: Lingua.t("Home"), icon: "go-home-symbolic", sotto: store.loading ? Lingua.t("Carico i cataloghi…") : Lingua.t("%1 app disponibili", store.appCount) },
        { key: "explore", label: Lingua.t("Esplora"), icon: "view-app-grid-symbolic", sotto: Lingua.t("Le app di tutte le sorgenti attive, per categoria") },
        { key: "personalize", label: Lingua.t("Personalizza"), icon: "draw-brush-symbolic", sotto: Lingua.t("Widget, temi, icone e cursori dal KDE Store, creati dalla comunità") },
        { key: "installed", label: Lingua.t("Installate"), icon: "checkmark-symbolic", sotto: Lingua.t("%1 app da Fedora, Flathub e dalle altre sorgenti", store.installed.length) },
        { key: "updates", label: Lingua.t("Aggiornamenti"), icon: "update-none-symbolic", sotto: store.updatesLoading ? Lingua.t("Controllo, intanto puoi usare lo Store") : store.snapshotsReady ? Lingua.t("Prima salvo una copia: se qualcosa va storto, torni indietro da «Ripristina»") : Lingua.t("Su questo PC non posso salvare una copia del sistema prima di aggiornare") },
        { key: "sources", label: Lingua.t("Sorgenti"), icon: "folder-cloud-symbolic", sotto: Lingua.t("Da dove può arrivare il software") }
    ]
    readonly property var pagina: pages.find(p => p.key === page) || pages[0]
    readonly property int trovate: ricerca.results.length
    onPageChanged: openApp = ""
    function vai(p) { cn.query = ""; query = ""; openApp = ""; page = p }

    Shortcut { sequences: ["Escape"]; onActivated: if (win.openApp) win.openApp = ""; else if (cn.query) cn.query = "" }
    Timer { id: aspetta; interval: 280; onTriggered: { win.query = cn.query.trim(); if (win.query) win.openApp = "" } }

    Comune.Cornice {
        id: cn
        anchors.fill: parent
        nome: "Mocha Store"; cerca: Lingua.t("Cerca un'app")
        voci: win.pages.map(p => ({ id: p.key, title: p.label, sym: p.icon, conto: p.key === "updates" ? store.updates.length : 0 }))
        scelta: win.query === "" && win.openApp === "" ? win.page : ""
        fondo: ({ id: "operazioni", title: Lingua.t("Operazioni"), sym: "view-process-system-symbolic", conto: store.activeJobs })
        onQueryChanged: aspetta.restart()
        onInvio: { aspetta.stop(); win.query = cn.query.trim(); if (win.query) win.openApp = "" }
        onVai: id => { if (id === "operazioni") jobs.open(); else win.vai(id) }
        onCasa: win.vai("home")

        Comune.Testata {
            id: testa
            anchors { left: parent.left; right: parent.right; top: parent.top }
            height: 52
            ritorno: win.openApp !== "" ? win.query !== "" ? Lingua.t("Risultati") : win.pagina.label : ""
            onIndietro: win.openApp = ""
            segno: win.openApp !== "" ? "" : win.query !== "" ? "search-symbolic" : win.pagina.icon
            titolo: win.openApp !== "" ? scheda.info.name || Lingua.t("App") : win.query !== "" ? Lingua.t("Risultati") : win.pagina.label
            sotto: win.openApp !== "" ? scheda.info.developer || "" : win.query !== "" ? (store.loading ? Lingua.t("Per «%1»", win.query) : (win.trovate >= 200 ? Lingua.t("Per «%1», i primi 200", win.query) : Lingua.t("Per «%1», %2 app", win.query, win.trovate))) : win.pagina.sotto
            onChiudi: win.close()
        }
        // le pagine hanno già i loro 28 px ai lati: qui se ne tolgono altrettanti, così si allineano alla testata
        Item {
        clip: true                                  // niente esce dagli angoli tondi della finestra
        anchors { left: parent.left; right: parent.right; leftMargin: -24; rightMargin: -16; top: testa.bottom; topMargin: 16; bottom: parent.bottom; bottomMargin: -14 }
        ColumnLayout {
            anchors { fill: parent; leftMargin: -4; rightMargin: -12 }
            spacing: 12
            Rectangle {
                Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
                implicitHeight: 52; radius: 16
                visible: store.banner !== ""
                color: Qt.alpha(Theme.yellow, 0.12)
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 8
                    Kirigami.Icon { implicitWidth: 18; implicitHeight: 18; source: "dialog-warning"; color: Theme.yellow }
                    QQC2.Label { text: store.banner; color: Theme.text; elide: Text.ElideRight; Layout.fillWidth: true }
                    GlassButton { text: Lingua.t("Operazioni"); onClicked: jobs.open() }
                    GlassButton { text: Lingua.t("Chiudi"); onClicked: store.dismissBanner() }
                }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                StackLayout {
                    visible: win.openApp === ""       // la scheda dell'app è trasparente: sotto non deve vedersi la pagina
                    anchors.fill: parent
                    currentIndex: win.query !== "" ? 6 : win.pages.findIndex(p => p.key === win.page)
                    HomePage {}
                    ExplorePage {}
                    PersonalizePage {}
                    InstalledPage {}
                    UpdatesPage {}
                    SourcesPage {}
                    SearchPage { id: ricerca }
                }
                AppPage {
                    id: scheda
                    anchors.fill: parent
                    visible: win.openApp !== ""
                    appKey: win.openApp
                    opacity: visible ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                }
            }
        }
        }
    }

    JobsDrawer { id: jobs }
}
