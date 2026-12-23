// Mocha OS: l'icona di un'app mentre cambia forma (vedi FormaIcone.qml)
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

Item {
    id: root
    property var forme: null
    property string app: ""
    property color accento: "white"
    readonly property bool copre: forme.inCorso && dopo.status === Image.Ready
    readonly property bool nostra: app.startsWith("mocha")
    // tessere intere prima e dopo il passaggio (Mocha Studio passa le sue)
    property string fontePrima: forme.primaTutte && app ? forme.cartella + "piene.prima/" + encodeURIComponent(app) + ".png?" + forme.giro : ""
    property string fonteDopo: app ? forme.cartella + "piene/" + encodeURIComponent(app) + ".png?" + forme.giro : ""

    Item {
        id: disegno
        anchors.fill: parent
        visible: false
        layer.enabled: true
        Image { id: prima; anchors.fill: parent; cache: false; smooth: true; mipmap: true
                source: root.fontePrima }
        Image { id: dopo; anchors.fill: parent; cache: false; smooth: true; mipmap: true
                source: root.fonteDopo
                opacity: prima.status === Image.Ready ? Math.min(1, Math.max(0, root.forme.x01)) : 1 }
    }
    Item {
        id: sagoma
        anchors.fill: parent
        visible: false
        layer.enabled: true; layer.smooth: true; layer.samples: 4
        Shape {
            width: 100; height: 100; transformOrigin: Item.TopLeft; scale: root.width / 100
            ShapePath { fillColor: "black"; strokeWidth: -1; PathPolyline { path: root.forme.contorno } }
        }
    }
    MultiEffect {
        anchors.fill: parent
        visible: root.copre
        source: disegno
        maskEnabled: true; maskSource: sagoma; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0
    }
    // gli strumenti di Mocha OS hanno il bordo nel colore d'accento
    Shape {
        visible: root.copre && root.nostra
        width: 100; height: 100; transformOrigin: Item.TopLeft; scale: root.width / 100
        layer.enabled: true; layer.samples: 4
        ShapePath { fillColor: "transparent"; strokeColor: root.accento; strokeWidth: 3.9; joinStyle: ShapePath.RoundJoin
                    PathPolyline { path: root.forme.contorno } }
    }
}
