import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Scheda della chiavetta: in basso a destra, sopra il pannello.
Window {
    id: win
    width: 420; height: 206
    color: "transparent"
    title: Lingua.t("Chiavetta USB")
    LayerShell.Window.scope: "mochaglass-usb"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorRight
    LayerShell.Window.margins.bottom: 70
    LayerShell.Window.margins.right: 12
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    Component.onCompleted: visible = true

    property var info: api.info()
    property int photos: -1
    property string msg: ""
    property real prog: -1
    Timer { interval: 50; running: true; onTriggered: win.photos = api.photoCount() }
    Timer { interval: 1500; repeat: true; running: true; onTriggered: if (!api.collegata()) Qt.quit() }     // staccata: la scheda non serve più
    Timer { id: life; interval: 25000; running: win.prog < 0; onTriggered: Qt.quit() }
    Connections { target: api
        function onProgress(i, n) { win.prog = i / n; win.msg = Lingua.t("Importo… %1 di %2", i, n) }
        function onDone(t) { win.prog = -1; win.msg = t; life.restart() } }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    function gb(b) { return b >= 1e9 ? Lingua.t("%1 GB", (b / 1e9).toFixed(1).replace(".", ",")) : Lingua.t("%1 MB", Math.round(b / 1e6)) }

    Glass {
        anchors.fill: parent; anchors.margins: 8
        opacityLevel: 0.94
        opacity: 0; x: 30
        Component.onCompleted: { opacity = 1; x = 0 }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        Behavior on x { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        ColumnLayout {
            anchors.fill: parent; spacing: 12
            RowLayout {
                spacing: 14
                Rectangle { width: 52; height: 52; radius: 16; color: Theme.alpha(Theme.accent, 0.2)
                    Ico { anchors.centerIn: parent; name: "drive-removable-media-usb"; px: 32 } }
                ColumnLayout { spacing: 2; Layout.fillWidth: true
                    Txt { text: win.info.name; size: 16; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                    Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; size: 12; alpha: win.msg ? 0.85 : 0.65
                          text: win.msg || (win.photos > 0 ? Lingua.t("%1 usati di %2 · %3 foto e video", win.gb(win.info.used), win.gb(win.info.total), win.photos) : Lingua.t("%1 usati di %2", win.gb(win.info.used), win.gb(win.info.total))) } }
                Chiudi { onClicked: Qt.quit() }
            }
            Rectangle { Layout.fillWidth: true; height: 6; radius: 3; color: Qt.rgba(1, 1, 1, 0.1)
                Rectangle { height: parent.height; radius: 3; color: Theme.accent
                            width: parent.width * (win.prog >= 0 ? win.prog : win.info.used / Math.max(1, win.info.total))
                            Behavior on width { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } } } }
            Item { Layout.fillHeight: true }
            RowLayout { spacing: 8
                Btn { text: Lingua.t("Apri"); icon: "document-open-folder"; primary: true; onClicked: { api.open(); Qt.quit() } }
                Btn { visible: win.photos > 0; text: Lingua.t("Importa foto"); icon: "folder-pictures"; enabled: win.prog < 0
                      onClicked: { win.msg = Lingua.t("Preparo l'importazione…"); api.importPhotos() } }
                Item { Layout.fillWidth: true }
                Btn { text: Lingua.t("Espelli"); icon: "media-eject"
                      onClicked: { let e = api.eject(); if (e === "") Qt.quit(); else win.msg = e } }
            }
        }
    }
}
