import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."
import "Lingua.js" as Lingua

QQC2.Drawer {
    id: drawer
    edge: Qt.RightEdge
    readonly property real bordo: cn.bordo             // sta dentro il vetro della finestra, non nel margine trasparente
    width: 420 + bordo
    height: parent.height
    topInset: bordo; bottomInset: bordo; rightInset: bordo
    topPadding: bordo; bottomPadding: bordo; rightPadding: bordo
    QQC2.Overlay.modal: Item { Rectangle { anchors.fill: parent; anchors.margins: cn.bordo; radius: cn.piena ? 0 : 32; color: Qt.rgba(0, 0, 0, 0.45) } }
    background: Rectangle { color: Theme.mantle; topRightRadius: cn.piena ? 0 : 32; bottomRightRadius: topRightRadius; topLeftRadius: 20; bottomLeftRadius: 20 }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 16
        spacing: 10
        RowLayout {
            QQC2.Label { text: Lingua.t("Operazioni"); color: Theme.text; font.family: "Inter Display"; font.pixelSize: 20; font.weight: Font.Bold; Layout.fillWidth: true }
            GlassButton { text: Lingua.t("Pulisci"); implicitHeight: 30; onClicked: store.clearJobs() }
        }
        QQC2.Label { visible: store.jobs.length === 0; text: Lingua.t("Nessuna operazione."); color: Theme.subtext }
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 8; clip: true
            model: store.jobs
            delegate: GlassCard {
                id: lavoro
                required property var modelData
                width: ListView.view.width
                height: jc.implicitHeight + 24
                hoverable: false
                readonly property color stateColor: modelData.state === "done" ? Theme.green
                    : modelData.state === "failed" ? Theme.red
                    : modelData.state === "cancelled" ? Theme.overlay : win.accent
                ColumnLayout {
                    id: jc
                    anchors.fill: parent; anchors.margins: 12
                    spacing: 6
                    RowLayout {
                        Kirigami.Icon {
                            implicitWidth: 16; implicitHeight: 16; color: lavoro.stateColor
                            source: modelData.state === "done" ? "checkmark" : modelData.state === "failed" ? "dialog-error"
                                  : modelData.state === "cancelled" ? "dialog-cancel" : "view-refresh"
                        }
                        QQC2.Label { text: modelData.title; color: Theme.text; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                    QQC2.ProgressBar {
                        visible: modelData.active
                        Layout.fillWidth: true; from: 0; to: 100; value: modelData.progress
                        indeterminate: modelData.state === "running" && modelData.progress === 0 && modelData.kind !== "none"
                    }
                    QQC2.Label {
                        visible: modelData.message !== ""
                        text: modelData.message; color: Theme.subtext; font.pointSize: 9
                        wrapMode: Text.Wrap; maximumLineCount: 4; elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    RowLayout {
                        Item { Layout.fillWidth: true }
                        GlassButton { visible: modelData.state === "queued" || (modelData.state === "running" && modelData.cancellable); text: Lingua.t("Annulla"); implicitHeight: 28; onClicked: store.cancelJob(modelData.jobId) }
                        GlassButton { visible: modelData.state === "failed" || modelData.state === "cancelled"; text: Lingua.t("Riprova"); implicitHeight: 28; onClicked: store.retryJob(modelData.jobId) }
                    }
                }
            }
        }
    }
}
