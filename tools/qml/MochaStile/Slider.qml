import QtQuick
import QtQuick.Templates as T
import Mocha

T.Slider {
    id: s
    implicitWidth: horizontal ? 160 : 28
    implicitHeight: horizontal ? 28 : 160
    opacity: enabled ? 1 : 0.45
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        x: s.horizontal ? 0 : (s.width - width) / 2; y: s.horizontal ? (s.height - height) / 2 : 0
        width: s.horizontal ? s.width : 6; height: s.horizontal ? 6 : s.height; radius: 3
        color: Qt.rgba(1, 1, 1, 0.08)
        Rectangle {
            radius: 3; color: Theme.accent
            width: s.horizontal ? Math.max(8, s.position * parent.width) : 6
            height: s.horizontal ? 6 : Math.max(8, s.position * parent.height)
            y: s.horizontal ? 0 : parent.height - height
        }
    }
    handle: Rectangle {
        x: s.horizontal ? s.visualPosition * (s.width - width) : (s.width - width) / 2
        y: s.horizontal ? (s.height - height) / 2 : s.visualPosition * (s.height - height)
        width: 20; height: 20; radius: 10; color: "white"
        border.width: s.visualFocus ? 5 : 3; border.color: Qt.darker(Theme.accent, 1.15)
    }
}
