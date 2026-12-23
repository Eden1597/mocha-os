import QtQuick
import QtQuick.Templates as T
import Mocha

T.TextField {
    id: t
    implicitWidth: 200; implicitHeight: 36
    leftPadding: 14; rightPadding: 14
    font.family: "Inter"; font.pixelSize: 14
    color: Theme.text; selectionColor: Theme.alpha(Theme.accent, 0.5); selectedTextColor: Theme.text
    placeholderTextColor: Theme.alpha(Theme.text, 0.72)
    verticalAlignment: TextInput.AlignVCenter; selectByMouse: true
    opacity: enabled ? 1 : 0.45
    Text {
        x: t.leftPadding; width: t.width - t.leftPadding - t.rightPadding; height: t.height
        visible: !t.length && !t.preeditText; text: t.placeholderText; font: t.font; color: t.placeholderTextColor
        verticalAlignment: Text.AlignVCenter; horizontalAlignment: t.horizontalAlignment; elide: Text.ElideRight
    }
    T.ContextMenu.menu: MenuTesto { campo: t }
    background: Rectangle {
        radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
        border.width: t.activeFocus ? 2 : 1; border.color: t.activeFocus ? Theme.accent : Qt.rgba(1, 1, 1, 0.08)
    }
}
