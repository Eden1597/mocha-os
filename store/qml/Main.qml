import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha as Comune
import "."

QQC2.ApplicationWindow {
    id: win
    visible: true
    width: 1400; height: 900
    minimumWidth: 1000; minimumHeight: Screen.height > 0 ? Math.min(640, Screen.height - 130) : 640      // 130: barra in alto, dock e barra del titolo
    title: "Mocha Store"
    readonly property bool sfocata: vetri.attivo
    color: sfocata ? Qt.alpha(Theme.base, 0.76) : Theme.base
    readonly property color barra: sfocata ? Qt.rgba(0, 0, 0, 0.16) : Theme.mantle      // barre in alto e di lato

    readonly property color accent: store.accent
    Binding { target: Comune.Theme; property: "accent"; value: win.accent }        // lo usano i controlli di MochaStile
    property string page: store.startPage
    property string query: store.startQuery
    property string exploreCat: "games"
    property string openApp: ""
    Component.onCompleted: { if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 130) }; if (sfocata) vetri.intera(win); if (store.startApp) openApp = store.startApp }

    readonly property var pages: [
        { key: "home", label: "Home", icon: "go-home" },
        { key: "explore", label: "Esplora", icon: "view-list-icons" },
        { key: "personalize", label: "Personalizza", icon: "draw-brush" },
        { key: "installed", label: "Installate", icon: "checkmark" },
        { key: "updates", label: "Aggiornamenti", icon: "update-none" },
        { key: "sources", label: "Sorgenti", icon: "folder-cloud" }
    ]
    onPageChanged: openApp = ""

    Shortcut { sequences: [StandardKey.Find]; onActivated: search.forceActiveFocus() }
    Shortcut { sequences: ["Escape"]; onActivated: if (win.openApp) win.openApp = ""; else if (search.text) search.text = "" }

    header: Rectangle {
        height: 64
        color: win.barra
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.line }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16; anchors.rightMargin: 16
            spacing: 12
            Kirigami.Icon {
                // la Tazza del tema di icone: segue accento e forma scelta in Mocha Studio
                implicitWidth: 36; implicitHeight: 36
                source: "mochaglass-store"
                fallback: Qt.resolvedUrl("../icons/mochaglass-store.svg")
            }
            ColumnLayout {
                spacing: 0
                Layout.preferredWidth: 170
                QQC2.Label { text: "Mocha Store"; font.weight: Font.DemiBold; font.pointSize: 12; color: Theme.text }
                QQC2.Label { text: store.loading ? "Carico i cataloghi…" : store.appCount + " app disponibili"; color: Theme.subtext; font.pointSize: 9 }
            }
            Item { Layout.fillWidth: true }
            QQC2.TextField {
                id: search
                text: store.startQuery
                Layout.preferredWidth: Math.min(560, win.width * 0.42)
                placeholderText: "Cerca app, giochi, strumenti…  (Ctrl+F)"
                color: Theme.text
                leftPadding: 38
                background: Rectangle {
                    radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                    border.width: search.activeFocus ? 2 : 0; border.color: win.accent
                    Behavior on border.color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                }
                Kirigami.Icon { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 16; height: 16; source: "search"; color: Theme.subtext }
                onTextChanged: searchDelay.restart()
                Timer { id: searchDelay; interval: 280; onTriggered: { win.query = search.text.trim(); if (win.query) win.openApp = "" } }
            }
            Item { Layout.fillWidth: true }
            // pulsante operazioni con contatore
            GlassButton {
                text: store.activeJobs > 0 ? "Operazioni (" + store.activeJobs + ")" : "Operazioni"
                iconName: "view-process-system"
                primary: store.activeJobs > 0
                onClicked: jobs.open()
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0
        // ---------------- barra laterale
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 220
            color: win.barra
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.line }
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 12
                spacing: 4
                Repeater {
                    model: win.pages
                    delegate: Rectangle {
                        required property var modelData
                        readonly property bool cur: win.page === modelData.key && win.query === "" && win.openApp === ""
                        Layout.fillWidth: true; Layout.preferredHeight: 40; radius: 20
                        color: cur ? Qt.alpha(win.accent, 0.22) : ma.containsMouse ? Theme.glass : "transparent"
                        border.width: cur ? 1 : 0; border.color: Qt.alpha(win.accent, 0.6)
                        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 12; spacing: 10
                            Kirigami.Icon { implicitWidth: 18; implicitHeight: 18; source: modelData.icon; color: cur ? win.accent : Theme.text }
                            QQC2.Label { text: modelData.label; color: cur ? win.accent : Theme.text; Layout.fillWidth: true }
                            Rectangle {
                                visible: modelData.key === "updates" && store.updates.length > 0
                                height: 20; width: Math.max(20, cnt.implicitWidth + 10); radius: 10; color: win.accent
                                QQC2.Label { id: cnt; anchors.centerIn: parent; text: store.updates.length; color: Theme.base; font.pointSize: 9; font.weight: Font.Bold }
                            }
                        }
                        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { search.text = ""; win.query = ""; win.openApp = ""; win.page = modelData.key } }
                    }
                }
                Item { Layout.fillHeight: true }
                // legenda sorgenti attive
                QQC2.Label { text: "Sorgenti attive"; color: Theme.overlay; font.pointSize: 9; Layout.leftMargin: 6 }
                Flow {
                    Layout.fillWidth: true; Layout.leftMargin: 6
                    spacing: 4
                    Repeater {
                        model: store.sources.filter(s => s.enabled)
                        SourcePill { required property var modelData; source: modelData.key }
                    }
                }
            }
        }

        // ---------------- contenuto
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 0
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: store.banner !== "" ? 48 : 0
                visible: store.banner !== ""
                color: Qt.alpha(Theme.yellow, 0.12)
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Qt.alpha(Theme.yellow, 0.35) }
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 12
                    Kirigami.Icon { implicitWidth: 18; implicitHeight: 18; source: "dialog-warning"; color: Theme.yellow }
                    QQC2.Label { text: store.banner; color: Theme.text; elide: Text.ElideRight; Layout.fillWidth: true }
                    GlassButton { text: "Operazioni"; implicitHeight: 30; onClicked: jobs.open() }
                    GlassButton { text: "Chiudi"; implicitHeight: 30; onClicked: store.dismissBanner() }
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
                    SearchPage {}
                }
                AppPage {
                    anchors.fill: parent
                    visible: win.openApp !== ""
                    appKey: win.openApp
                    opacity: visible ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                }
            }
        }
    }

    JobsDrawer { id: jobs }
}
