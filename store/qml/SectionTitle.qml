import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import "."

ColumnLayout {
    property alias title: t.text
    property alias subtitle: s.text
    spacing: 2
    QQC2.Label { id: t; color: Theme.text; font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold }
    QQC2.Label { id: s; color: Theme.subtext; visible: text !== ""; wrapMode: Text.Wrap; Layout.fillWidth: true }
}
