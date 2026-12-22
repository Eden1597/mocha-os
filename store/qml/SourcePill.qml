import QtQuick
import QtQuick.Controls as QQC2
import "."

Rectangle {
    id: pill
    property string source: "fedora"
    property bool selected: false
    property bool big: false
    signal clicked()
    readonly property color tint: Theme.sourceColors[source] || Theme.text
    implicitWidth: lbl.implicitWidth + (big ? 24 : 14)
    implicitHeight: big ? 30 : 20
    radius: height / 2
    color: selected ? Qt.alpha(tint, 0.30) : Qt.alpha(tint, 0.13)
    border.width: selected ? 1.5 : 1
    border.color: Qt.alpha(tint, selected ? 0.9 : 0.35)
    QQC2.Label {
        id: lbl
        anchors.centerIn: parent
        text: Theme.sourceNames[pill.source] || pill.source
        color: pill.tint
        font.pointSize: pill.big ? 9.5 : 7.5
        font.weight: Font.DemiBold
    }
    MouseArea { anchors.fill: parent; enabled: pill.big; cursorShape: Qt.PointingHandCursor; onClicked: pill.clicked() }
}
