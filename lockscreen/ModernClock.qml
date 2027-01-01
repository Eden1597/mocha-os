import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "MochaStyleData.js" as MS
import "Lingua.js" as Lingua

// Mocha OS: orologio della lockscreen, regolabile da Mocha Studio.
// Ogni valore arriva da MochaStyleData.js (st); se manca si usa il ripiego scritto qui.
// Mantiene id "clock" e la compatibilità con WallpaperFader (il genitore gli dà "shadow").
ColumnLayout {
    id: clock
    spacing: 0

    property var st: MS.s
    property color accentOverride: "transparent"   // l'anteprima dello Studio passa l'accento
    function v(k, d) { const x = st ? st[k] : undefined; return (x === undefined || x === null) ? d : x }

    property date now: new Date()
    // A schermo spento non arrivano più fotogrammi: niente animazioni e un passo ogni 15 secondi. Il primo che torna lo risveglia.
    property bool acceso: true
    property bool fotogramma: true
    Timer { interval: clock.acceso ? 1000 : 15000; running: true; repeat: true; triggeredOnStart: true; onTriggered: clock.now = new Date() }
    Timer {
        interval: 5000; repeat: true; running: clock.acceso && clock.Window.window !== null
        onRunningChanged: clock.fotogramma = true
        onTriggered: {
            clock.acceso = clock.fotogramma
            clock.fotogramma = false
            clock.Window.window.update()              // anche se non cambia niente, un fotogramma da aspettare c'è
        }
    }
    Connections {
        target: clock.Window.window
        function onFrameSwapped() {
            clock.fotogramma = true
            if (!clock.acceso) { clock.acceso = true; clock.now = new Date() }
        }
    }

    readonly property color accent: accentOverride.a > 0 ? accentOverride : Kirigami.Theme.focusColor
    readonly property color hoursColor: v("clock_hoursColor", "#cdd6f4")
    readonly property string minutesMode: v("clock_minutesMode", "gradient")
    readonly property bool gradMinutes: minutesMode === "gradient"
    readonly property bool gradHours: gradMinutes && v("clock_gradientHours", false)
    readonly property color minutesColor: minutesMode === "accent" ? accent
                                         : minutesMode === "custom" ? v("clock_minutesColor", "#cdd6f4") : hoursColor
    readonly property color gradFrom: v("clock_gradientFrom", "#cdd6f4")
    readonly property color gradTo: v("clock_gradientToMode", "accent") === "accent" ? accent : v("clock_gradientTo", "#80d7f0")
    readonly property int hAlign: { const a = v("clock_align", "center"); return a === "left" ? Qt.AlignLeft : a === "right" ? Qt.AlignRight : Qt.AlignHCenter }
    function colorFor(mode, custom) { return mode === "accent" ? accent : mode === "custom" ? custom : hoursColor }

    // ---- ore e minuti nel formato scelto
    readonly property string fmt: v("clock_format", "24")
    readonly property int h24: now.getHours()
    readonly property string hoursText: fmt === "24" ? (h24 < 10 ? "0" : "") + h24 : String(h24 % 12 || 12)
    readonly property string minutesText: Qt.formatTime(now, "mm")
    readonly property string ampm: fmt === "12ap" ? (h24 < 12 ? "AM" : "PM") : ""

    opacity: v("clock_opacity", 1)

    // ---- entrata (all'apertura della lockscreen); "none" = nessun livello in più
    readonly property string enterFx: v("clock_enterFx", "none")
    property real enterK: 1
    function playEnter() { if (enterFx !== "none") enterAnim.restart() }
    onEnterFxChanged: playEnter()
    Component.onCompleted: playEnter()
    NumberAnimation { id: enterAnim; target: clock; property: "enterK"; from: 0; to: 1; duration: 900 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
    // verso l'isola (Continuo.qml): 0 al suo posto, 1 grande quanto l'ora dell'isola e al suo posto, in alto al centro
    property real verso: 0
    property real versoX: 0
    property real versoY: 0
    readonly property real mezzoY: transformOrigin === Item.Bottom ? height - height * scale / 2 : height / 2
    transform: [
        Scale { origin.x: clock.width / 2; origin.y: clock.mezzoY
                xScale: clock.verso > 0 ? Math.pow(17 / Math.max(17, clock.v("clock_size", 196) * clock.scale), clock.verso) : 1; yScale: xScale },
        Translate { x: clock.verso * (clock.versoX - clock.x - clock.width / 2); y: clock.verso * (clock.versoY - clock.y - clock.mezzoY) },
        Translate { y: clock.enterFx === "slide" ? (1 - clock.enterK) * 70 : 0 },
        Scale { origin.x: clock.width / 2; origin.y: clock.height / 2
                xScale: clock.enterFx === "zoom" ? 0.8 + 0.2 * clock.enterK : 1; yScale: xScale }
    ]
    layer.enabled: enterFx !== "none" && enterK < 1
    layer.effect: clock.enterFx === "blur" ? blurFx : fadeFx
    Component { id: fadeFx; ShaderEffect { property variant source; opacity: clock.enterK } }
    Component { id: blurFx; FastBlur { radius: (1 - clock.enterK) * 48; opacity: Math.min(1, clock.enterK * 1.6) } }

    // testo dell'ora, pieno o sfumato
    component TimeText: Item {
        id: tt
        property string text
        property bool grad: false
        property color solid: clock.hoursColor
        property real sizeFactor: 1
        implicitWidth: label.implicitWidth
        implicitHeight: label.implicitHeight
        Text {
            id: label
            text: tt.text
            color: tt.solid
            visible: !tt.grad
            font.family: clock.v("clock_font", "Inter Display")
            font.weight: clock.v("clock_weight", 800)
            font.pixelSize: Math.round(clock.v("clock_size", 196) * tt.sizeFactor)
            font.letterSpacing: clock.v("clock_spacing", -7) * tt.sizeFactor
            font.italic: clock.v("clock_italic", false)
            font.features: clock.v("clock_tabular", true) ? { "tnum": 1 } : {}
        }
        LinearGradient {
            anchors.fill: parent
            source: label
            visible: tt.grad
            readonly property string dir: clock.v("clock_gradientDir", "down")
            readonly property real a: clock.v("clock_gradientStart", 0.15)
            readonly property real b: clock.v("clock_gradientEnd", 0.9)
            start: dir === "down" ? Qt.point(0, height * a) : dir === "up" ? Qt.point(0, height * b)
                 : dir === "right" ? Qt.point(width * a, 0) : dir === "left" ? Qt.point(width * b, 0)
                 : Qt.point(width * a, height * a)
            end: dir === "down" ? Qt.point(0, height * b) : dir === "up" ? Qt.point(0, height * a)
               : dir === "right" ? Qt.point(width * b, 0) : dir === "left" ? Qt.point(width * a, 0)
               : Qt.point(width * b, height * b)
            gradient: Gradient {
                GradientStop { position: 0; color: clock.gradFrom }
                GradientStop { position: 1; color: clock.gradTo }
            }
        }
    }

    // data (sopra o sotto l'ora)
    component DateLine: Rectangle {
        id: dl
        Layout.alignment: clock.hAlign
        // sugli schermi piccoli l'orologio si rimpicciolisce per far posto alla password: la data non scende sotto i 12 pixel
        readonly property bool sopra: clock.v("date_position", "above") === "above"
        scale: clock.scale > 0 ? Math.max(1, Math.min(2.4, 12 / (clock.v("date_size", 15) * clock.scale))) : 1
        transformOrigin: clock.hAlign === Qt.AlignLeft ? (sopra ? Item.BottomLeft : Item.TopLeft)
                       : clock.hAlign === Qt.AlignRight ? (sopra ? Item.BottomRight : Item.TopRight) : (sopra ? Item.Bottom : Item.Top)
        readonly property bool pill: clock.v("date_pill", true)
        readonly property string cs: clock.v("date_case", "upper")
        implicitWidth: dateText.implicitWidth + (pill ? 2 * clock.v("date_pillPadX", 20) : 0)
        implicitHeight: pill ? clock.v("date_pillHeight", 38) : dateText.implicitHeight
        radius: Math.min(height / 2, clock.v("date_pillRadius", 19))
        color: pill ? clock.v("date_pillColor", "#6b12121c") : "transparent"
        border.width: pill ? clock.v("date_pillBorder", 1) : 0
        border.color: clock.v("date_pillBorderColor", "#1affffff")
        Rectangle {
            visible: clock.v("date_underline", true)
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: dl.pill ? 1 : -4 }
            width: parent.width * clock.v("date_underlineWidth", 0.32); height: 2; radius: 1
            color: clock.accent; opacity: 0.8
        }
        Text {
            id: dateText
            anchors.centerIn: parent
            text: {
                const t = Qt.locale(Lingua.regione()).toString(clock.now, Lingua.t(clock.v("date_format", Lingua.t("dddd d MMMM"))))
                return dl.cs === "upper" ? t.toUpperCase() : dl.cs === "capital" ? t.charAt(0).toUpperCase() + t.slice(1) : t
            }
            color: clock.colorFor(clock.v("date_colorMode", "accent") === "text" ? "hours" : clock.v("date_colorMode", "accent"),
                                  clock.v("date_color", "#b4befe"))
            font.family: clock.v("date_font", "Inter")
            font.weight: clock.v("date_weight", 600)
            font.pixelSize: clock.v("date_size", 15)
            font.letterSpacing: clock.v("date_spacing", 4)
        }
    }

    DateLine {
        visible: clock.v("date_visible", true) && clock.v("date_position", "above") === "above"
        Layout.bottomMargin: clock.v("date_gap", -4)
    }

    // ---- ore : minuti
    Item {
        id: timeBox
        Layout.alignment: clock.hAlign
        implicitWidth: timeRow.implicitWidth
        implicitHeight: timeRow.implicitHeight
        readonly property string anim: clock.v("clock_anim", "none")
        transform: Translate { id: floatT; y: 0 }
        SequentialAnimation on opacity {
            running: timeBox.anim === "breathe" && clock.acceso; loops: Animation.Infinite
            onRunningChanged: if (!running) timeBox.opacity = 1
            NumberAnimation { from: 1; to: 0.78; duration: 3200; easing.type: Easing.InOutSine }
            NumberAnimation { from: 0.78; to: 1; duration: 3200; easing.type: Easing.InOutSine }
        }
        SequentialAnimation {
            running: timeBox.anim === "float" && clock.acceso; loops: Animation.Infinite
            onRunningChanged: if (!running) floatT.y = 0
            NumberAnimation { target: floatT; property: "y"; from: 0; to: -10; duration: 3600; easing.type: Easing.InOutSine }
            NumberAnimation { target: floatT; property: "y"; from: -10; to: 0; duration: 3600; easing.type: Easing.InOutSine }
        }

        Glow {
            anchors.fill: timeRow
            source: timeRow
            visible: clock.v("clock_glow", false)
            z: -1
            transparentBorder: true
            radius: clock.v("clock_glowRadius", 24)
            samples: Math.min(129, radius * 2 + 1)
            spread: 0.2
            color: clock.v("clock_glowColorMode", "accent") === "accent" ? clock.accent : clock.v("clock_glowColor", "#80d7f0")
            opacity: clock.v("clock_glowStrength", 0.5)
        }

        Row {
            id: timeRow
            spacing: clock.v("sep_style", "dots") === "none" ? Math.max(4, clock.v("sep_margin", 12)) : clock.v("sep_margin", 12)

            TimeText { id: hoursItem; text: clock.hoursText; grad: clock.gradHours }

            // separatore
            Item {
                id: sep
                readonly property string style: clock.v("sep_style", "dots")
                readonly property real sz: clock.v("sep_size", 20)
                readonly property color col: clock.colorFor(clock.v("sep_colorMode", "accent"), clock.v("sep_color", "#80d7f0"))
                readonly property string blink: clock.v("sep_blink", "pulse")
                readonly property real dim: clock.v("sep_dim", 0.55)
                property real breath: 1
                visible: style !== "none"
                width: style === "none" ? 0 : style === "colon" ? colon.implicitWidth : style === "bar" ? sz * 0.5 : sz
                height: hoursItem.height
                opacity: blink === "none" ? 1 : blink === "breathe" ? breath : (clock.now.getSeconds() % 2 ? dim : 1)
                Behavior on opacity { enabled: sep.blink === "pulse" && clock.acceso; NumberAnimation { duration: 450; easing.type: Easing.InOutSine } }
                SequentialAnimation on breath {
                    running: sep.blink === "breathe" && clock.acceso; loops: Animation.Infinite
                    NumberAnimation { to: sep.dim; duration: 1800; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 1; duration: 1800; easing.type: Easing.InOutSine }
                }
                Column {
                    visible: sep.style === "dots" || sep.style === "dot"
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: clock.v("sep_offset", 6)
                    spacing: clock.v("sep_gap", 40)
                    Repeater {
                        model: sep.style === "dot" ? 1 : 2
                        Rectangle { width: sep.sz; height: sep.sz; radius: sep.sz / 2; color: sep.col }
                    }
                }
                Rectangle {
                    visible: sep.style === "bar"
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: clock.v("sep_offset", 6)
                    width: sep.sz * 0.5; height: Math.max(sep.sz, clock.v("sep_gap", 40) + sep.sz * 2)
                    radius: width / 2; color: sep.col
                }
                Text {
                    id: colon
                    visible: sep.style === "colon"
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: clock.v("sep_offset", 6) - 6
                    text: ":"
                    color: sep.col
                    font.family: clock.v("clock_font", "Inter Display")
                    font.weight: clock.v("clock_weight", 800)
                    font.pixelSize: clock.v("clock_size", 196)
                }
            }

            TimeText { text: clock.minutesText; grad: clock.gradMinutes; solid: clock.minutesColor }
            TimeText {
                visible: clock.ampm !== ""
                anchors.bottom: hoursItem.bottom
                anchors.bottomMargin: hoursItem.height * 0.22
                text: clock.ampm; sizeFactor: 0.28; solid: clock.minutesColor
            }
        }
    }

    // ---- secondi
    Item {
        id: secs
        readonly property string style: clock.v("sec_style", "bar")
        readonly property color col: clock.colorFor(clock.v("sec_colorMode", "accent") === "text" ? "hours" : clock.v("sec_colorMode", "accent"),
                                                    clock.v("sec_color", "#80d7f0"))
        readonly property real w: clock.v("sec_width", 260)
        readonly property real th: clock.v("sec_thickness", 4)
        readonly property int s: clock.now.getSeconds()
        visible: style !== "none"
        Layout.alignment: clock.hAlign
        Layout.topMargin: clock.v("sec_gap", -10)
        implicitWidth: style === "text" ? secText.implicitWidth : w
        implicitHeight: style === "text" ? secText.implicitHeight : style === "dots" ? th * 2 : th

        Item {
            anchors.fill: parent
            visible: secs.style === "bar"
            Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.rgba(1, 1, 1, clock.v("sec_track", 0.12)) }
            Rectangle {
                height: parent.height; radius: height / 2
                width: Math.max(height, parent.width * secs.s / 59)
                color: secs.col
                Behavior on width { enabled: secs.style === "bar" && clock.acceso && clock.v("sec_smooth", true) && secs.s !== 0; NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }
            }
        }
        Row {
            anchors.centerIn: parent
            visible: secs.style === "dots"
            spacing: Math.max(2, (secs.w - 12 * secs.th * 2) / 11)
            Repeater {
                model: 12
                Rectangle {
                    width: secs.th * 2; height: width; radius: width / 2
                    color: index <= Math.floor(secs.s / 5) ? secs.col : Qt.rgba(1, 1, 1, clock.v("sec_track", 0.12))
                    Behavior on color { enabled: secs.style === "dots" && clock.acceso; ColorAnimation { duration: 300 * Kirigami.Units.longDuration / 250 } }
                }
            }
        }
        Text {
            id: secText
            visible: secs.style === "text"
            text: (secs.s < 10 ? "0" : "") + secs.s
            color: secs.col
            font.family: clock.v("date_font", "Inter")
            font.weight: 600
            font.pixelSize: Math.max(10, secs.th * 5)
            font.features: { "tnum": 1 }
        }
    }

    DateLine {
        visible: clock.v("date_visible", true) && clock.v("date_position", "above") === "below"
        Layout.topMargin: clock.v("date_gap", -4) + 14
    }
}
