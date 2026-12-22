import QtQuick
import org.kde.kirigami as Kirigami

// Mocha OS: animazione di apertura di un pannello a comparsa.
// Il contenuto usa  opacity: fx.op, scale: fx.sc  e
//   transform: [Scale { origin.x: width / 2; xScale: fx.sx; yScale: fx.sy }, Translate { y: fx.dy }]
// poi fx.play().
// Stili: none, fade, zoom, slide, bounce, isola (si allarga dalla pillola come la Mocha Island).
// Copia condivisa da Mocha Studio (fx/OpenFx.qml): non modificare le copie nei widget.
QtObject {
    id: fx
    property string style: "fade"
    property int duration: 220
    property real op: 1
    property real sc: 1
    property real sx: 1
    property real sy: 1
    property real dy: 0
    readonly property bool isola: style === "isola"
    readonly property var anim: ParallelAnimation {
        SequentialAnimation {
            PropertyAction { target: fx; property: "op"; value: fx.style === "none" ? 1 : 0 }
            PauseAnimation { duration: fx.isola ? 110 : 0 }
            NumberAnimation { target: fx; property: "op"; from: fx.style === "none" ? 1 : 0; to: 1
                              duration: fx.isola ? 260 * Kirigami.Units.longDuration / 250 : fx.duration * 0.8; easing.type: Easing.OutCubic }
        }
        NumberAnimation { target: fx; property: "sc"; from: fx.style === "zoom" ? 0.92 : fx.style === "bounce" ? 0.84 : 1; to: 1
                          duration: fx.duration; easing.type: fx.style === "bounce" ? Easing.OutBack : Easing.OutCubic; easing.overshoot: 1.4 }
        // isola: stessi tempi e rimbalzo dell'isola (460 / 420 ms, overshoot 1.2)
        NumberAnimation { target: fx; property: "sx"; from: fx.isola ? 0.32 : 1; to: 1; duration: 460 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutBack; easing.overshoot: 1.2 }
        NumberAnimation { target: fx; property: "sy"; from: fx.isola ? 0.10 : 1; to: 1; duration: 420 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutBack; easing.overshoot: 1.2 }
        NumberAnimation { target: fx; property: "dy"; from: fx.style === "slide" ? -16 : fx.style === "bounce" ? -6 : 0; to: 0
                          duration: fx.duration * 1.2; easing.type: Easing.OutCubic }
    }
    function play() { anim.restart() }
}
