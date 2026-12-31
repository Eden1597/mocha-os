import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha as Comune
import "."
import "Lingua.js" as Lingua

QQC2.ScrollView {
    id: page
    contentWidth: availableWidth; rightPadding: 0
    QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

    ColumnLayout {
        width: page.availableWidth
        spacing: 26

        // ---------------- l'app in evidenza
        Comune.Protagonista {
            id: primo
            readonly property var app: store.loading ? null : store.featured.find(a => !a.installed) || store.featured[0] || null
            Layout.leftMargin: 28; Layout.rightMargin: 28
            sopra: app ? Lingua.t("Da provare") : ""
            titolo: app ? app.name : store.loading ? Lingua.t("Leggo i cataloghi…") : Lingua.t("Cerca una volta, scegli tu da dove installare")
            sotto: app ? app.summary : ""
            Comune.Btn { visible: !!primo.app; inverso: true; primary: true; text: Lingua.t("Vedi l'app"); onClicked: win.openApp = primo.app.key }
            Comune.Btn { inverso: true; text: Lingua.t("Esplora le categorie"); onClicked: win.page = "explore" }
        }
        ColumnLayout {
            visible: !store.loading && store.featured.length > 1
            Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28; spacing: 10
            QQC2.Label { text: Lingua.t("In evidenza"); color: Theme.text; font.pixelSize: 16; font.weight: Font.Bold }
            GridLayout {
                Layout.fillWidth: true; columns: page.availableWidth > 900 ? 3 : 2; columnSpacing: 12; rowSpacing: 12
                Repeater {
                    model: store.featured.filter(a => !primo.app || a.key !== primo.app.key).slice(0, page.availableWidth > 900 ? 3 : 2)
                    AppCard { required property var modelData; app: modelData; Layout.fillWidth: true; Layout.preferredWidth: 100; Layout.preferredHeight: 104 }
                }
            }
        }

        QQC2.BusyIndicator { Layout.alignment: Qt.AlignHCenter; visible: store.loading; running: visible }
        GlassCard {
            visible: store.flathubMissing
            Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
            Layout.preferredHeight: 60
            hoverable: false
            color: Qt.alpha(Theme.yellow, 0.08); border.color: Qt.alpha(Theme.yellow, 0.3)
            RowLayout {
                anchors.fill: parent; anchors.margins: 12
                Kirigami.Icon { implicitWidth: 18; implicitHeight: 18; source: "dialog-warning"; color: Theme.yellow }
                QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text; text: Lingua.t("Il catalogo di Flathub non è disponibile: vedi solo le app di Fedora.") }
                GlassButton { text: Lingua.t("Scarica il catalogo"); enabled: !store.busy["source:flathub-appstream"]; onClicked: store.refreshFlathub() }
            }
        }
        QQC2.Label { Layout.leftMargin: 28; visible: store.catalogError !== ""; text: store.catalogError; color: Theme.red; wrapMode: Text.Wrap }

        // ---------------- righe per categoria
        Repeater {
            model: store.loading ? [] : store.categories
            delegate: ColumnLayout {
                required property var modelData
                readonly property var items: store.byCategory(modelData.key).slice(0, 14)
                Layout.fillWidth: true
                spacing: 10
                visible: items.length > 0
                RowLayout {
                    Layout.leftMargin: 28; Layout.rightMargin: 28
                    Kirigami.Icon { implicitWidth: 20; implicitHeight: 20; source: modelData.icon; color: win.accent; isMask: true }
                    QQC2.Label { text: modelData.label; color: Theme.text; font.pixelSize: 16; font.weight: Font.Bold; Layout.fillWidth: true }
                    GlassButton { text: Lingua.t("Vedi tutte"); implicitHeight: 30; onClicked: { win.exploreCat = modelData.key; win.page = "explore" } }
                }
                ListView {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 118
                    leftMargin: 28; rightMargin: 28
                    orientation: ListView.Horizontal
                    spacing: 12
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    model: parent.items
                    delegate: AppCard { required property var modelData; app: modelData; width: 300; height: 104 }
                    QQC2.ScrollBar.horizontal: QQC2.ScrollBar { policy: QQC2.ScrollBar.AsNeeded; leftPadding: 28; rightPadding: 28 }
                }
            }
        }
        Item { Layout.preferredHeight: 20 }
    }
}
