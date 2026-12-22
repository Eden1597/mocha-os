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
    Rectangle {
        id: shape
        anchors.fill: parent; radius: g.radius
        color: Qt.tint(Qt.rgba(0.094, 0.094, 0.145, g.sfocato ? Math.min(g.velo, g.opacityLevel) : g.opacityLevel), Theme.alpha(Theme.accent, g.strength))
        layer.enabled: g.shadow
        layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#aa000000"; shadowBlur: 1.0; blurMax: g.ariaOmbra; shadowVerticalOffset: 2; autoPaddingEnabled: true }
    }
    Rectangle {   // luce sul bordo alto
        anchors.fill: parent; radius: g.radius; color: "transparent"
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.05) }
            GradientStop { position: 0.35; color: "transparent" }
        }
    }
    // il contenuto entra con una piccola salita in dissolvenza (la finestra la anima KWin)
    Item { id: inner; anchors.fill: parent; anchors.margins: g.padding
        opacity: 0
        transform: Translate { id: rise; y: 12 }
        Component.onCompleted: enter.start()
        ParallelAnimation { id: enter
            NumberAnimation { target: inner; property: "opacity"; to: 1; duration: Theme.ms(300); easing.type: Easing.OutCubic }
            NumberAnimation { target: rise; property: "y"; to: 0; duration: Theme.ms(420); easing.type: Easing.OutCubic } } }
}
