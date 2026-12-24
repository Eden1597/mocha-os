import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

QQC2.ScrollView {
    id: page
    contentWidth: availableWidth
    QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

    ColumnLayout {
        width: page.availableWidth
        spacing: 26

        // ---------------- banner
        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: 24; Layout.leftMargin: 28; Layout.rightMargin: 28
            Layout.preferredHeight: 250
            radius: 20
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(win.accent, 0.55) }
                GradientStop { position: 0.55; color: Qt.alpha(Theme.lilac, 0.35) }
                GradientStop { position: 1; color: Qt.alpha(Theme.base, 0.2) }
            }
            border.width: 1; border.color: Qt.alpha("white", 0.12)
            clip: true
            // bagliori decorativi
            Rectangle { x: parent.width * 0.62; y: -80; width: 320; height: 320; radius: 160; color: Qt.alpha(Theme.lilac, 0.18) }
            Rectangle { x: parent.width * 0.80; y: 110; width: 220; height: 220; radius: 110; color: Qt.alpha(win.accent, 0.20) }

            RowLayout {
                anchors.fill: parent; anchors.margins: 28
                spacing: 24
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.minimumWidth: 320
                    spacing: 8
                    QQC2.Label { text: "Benvenuto nel tuo store"; color: Theme.text; font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold }
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: store.loading ? "Sto leggendo i cataloghi…"
                              : store.appCount + " app da Fedora, Flathub e dalle sorgenti che attivi. Cerca una volta, scegli tu da dove installare."
                        color: Qt.alpha(Theme.text, 0.85); wrapMode: Text.Wrap
                    }
                    RowLayout {
                        Layout.topMargin: 6; spacing: 8
                        GlassButton { text: "Esplora le categorie"; primary: true; iconName: "view-list-icons"; onClicked: win.page = "explore" }
                        GlassButton { text: "Sorgenti"; iconName: "folder-cloud"; onClicked: win.page = "sources" }
                    }
                }
                // app in evidenza
                ListView {
                    Layout.preferredWidth: Math.min(4 * 182 - 12, parent.width * 0.58)
                    Layout.fillHeight: true
                    orientation: ListView.Horizontal
                    spacing: 12
                    clip: true
                    model: store.featured.slice(0, 4)
                    delegate: GlassCard {
                        required property var modelData
                        width: 170; height: ListView.view.height
                        accent: win.accent
                        color: hovered ? Qt.rgba(0.07, 0.07, 0.11, 0.55) : Qt.rgba(0.07, 0.07, 0.11, 0.40)
                        onClicked: win.openApp = modelData.key
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14
                            spacing: 6
                            Kirigami.Icon { Layout.preferredWidth: 64; Layout.preferredHeight: 64; Layout.alignment: Qt.AlignHCenter; source: modelData.icon; fallback: "application-x-executable" }
                            QQC2.Label { Layout.fillWidth: true; text: modelData.name; color: Theme.text; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight }
                            QQC2.Label { Layout.fillWidth: true; Layout.fillHeight: true; text: modelData.summary; color: Theme.subtext; font.pointSize: 9; wrapMode: Text.Wrap; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter; maximumLineCount: 3 }
                            SourcePill { Layout.alignment: Qt.AlignHCenter; source: modelData.recommended }
                        }
                    }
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
                QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text; text: "Il catalogo di Flathub non è disponibile: vedi solo le app di Fedora." }
                GlassButton { text: "Scarica il catalogo"; enabled: !store.busy["source:flathub-appstream"]; onClicked: store.refreshFlathub() }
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
                    GlassButton { text: "Vedi tutte"; implicitHeight: 30; onClicked: { win.exploreCat = modelData.key; win.page = "explore" } }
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
