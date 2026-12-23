import QtQuick
import QtQuick.Templates as T
import Mocha

T.ToolTip {
    id: t
    x: parent ? (parent.width - implicitWidth) / 2 : 0
    y: parent ? parent.height + 6 : 0
    implicitWidth: Math.min(360, prova.advanceWidth + 26)
    implicitHeight: scritta.implicitHeight + 16
    margins: 8; padding: 0
    delay: 500
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent | T.Popup.CloseOnReleaseOutsideParent
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
    TextMetrics { id: prova; font: scritta.font; text: t.text.split("\n").reduce((a, b) => a.length > b.length ? a : b, "") }
    contentItem: Item {
        Text { id: scritta; anchors.verticalCenter: parent.verticalCenter; x: 12; width: t.implicitWidth - 24; text: t.text; font.family: "Inter"; font.pixelSize: 13; color: Theme.text; wrapMode: Text.Wrap }
    }
    background: Rectangle { radius: 12; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
}
