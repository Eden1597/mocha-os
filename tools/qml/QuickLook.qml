import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Pdf
import QtMultimedia
import Mocha
import "Lingua.js" as Lingua

// Anteprima veloce: finestra di vetro, frecce per i file vicini, Spazio/Esc per chiudere.
Window {
    id: win
    width: 1120; height: 780
    minimumWidth: 520; minimumHeight: 380
    visible: true
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.Window
    title: cur.name ? Lingua.t("%1 — Anteprima", cur.name) : Lingua.t("Anteprima")

    property int index: api.start()
    property var cur: api.info(index)
    function go(d) { index = (index + d + api.count()) % api.count(); cur = api.info(index); zoom = 1 }
    property real zoom: 1

    Shortcut { sequences: ["Escape", "Space"]; onActivated: Qt.quit() }
    Shortcut { sequences: ["Right", "Down"]; onActivated: win.go(1) }
    Shortcut { sequences: ["Left", "Up"]; onActivated: win.go(-1) }
    Shortcut { sequence: "Return"; onActivated: { api.open(cur.path); Qt.quit() } }

    Glass {
        id: glass
        anchors.fill: parent; anchors.margins: 12
        radius: 32; padding: 0
        opacityLevel: 0.95
        opacity: 0; scale: 0.96
        Component.onCompleted: { opacity = 1; scale = 1 }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }

        // barra in alto: trascinabile
        Item {
            id: bar
            anchors { left: parent.left; right: parent.right; top: parent.top }
            height: 64
            DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 16; spacing: 12
                Ico { name: cur.icon; px: 30 }
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 1
                    Txt { Layout.fillWidth: true; text: cur.name; size: 16; font.weight: Font.DemiBold }
                    Txt { Layout.fillWidth: true; text: (api.count() > 1 ? Lingua.t("%1  ·  %2  ·  %3 di %4", cur.mime, cur.size, win.index + 1, api.count()) : ("" + cur.mime + "  ·  " + cur.size)); size: 12; alpha: 0.6 }
                }
                Btn { text: Lingua.t("Apri"); primary: true; onClicked: { api.open(cur.path); Qt.quit() } }
                Btn { text: Lingua.t("Mostra"); icon: "folder-open"; onClicked: { api.reveal(cur.path); Qt.quit() } }
                Chiudi { onClicked: Qt.quit() }
            }
        }

        // contenuto
        Rectangle {
            id: stage
            anchors { left: parent.left; right: parent.right; top: bar.bottom; bottom: parent.bottom; margins: 14; topMargin: 0 }
            radius: 16; color: Qt.rgba(0, 0, 0, 0.25); clip: true

            // immagini (rotella: zoom)
            Image {
                visible: cur.kind === "image"
                anchors.centerIn: parent
                width: parent.width * win.zoom; height: parent.height * win.zoom
                source: cur.kind === "image" ? cur.url : ""
                fillMode: Image.PreserveAspectFit; asynchronous: true; smooth: true; mipmap: true
                autoTransform: true
            }
            WheelHandler { enabled: cur.kind === "image"; onWheel: e => win.zoom = Math.max(1, Math.min(6, win.zoom * (e.angleDelta.y > 0 ? 1.15 : 0.87))) }

            // PDF
            Loader {
                anchors.fill: parent
                active: cur.kind === "pdf"
                sourceComponent: PdfMultiPageView { document: PdfDocument { source: cur.url } }
            }

            // video e audio: clic per pausa
            Loader {
                anchors.fill: parent
                active: cur.kind === "video" || cur.kind === "audio"
                sourceComponent: Item {
                    MediaPlayer {
                        id: mp; source: cur.url; videoOutput: vo
                        audioOutput: AudioOutput {}
                        Component.onCompleted: play()
                    }
                    VideoOutput { id: vo; anchors.fill: parent; visible: cur.kind === "video" }
                    Column {
                        visible: cur.kind === "audio"; anchors.centerIn: parent; spacing: 14
                        Ico { name: cur.icon; px: 128; anchors.horizontalCenter: parent.horizontalCenter }
                        Txt { text: mp.metaData.stringValue(MediaMetaData.Title) || cur.name; size: 20; anchors.horizontalCenter: parent.horizontalCenter }
                    }
                    MouseArea { anchors.fill: parent; onClicked: mp.playbackState === MediaPlayer.PlayingState ? mp.pause() : mp.play() }
                    // barra di avanzamento
                    Rectangle {
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 18 }
                        height: 5; radius: 3; color: Qt.rgba(1, 1, 1, 0.15)
                        Rectangle { height: parent.height; radius: 3; color: Theme.accent; width: mp.duration > 0 ? parent.width * mp.position / mp.duration : 0 }
                        MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: e => mp.position = mp.duration * e.x / width }
                    }
                }
            }

            // testo
            ScrollView {
                anchors.fill: parent; anchors.margins: 6
                visible: cur.kind === "text"
                TextArea {
                    id: scritto; ContextMenu.menu: MenuTesto { campo: scritto }
                    readOnly: true; text: cur.text; wrapMode: TextEdit.NoWrap
                    font.family: "JetBrains Mono"; font.pixelSize: Math.round(13 * Theme.testo); color: Theme.text
                    selectionColor: Theme.alpha(Theme.accent, 0.45)
                    background: null
                }
            }

            // cartelle e altri file
            Column {
                visible: cur.kind === "folder" || cur.kind === "other"
                anchors.centerIn: parent; spacing: 16
                Ico { name: cur.icon; px: 160; anchors.horizontalCenter: parent.horizontalCenter }
                Txt { text: cur.name; size: 20; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
                Txt { text: cur.mime + " · " + cur.size; size: 13; alpha: 0.6; anchors.horizontalCenter: parent.horizontalCenter }
            }

            // frecce laterali
            Repeater {
                model: api.count() > 1 ? [-1, 1] : []
                delegate: Rectangle {
                    required property int modelData
                    width: 44; height: 44; radius: 22
                    anchors.verticalCenter: parent.verticalCenter
                    x: modelData < 0 ? 14 : stage.width - width - 14
                    color: ar.containsMouse ? Theme.alpha(Theme.accent, 0.9) : Qt.rgba(0.07, 0.07, 0.11, 0.6)
                    opacity: stageHover.hovered ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(120) } }
                    Txt { anchors.centerIn: parent; text: modelData < 0 ? "‹" : "›"; size: 26; color: ar.containsMouse ? Theme.crust : Theme.text }
                    MouseArea { id: ar; anchors.fill: parent; hoverEnabled: true; onClicked: win.go(modelData) }
                }
            }
            HoverHandler { id: stageHover }
        }
    }
}
