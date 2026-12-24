import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

ColumnLayout {
    id: page
    spacing: 12
    property string kind: "plasmoids"
    property bool started: false
    function browse() { started = true; store.kdeBrowse(kind, filter.text) }

    RowLayout {
        Layout.topMargin: 24; Layout.leftMargin: 28; Layout.rightMargin: 28
        SectionTitle { Layout.fillWidth: true; title: "Personalizza"; subtitle: "Widget, temi, icone, colori e cursori dal KDE Store, creati dalla comunità." }
    }
    RowLayout {
        Layout.leftMargin: 28; Layout.rightMargin: 28
        spacing: 8
        Repeater {
            model: store.kdeKinds
            delegate: Rectangle {
                required property var modelData
                readonly property bool cur: page.kind === modelData.key
                height: 34; width: kl.implicitWidth + 30; radius: 17
                color: cur ? Qt.alpha(win.accent, 0.22) : km.containsMouse ? Theme.glassHover : Theme.glass
                border.width: 1; border.color: cur ? Qt.alpha(win.accent, 0.7) : Theme.line
                QQC2.Label { id: kl; anchors.centerIn: parent; text: modelData.label; color: cur ? win.accent : Theme.text }
                MouseArea { id: km; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { page.kind = modelData.key; page.browse() } }
            }
        }
        Item { Layout.fillWidth: true }
        QQC2.TextField {
            id: filter
            Layout.preferredWidth: 260
            placeholderText: "Cerca nel KDE Store…"
            color: Theme.text
            onAccepted: page.browse()
        }
    }
    // primo accesso: nessun download finché l'utente non sceglie
    Item {
        visible: !page.started
        Layout.fillWidth: true; Layout.fillHeight: true
        Column {
            anchors.centerIn: parent
            spacing: 12
            Kirigami.Icon { anchors.horizontalCenter: parent.horizontalCenter; width: 64; height: 64; source: "applications-graphics-symbolic"; color: win.accent; isMask: true }
            QQC2.Label { anchors.horizontalCenter: parent.horizontalCenter; text: "Il catalogo del KDE Store viene scaricato quando lo apri."; color: Theme.subtext }
            GlassButton { anchors.horizontalCenter: parent.horizontalCenter; primary: true; text: "Mostra i più apprezzati"; onClicked: page.browse() }
        }
    }
    QQC2.BusyIndicator { visible: page.started && store.kdeLoading; running: visible; Layout.alignment: Qt.AlignHCenter }
    QQC2.Label { visible: store.kdeError !== ""; text: store.kdeError; color: Theme.peach; Layout.leftMargin: 28 }
    GlassButton { visible: store.kdeError !== "" && !store.kdeLoading; Layout.leftMargin: 28; text: "Riprova"; onClicked: page.browse() }
    GridView {
        id: grid
        visible: page.started
        Layout.fillWidth: true; Layout.fillHeight: true
        Layout.leftMargin: 21; Layout.rightMargin: 21
        readonly property int cols: Math.max(1, Math.floor(width / 280))
        cellWidth: Math.floor(width / cols); cellHeight: 290
        clip: true
        model: store.kdeItems
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        delegate: Item {
            required property var modelData
            width: grid.cellWidth; height: grid.cellHeight
            GlassCard {
                anchors.fill: parent; anchors.margins: 7
                id: scheda
                hoverable: false
                readonly property var job: store.busy["kde:" + modelData.id]
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 12
                    spacing: 6
                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: 150
                        radius: 12; color: Qt.rgba(0, 0, 0, 0.25); clip: true
                        Image { anchors.fill: parent; source: modelData.preview; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 520 }
                    }
                    QQC2.Label { text: modelData.name; color: Theme.text; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                    QQC2.Label { text: "di " + modelData.author + (modelData.score ? "  ·  ★ " + (modelData.score / 10).toFixed(1).replace(".", ",") : ""); color: Theme.overlay; font.pointSize: 9; elide: Text.ElideRight; Layout.fillWidth: true }
                    Item { Layout.fillHeight: true }
                    RowLayout {
                        QQC2.ComboBox {
                            id: dl
                            visible: modelData.downloads.length > 1
                            Layout.fillWidth: true
                            model: modelData.downloads.map(d => d.name)
                        }
                        Item { visible: modelData.downloads.length <= 1; Layout.fillWidth: true }
                        GlassButton {
                            text: scheda.job ? "In corso…" : "Installa"
                            enabled: modelData.downloads.length > 0 && !scheda.job
                            implicitHeight: 30
                            onClicked: store.kdeInstall(page.kind, modelData.id, dl.visible ? dl.currentIndex : 0)
                        }
                    }
                }
            }
        }
    }
}
