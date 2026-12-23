import QtQuick
import QtQuick.Shapes

// Quadrante con le lancette. Il modello decide fondo e segni; le lancette sono sempre piene e arrotondate.
Item {
    id: t
    required property var quadro
    readonly property string modello: quadro.modello
    readonly property real d: quadro.px
    readonly property int ore: quadro.now.getHours() % 12
    readonly property int minuti: quadro.now.getMinutes()
    readonly property bool pieno: modello === "petalo"          // fondo d'accento: tutto il resto è scuro
    readonly property color cOre: pieno ? quadro.scuro : quadro.hourColor
    readonly property color cMin: pieno ? quadro.scuro : quadro.minColor
    implicitWidth: d
    implicitHeight: d
    Accessible.role: Accessible.StaticText
    Accessible.name: quadro.hh + ":" + quadro.mm

    // punti di una forma chiusa attorno al centro: raggio(a) dice la distanza a ogni angolo
    function forma(raggio) {
        const p = []
        for (let i = 0; i <= 240; i++) {
            const a = i / 240 * 2 * Math.PI, r = raggio(a)
            p.push(Qt.point(d / 2 + r * Math.sin(a), d / 2 - r * Math.cos(a)))
        }
        return p
    }
    // distanza dal centro al bordo di un quadrato molto arrotondato (superellisse)
    function rQuadro(a, r) { return r / Math.pow(Math.pow(Math.abs(Math.sin(a)), 4.5) + Math.pow(Math.abs(Math.cos(a)), 4.5), 1 / 4.5) }

    Item {
        id: disco
        width: t.d; height: t.d
        x: t.quadro.al === "right" ? t.width - width : t.quadro.al === "center" ? (t.width - width) / 2 : 0

        // ---- fondo
        Rectangle {
            visible: ["vetro", "numeri", "anello"].indexOf(t.modello) >= 0
            anchors.fill: parent; radius: width / 2
            color: t.quadro.vetro; border.width: 1; border.color: t.quadro.bordo
        }
        Loader {
            active: t.modello === "petalo" || t.modello === "quadrato"
            anchors.fill: parent
            sourceComponent: Shape {
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    fillColor: t.pieno ? t.quadro.acc : t.quadro.vetro
                    strokeColor: t.pieno ? "transparent" : t.quadro.bordo; strokeWidth: t.pieno ? -1 : 1
                    PathPolyline {
                        path: t.pieno ? t.forma(a => t.d * (0.472 + 0.026 * Math.cos(10 * a)))
                                      : t.forma(a => t.rQuadro(a, t.d * 0.495))
                    }
                }
            }
        }
        // ---- anello dei minuti
        Loader {
            active: t.modello === "anello"
            anchors.fill: parent
            sourceComponent: Shape {
                id: anello
                preferredRendererType: Shape.CurveRenderer
                readonly property real spesso: t.d * 0.07
                property real arco: t.minuti * 6
                Behavior on arco { enabled: t.quadro.passo > 0; NumberAnimation { duration: 240 * t.quadro.passo; easing.type: Easing.OutCubic } }
                ShapePath {
                    fillColor: "transparent"; strokeColor: Qt.rgba(1, 1, 1, 0.08); strokeWidth: anello.spesso
                    PathAngleArc { centerX: t.d / 2; centerY: t.d / 2; radiusX: t.d * 0.42; radiusY: radiusX; startAngle: 0; sweepAngle: 360 }
                }
                ShapePath {
                    fillColor: "transparent"; strokeColor: t.quadro.acc; strokeWidth: anello.spesso; capStyle: ShapePath.RoundCap
                    PathAngleArc { centerX: t.d / 2; centerY: t.d / 2; radiusX: t.d * 0.42; radiusY: radiusX; startAngle: -90; sweepAngle: Math.max(0.1, anello.arco) }
                }
            }
        }

        // ---- segni delle ore
        Repeater {
            model: t.modello === "anello" ? 0 : 12
            Item {
                id: segno
                required property int index
                readonly property bool quarto: index % 3 === 0
                readonly property bool tondo: t.modello === "punti" || t.modello === "numeri" || t.modello === "petalo"
                readonly property bool cifra: t.modello === "numeri" && quarto
                readonly property bool attuale: t.modello === "punti" && index === t.ore
                readonly property real ang: index * Math.PI / 6
                readonly property real r: t.modello === "quadrato" ? t.rQuadro(ang, t.d * 0.415)
                                        : t.modello === "petalo" ? t.d * 0.385 : t.modello === "numeri" ? t.d * (quarto ? 0.375 : 0.405)
                                        : t.modello === "punti" ? t.d * 0.455 : t.d * 0.42
                x: t.d / 2 + r * Math.sin(ang); y: t.d / 2 - r * Math.cos(ang)
                Rectangle {
                    visible: !segno.cifra && !(t.modello === "petalo" && !segno.quarto)
                    anchors.centerIn: parent
                    width: t.d * (segno.attuale ? 0.075 : segno.tondo ? (segno.quarto ? 0.04 : 0.028) : segno.quarto ? 0.026 : 0.018)
                    height: segno.tondo ? width : t.d * (segno.quarto ? 0.075 : 0.045)
                    radius: width / 2
                    rotation: segno.tondo ? 0 : segno.index * 30
                    color: t.pieno ? Qt.alpha(t.quadro.scuro, 0.55) : segno.attuale ? t.quadro.acc : Qt.rgba(1, 1, 1, t.modello === "punti" ? 0.9 : segno.quarto ? 0.8 : 0.4)
                }
                Text {
                    visible: segno.cifra
                    anchors.centerIn: parent
                    text: segno.index === 0 ? "12" : segno.index
                    color: "white"
                    font.family: t.quadro.fontOra.family; font.weight: Font.DemiBold; font.pixelSize: Math.max(1, t.d * 0.125)
                }
            }
        }

        // ---- lancette
        component Lancetta: Item {
            id: l
            property real lunga
            property real larga
            property color tinta
            property real gradi
            property bool ferma: false
            anchors.fill: parent
            rotation: gradi
            // dalla parte più corta: da 59 a 0 minuti va avanti, non torna indietro
            Behavior on rotation {
                enabled: t.quadro.passo > 0 && !l.ferma
                RotationAnimation { direction: RotationAnimation.Shortest; duration: 240 * t.quadro.passo; easing.type: Easing.OutCubic }
            }
            Rectangle {
                width: t.d * l.larga; height: t.d * l.lunga + width / 2; radius: width / 2
                x: (t.d - width) / 2; y: t.d / 2 - t.d * l.lunga
                color: l.tinta
                antialiasing: true
            }
        }
        readonly property real lOre: t.modello === "anello" ? 0.2 : t.modello === "numeri" ? 0.21 : 0.24
        readonly property real lMin: t.modello === "anello" ? 0.31 : t.modello === "numeri" ? 0.31 : t.modello === "petalo" ? 0.33 : t.modello === "punti" ? 0.38 : 0.35
        readonly property real grosse: t.modello === "petalo" || t.modello === "punti" ? 1.35 : 1
        Lancetta { lunga: disco.lMin; larga: 0.042 * disco.grosse; tinta: t.cMin; gradi: t.minuti * 6 }
        Lancetta { lunga: disco.lOre; larga: 0.062 * disco.grosse; tinta: t.cOre; gradi: t.ore * 30 + t.minuti * 0.5 }
        Lancetta { visible: t.quadro.secondi; lunga: disco.lMin + (t.modello === "numeri" ? -0.01 : 0.02); larga: 0.014; ferma: true
                   tinta: t.pieno ? t.quadro.scuro : t.quadro.acc; gradi: t.quadro.now.getSeconds() * 6 }
        Rectangle {
            anchors.centerIn: parent
            width: t.d * 0.03 * disco.grosse; height: width; radius: width / 2
            color: t.pieno ? t.quadro.acc : t.quadro.scuro
        }
    }
}
