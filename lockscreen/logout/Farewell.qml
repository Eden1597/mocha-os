// Mocha OS: saluto allo spegnimento e al riavvio.
// E' il finale di avvio al contrario: "OS" svanisce, la capsula torna puntino, il puntino salta indietro
// e cancella "ocha", il logo torna al centro, la M scende e lo squircle si riapre nell'arco che gira,
// lo stesso con cui riparte Plymouth. Misure identiche a make-boot-theme.py e alla schermata di caricamento.
// play(fn): mostra il saluto e poi esegue fn (che spegne o riavvia). Se qualcosa va storto, fn parte comunque.
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: fw
    anchors.fill: parent
    color: "#1e1e2e"
    visible: opacity > 0
    opacity: 0
    z: 1000

    readonly property color acc: Kirigami.Theme.focusColor
    readonly property color txt: "#cdd6f4"
    property real t: 0          // 0 = logo completo, 1 = arco aperto
    property real spin: 0       // rotazione dell'arco finale
    property var pending: null

    function play(fn) {
        if (pending) return;
        pending = fn;
        safety.start();
        seq.start();
    }
    function finish() {
        if (!pending) return;
        const f = pending; pending = null;
        safety.stop();
        f();
    }

    // l'interfaccia sotto non deve ricevere clic mentre si saluta
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons }

    SequentialAnimation {
        id: seq
        NumberAnimation { target: fw; property: "opacity"; to: 1; duration: 280; easing.type: Easing.OutCubic }
        NumberAnimation { target: fw; property: "t"; from: 0; to: 1; duration: 1500; easing.type: Easing.Linear }
        PauseAnimation { duration: 250 }
        ScriptAction { script: fw.finish() }
    }
    NumberAnimation on spin { running: fw.t > 0.85; from: 0; to: 2 * Math.PI; duration: 3000; loops: Animation.Infinite }
    Timer { id: safety; interval: 3500; onTriggered: fw.finish() }

    TextMetrics { id: ochaM; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 64; text: "ocha" }
    TextMetrics { id: osM; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 30; text: "OS" }

    onTChanged: cv.requestPaint()
    onSpinChanged: cv.requestPaint()

    Canvas {
        id: cv
        anchors.fill: parent
        function ez(v) { v = Math.max(0, Math.min(1, v)); return v * v * (3 - 2 * v); }
        function seg(a, b) { return ez((fw.t - a) / (b - a)); }
        function shape(c, cx, cy, R, n, a0, a1) {
            c.beginPath();
            const k = 120;
            for (let j = 0; j <= k; j++) {
                const a = a0 + (a1 - a0) * j / k, co = Math.cos(a), si = Math.sin(a);
                const px = cx + R * Math.sign(co) * Math.pow(Math.abs(co), 2 / n);
                const py = cy + R * Math.sign(si) * Math.pow(Math.abs(si), 2 / n);
                j ? c.lineTo(px, py) : c.moveTo(px, py);
            }
        }
        onPaint: {
            const c = getContext("2d");
            c.reset();
            const R = 72, sw = 7.5, cy = height / 2;
            const capW = osM.advanceWidth + 44, capH = 54, gap1 = 22, gap2 = 16;
            const total = 2 * R + sw + gap1 + ochaM.advanceWidth + gap2 + capW;
            const logoFinal = width / 2 - total / 2 + R + sw / 2;
            const tx = logoFinal + R + sw / 2 + gap1, base = cy + 24;
            const capx = tx + ochaM.advanceWidth + gap2 + capW / 2;
            const acc = fw.acc;
            const back = seg(0.55, 0.72);                         // il logo torna al centro
            const cx = logoFinal + (width / 2 - logoFinal) * back;
            c.lineCap = "round"; c.lineJoin = "round";

            // 1. capsula "OS" che torna puntino, poi salto indietro e cancellatura di "ocha"
            const shrink = seg(0.06, 0.22), hop = seg(0.22, 0.34), erase = seg(0.34, 0.56);
            if (erase < 1) {
                c.save();
                c.beginPath(); c.rect(tx - 6, 0, ochaM.advanceWidth * (1 - erase) + 6, height); c.clip();
                c.font = "bold 64px Comfortaa"; c.fillStyle = fw.txt; c.textBaseline = "alphabetic";
                c.fillText("ocha", tx, base);
                c.restore();
            }
            const dotR = 5.5;
            if (shrink < 1) {
                const cw = capW - (capW - 2 * dotR) * shrink, ch = capH - (capH - 2 * dotR) * shrink, r = Math.min(cw, ch) / 2;
                c.beginPath(); c.roundedRect(capx - cw / 2, cy - ch / 2, cw, ch, r, r);
                c.fillStyle = acc; c.fill();
                const a = 1 - seg(0, 0.08);
                if (a > 0) {
                    c.globalAlpha = a; c.font = "bold 30px Comfortaa"; c.fillStyle = "#1e1e2e";
                    c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("OS", capx, cy + 1);
                    c.globalAlpha = 1; c.textAlign = "start";
                }
            } else if (erase < 1) {
                let px, py;
                const x1 = tx + ochaM.advanceWidth, y1 = base + 14;
                if (hop < 1) {
                    px = capx + (x1 - capx) * hop;
                    py = cy + (y1 - cy) * hop - 46 * Math.sin(Math.PI * hop);
                } else {
                    px = tx + ochaM.advanceWidth * (1 - erase); py = y1;
                }
                c.beginPath(); c.arc(px, py, dotR, 0, 2 * Math.PI); c.fillStyle = acc; c.fill();
            }

            // 2. la M scende ed esce dal basso
            const m = 1 - seg(0.62, 0.82);
            if (m > 0) {
                c.save();
                c.beginPath(); c.rect(cx - R, cy + R * 0.62 - R * 1.6 * m, 2 * R, 2 * R); c.clip();
                c.globalAlpha = Math.min(1, m * 1.6);
                c.font = "bold 92px Comfortaa"; c.fillStyle = fw.txt;
                c.textAlign = "center"; c.textBaseline = "middle";
                c.fillText("M", cx, cy + 4);
                c.restore();
            }

            // 3. lo squircle si riapre nell'arco che gira, sopra la traccia tenue
            const o = seg(0.78, 1.0);
            const n = 4.2 - 2.2 * o;
            c.lineWidth = sw; c.lineJoin = "bevel";      // con «round» restano due granelli sul bordo
            if (o > 0) {
                c.strokeStyle = Qt.rgba(1, 1, 1, 0.10 * o);
                shape(c, cx, cy, R, n, 0, 2 * Math.PI); c.closePath(); c.stroke();
            }
            c.strokeStyle = acc;
            const len = 2 * Math.PI - (2 * Math.PI - 1.8) * o;
            const head = -Math.PI / 2 + 1.8 + 1.2 * (1 - o) + fw.spin;
            if (o <= 0) { shape(c, cx, cy, R, n, 0, 2 * Math.PI); c.closePath(); }
            else shape(c, cx, cy, R, n, head - len, head);
            c.stroke();
        }
    }
}
