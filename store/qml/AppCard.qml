import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

// Scheda di un'app nei risultati e nelle righe di categoria.
GlassCard {
    id: card
    property var app: ({})
    readonly property var job: store.busy[app.key]
    accent: win.accent
    implicitWidth: 300
    implicitHeight: 104
    onClicked: win.openApp = app.key

    RowLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 14
        Kirigami.Icon {
            Layout.preferredWidth: 56; Layout.preferredHeight: 56
            Layout.alignment: Qt.AlignTop
            source: card.app.icon || "application-x-executable"
            fallback: "application-x-executable"
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            RowLayout {
                spacing: 6
                QQC2.Label {
                    text: card.app.name || ""
                    color: Theme.text; font.weight: Font.DemiBold; font.pointSize: 10.5
                    elide: Text.ElideRight; Layout.fillWidth: true
                }
                Kirigami.Icon {
                    visible: card.app.installed === true
                    implicitWidth: 14; implicitHeight: 14
                    source: "checkmark"; color: Theme.green
                }
            }
            QQC2.Label {
                text: card.app.summary || ""
                color: Theme.subtext; font.pointSize: 8.5
                wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Item { Layout.fillHeight: true }
            Flow {
                Layout.fillWidth: true
                spacing: 4
                Repeater {
                    model: card.app.sources || []
                    SourcePill { required property string modelData; source: modelData }
                }
            }
        }
    }
    Rectangle {
        visible: card.job !== undefined
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
        height: 3; radius: 2
        color: Qt.alpha(win.accent, 0.15)
        Rectangle {
            width: parent.width * (card.job ? Math.max(0.04, card.job.progress / 100) : 0)
            height: parent.height; radius: 2; color: win.accent
            Behavior on width { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
        }
    }
}
