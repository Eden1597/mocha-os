import QtQuick
import QtQuick.Shapes
import org.kde.layershell as LayerShell
import Mocha

// Passaggio da un tema all'altro (tools/cambio.py): pillola d'attesa su ogni schermo, poi la foto del desktop di prima
// a tutto schermo mentre dietro cambia tutto, infine la lama di luce che la porta via, insieme su tutti i monitor.
Item {
    id: root
    property string scritta: primaScritta
    property var foto: []
    property int disegnate: 0
    property bool coperto: false
    property real k: 0
    property color orlo: Theme.accent
    property real giro: 0
    property real vista: 0                // la pillola che entra
    readonly property int sotto: 160      // dal bordo in basso: sopra il dock
    NumberAnimation on giro { from: 0; to: 360; duration: Math.max(1, Theme.ms(1100)); loops: Animation.Infinite; running: Theme.passo > 0 && root.k === 0 }
    NumberAnimation { id: entra; target: root; property: "vista"; to: 1; duration: Theme.ms(180); easing.type: Easing.OutCubic }
    Component.onCompleted: entra.start()

    Connections {
        target: api
        function onTesto(t) { root.scritta = t }
        function onCopri(f) { root.disegnate = 0; root.foto = f }
        function onSvela(c) { if (/^#[0-9a-fA-F]{6}$/.test(c)) root.orlo = c; passa.start() }
        function onChiudi() { esce.start() }
    }
    // stessa durata e curva del cambio di sfondo (mochavivo)
    NumberAnimation { id: passa; target: root; property: "k"; to: 1; duration: Math.max(1, Theme.ms(1150) * rallenta); easing.type: Easing.InOutCubic
                      onFinished: api.finita() }
    SequentialAnimation { id: esce
        NumberAnimation { target: root; property: "vista"; to: 0; duration: Theme.ms(180); easing.type: Easing.OutCubic }
        ScriptAction { script: api.finita() } }

    component Pillola: Rectangle {
        // piena, non di vetro: nella foto c'è già la sua copia, che non si deve intravedere
        width: Math.ceil((riga.width + 32) / 2) * 2; height: 44; radius: 22
        color: Theme.crust
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        Accessible.role: Accessible.StaticText; Accessible.name: root.scritta
        Row {
            id: riga
            anchors.centerIn: parent; spacing: 12
            Shape {
                width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter
                rotation: root.giro; preferredRendererType: Shape.CurveRenderer
                ShapePath { fillColor: "transparent"; strokeColor: Qt.rgba(1, 1, 1, 0.08); strokeWidth: 2.5
                            PathAngleArc { centerX: 9; centerY: 9; radiusX: 7.5; radiusY: 7.5; startAngle: 0; sweepAngle: 360 } }
                ShapePath { fillColor: "transparent"; strokeColor: Theme.accent; strokeWidth: 2.5; capStyle: ShapePath.RoundCap
                            PathAngleArc { centerX: 9; centerY: 9; radiusX: 7.5; radiusY: 7.5; startAngle: -90; sweepAngle: 100 } }
            }
            Txt { text: root.scritta; size: 14; anchors.verticalCenter: parent.verticalCenter }
        }
    }

    // 1. la pillola da sola: non prende clic, si continua a usare il PC
    Instantiator {
        model: Qt.application.screens
        delegate: Window {
            required property var modelData
            screen: modelData
            width: 560; height: 44
            color: "transparent"
            flags: Qt.WindowTransparentForInput | Qt.FramelessWindowHint
            title: "Mocha cambio tema"
            required property int index
            visible: !root.coperto
            LayerShell.Window.screen: api.schermo(index)      // «screen» da solo non basta: finirebbero tutte sullo stesso monitor
            LayerShell.Window.scope: "mochaglass-cambio"
            LayerShell.Window.layer: LayerShell.Window.LayerOverlay
            LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
            LayerShell.Window.margins.bottom: root.sotto
            LayerShell.Window.exclusionZone: -1
            LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
            Pillola { anchors.horizontalCenter: parent.horizontalCenter; opacity: root.vista }
        }
    }

    // 2. la foto a tutto schermo, con la stessa pillola nello stesso punto
    Instantiator {
        model: root.foto.length ? Qt.application.screens : 0
        delegate: Window {
            id: telo
            required property var modelData
            required property int index
            property bool contata: false
            screen: modelData
            width: modelData.width; height: modelData.height
            color: "transparent"
            flags: Qt.FramelessWindowHint
            title: "Mocha cambio tema"
            visible: immagine.status === Image.Ready
            LayerShell.Window.screen: api.schermo(index)
            LayerShell.Window.scope: "mochaglass-cambio"
            LayerShell.Window.layer: LayerShell.Window.LayerOverlay
            LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
            LayerShell.Window.exclusionZone: -1
            LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
            onFrameSwapped: if (!contata) { contata = true; root.disegnate++
                if (root.disegnate === root.foto.length) { root.coperto = true; api.pronta() } }
            Item {
                id: prima
                anchors.fill: parent; visible: false; layer.enabled: true
                Image { id: immagine; anchors.fill: parent; source: root.foto[telo.index] || ""; cache: false; asynchronous: true }
                Pillola { anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - root.sotto - height }
            }
            ShaderEffect {
                anchors.fill: parent
                property var source: prima
                readonly property real k: root.k
                readonly property color orlo: root.orlo
                fragmentShader: "shader/scopri.frag.qsb"
            }
        }
    }
}
