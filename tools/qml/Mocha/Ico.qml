import QtQuick

// Icona del tema (MochaAccent) o file: name = nome icona o percorso assoluto.
// Item con dimensione implicita = px (un'Image nuda dichiarerebbe la sua sourceSize ai layout).
Item {
    property string name: "application-x-executable"
    property int px: 24
    width: px; height: px
    implicitWidth: px; implicitHeight: px
    Image {
        anchors.fill: parent
        sourceSize.width: parent.px * 2; sourceSize.height: parent.px * 2
        source: parent.name === "" ? "" : "image://icon/" + parent.name
        smooth: true; asynchronous: true
    }
}
