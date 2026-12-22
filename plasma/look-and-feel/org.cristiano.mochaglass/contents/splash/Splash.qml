// Mocha OS: schermata di caricamento del desktop.
// Riprende l'ultimo fotogramma dell'avvio (Plymouth) con le stesse misure in pixel, cosi' il passaggio e' continuo:
// squircle d'accento con la M, "ocha" e la capsula "OS". Durante il caricamento la capsula respira piano,
// una linea sottile sotto la parola segue le fasi; alla fine tutto svanisce sul desktop.
import QtQuick
import "Accent.js" as A

Rectangle {
    id: root
    color: "#1e1e2e"
    property int stage
    readonly property color acc: A.accent
    readonly property color txt: "#cdd6f4"

    // misure identiche a make-boot-theme.py (_end_frame)
    readonly property real r: 72
    readonly property real sw: 7.5
    readonly property real gap1: 22
    readonly property real gap2: 16
    readonly property real capW: osM.advanceWidth + 44
    readonly property real capH: 54
    readonly property real total: 2 * r + sw + gap1 + ochaM.advanceWidth + gap2 + capW

    onStageChanged: if (stage >= 5) fadeOut.start()

    TextMetrics { id: ochaM; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 64; text: "ocha" }
    TextMetrics { id: osM; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 30; text: "OS" }
    TextMetrics { id: mM; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 92; text: "M" }

    Item {
        id: logo
        width: root.total; height: 2 * root.r + root.sw + 40
        anchors.centerIn: parent
        readonly property real cy: height / 2

        Canvas {
            id: shape
            x: -1; y: logo.cy - height / 2
            width: 2 * root.r + root.sw + 2; height: width
            onPaint: {
                const c = getContext("2d"), R = root.r, cx = width / 2, cy = height / 2, n = 4.2;
                c.reset(); c.beginPath();
                for (let j = 0; j <= 180; j++) {
                    const a = j / 180 * 2 * Math.PI, co = Math.cos(a), si = Math.sin(a);
                    const px = cx + R * Math.sign(co) * Math.pow(Math.abs(co), 2 / n);
                    const py = cy + R * Math.sign(si) * Math.pow(Math.abs(si), 2 / n);
                    j ? c.lineTo(px, py) : c.moveTo(px, py);
                }
                c.closePath(); c.lineWidth = root.sw; c.lineJoin = "round"; c.strokeStyle = root.acc; c.stroke();
            }
        }
        Text {   // la M, centrata sull'inchiostro come nel fotogramma di avvio
            text: "M"; color: root.txt
            font: mM.font
            x: shape.x + shape.width / 2 - mM.tightBoundingRect.x - mM.tightBoundingRect.width / 2
            y: logo.cy - baselineOffset + mM.tightBoundingRect.height / 2   // maiuscola appoggiata sulla linea di base
        }
        Text {
            id: ocha
            text: "ocha"; color: root.txt; font: ochaM.font
            x: 2 * root.r + root.sw + root.gap1
            y: logo.cy + 24 - baselineOffset
        }
        Rectangle {
            id: capsule
            width: root.capW; height: root.capH; radius: height / 2
            x: ocha.x + ochaM.advanceWidth + root.gap2
            y: logo.cy - height / 2
            color: root.acc
            Text { anchors.centerIn: parent; anchors.verticalCenterOffset: 1; text: "OS"; color: "#1e1e2e"; font: osM.font }
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.06; duration: 900; easing.type: Easing.InOutSine }
                NumberAnimation { to: 1.0; duration: 900; easing.type: Easing.InOutSine }
            }
        }
        Rectangle {   // linea delle fasi, sotto la parola
            x: ocha.x; y: logo.cy + 50; height: 3; radius: 1.5
            width: (capsule.x + capsule.width - ocha.x) * Math.min(1, root.stage / 5)
            color: Qt.rgba(root.acc.r, root.acc.g, root.acc.b, 0.55)
            Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
        }
    }

    OpacityAnimator { id: fadeOut; target: root; from: 1; to: 0; duration: 450; easing.type: Easing.InOutQuad }
}
