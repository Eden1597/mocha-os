import QtQuick
import org.kde.kirigami as Kirigami
import Qt5Compat.GraphicalEffects

// Mocha OS: effetti al passaggio e al clic per un riquadro. Va messo come figlio del riquadro;
// il riquadro usa  scale: fx.scaleV  e  transform: Translate { y: fx.liftY }.
// Copia condivisa da Mocha Studio (fx/HoverFx.qml): non modificare le copie nei widget.
Item {
    id: fx
    anchors.fill: parent
    z: -1
    property string style: "lighten"   // none, lighten, lift, grow, glow
    property string click: "none"      // none, pulse, ripple
    property bool hovered: false
    property color accent: "#80d7f0"
    property real radius: 0
    readonly property bool lightens: style !== "none"
    property real pulse: 1
    property real liftY: style === "lift" && hovered ? -3 : 0
    readonly property real scaleV: (style === "grow" && hovered ? 1.04 : 1) * pulse
    Behavior on liftY { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }

    function trigger(x, y) {
        if (click === "pulse") pulseAnim.restart()
        else if (click === "ripple") {
            rip.cx = x === undefined ? width / 2 : x
            rip.cy = y === undefined ? height / 2 : y
            ripAnim.restart()
        }
    }

    SequentialAnimation {
        id: pulseAnim
        NumberAnimation { target: fx; property: "pulse"; to: 0.93; duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutQuad }
        NumberAnimation { target: fx; property: "pulse"; to: 1; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutBack; easing.overshoot: 2.5 }
    }

    // ombra quando il riquadro si solleva
    RectangularGlow {
        anchors.fill: parent
        anchors.topMargin: 6; anchors.bottomMargin: -6
        glowRadius: 12; spread: 0.1; cornerRadius: fx.radius + glowRadius
        color: Qt.rgba(0, 0, 0, 0.45)
        opacity: fx.style === "lift" && fx.hovered ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
    }
    // bagliore d'accento
    RectangularGlow {
        anchors.fill: parent
        glowRadius: 10; spread: 0.15; cornerRadius: fx.radius + glowRadius
        color: Qt.alpha(fx.accent, 0.6)
        opacity: fx.style === "glow" && fx.hovered ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
    }
    // onda al clic (sopra il riquadro)
    Item {
        parent: fx.parent
        anchors.fill: parent
        z: 50
        visible: rip.opacity > 0
        layer.enabled: visible
        layer.effect: OpacityMask { maskSource: Rectangle { width: fx.width; height: fx.height; radius: fx.radius } }
        Rectangle {
            id: rip
            property real cx; property real cy; property real k: 0
            readonly property real d: Math.hypot(Math.max(cx, fx.width - cx), Math.max(cy, fx.height - cy)) * 2 * k
            x: cx - d / 2; y: cy - d / 2; width: d; height: d; radius: d / 2
            color: Qt.alpha(fx.accent, 0.45)
            opacity: 0
        }
    }
    ParallelAnimation {
        id: ripAnim
        NumberAnimation { target: rip; property: "k"; from: 0; to: 1; duration: 450 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
        NumberAnimation { target: rip; property: "opacity"; from: 1; to: 0; duration: 520 * Kirigami.Units.longDuration / 250; easing.type: Easing.InQuad }
    }
}
