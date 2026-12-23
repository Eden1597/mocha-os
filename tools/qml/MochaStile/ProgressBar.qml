import QtQuick
import QtQuick.Templates as T
import Mocha

T.ProgressBar {
    id: p
    implicitWidth: 160; implicitHeight: 6
    background: Rectangle { radius: 3; color: Qt.rgba(1, 1, 1, 0.08) }
    contentItem: Item {
        clip: true
        Rectangle { visible: !p.indeterminate; height: parent.height; radius: 3; color: Theme.accent; width: p.visualPosition > 0 ? Math.max(6, p.visualPosition * parent.width) : 0 }
        Rectangle {
            visible: p.indeterminate; height: parent.height; radius: 3; color: Theme.accent; width: parent.width * 0.3
            SequentialAnimation on x {
                running: p.indeterminate && p.visible; loops: Animation.Infinite
                NumberAnimation { from: -p.width * 0.3; to: p.width; duration: 1200; easing.type: Easing.InOutQuad }
            }
        }
    }
}
