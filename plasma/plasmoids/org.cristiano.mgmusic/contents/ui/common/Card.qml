import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Effects
import QtCore
import org.kde.plasma.plasmoid

// Superficie dei widget Mocha OS: tonale (MD3), angoli ampi (stile widget iOS), ombra morbida.
// `tint` colora leggermente la superficie; `from`/`to` la sostituiscono con una sfumatura piena.
Item {
    id: card
    property color tint: "#b4befe"
    property color from: "transparent"
    property color to: "transparent"
    readonly property bool gradientFill: from.a > 0
    property real radius: 26 * scale
    property real scale: 1
    property real strength: 0.14            // quanto l'accento colora la superficie
    property real inset: 9                  // margine trasparente: distanza uguale tra widget vicini
    default property alias content: inner.data
    // stile scelto in Mocha Studio › Widget del desktop (~/.config/mochaglass/widget-stile.json):
    // "*" vale per tutti, poi le regole del singolo widget (clic destro › Personalizza)
    property var styles: ({})
    readonly property var st: Object.assign({}, styles["*"] || {}, styles[Plasmoid.pluginName] || {})
    // stili: vetro (scuro), fumo (vetro chiaro), colore (accento), pieno (senza trasparenza), nudo (senza sfondo)
    readonly property string sty: st.stile || "vetro"
    // opzioni del widget scelte in Mocha Studio (stesso file, sezione "opt", per chiave breve: "system", "photos"…)
    readonly property string chiave: Plasmoid.pluginName.replace("org.cristiano.mg", "")
    readonly property var opt: (styles.opt || {})[chiave] || ({})
    readonly property real see: st.trasparenza !== undefined ? st.trasparenza : 0.13
    readonly property real effStrength: sty === "colore" ? Math.max(strength, 0.45) : sty === "pieno" ? strength * 0.6 : strength
    readonly property real effRadius: st.raggio !== undefined ? st.raggio * scale : radius
    readonly property color surface: sty === "nudo" ? "transparent"
        : sty === "pieno" ? Qt.tint(Qt.rgba(0.118, 0.118, 0.18, 1), Qt.alpha(tint, effStrength))
        : sty === "fumo" ? Qt.tint(Qt.rgba(0.36, 0.37, 0.47, (1 - see) * 0.6), Qt.alpha(tint, effStrength * 0.6))
        : Qt.tint(Qt.rgba(0.094, 0.094, 0.145, 1 - see), Qt.alpha(tint, effStrength))
    function loadStyle() {
        const x = new XMLHttpRequest()
        x.open("GET", StandardPaths.writableLocation(StandardPaths.ConfigLocation) + "/mochaglass/widget-stile.json")
        x.onreadystatechange = function () {
            if (x.readyState !== XMLHttpRequest.DONE) return
            try { const v = JSON.parse(x.responseText || "{}"); if (JSON.stringify(v) !== JSON.stringify(card.styles)) card.styles = v } catch (e) {}
        }
        x.send()
    }
    Timer { interval: 3000; running: true; repeat: true; triggeredOnStart: true; onTriggered: card.loadStyle() }
    property alias backdrop: back.data      // strati sotto il contenuto (es. copertina sfocata)

    // al passaggio del mouse la scheda si alza appena: si capisce che si puo' toccare
    HoverHandler { id: hov }
    property real lift: hov.hovered ? -3 * card.scale : 0
    Behavior on lift { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
    Item { id: frame; anchors.fill: parent; anchors.margins: card.inset; anchors.topMargin: card.inset + card.lift; anchors.bottomMargin: card.inset - card.lift }
    Rectangle {
        id: shape
        anchors.fill: frame; radius: card.effRadius
        color: card.surface
        gradient: card.gradientFill && card.sty !== "nudo" ? grad : null
        Gradient {
            id: grad; orientation: Gradient.Vertical
            GradientStop { position: 0; color: card.from }
            GradientStop { position: 1; color: card.to }
        }
        layer.enabled: true
        layer.effect: MultiEffect {
            shadowEnabled: card.st.ombra !== false && card.sty !== "nudo"; shadowColor: "#99000000"; shadowBlur: 0.9; shadowVerticalOffset: 6 * card.scale
            autoPaddingEnabled: true
        }
    }
    // strati interni ritagliati sulla forma arrotondata
    Item {
        id: clip; anchors.fill: frame; visible: back.children.length > 0
        layer.enabled: visible
        layer.effect: MultiEffect { maskEnabled: true; maskSource: maskShape; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0 }
        Item { id: back; anchors.fill: parent }
    }
    Rectangle { id: maskShape; anchors.fill: frame; radius: card.effRadius; visible: false; layer.enabled: true; layer.smooth: true }
    // luce sul bordo alto, come una lastra
    Rectangle {
        anchors.fill: frame; radius: card.effRadius; color: "transparent"
        border.width: card.sty === "nudo" ? 0 : 1; border.color: Qt.rgba(1, 1, 1, card.sty === "fumo" ? 0.18 : 0.07)
    }
    Item { id: inner; anchors.fill: frame; anchors.margins: 16 * card.scale }
}
