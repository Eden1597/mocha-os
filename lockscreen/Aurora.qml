import QtQuick
import QtQuick.Window
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "MochaStyleData.js" as MS

// Sfondo animato: aloni di colore che fluttuano lentamente + particelle.
// Regolabile da Mocha Studio (MochaStyleData.js), con ripieghi per ogni valore.
Item {
    id: aurora
    clip: true

    property var st: MS.s
    property color accentOverride: "transparent"
    function v(k, d) { const x = st ? st[k] : undefined; return (x === undefined || x === null) ? d : x }

    readonly property color accent: accentOverride.a > 0 ? accentOverride : Kirigami.Theme.focusColor
    readonly property var tints: [v("aurora_useAccent", false) ? accent : v("aurora_c1", "#cba6f7"),
                                    v("aurora_c2", "#89b4fa"), v("aurora_c3", "#94e2d5"),
                                    v("aurora_c4", "#f5c2e7"), v("aurora_c5", "#b4befe")]
    readonly property real speed: Math.max(0.1, v("aurora_speed", 1))
    readonly property real pSpeed: Math.max(0.2, v("particles_speed", 1))
    readonly property string style: v("aurora_style", "aurora")   // aurora, bokeh, stars, waves

    // Si anima solo se si vede: nascosta nelle scelte, o a schermo spento, non deve tenere occupato il processore.
    // A schermo spento non arrivano più fotogrammi; il primo che torna la riaccende.
    property bool schermoAcceso: true
    property bool fotogramma: true
    readonly property bool attiva: visible && schermoAcceso
    Connections {
        target: aurora.visible ? aurora.Window.window : null
        function onFrameSwapped() { aurora.fotogramma = true; aurora.schermoAcceso = true }
    }
    Timer {
        interval: 5000; repeat: true; running: aurora.attiva
        onRunningChanged: aurora.fotogramma = true
        onTriggered: { aurora.schermoAcceso = aurora.fotogramma; aurora.fotogramma = false }
    }

    Rectangle { anchors.fill: parent; color: "#11111b"; opacity: aurora.v("aurora_tint", 0.35) }

    // ---- aurora: aloni di colore
    Repeater {
        model: aurora.attiva && aurora.style === "aurora" ? 5 : 0
        delegate: RadialGradient {
            id: blob
            readonly property real s: Math.max(aurora.width, aurora.height) * (0.45 + (index % 3) * 0.12) * aurora.v("aurora_size", 1)
            readonly property real bx: aurora.width * [0.05, 0.55, 0.25, 0.70, 0.40][index] - s / 2
            readonly property real by: aurora.height * [0.20, 0.10, 0.75, 0.70, 0.45][index] - s / 2
            property real dx: 0
            property real dy: 0
            width: s; height: s
            x: bx + dx; y: by + dy
            opacity: aurora.v("aurora_blob", 0.30)
            gradient: Gradient {
                GradientStop { position: 0.0; color: aurora.tints[index] }
                GradientStop { position: 0.5; color: "transparent" }
            }
            SequentialAnimation on dx {
                loops: Animation.Infinite
                NumberAnimation { to: aurora.width * 0.18; duration: (17000 + index * 3100) / aurora.speed; easing.type: Easing.InOutSine }
                NumberAnimation { to: -aurora.width * 0.10; duration: (19000 + index * 2700) / aurora.speed; easing.type: Easing.InOutSine }
            }
            SequentialAnimation on dy {
                loops: Animation.Infinite
                NumberAnimation { to: -aurora.height * 0.12; duration: (15000 + index * 2300) / aurora.speed; easing.type: Easing.InOutSine }
                NumberAnimation { to: aurora.height * 0.10; duration: (21000 + index * 1900) / aurora.speed; easing.type: Easing.InOutSine }
            }
            RotationAnimation on rotation { from: 0; to: 360; duration: (60000 + index * 9000) / aurora.speed; loops: Animation.Infinite }
        }
    }

    // ---- bokeh: luci sfocate che respirano
    Repeater {
        model: aurora.attiva && aurora.style === "bokeh" ? 22 : 0
        delegate: RadialGradient {
            id: bk
            readonly property real s: (60 + Math.random() * 160) * aurora.v("aurora_size", 1)
            width: s; height: s
            x: Math.random() * aurora.width - s / 2
            y: Math.random() * aurora.height - s / 2
            opacity: 0
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.alpha(aurora.tints[index % 5], 0.9) }
                GradientStop { position: 0.38; color: Qt.alpha(aurora.tints[index % 5], 0.7) }
                GradientStop { position: 0.5; color: "transparent" }
            }
            SequentialAnimation on opacity {
                loops: Animation.Infinite
                PauseAnimation { duration: Math.random() * 6000 / aurora.speed }
                NumberAnimation { to: aurora.v("aurora_blob", 0.30) * 1.4; duration: (4000 + Math.random() * 4000) / aurora.speed; easing.type: Easing.InOutSine }
                NumberAnimation { to: aurora.v("aurora_blob", 0.30) * 0.2; duration: (5000 + Math.random() * 4000) / aurora.speed; easing.type: Easing.InOutSine }
            }
            NumberAnimation on y { loops: Animation.Infinite; from: bk.y; to: bk.y - 60; duration: 30000 / aurora.speed; easing.type: Easing.InOutSine }
        }
    }

    // ---- stelle cadenti
    Repeater {
        model: aurora.attiva && aurora.style === "stars" ? 6 : 0
        delegate: Item {
            id: star
            readonly property real len: (180 + Math.random() * 220) * aurora.v("aurora_size", 1)
            width: len; height: 3
            rotation: 155
            opacity: 0
            Rectangle {
                anchors.fill: parent; radius: 1.5
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Qt.alpha(aurora.tints[index % 5], 1) }
                    GradientStop { position: 1; color: "transparent" }
                }
            }
            Rectangle { width: 5; height: 5; radius: 2.5; anchors.verticalCenter: parent.verticalCenter; x: -1; color: "white" }
            SequentialAnimation {
                running: true; loops: Animation.Infinite
                PauseAnimation { duration: (1500 + Math.random() * 9000) / aurora.speed }
                ScriptAction { script: { star.x = aurora.width * (0.3 + Math.random() * 0.8); star.y = -50 + Math.random() * aurora.height * 0.4 } }
                ParallelAnimation {
                    NumberAnimation { target: star; property: "x"; to: star.x - aurora.width * 0.35; duration: 1400 / aurora.speed; easing.type: Easing.InQuad }
                    NumberAnimation { target: star; property: "y"; to: star.y + aurora.width * 0.16; duration: 1400 / aurora.speed; easing.type: Easing.InQuad }
                    SequentialAnimation {
                        NumberAnimation { target: star; property: "opacity"; to: Math.min(1, aurora.v("aurora_blob", 0.30) * 3); duration: 250 }
                        PauseAnimation { duration: 700 / aurora.speed }
                        NumberAnimation { target: star; property: "opacity"; to: 0; duration: 450 / aurora.speed }
                    }
                }
            }
        }
    }

    // ---- onde di luce
    Repeater {
        model: aurora.attiva && aurora.style === "waves" ? 4 : 0
        delegate: Rectangle {
            id: wave
            width: aurora.width * 1.6; height: aurora.height * 0.22 * aurora.v("aurora_size", 1)
            x: -aurora.width * 0.3
            y: aurora.height * (0.2 + index * 0.18)
            rotation: [-8, 5, -4, 9][index]
            opacity: aurora.v("aurora_blob", 0.30) * 1.3
            gradient: Gradient {
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.5; color: Qt.alpha(aurora.tints[index], 0.55) }
                GradientStop { position: 1.0; color: "transparent" }
            }
            SequentialAnimation on y {
                loops: Animation.Infinite
                NumberAnimation { to: wave.y - aurora.height * 0.08; duration: (9000 + index * 2300) / aurora.speed; easing.type: Easing.InOutSine }
                NumberAnimation { to: wave.y + aurora.height * 0.06; duration: (11000 + index * 1700) / aurora.speed; easing.type: Easing.InOutSine }
            }
            SequentialAnimation on rotation {
                loops: Animation.Infinite
                NumberAnimation { to: [-8, 5, -4, 9][index] + 4; duration: (13000 + index * 2000) / aurora.speed; easing.type: Easing.InOutSine }
                NumberAnimation { to: [-8, 5, -4, 9][index] - 3; duration: (12000 + index * 2500) / aurora.speed; easing.type: Easing.InOutSine }
            }
        }
    }

    // particelle luminose che salgono lentamente
    Repeater {
        model: aurora.attiva && aurora.v("particles_visible", true) ? Math.round(aurora.v("particles_count", 60)) : 0
        delegate: Rectangle {
            id: p
            readonly property real sz: (1.5 + Math.random() * 3) * aurora.v("particles_size", 1)
            width: sz; height: sz; radius: sz / 2
            color: aurora.tints[index % 5]
            x: Math.random() * aurora.width
            y: aurora.height + Math.random() * aurora.height
            opacity: 0
            SequentialAnimation {
                running: true; loops: Animation.Infinite
                PauseAnimation { duration: Math.random() * 12000 / aurora.pSpeed }
                ParallelAnimation {
                    NumberAnimation { target: p; property: "y"; from: aurora.height + 20; to: -20; duration: (18000 + Math.random() * 16000) / aurora.pSpeed }
                    SequentialAnimation {
                        NumberAnimation { target: p; property: "opacity"; from: 0; to: aurora.v("particles_opacity", 0.75); duration: 2500 / aurora.pSpeed }
                        PauseAnimation { duration: 10000 / aurora.pSpeed }
                        NumberAnimation { target: p; property: "opacity"; to: 0; duration: 4000 / aurora.pSpeed }
                    }
                }
            }
        }
    }
}
