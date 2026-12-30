import QtQuick
import QtQuick.Effects

// Icona del tema (MochaAccent) o file: name = nome icona o percorso assoluto.
// Item con dimensione implicita = px (un'Image nuda dichiarerebbe la sua sourceSize ai layout).
Item {
    id: i
    property string name: "application-x-executable"
    property int px: 24
    property color tinta: "transparent"     // se c'è, l'icona prende questo colore (azioni, mai app o file)
    readonly property bool tinta_: tinta.a > 0
    width: px; height: px
    implicitWidth: px; implicitHeight: px
    Image {
        id: img
        anchors.fill: parent
        visible: !i.tinta_; layer.enabled: i.tinta_
        sourceSize.width: i.px * 2; sourceSize.height: i.px * 2
        source: i.name === "" ? "" : "image://icon/" + i.name
        smooth: true
        // Store e Studio usano anche le icone di Kirigami, e KIconLoader non regge due fili insieme: lì si leggono nel filo della finestra
        asynchronous: typeof iconeSubito === "undefined"
    }
    Loader {
        anchors.fill: parent; active: i.tinta_
        sourceComponent: Item {
            Rectangle { id: colore; anchors.fill: parent; color: i.tinta; visible: false; layer.enabled: true }
            MultiEffect { anchors.fill: parent; source: colore; maskEnabled: true; maskSource: img; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
        }
    }
}
