import QtQuick
import QtQuick.Layouts
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "Lingua.js" as Lingua

// Imitazione di una finestra (cornice Darkly, ombra, trasparenze) e di un popup di Plasma
// (tema Mocha OS). "Riproduci" mostra l'effetto di apertura/chiusura scelto per KWin.
Item {
    id: wp
    readonly property var d: win.v
    function v(k, def) { const x = d[k]; return (x === undefined || x === null) ? def : x }
    readonly property color accent: win.accentNow
    readonly property color text: v("palette.text", "#cdd6f4")
    readonly property real speed: v("kwin.animSpeed", 1.25)
    width: 1280; height: 800

    function play(kind) {
        finta.opacity = 1; finta.scale = 1; finta.y = 120; pieces.visible = false
        if (speed <= 0) return
        if (kind === "close") (v("kwin.closeFx", "same") === "fallapart" ? fallAnim : closeAnim).restart()
        else if (kind === "minimize") minAnim.restart()
        else openAnim.restart()
    }

    // ---------------- finestra
    Item {
        id: finta
        x: 150; y: 120
        width: 640; height: 440
        transformOrigin: Item.Center
        readonly property int r: wp.v("kwin.cornerRadius", 10)
        readonly property var shadowPx: ({ "ShadowNone": 0, "ShadowSmall": 12, "ShadowMedium": 24, "ShadowLarge": 40, "ShadowVeryLarge": 64 })
        RectangularGlow {
            anchors.fill: parent; anchors.topMargin: 8; anchors.bottomMargin: -8
            glowRadius: finta.shadowPx[wp.v("kwin.shadowSize", "ShadowLarge")] || 0
            visible: glowRadius > 0
            spread: 0.05; cornerRadius: finta.r + glowRadius
            color: Qt.rgba(0, 0, 0, wp.v("kwin.shadowStrength", 90) / 255 * 0.9)
        }
        Rectangle {
            id: frame
            property bool moving: false
            anchors.fill: parent
            opacity: moving && wp.v("kwin.moveTranslucency", false) ? wp.v("kwin.moveOpacity", 75) / 100 : 1
            radius: finta.r
            color: wp.v("palette.window", "#181825")
            readonly property int bw: ({ "None": 0, "NoSides": 0, "Tiny": 1, "Normal": 3, "Large": 5 })[wp.v("kwin.borderSize", "Tiny")] ?? 1
            border.width: bw; border.color: Qt.rgba(1, 1, 1, 0.08)
            clip: true
            // barra del titolo
            Rectangle {
                id: title
                width: parent.width; height: btnRow.height + 14
                radius: finta.r
                color: wp.v("kwin.blurTitle", true) ? Qt.rgba(0.09, 0.09, 0.14, 0.72) : wp.v("palette.header", "#181825")
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: finta.r; color: parent.color }
                MouseArea {  // trascina la finestra per provare la trasparenza durante lo spostamento
                    anchors.fill: parent
                    drag.target: finta
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    onPressedChanged: frame.moving = pressed
                }
                Text {
                    readonly property string al: wp.v("kwin.titleAlign", "AlignCenterFullWidth")
                    anchors.verticalCenter: parent.verticalCenter
                    x: al === "AlignLeft" ? 16 : al === "AlignRight" ? btnRow.x - width - 16
                       : al === "AlignCenter" ? (btnRow.x - width) / 2 : (parent.width - width) / 2
                    text: "Dolphin — Home"; color: wp.text; font.pixelSize: 13; font.weight: Font.DemiBold
                }
                Row {
                    id: btnRow
                    readonly property int s: ({ "ButtonTiny": 14, "ButtonSmall": 18, "ButtonDefault": 20, "ButtonLarge": 24, "ButtonVeryLarge": 30 })[wp.v("kwin.buttonSize", "ButtonLarge")] ?? 24
                    anchors.right: parent.right; anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8
                    Repeater {
                        model: [["window-minimize-symbolic", "minimize"], ["window-maximize-symbolic", "open"], ["window-close-symbolic", "close"]]
                        Rectangle {
                            required property var modelData
                            width: btnRow.s; height: width; radius: width / 2
                            color: tbm.containsMouse ? (modelData[1] === "close" ? "#f38ba8" : Qt.rgba(1, 1, 1, 0.2)) : Qt.rgba(1, 1, 1, 0.08)
                            Kirigami.Icon { anchors.centerIn: parent; width: parent.width * 0.6; height: width; source: modelData[0]; isMask: true; color: wp.text }
                            MouseArea { id: tbm; anchors.fill: parent; hoverEnabled: true; onClicked: wp.play(modelData[1]) }
                        }
                    }
                }
            }
            // contenuto: barra laterale e vista file
            Row {
                y: title.height
                width: parent.width; height: parent.height - title.height
                Rectangle {
                    width: 170; height: parent.height
                    color: Qt.rgba(0.09, 0.09, 0.14, wp.v("kwin.sidebarOpacity", 74) / 100)
                    Column {
                        x: 10; y: 12; spacing: 4
                        Repeater {
                            model: [["user-home", "Home"], ["folder-download", Lingua.t("Scaricati")], ["folder-pictures", Lingua.t("Immagini")], ["folder-music", Lingua.t("Musica")]]
                            Rectangle {
                                required property var modelData
                                required property int index
                                width: 150; height: 30; radius: wp.v("theme.selRadius", 12)
                                color: index === 0 ? Qt.alpha(wp.accent, wp.v("theme.selOpacity", 0.38)) : "transparent"
                                Row { anchors.verticalCenter: parent.verticalCenter; x: 8; spacing: 8
                                      Kirigami.Icon { width: 16; height: 16; source: modelData[0] }
                                      Text { text: modelData[1]; color: wp.text; font.pixelSize: 12 } }
                            }
                        }
                    }
                }
                Rectangle {
                    width: parent.width - 170; height: parent.height
                    color: wp.v("kwin.transparentDolphin", false) ? Qt.rgba(0.12, 0.12, 0.18, 0.6) : wp.v("palette.base", "#1e1e2e")
                    Grid {
                        x: 18; y: 18; columns: 4; spacing: 18
                        Repeater {
                            model: 8
                            Column {
                                spacing: 4
                                Kirigami.Icon { width: 64; height: 64; source: "folder" }
                                Text { text: Lingua.t("Cartella %1", index + 1); color: wp.v("palette.subtext", "#a6adc8"); font.pixelSize: 12 }
                            }
                        }
                    }
                }
            }
        }
        // oscura le finestre inattive
        Rectangle { anchors.fill: parent; radius: finta.r; color: "black"; opacity: wp.v("kwin.dimInactive", false) ? wp.v("kwin.dimStrength", 20) / 100 : 0 }
    }
    // chiusura "a pezzi"
    Item {
        id: pieces
        visible: false
        x: finta.x; y: finta.y; width: finta.width; height: finta.height
        Repeater {
            id: pr
            model: 48
            Rectangle {
                required property int index
                readonly property int cx: index % 8
                readonly property int cy: Math.floor(index / 8)
                property real t: 0
                width: pieces.width / 8; height: pieces.height / 6
                x: cx * width + (cx - 3.5) * 40 * t
                y: cy * height + (cy - 2.5) * 30 * t + 120 * t * t
                rotation: (index * 37 % 60 - 30) * t
                opacity: 1 - t
                color: cy === 0 ? Qt.rgba(0.09, 0.09, 0.14, 1) : wp.v("palette.base", "#1e1e2e")
                border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.05)
            }
        }
    }
    ParallelAnimation {
        id: openAnim
        readonly property string fx: wp.v("kwin.openEffect", "scale")
        NumberAnimation { target: finta; property: "opacity"; from: openAnim.fx === "none" ? 1 : 0; to: 1; duration: 250 * wp.speed }
        NumberAnimation { target: finta; property: "scale"; from: openAnim.fx === "scale" ? 0.85 : openAnim.fx === "glide" ? 0.95 : 1; to: 1; duration: 250 * wp.speed; easing.type: Easing.OutCubic }
        NumberAnimation { target: finta; property: "y"; from: openAnim.fx === "glide" ? 170 : 120; to: 120; duration: 250 * wp.speed; easing.type: Easing.OutCubic }
    }
    SequentialAnimation {
        id: closeAnim
        ParallelAnimation {
            NumberAnimation { target: finta; property: "opacity"; to: 0; duration: 220 * wp.speed }
            NumberAnimation { target: finta; property: "scale"; to: openAnim.fx === "scale" ? 0.85 : 1; duration: 220 * wp.speed }
        }
        PauseAnimation { duration: 500 }
        ScriptAction { script: wp.play("open") }
    }
    SequentialAnimation {
        id: fallAnim
        ScriptAction { script: { finta.opacity = 0; pieces.visible = true; for (let i = 0; i < 48; i++) pr.itemAt(i).t = 0 } }
        NumberAnimation { targets: Array.from({ length: 48 }, (_, i) => pr.itemAt(i)); property: "t"; from: 0; to: 1; duration: 700 * wp.speed; easing.type: Easing.InQuad }
        PauseAnimation { duration: 400 }
        ScriptAction { script: wp.play("open") }
    }
    SequentialAnimation {
        id: minAnim
        readonly property string fx: wp.v("kwin.minimizeEffect", "magiclamp")
        ParallelAnimation {
            NumberAnimation { target: finta; property: "scale"; to: minAnim.fx === "none" ? 1 : 0.1; duration: minAnim.fx === "none" ? 0 : 300 * wp.speed; easing.type: Easing.InCubic }
            NumberAnimation { target: finta; property: "y"; to: minAnim.fx === "magiclamp" ? 560 : 400; duration: minAnim.fx === "none" ? 0 : 300 * wp.speed; easing.type: Easing.InCubic }
            NumberAnimation { target: finta; property: "opacity"; to: 0; duration: 300 * wp.speed }
        }
        PauseAnimation { duration: 500 }
        ScriptAction { script: wp.play("open") }
    }

    // ---------------- popup di Plasma
    Item {
        x: 860; y: 160; width: 320; height: 330
        RectangularGlow {
            anchors.fill: parent; anchors.topMargin: 6; anchors.bottomMargin: -6
            glowRadius: 24; spread: 0.05; cornerRadius: pop.radius + glowRadius
            color: Qt.rgba(0, 0, 0, wp.v("theme.shadow", 0.38))
        }
        Rectangle {
            id: pop
            anchors.fill: parent
            radius: wp.v("theme.dialogRadius", 14)
            color: Qt.rgba(0.12, 0.12, 0.18, wp.v("theme.dialogOpacity", 0.8))
            border.width: 1; border.color: Qt.rgba(1, 1, 1, wp.v("theme.dialogBorder", 0.1))
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 16; spacing: 12
                Text { text: Lingua.t("Popup di Plasma"); color: wp.text; font.weight: Font.DemiBold; font.pixelSize: 14 }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 36
                    radius: wp.v("theme.fieldRadius", 14); color: Qt.rgba(1, 1, 1, wp.v("theme.fieldOpacity", 0.07))
                    border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.1)
                    Text { anchors.verticalCenter: parent.verticalCenter; x: 12; text: Lingua.t("Campo di testo"); color: wp.text; opacity: 0.5; font.pixelSize: 12 }
                }
                Repeater {
                    model: [Lingua.t("Elemento selezionato"), Lingua.t("Altro elemento"), Lingua.t("Altro ancora")]
                    Rectangle {
                        required property string modelData
                        required property int index
                        Layout.fillWidth: true; implicitHeight: 34
                        radius: wp.v("theme.selRadius", 12)
                        color: index === 0 ? Qt.alpha(wp.accent, wp.v("theme.selOpacity", 0.38)) : "transparent"
                        Text { anchors.verticalCenter: parent.verticalCenter; x: 12; text: modelData; color: wp.text; font.pixelSize: 12 }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: wp.v("theme.sliderThickness", 5); radius: height / 2
                    color: Qt.rgba(1, 1, 1, 0.15)
                    Rectangle { width: parent.width * 0.6; height: parent.height; radius: parent.radius; color: wp.accent }
                }
                Item { Layout.fillHeight: true }
            }
        }
        Rectangle {  // suggerimento
            x: 40; y: parent.height + 18; width: 200; height: 34
            radius: 10; color: Qt.rgba(0.12, 0.12, 0.18, wp.v("theme.tooltipOpacity", 0.88))
            border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.1)
            Text { anchors.centerIn: parent; text: Lingua.t("Suggerimento"); color: wp.text; font.pixelSize: 12 }
        }
    }
}
