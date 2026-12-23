import QtQuick
import QtQuick.Templates as T
import QtQuick.Controls as QQC2
import Mocha

T.ComboBox {
    id: c
    implicitWidth: Math.max(120, Math.ceil(largo) + leftPadding + rightPadding + 2)
    implicitHeight: 36
    // larga quanto la voce più lunga, così cambiando scelta non si sposta niente
    property real largo: 0
    TextMetrics { id: prova; font: c.font }
    function misura() { let w = 0; for (let i = 0; i < Math.min(count, 60); i++) { prova.text = textAt(i); w = Math.max(w, prova.advanceWidth) } largo = w }
    onCountChanged: misura()
    Component.onCompleted: misura()
    leftPadding: 14; rightPadding: 30
    font.family: "Inter"; font.pixelSize: 14
    opacity: enabled ? 1 : 0.45
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: height / 2
        color: c.hovered || c.visualFocus || c.popup.visible ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
        border.width: c.visualFocus ? 2 : 0; border.color: Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    }
    contentItem: Text { text: c.displayText; font: c.font; color: Theme.text; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
    indicator: Text { x: c.width - width - 12; anchors.verticalCenter: parent ? parent.verticalCenter : undefined; text: "▾"; font.pixelSize: 12; color: Theme.text; opacity: 0.72 }
    delegate: QQC2.ItemDelegate {
        required property var model
        required property int index
        width: ListView.view ? ListView.view.width : c.width
        text: c.textRole ? model[c.textRole] : (model.modelData ?? "")
        highlighted: c.highlightedIndex === index
        scelta: c.currentIndex === index
    }
    popup: T.Popup {
        y: c.height + 6
        width: Math.max(c.width, 200)
        height: Math.min(contentItem.implicitHeight + 16, 360, (c.Window.height || 9999) - 24)
        margins: 12; padding: 8
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) } }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
        background: Rectangle { radius: 16; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
        contentItem: ListView {
            clip: true; implicitHeight: contentHeight; boundsBehavior: Flickable.StopAtBounds
            model: c.popup.visible ? c.delegateModel : null
            currentIndex: c.highlightedIndex; highlightMoveDuration: 0
            QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        }
    }
}
