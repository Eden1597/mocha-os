import QtQuick
import QtQuick.Layouts
import Mocha

// Un passo numerato; `fatto` lo spunta.
RowLayout {
    id: ps
    property string n
    property string testo
    property bool fatto: false
    Layout.fillWidth: true; spacing: 12
    Rectangle { Layout.alignment: Qt.AlignTop; implicitWidth: 26; implicitHeight: 26; radius: 13; color: Theme.alpha(ps.fatto ? Theme.green : Theme.accent, 0.18)
        Txt { anchors.centerIn: parent; text: ps.fatto ? "✓" : ps.n; size: 13; font.weight: Font.Bold; color: ps.fatto ? Theme.green : Theme.accent } }
    Txt { Layout.fillWidth: true; Layout.topMargin: 3; text: ps.testo; size: 14; wrapMode: Text.WordWrap; lineHeight: 1.15 }
}
