import QtQuick
import QtQuick.Templates as T
import Mocha

// Come `Conferma` di Mocha Store: titolo 20 Bold, angoli 20, l'azione a destra.
T.Dialog {
    id: d
    implicitWidth: Math.max(320, implicitContentWidth + leftPadding + rightPadding, implicitHeaderWidth, implicitFooterWidth)
    implicitHeight: implicitContentHeight + topPadding + bottomPadding + (implicitHeaderHeight > 0 ? implicitHeaderHeight : 0) + (implicitFooterHeight > 0 ? implicitFooterHeight : 0)
    padding: 20; topPadding: 12
    focus: true                              // Esc la chiude
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(180) } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
    background: Rectangle { radius: 20; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
    header: Text {
        visible: text !== ""; text: d.title; elide: Text.ElideRight
        leftPadding: 20; rightPadding: 20; topPadding: 20
        font.family: "Inter Display"; font.pixelSize: 20; font.weight: Font.Bold; color: Theme.text
    }
    footer: DialogButtonBox { id: pulsanti; visible: count > 0 }
    onAboutToShow: pulsanti.evidenzia()
    T.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.45); Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
}
