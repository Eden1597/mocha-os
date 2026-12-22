import QtQuick

// Testo dei widget: Inter, bianco su superfici scure
Text {
    property real size: 13
    property real alpha: 1
    property bool display: false
    font.family: display ? "Inter Display" : "Inter"
    font.pixelSize: size
    color: Qt.rgba(1, 1, 1, alpha)
    renderType: Text.NativeRendering
    elide: Text.ElideRight
}
