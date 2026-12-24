import QtQuick
import QtQuick.Templates as T
import Mocha

T.ScrollBar {
    id: b
    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: implicitContentHeight + topPadding + bottomPadding
    padding: 2; minimumSize: 0.08
    visible: policy === T.ScrollBar.AlwaysOn || (policy === T.ScrollBar.AsNeeded && size < 1)
    contentItem: Rectangle {
        implicitWidth: 6; implicitHeight: 6; radius: 3
        color: Qt.rgba(1, 1, 1, b.pressed ? 0.5 : b.hovered ? 0.4 : 0.25)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    }
}
