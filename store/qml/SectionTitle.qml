import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import "."

ColumnLayout {
    property alias title: t.text
    property alias subtitle: s.text
    spacing: 2
    QQC2.Label { id: t; color: Theme.text; font.pointSize: 18; font.weight: Font.DemiBold }
    QQC2.Label { id: s; color: Theme.subtext; visible: text !== ""; wrapMode: Text.Wrap; Layout.fillWidth: true }
}
