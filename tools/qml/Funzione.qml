import QtQuick
import Mocha

// Disegno animato di una funzione di Mocha OS (Benvenuto). Tutto nei toni dell'accento.
Item {
    id: f
    property string tipo
    property bool viva: true
    readonly property color a: Theme.accent
    readonly property color scuro: Qt.tint(Theme.crust, Theme.alpha(Theme.accent, 0.22))
    readonly property color medio: Qt.tint(Theme.mantle, Theme.alpha(Theme.accent, 0.42))
    clip: true
    Loader { anchors.fill: parent; active: f.viva
             sourceComponent: ({ vivi: vivi, tv: tv, isola: isola, musica: musica, giornata: giornata, gioco: gioco, ai: ai, windows: windows })[f.tipo] || null }

    component Finestra: Rectangle { radius: 12; color: f.medio; border.width: 1; border.color: Theme.alpha(f.a, 0.4)
        Row { x: 10; y: 9; spacing: 5; Repeater { model: 3; Rectangle { width: 7; height: 7; radius: 4; color: Theme.alpha(f.a, 0.4 + index * 0.2); required property int index } } } }

    Component { id: vivi                     // pioggia che cade davanti alle colline
        Item {
            Rectangle { x: parent.width * 0.62; y: 34; width: 46; height: 46; radius: 23; color: Theme.alpha(f.a, 0.85) }
            Rectangle { x: -60; y: parent.height * 0.62; width: parent.width * 0.9; height: 260; radius: 130; color: f.medio }
            Rectangle { x: parent.width * 0.35; y: parent.height * 0.72; width: parent.width; height: 260; radius: 130; color: Qt.darker(f.medio, 1.25) }
            Repeater { model: 34
                Rectangle { id: g; required property int index
                    readonly property real fase: (index * 0.618) % 1
                    x: (index * 0.377 % 1) * parent.width; width: 2; height: 12 + fase * 10; radius: 1; color: Theme.alpha(f.a, 0.35 + fase * 0.5); rotation: 8
                    SequentialAnimation on y { loops: Animation.Infinite
                        PropertyAction { value: -30 }
                        PauseAnimation { duration: g.fase * 900 }
                        NumberAnimation { from: -30; to: 260; duration: 800 + g.fase * 500 } } } } } }
    Component { id: tv                       // copertine che scorrono, quella scelta si ingrandisce
        Item { id: t; property int n: 0
            Timer { interval: 1100; running: true; repeat: true; onTriggered: t.n = (t.n + 1) % 5 }
            Rectangle { x: 24; y: 24; width: 110; height: 12; radius: 6; color: Theme.alpha(f.a, 0.8) }
            Rectangle { x: 24; y: 44; width: 70; height: 8; radius: 4; color: Theme.alpha(f.a, 0.35) }
            Row { y: 78; x: 24 - t.n * 40; spacing: 16; Behavior on x { NumberAnimation { duration: Theme.ms(420); easing.type: Easing.OutCubic } }
                Repeater { model: 7
                    Rectangle { required property int index; readonly property bool su: index === t.n; width: 84; height: 116; radius: 12
                        color: Qt.tint(f.medio, Theme.alpha(f.a, (index * 0.37 % 1) * 0.6)); scale: su ? 1.12 : 0.94
                        border.width: su ? 3 : 0; border.color: f.a; z: su ? 1 : 0
                        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } } } } } } }
    Component { id: isola                    // la pillola si apre e mostra la musica
        Item { id: i; property bool larga: false
            Timer { interval: 1700; running: true; repeat: true; triggeredOnStart: true; onTriggered: i.larga = !i.larga }
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 26; radius: i.larga ? 26 : 17; color: Theme.crust; border.width: 1.5; border.color: f.a
                width: i.larga ? 270 : 118; height: i.larga ? 96 : 34; clip: true
                Behavior on width { NumberAnimation { duration: Theme.ms(460); easing.type: Easing.OutBack; easing.overshoot: 1.1 } }
                Behavior on height { NumberAnimation { duration: Theme.ms(460); easing.type: Easing.OutBack; easing.overshoot: 1.1 } }
                Behavior on radius { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutCubic } }
                Txt { anchors.centerIn: parent; text: "21:00"; size: 14; font.weight: Font.DemiBold; opacity: i.larga ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
                Item { width: 270; height: 96; anchors.centerIn: parent; opacity: i.larga ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
                    Rectangle { x: 18; y: 18; width: 60; height: 60; radius: 14; color: f.a }
                    Rectangle { x: 94; y: 28; width: 96; height: 11; radius: 6; color: Theme.alpha(Theme.text, 0.85) }
                    Rectangle { x: 94; y: 49; width: 64; height: 9; radius: 5; color: Theme.alpha(Theme.text, 0.35) }
                    Row { x: 212; y: 34; spacing: 4
                        Repeater { model: 4; Rectangle { id: b; required property int index; width: 5; radius: 3; color: f.a; height: 10; anchors.verticalCenter: undefined
                            SequentialAnimation on height { loops: Animation.Infinite
                                NumberAnimation { to: 28; duration: 260 + b.index * 90 } NumberAnimation { to: 8; duration: 300 + b.index * 60 } } } } } } }
            Rectangle { y: parent.height - 34; anchors.horizontalCenter: parent.horizontalCenter; width: 190; height: 22; radius: 11; color: f.medio } } }
    Component { id: musica                   // la copertina cambia e i colori la seguono
        Item { id: m; property real giro: 0
            readonly property color c: Qt.hsla((f.a.hslHue + giro) % 1, Math.max(0.45, f.a.hslSaturation), 0.76, 1)
            SequentialAnimation on giro { loops: Animation.Infinite
                PauseAnimation { duration: 900 } NumberAnimation { to: 0.12; duration: 700 } PauseAnimation { duration: 900 } NumberAnimation { to: 0; duration: 700 } }
            Rectangle { anchors.fill: parent; color: Theme.alpha(m.c, 0.16) }
            Rectangle { x: 40; anchors.verticalCenter: parent.verticalCenter; width: 116; height: 116; radius: 20; color: m.c
                Rectangle { anchors.centerIn: parent; width: 62; height: 62; radius: 31; color: Theme.alpha(Theme.crust, 0.85)
                    Rectangle { anchors.centerIn: parent; width: 18; height: 18; radius: 9; color: m.c } } }
            Row { x: 184; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Repeater { model: 9; Rectangle { id: q; required property int index; width: 9; radius: 5; color: m.c; height: 20; anchors.verticalCenter: parent.verticalCenter
                    SequentialAnimation on height { loops: Animation.Infinite
                        NumberAnimation { to: 34 + (q.index * 37 % 70); duration: 280 + q.index * 23; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 14; duration: 320 + q.index * 17; easing.type: Easing.InOutSine } } } } } } }
    Component { id: giornata                 // il sole attraversa il cielo e diventa luna
        Item { id: s; property real ora: 0
            NumberAnimation on ora { from: 0; to: 1; duration: 6000; loops: Animation.Infinite }
            readonly property real luce: Math.max(0, Math.sin(ora * 2 * Math.PI))
            Rectangle { anchors.fill: parent; color: Theme.alpha(f.a, 0.08 + s.luce * 0.35) }
            Rectangle { readonly property real t: (s.ora * 2) % 1; readonly property bool notte: s.ora >= 0.5
                x: t * (parent.width + 60) - 55; y: 150 - Math.sin(t * Math.PI) * 120; width: 50; height: 50; radius: 25; color: notte ? Theme.text : f.a
                Rectangle { visible: parent.notte; x: 14; y: -6; width: 46; height: 46; radius: 23; color: Qt.tint(f.scuro, Theme.alpha(f.a, 0.08)) } }
            Finestra { x: 60; y: parent.height - 92; width: parent.width - 120; height: 130; color: Qt.tint(Theme.crust, Theme.alpha(f.a, 0.2 + s.luce * 0.55)) } } }
    Component { id: gioco                    // il controller pulsa, la barra delle prestazioni sale
        Item {
            Repeater { model: 3; Rectangle { id: o; required property int index; anchors.centerIn: c; width: 120; height: 120; radius: 60; color: "transparent"; border.width: 2; border.color: f.a; opacity: 0
                SequentialAnimation { running: true; loops: Animation.Infinite
                    PauseAnimation { duration: o.index * 600 }
                    ParallelAnimation { NumberAnimation { target: o; property: "scale"; from: 0.7; to: 2; duration: 1800; easing.type: Easing.OutCubic }
                                        NumberAnimation { target: o; property: "opacity"; from: 0.7; to: 0; duration: 1800 } }
                    PauseAnimation { duration: 1200 - o.index * 600 } } } }
            Item { id: c; width: 130; height: 84; anchors.horizontalCenter: parent.horizontalCenter; y: 44
                Rectangle { x: 0; y: 24; width: 56; height: 62; radius: 28; color: f.a; rotation: 14 }
                Rectangle { x: 74; y: 24; width: 56; height: 62; radius: 28; color: f.a; rotation: -14 }
                Rectangle { x: 10; y: 8; width: 110; height: 56; radius: 26; color: f.a }
                Rectangle { x: 27; y: 31; width: 22; height: 7; radius: 3; color: Theme.crust } Rectangle { x: 34.5; y: 23.5; width: 7; height: 22; radius: 3; color: Theme.crust }
                Rectangle { x: 86; y: 24; width: 9; height: 9; radius: 5; color: Theme.crust } Rectangle { x: 97; y: 35; width: 9; height: 9; radius: 5; color: Theme.crust } }
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 44; width: 220; height: 10; radius: 5; color: f.medio
                Rectangle { height: 10; radius: 5; color: f.a; width: 60
                    SequentialAnimation on width { loops: Animation.Infinite
                        NumberAnimation { from: 60; to: 220; duration: 1300; easing.type: Easing.OutCubic } PauseAnimation { duration: 1400 } NumberAnimation { to: 60; duration: Theme.ms(600) } } } } } }
    Component { id: ai                       // domanda, puntini, risposta
        Item { id: d; property int passo: 0
            Timer { interval: 1000; running: true; repeat: true; onTriggered: d.passo = (d.passo + 1) % 5 }
            Rectangle { anchors.right: parent.right; anchors.rightMargin: 28; y: 30; width: 190; height: 44; radius: 20; color: f.a; opacity: 1
                Rectangle { x: 20; y: 17; width: 150; height: 10; radius: 5; color: Theme.alpha(Theme.crust, 0.55) } }
            Rectangle { x: 28; y: 92; radius: 20; color: f.medio; width: d.passo >= 2 ? 250 : 84; height: d.passo >= 2 ? 92 : 44; opacity: d.passo >= 1 ? 1 : 0
                Behavior on width { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutBack } } Behavior on height { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Row { anchors.centerIn: parent; spacing: 7; visible: d.passo < 2
                    Repeater { model: 3; Rectangle { id: p; required property int index; width: 9; height: 9; radius: 5; color: f.a
                        SequentialAnimation on opacity { loops: Animation.Infinite; PauseAnimation { duration: p.index * 160 } NumberAnimation { from: 1; to: 0.2; duration: 320 } NumberAnimation { to: 1; duration: 320 } } } } }
                Column { x: 20; y: 20; spacing: 11; visible: d.passo >= 2
                    Repeater { model: [200, 176, 120]; Rectangle { required property int modelData; width: modelData; height: 10; radius: 5; color: Theme.alpha(Theme.text, 0.65) } } } } } }
    Component { id: windows                  // doppio clic sul file: si apre la finestra
        Item { id: w; property bool aperta: false
            SequentialAnimation { running: true; loops: Animation.Infinite
                PauseAnimation { duration: 800 }
                NumberAnimation { target: ic; property: "scale"; to: 0.88; duration: Theme.ms(90) } NumberAnimation { target: ic; property: "scale"; to: 1; duration: Theme.ms(90) }
                NumberAnimation { target: ic; property: "scale"; to: 0.88; duration: Theme.ms(90) } NumberAnimation { target: ic; property: "scale"; to: 1; duration: Theme.ms(90) }
                ScriptAction { script: w.aperta = true } PauseAnimation { duration: 2200 } ScriptAction { script: w.aperta = false } }
            Rectangle { id: ic; x: 34; anchors.verticalCenter: parent.verticalCenter; width: 74; height: 90; radius: 14; color: f.a
                Txt { anchors.centerIn: parent; text: ".exe"; size: 18; font.weight: Font.Bold; color: Theme.crust } }
            Finestra { x: 136; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 166; height: 150; transformOrigin: Item.Left
                scale: w.aperta ? 1 : 0.5; opacity: w.aperta ? 1 : 0
                Behavior on scale { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutBack } } Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Column { x: 18; y: 38; spacing: 12; Repeater { model: [120, 150, 90]; Rectangle { required property int modelData; width: modelData; height: 11; radius: 6; color: Theme.alpha(Theme.text, 0.45) } } } } } }
}
