import QtQuick
import org.kde.kirigami as Kirigami
import "."

// Scheda in vetro Mocha OS: si schiarisce e si solleva al passaggio del mouse.
Rectangle {
    id: card
    property bool hoverable: true
    property color accent: Theme.lilac
    readonly property bool hovered: ma.containsMouse
    signal clicked()
    default property alias content: inner.data

    radius: Theme.radius
    color: hoverable && hovered ? Theme.glassHover : Theme.glass
    border.width: 1
    border.color: hoverable && hovered ? Qt.alpha(accent, 0.45) : Theme.line
    transform: Translate { y: card.hoverable && card.hovered ? -2 : 0; Behavior on y { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } } }
    Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
    Behavior on border.color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        enabled: card.hoverable
        cursorShape: card.hoverable ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: card.clicked()
    }
    Item { id: inner; anchors.fill: parent }
}
