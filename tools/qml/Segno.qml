import QtQuick
import QtQuick.Shapes
import Mocha
import "segni.js" as Segni

// Icona di un avviso, animata una volta sola quando arriva (parti()); poi resta ferma.
// Con un segno (vedi segni.js) il disegno si traccia da solo e fa il suo gesto; senza, resta l'icona o la foto
// di chi scrive, qualunque forma abbia: entra intera, con un'onda del suo colore, senza ritocchi al marchio.
// Animazioni spente (Theme.passo = 0): si vede subito il disegno finito.
Item {
    id: s
    property string segno: ""
    property string icona: ""
    property string immagine: ""          // foto o immagine dell'avviso
    property string iniziale: "?"         // se non c'è né icona né foto
    property color tinta: Theme.accent    // colore dell'app
    property real livello: -1             // batteria: 0-1, -1 = non si sa
    property int px: 40
    readonly property var d: Segni.SEGNI[segno] || null
    readonly property bool poca: segno === "batteria" && livello >= 0 && livello <= 0.2
    readonly property color colore: !d ? tinta : poca ? Theme.red : d.colore ? Theme[d.colore] : Theme.accent
    readonly property string moto: d && d.moto ? d.moto : ""
    // avanzamenti dell'animazione: a riposo valgono la figura finita
    property real ta: 1
    property real tb: 1
    property real gesto: 1
    property real onda: 1
    readonly property bool inCorso: anim.running
    implicitWidth: px; implicitHeight: px
    width: px; height: px

    function parti(attesa) {
        anim.stop()
        if (Theme.passo <= 0) { ta = tb = gesto = onda = 1; return }
        ta = tb = gesto = onda = 0
        pausa.duration = Math.max(0, attesa || 0)
        anim.start()
    }
    // il gesto, in gradi o in unità della griglia: finisce sempre a zero
    function dondolio(g) { return Math.sin(g * Math.PI * 4) * 16 * (1 - g) }
    readonly property real giro: moto === "gira" ? -360 * (1 - gesto) : moto === "dondola" ? dondolio(gesto) : 0
    readonly property real salto: moto === "cade" ? -5 * (1 - gesto) : moto === "sale" ? 4 * (1 - gesto) : 0

    SequentialAnimation {
        id: anim
        PauseAnimation { id: pausa }
        ParallelAnimation {
            NumberAnimation { target: s; property: "onda"; to: 1; duration: Theme.ms(620); easing.type: Easing.OutCubic }
            NumberAnimation { target: s; property: "ta"; to: 1; duration: Theme.ms(s.d ? 340 : 460); easing.type: s.d ? Easing.OutCubic : Easing.OutBack; easing.overshoot: 1.2 }
            SequentialAnimation {
                PauseAnimation { duration: Theme.ms(180) }
                NumberAnimation { target: s; property: "tb"; to: 1; duration: Theme.ms(240); easing.type: Easing.OutCubic }
            }
            SequentialAnimation {
                PauseAnimation { duration: Theme.ms(s.moto === "gira" || s.moto === "livello" ? 80 : 180) }
                NumberAnimation { target: s; property: "gesto"; to: 1
                    duration: Theme.ms(s.moto === "dondola" ? 760 : s.moto === "gira" || s.moto === "livello" ? 620 : 460)
                    easing.type: s.moto === "dondola" ? Easing.Linear : s.moto === "cade" || s.moto === "sale" ? Easing.OutBack : Easing.OutCubic
                    easing.overshoot: 1.2 }
            }
        }
    }

    // onda: un solo cerchio che si allarga e svanisce
    Rectangle {
        anchors.fill: parent; radius: width / 2; color: "transparent"
        visible: s.onda > 0 && s.onda < 1
        border.width: 1.5; border.color: s.colore
        opacity: 0.55 * (1 - s.onda); scale: 1 + 0.36 * s.onda
    }

    // ---- icona o foto di chi scrive
    Item {
        anchors.fill: parent; visible: !s.d
        scale: 0.7 + 0.3 * s.ta; opacity: Math.min(1, s.ta * 2)
        Rectangle { anchors.fill: parent; radius: width / 2; visible: foto.status !== Image.Ready
                    color: s.icona ? Theme.alpha(s.tinta, 0.22) : s.tinta }
        Image { id: foto; anchors.fill: parent; asynchronous: true; sourceSize.width: 96; sourceSize.height: 96
                source: s.immagine ? "image://round/" + s.immagine + "?r=0.5" : "" }
        Ico { anchors.centerIn: parent; visible: foto.status !== Image.Ready && !!s.icona; name: s.icona; px: Math.round(s.px * 0.6) }
        Txt { anchors.centerIn: parent; visible: foto.status !== Image.Ready && !s.icona
              text: s.iniziale.charAt(0).toUpperCase(); display: true; size: Math.round(s.px / 2); font.weight: Font.Black; color: Theme.crust }
    }

    // ---- segno disegnato, su una griglia di 24
    Loader {
        anchors.fill: parent; active: !!s.d
        sourceComponent: Item {
            Rectangle { anchors.fill: parent; radius: width / 2; color: Theme.alpha(s.colore, 0.22) }
            Item {
                id: griglia
                width: 24; height: 24; anchors.centerIn: parent
                scale: s.px * 0.72 / 24
                readonly property bool tutto: s.d.su === "tutto"
                transform: [
                    Rotation { origin.x: 12; origin.y: s.moto === "dondola" ? 5 : 12; angle: griglia.tutto ? s.giro : 0 },
                    Translate { y: griglia.tutto ? s.salto : 0 }
                ]
                Rectangle {      // livello della batteria: solo se si conosce
                    visible: s.moto === "livello" && s.livello >= 0
                    x: 6.4; y: 10; height: 4; radius: 1
                    width: Math.max(1.2, 9.2 * (s.livello + ((s.poca ? 1 : 0) - s.livello) * (1 - s.gesto)))
                    color: s.colore; opacity: s.tb
                }
                Tratto { percorso: s.d.a || ""; fine: s.ta }
                Tratto { percorso: s.d.b || ""; fine: s.tb
                    transform: [
                        Rotation { origin.x: 12; origin.y: 12; angle: s.d.su === "b" ? s.giro : 0 },
                        Translate { y: s.d.su === "b" ? s.salto : 0 }
                    ]
                }
            }
        }
    }

    component Tratto: Shape {
        id: t
        property string percorso: ""
        property real fine: 1
        width: 24; height: 24
        visible: percorso !== "" && fine > 0.001
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: s.colore; strokeWidth: 1.9; fillColor: "transparent"
            capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            trim.end: t.fine
            PathSvg { path: t.percorso }
        }
    }
}
