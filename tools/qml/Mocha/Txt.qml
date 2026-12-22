import QtQuick

Text {
    property real size: 14
    property real alpha: 1
    // il vetro ora lascia passare lo sfondo: i testi secondari non scendono sotto 0.72, per leggersi anche sul chiaro
    readonly property real alphaVera: alpha >= 0.55 ? Math.max(0.72, alpha) : alpha
    property bool display: false
    font.family: display ? "Inter Display" : "Inter"
    font.pixelSize: size
    color: Qt.rgba(0.804, 0.839, 0.957, alphaVera)
    elide: Text.ElideRight
    renderType: Text.NativeRendering
}
