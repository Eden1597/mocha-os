import QtQuick
import QtCore
import QtQuick.Effects
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as MgRun
import "common"

// Orologio grande della scrivania: «09:41» e sotto «Lunedì 14 dicembre», con un'ombra morbida
// perché si legga su ogni sfondo. Le dimensioni seguono quelle del widget.
// Lo stile (carattere, colori, formato, data, allineamento, effetti) si sceglie in
// Mocha Studio › Orologio della scrivania, che scrive ~/.config/mochaglass/orologio.json:
// qui si rilegge ogni 2 secondi, quindi i cambi si vedono subito.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: "Personalizza…"; icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Orologio della scrivania\" --widget=org.cristiano.mgclock #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    preferredRepresentation: fullRepresentation
    property date now: new Date()
    property var s: ({})
    property string _raw: ""
    Accent { id: accent }
    function o(k, d) { return root.s[k] !== undefined ? root.s[k] : d }

    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }
    Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            const x = new XMLHttpRequest()
            try {
                x.open("GET", StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.config/mochaglass/orologio.json", false)
                x.send()
                const t = (x.responseText || "").trim()
                if (t && t !== root._raw) { root._raw = t; root.s = JSON.parse(t) }
            } catch (e) {}
        }
    }

    function day(d) {
        let s = d.toLocaleDateString(Qt.locale(), o("date.format", "dddd d MMMM"))
        const c = o("date.case", "capital")
        return c === "upper" ? s.toUpperCase() : c === "normal" ? s.toLowerCase() : s.charAt(0).toUpperCase() + s.slice(1)
    }
    function pick(mode, custom, fallback) {
        return mode === "accent" ? accent.color : mode === "custom" ? custom : fallback
    }
    readonly property string fmt: o("format", "24")
    readonly property string hh: Qt.formatTime(now, fmt === "24" ? "HH" : "h")
    readonly property string mm: Qt.formatTime(now, "mm") + (o("seconds", false) ? ":" + Qt.formatTime(now, "ss") : "")
    readonly property string ap: fmt === "12ap" ? " " + Qt.formatTime(now, "AP") : ""
    readonly property color hourColor: pick(o("colorMode", "white"), o("color", "#ffffff"), "white")
    readonly property color minColor: { const m = o("minutesMode", "same"); return m === "same" ? hourColor : pick(m, o("minutesColor", "#b4befe"), hourColor) }
    readonly property color dateColor: pick(o("date.colorMode", "white"), o("date.color", "#cdd6f4"), Qt.rgba(1, 1, 1, 0.78))

    fullRepresentation: Item {
        id: box
        Layout.minimumWidth: 320; Layout.minimumHeight: 150
        Layout.preferredWidth: 560; Layout.preferredHeight: 230
        readonly property bool stacked: root.o("stacked", false)
        readonly property int px: Math.round(Math.min(box.height * (stacked ? 0.4 : 0.62),
                                                      box.width * (root.o("seconds", false) ? 0.2 : 0.29)) * root.o("size", 1.0))
        readonly property string al: root.o("align", "left")

        Item {
            id: face
            anchors.fill: parent
            // ombra come «layer» dell'orologio: si ridisegna da sola se il widget passa per un attimo a
            // dimensione zero (monitor spento e riacceso), invece di sparire
            layer.enabled: (root.o("shadow", true) || root.o("glow", false)) && width > 0 && height > 0
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: root.o("glow", false) ? accent.color : Qt.rgba(0, 0, 0, root.o("shadowStrength", 0.45))
                shadowBlur: root.o("glow", false) ? 1.0 : 0.7
                shadowVerticalOffset: root.o("glow", false) ? 0 : 3; shadowHorizontalOffset: 0
                autoPaddingEnabled: true
            }
            Rectangle {     // sfondo di vetro (facoltativo)
                visible: root.o("pill", false)
                x: col.x - 24; y: col.y - 14; width: col.width + 48; height: col.height + 28; radius: 28
                color: Qt.rgba(0.07, 0.07, 0.11, 0.45); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
            }
            Column {
                id: col
                width: Math.max(time.implicitWidth, d1.implicitWidth, d2.implicitWidth)
                x: box.al === "right" ? box.width - width - 4 : box.al === "center" ? (box.width - width) / 2 : 4
                y: root.o("pill", false) ? 14 : 0
                opacity: root.o("opacity", 1.0)
                Text {
                    id: d1
                    visible: root.o("date.visible", true) && root.o("date.position", "below") === "above"
                    width: col.width; horizontalAlignment: box.al === "right" ? Text.AlignRight : box.al === "center" ? Text.AlignHCenter : Text.AlignLeft
                    leftPadding: box.al === "left" ? 4 : 0
                    text: root.day(root.now); color: root.dateColor
                    font.family: root.o("date.font", "Inter"); font.weight: Font.Medium
                    font.pixelSize: Math.max(10, Math.round(box.px * root.o("date.size", 0.19)))
                }
                Text {
                    id: time
                    width: col.width
                    horizontalAlignment: box.al === "right" ? Text.AlignRight : box.al === "center" ? Text.AlignHCenter : Text.AlignLeft
                    textFormat: Text.StyledText
                    text: "<font color='" + root.hourColor + "'>" + root.hh + "</font>" + (box.stacked ? "<br>" : ":")
                          + "<font color='" + root.minColor + "'>" + root.mm + "</font>" + root.ap
                    color: root.hourColor
                    lineHeight: box.stacked ? 0.82 : 1.0
                    font.family: root.o("font", "Inter Display"); font.weight: root.o("weight", 700)
                    font.pixelSize: box.px
                    font.letterSpacing: box.px * root.o("spacing", -2.7) / 100
                    font.features: { "tnum": 1 }
                }
                Text {
                    id: d2
                    visible: root.o("date.visible", true) && root.o("date.position", "below") === "below"
                    width: col.width; horizontalAlignment: box.al === "right" ? Text.AlignRight : box.al === "center" ? Text.AlignHCenter : Text.AlignLeft
                    leftPadding: box.al === "left" ? 4 : 0
                    text: root.day(root.now); color: root.dateColor
                    font.family: root.o("date.font", "Inter"); font.weight: Font.Medium
                    font.pixelSize: Math.max(10, Math.round(box.px * root.o("date.size", 0.19)))
                }
            }
        }
        // suggerimento intelligente: spegnimento programmato, cambio dell'ora legale, ore piccole
        Hint { chiave: "clock" }
    }
}
