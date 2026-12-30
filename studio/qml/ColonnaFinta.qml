import QtQuick
import org.kde.kirigami as Kirigami

// La colonna di icone delle finestre piccole, nelle anteprime. Quella vera è fx/Colonnina.qml.
Item {
    id: c
    property var su: []
    property var giu: []
    property color accent
    property color fg: "#cdd6f4"
    width: 64
    component Voce: Item {
        required property string modelData
        required property int index
        property bool scelta: false
        width: 64; height: 48
        Rectangle { anchors.centerIn: parent; width: 40; height: 40; radius: 12; color: parent.scelta ? Qt.alpha(c.accent, 0.22) : "transparent"
            Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: modelData; isMask: true; color: parent.parent.scelta ? c.accent : c.fg; opacity: parent.parent.scelta ? 1 : 0.8 } }
    }
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Qt.rgba(1, 1, 1, 0.07) }
    Column { y: 12; Repeater { model: c.su; Voce { scelta: index === 0 } } }
    Column { anchors { bottom: parent.bottom; bottomMargin: 12 } Repeater { model: c.giu; Voce {} } }
}
