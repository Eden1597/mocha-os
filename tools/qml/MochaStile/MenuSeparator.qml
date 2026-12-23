import QtQuick
import QtQuick.Templates as T

T.MenuSeparator {
    implicitWidth: 100; implicitHeight: 9
    contentItem: Item { Rectangle { x: 8; width: parent.width - 16; height: 1; anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, 0.1) } }
}
