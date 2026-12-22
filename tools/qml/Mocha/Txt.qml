import QtQuick

Text {
    property real size: 14
    property real alpha: 1
    property bool display: false
    font.family: display ? "Inter Display" : "Inter"
    font.pixelSize: size
    color: Qt.rgba(0.804, 0.839, 0.957, alpha)
    elide: Text.ElideRight
    renderType: Text.NativeRendering
}
