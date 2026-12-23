import QtQuick
import QtQuick.Templates as T
import Mocha

T.TextArea {
    id: t
    implicitWidth: Math.max(200, contentWidth + leftPadding + rightPadding)
    implicitHeight: Math.max(72, contentHeight + topPadding + bottomPadding)
    leftPadding: 14; rightPadding: 14; topPadding: 10; bottomPadding: 10
    color: Theme.text; selectionColor: Theme.alpha(Theme.accent, 0.5); selectedTextColor: Theme.text
    placeholderTextColor: Theme.alpha(Theme.text, 0.72); selectByMouse: true
    opacity: enabled ? 1 : 0.45
    Text { x: t.leftPadding; y: t.topPadding; visible: !t.length && !t.preeditText; text: t.placeholderText; font: t.font; color: t.placeholderTextColor }
    T.ContextMenu.menu: MenuTesto { campo: t }
    background: Rectangle {
        radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
        border.width: t.activeFocus ? 2 : 1; border.color: t.activeFocus ? Theme.accent : Qt.rgba(1, 1, 1, 0.08)
    }
}
