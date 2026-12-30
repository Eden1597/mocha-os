import QtQuick
import QtQuick.Effects

// Superficie di vetro: scura, leggermente tinta d'accento, con lo sfondo sfocato dietro (KWin, come kitty), bordo luminoso e ombra.
Item {
    id: g
    property real radius: Theme.radius
    property real strength: 0.10
    property real opacityLevel: 0.90
    property bool shadow: typeof mtShot === "undefined" || !mtShot
    default property alias content: inner.data
    property real padding: 20
    // con la sfocatura il vetro lascia vedere di più; senza (KWin non disponibile) resta coprente come `opacityLevel`
    readonly property bool sfocato: typeof vetri !== "undefined" && vetri !== null && vetri.attivo
    property real velo: 0.76
    Component.onCompleted: if (sfocato) vetri.aggiungi(g)
    // l'ombra sta nel margine trasparente della finestra: più larga verrebbe tagliata dritta
    property real ariaOmbra: anchors.margins > 0 ? Math.max(6, anchors.margins - 2) : 32
    // Luce vera (sfocato.py): da che parte arriva la luce dello sfondo. `lume` 0: nessuna luce, tutto come sempre
    property real lume: 0
    property real luceX: 0                 // verso della luce, lungo al massimo 1
    property real luceY: 0
    property color luceColore: "white"
    readonly property real spinta: Math.min(6, ariaOmbra / 2)       // l'ombra non deve uscire dalla finestra
    Behavior on lume { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
    Behavior on luceX { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
    Behavior on luceY { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
    Rectangle {
        id: shape
        anchors.fill: parent; radius: g.radius
        color: Qt.tint(Qt.rgba(0.094, 0.094, 0.145, g.sfocato ? Math.min(g.velo, g.opacityLevel) : g.opacityLevel), Theme.alpha(Theme.accent, g.strength))
        layer.enabled: g.shadow
        layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#aa000000"; shadowBlur: 1.0; blurMax: g.ariaOmbra - (g.lume > 0 ? g.spinta : 0)
            shadowHorizontalOffset: -g.luceX * g.spinta * g.lume; shadowVerticalOffset: 2 * (1 - g.lume) - g.luceY * g.spinta * g.lume; autoPaddingEnabled: true }
    }
    Rectangle {   // luce sul bordo alto
        anchors.fill: parent; radius: g.radius; color: "transparent"
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.05) }
            GradientStop { position: 0.35; color: "transparent" }
        }
    }
    Loader {
        anchors.fill: parent; active: g.lume > 0 && g.radius > 0
        sourceComponent: ShaderEffect {
            readonly property real lungo: Math.hypot(g.luceX, g.luceY)
            property real raggio: g.radius
            property real verso: Math.min(1, lungo * 2)
            property real forza: g.lume
            property size misura: Qt.size(width, height)
            property point n: lungo > 0.001 ? Qt.point(g.luceX / lungo, g.luceY / lungo) : Qt.point(0, 0)
            property color tinta: g.luceColore
            fragmentShader: Qt.resolvedUrl("luce/filo.frag.qsb")
        }
    }
    // il contenuto entra con una piccola salita in dissolvenza (la finestra la anima KWin)
    Item { id: inner; anchors.fill: parent; anchors.margins: g.padding
        opacity: 0
        transform: Translate { id: rise; y: 12 }
        Component.onCompleted: enter.start()
        ParallelAnimation { id: enter
            NumberAnimation { target: inner; property: "opacity"; to: 1; duration: Theme.ms(240); easing.type: Easing.OutCubic }
            NumberAnimation { target: rise; property: "y"; to: 0; duration: Theme.ms(340); easing.type: Easing.OutCubic } } }
}
