import QtQuick
import QtQuick.Templates as T

T.TabBar {
    id: b
    implicitWidth: contentWidth + 8; implicitHeight: 36
    padding: 4; spacing: 2
    contentWidth: { let w = 0; for (let i = 0; i < count; i++) w += itemAt(i).implicitWidth + (i ? spacing : 0); return w }
    contentHeight: 28
    contentItem: ListView { model: b.contentModel; currentIndex: b.currentIndex; spacing: b.spacing; orientation: ListView.Horizontal; interactive: false }
    background: Rectangle { radius: 18; color: Qt.rgba(0, 0, 0, 0.25) }
}
