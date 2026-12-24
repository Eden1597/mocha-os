import QtQuick
import QtQuick.Templates as T
import Mocha

T.Menu {
    id: m
    implicitWidth: Math.max(220, contentItem.largo + 16)
    implicitHeight: contentItem.implicitHeight + 16
    margins: 8; padding: 8; overlap: 1
    delegate: MenuItem {}
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
    contentItem: ListView {
        focus: true; Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Escape      // Esc chiude il menu, non la finestra
        property real largo: 0
        implicitHeight: contentHeight; model: m.contentModel; currentIndex: m.currentIndex
        interactive: contentHeight > height + 1; clip: true
        function misura() { let w = 0; for (let i = 0; i < m.count; i++) { const v = m.itemAt(i); if (v) w = Math.max(w, v.implicitWidth) } largo = w }
        onCountChanged: misura()
        Component.onCompleted: misura()
        Connections { target: m; function onAboutToShow() { m.contentItem.misura() } }
    }
    background: Rectangle { radius: 16; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
}
