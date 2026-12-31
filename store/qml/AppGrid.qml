import QtQuick
import QtQuick.Controls as QQC2
import "."
import "Lingua.js" as Lingua

// Griglia adattiva di AppCard.
GridView {
    id: grid
    property string emptyText: Lingua.t("Nessuna app trovata.")
    readonly property int cols: Math.max(1, Math.floor(width / 320))
    cellWidth: Math.floor(width / cols)
    cellHeight: 118
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
    delegate: Item {
        required property var modelData
        width: grid.cellWidth; height: grid.cellHeight
        AppCard { anchors.fill: parent; anchors.margins: 7; app: modelData }
    }
    QQC2.Label {
        anchors.centerIn: parent
        visible: grid.count === 0
        text: grid.emptyText
        color: Theme.subtext
    }
}
