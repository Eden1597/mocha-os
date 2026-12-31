import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Pillola privacy in alto al centro: chi usa microfono/webcam. Sparisce da sola quando smettono.
Window {
    id: win
    width: pill.implicitWidth + 24; height: 64
    color: "transparent"
    title: Lingua.t("Privacy")
    LayerShell.Window.scope: "mochaglass-privacy"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop
    LayerShell.Window.margins.top: 6
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    Component.onCompleted: visible = true

    property var st: api.state()
    property int emptyTicks: 0
    readonly property bool mic: st.mic.length > 0
    readonly property bool cam: st.cam.length > 0
    Timer {
        interval: 1500; running: true; repeat: true
        onTriggered: {
            win.st = api.state()
            win.emptyTicks = (win.mic || win.cam) ? 0 : win.emptyTicks + 1
            if (win.emptyTicks >= 2) out.start()
        }
    }
    SequentialAnimation { id: out
        NumberAnimation { target: pill; property: "opacity"; to: 0; duration: Theme.ms(240) }
        ScriptAction { script: Qt.quit() } }

    Rectangle {
        id: pill
        anchors.centerIn: parent
        implicitWidth: row.implicitWidth + 28; height: 40; radius: 20
        color: Qt.rgba(0.07, 0.07, 0.11, vetri.attivo ? 0.76 : 0.92)
        border.width: 1; border.color: win.st.muted ? Qt.rgba(1, 1, 1, 0.15) : Theme.alpha(win.cam ? Theme.green : Theme.yellow, 0.7)
        opacity: 0; y: -20
        Component.onCompleted: { vetri.aggiungi(pill); opacity = 1; y = 0 }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        Behavior on y { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
        RowLayout {
            id: row
            anchors.centerIn: parent; spacing: 10
            Rectangle { width: 10; height: 10; radius: 5; color: win.cam ? Theme.green : (win.st.muted ? Theme.overlay : Theme.yellow)
                SequentialAnimation on opacity { loops: Animation.Infinite; running: !win.st.muted
                    NumberAnimation { to: 0.35; duration: 900 } NumberAnimation { to: 1; duration: 900 } } }
            Ico { visible: win.cam; name: "camera-web"; px: 18 }
            Ico { visible: win.mic; name: win.st.muted ? "microphone-sensitivity-muted" : "audio-input-microphone"; px: 18 }
            Txt {
                size: 13
                text: {
                    let who = win.st.cam.concat(win.st.mic.filter(a => win.st.cam.indexOf(a) < 0))
                    let what = win.cam && win.mic ? Lingua.t("webcam e microfono") : win.cam ? "webcam" : Lingua.t("microfono")
                    return (win.st.muted && win.mic ? Lingua.t("%1 · %2 (muto)", who.slice(0, 2).join(", ") || Lingua.t("Un'app"), what) : ("" + (who.slice(0, 2).join(", ") || Lingua.t("Un'app")) + " · " + what))
                }
            }
            Rectangle { visible: win.mic; width: 1; height: 18; color: Qt.rgba(1, 1, 1, 0.15) }
            Txt { visible: win.mic; text: win.st.muted ? Lingua.t("Riattiva") : Lingua.t("Silenzia"); size: 13; color: Theme.accent; font.weight: Font.DemiBold }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                    onClicked: { if (win.mic) { api.toggleMic(); win.st = api.state() } else api.settings() } }
    }
}
