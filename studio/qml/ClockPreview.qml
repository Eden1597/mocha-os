import QtQuick
import QtQuick.Effects

// Anteprima dell'orologio della scrivania: stessa resa del widget (mgclock) sopra il tuo sfondo.
Rectangle {
    id: pv
    property var v: ({})
    property color acc: "#b4befe"
    implicitHeight: width * 0.62
    radius: 14; clip: true; color: "#11111b"
    function o(k, d) { const x = pv.v["clock." + k]; return x !== undefined ? x : d }
    function pick(mode, custom, fallback) { return mode === "accent" ? pv.acc : mode === "custom" ? custom : fallback }
    property date now: new Date()
    Timer { interval: 1000; running: pv.visible; repeat: true; onTriggered: pv.now = new Date() }
    readonly property string fmt: o("format", "24")
    readonly property string hh: Qt.formatTime(now, fmt === "24" ? "HH" : "h")
    readonly property string mm: Qt.formatTime(now, "mm") + (o("seconds", false) ? ":" + Qt.formatTime(now, "ss") : "")
    readonly property string ap: fmt === "12ap" ? " " + Qt.formatTime(now, "AP") : ""
    readonly property color hourColor: pick(o("colorMode", "white"), o("color", "#ffffff"), "white")
    readonly property color minColor: { const m = o("minutesMode", "same"); return m === "same" ? hourColor : pick(m, o("minutesColor", "#b4befe"), hourColor) }
    readonly property color dateColor: pick(o("date.colorMode", "white"), o("date.color", "#cdd6f4"), Qt.rgba(1, 1, 1, 0.78))
    function day(d) {
        let s = d.toLocaleDateString(Qt.locale(), o("date.format", "dddd d MMMM"))
        const c = o("date.case", "capital")
        return c === "upper" ? s.toUpperCase() : c === "normal" ? s.toLowerCase() : s.charAt(0).toUpperCase() + s.slice(1)
    }

    Image { anchors.fill: parent; source: win.lockWall; fillMode: Image.PreserveAspectCrop; asynchronous: true
            sourceSize.width: 900 }
    // il widget sul desktop, in scala
    Item {
        id: box
        width: parent.width * 0.62; height: width * 230 / 560
        x: parent.width * 0.08; y: parent.height * 0.12
        readonly property bool stacked: pv.o("stacked", false)
        readonly property int px: Math.round(Math.min(box.height * (stacked ? 0.4 : 0.62),
                                                      box.width * (pv.o("seconds", false) ? 0.2 : 0.29)) * pv.o("size", 1.0))
        readonly property string al: pv.o("align", "left")
        Item {
            id: face
            anchors.fill: parent
            // ombra/bagliore come «layer» dell'orologio stesso: se l'anteprima passa per un attimo a dimensione
            // zero (cambio di pagina, finestra ridimensionata) si ridisegna da sola. Prima, con una sorgente
            // nascosta, l'orologio poteva sparire e non tornare piu'.
            layer.enabled: (pv.o("shadow", true) || pv.o("glow", false)) && width > 0 && height > 0
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: pv.o("glow", false) ? pv.acc : Qt.rgba(0, 0, 0, pv.o("shadowStrength", 0.45))
                shadowBlur: pv.o("glow", false) ? 1.0 : 0.7
                shadowVerticalOffset: pv.o("glow", false) ? 0 : 3
                autoPaddingEnabled: true
            }
            Rectangle {
                visible: pv.o("pill", false)
                x: col.x - 16; y: col.y - 10; width: col.width + 32; height: col.height + 20; radius: 20
                color: Qt.rgba(0.07, 0.07, 0.11, 0.45); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
            }
            Column {
                id: col
                width: Math.max(time.implicitWidth, d1.implicitWidth, d2.implicitWidth)
                x: box.al === "right" ? box.width - width - 4 : box.al === "center" ? (box.width - width) / 2 : 4
                y: pv.o("pill", false) ? 10 : 0
                opacity: pv.o("opacity", 1.0)
                Text {
                    id: d1
                    visible: pv.o("date.visible", true) && pv.o("date.position", "below") === "above"
                    width: col.width; horizontalAlignment: box.al === "right" ? Text.AlignRight : box.al === "center" ? Text.AlignHCenter : Text.AlignLeft
                    text: pv.day(pv.now); color: pv.dateColor
                    font.family: pv.o("date.font", "Inter"); font.weight: Font.Medium
                    font.pixelSize: Math.max(8, Math.round(box.px * pv.o("date.size", 0.19)))
                }
                Text {
                    id: time
                    width: col.width
                    horizontalAlignment: box.al === "right" ? Text.AlignRight : box.al === "center" ? Text.AlignHCenter : Text.AlignLeft
                    textFormat: Text.StyledText
                    text: "<font color='" + pv.hourColor + "'>" + pv.hh + "</font>" + (box.stacked ? "<br>" : ":")
                          + "<font color='" + pv.minColor + "'>" + pv.mm + "</font>" + pv.ap
                    color: pv.hourColor
                    lineHeight: box.stacked ? 0.82 : 1.0
                    font.family: pv.o("font", "Inter Display"); font.weight: pv.o("weight", 700)
                    font.pixelSize: box.px
                    font.letterSpacing: box.px * pv.o("spacing", -2.7) / 100
                    font.features: { "tnum": 1 }
                }
                Text {
                    id: d2
                    visible: pv.o("date.visible", true) && pv.o("date.position", "below") === "below"
                    width: col.width; horizontalAlignment: box.al === "right" ? Text.AlignRight : box.al === "center" ? Text.AlignHCenter : Text.AlignLeft
                    text: pv.day(pv.now); color: pv.dateColor
                    font.family: pv.o("date.font", "Inter"); font.weight: Font.Medium
                    font.pixelSize: Math.max(8, Math.round(box.px * pv.o("date.size", 0.19)))
                }
            }
        }
    }
}
