import QtQuick
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// «Parte il gioco e il PC si prepara da solo»: l'isola dice «Modalità Gioco», accanto entrano una alla volta
// le cose che sono cambiate. Dopo cinque secondi se ne va. Sta sopra il gioco senza prendere clic né tasti.
Window {
    id: win
    readonly property real u: Math.min(height / 1080, width / 1920)          // misure della presentazione, su qualunque schermo
    width: Screen.width; height: Screen.height
    color: "transparent"
    title: Lingua.t("Modalità Gioco")
    flags: Qt.WindowTransparentForInput | Qt.FramelessWindowHint
    LayerShell.Window.scope: "mochaglass-preparo"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    Component.onCompleted: { visible = true; entra.start() }

    property real isola: 0          // 0 = piccola e nascosta, 1 = aperta
    property real velo: 0
    property real testi: 1
    SequentialAnimation {
        id: entra
        PauseAnimation { duration: Theme.ms(400) }                 // lascia comparire la finestra del gioco
        ParallelAnimation {
            NumberAnimation { target: win; property: "isola"; to: 1; duration: Theme.ms(640); easing.type: Easing.OutExpo }
            NumberAnimation { target: win; property: "velo"; to: 1; duration: Theme.ms(400) }
        }
        PauseAnimation { duration: 3600 }
        ParallelAnimation {
            NumberAnimation { target: win; property: "testi"; to: 0; duration: Theme.ms(320); easing.type: Easing.InCubic }
            NumberAnimation { target: win; property: "velo"; to: 0; duration: Theme.ms(400) }
            SequentialAnimation { PauseAnimation { duration: Theme.ms(160) }
                NumberAnimation { target: win; property: "isola"; to: 0; duration: Theme.ms(400); easing.type: Easing.InOutCubic } }
        }
        ScriptAction { script: Qt.quit() }
    }

    // un velo a sinistra: le scritte si leggono anche su un gioco chiaro
    Rectangle { anchors.fill: parent; opacity: win.velo
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.alpha(Theme.crust, 0.75) }
            GradientStop { position: 0.55; color: Theme.alpha(Theme.crust, 0) } } }

    Rectangle {
        id: pillola
        anchors.horizontalCenter: parent.horizontalCenter; y: 6
        width: 200 + (Math.max(450 * win.u, nome.implicitWidth + 96 * win.u) - 200) * win.isola; height: 46 + (76 * win.u - 46) * win.isola
        radius: Math.min(height / 2, 34 * win.u); opacity: Math.min(1, win.isola * 4)
        color: Qt.rgba(0.024, 0.024, 0.039, 0.97); border.width: 1.2; border.color: Theme.alpha(Theme.accent, 0.4); clip: true
        Txt { id: nome; anchors.centerIn: parent; text: Lingua.t("Modalità Gioco"); display: true; size: 34 * win.u; font.weight: Font.DemiBold; color: "white"
              opacity: Math.max(0, win.isola * 2.5 - 1.5) }
    }

    Column {
        x: 120 * win.u; y: 420 * win.u; spacing: 26 * win.u; opacity: win.testi
        Repeater {
            model: api.righe
            Item {
                id: riga
                required property string modelData
                required property int index
                property real q: 0
                property real cerchio: 0
                width: 900 * win.u; height: 82 * win.u; opacity: q
                transform: Translate { x: -70 * win.u * (1 - riga.q) }
                SequentialAnimation { running: true
                    PauseAnimation { duration: 1000 + riga.index * 500 }
                    ParallelAnimation {
                        NumberAnimation { target: riga; property: "q"; to: 1; duration: Theme.ms(480); easing.type: Easing.OutExpo }
                        NumberAnimation { target: riga; property: "cerchio"; to: 1; duration: Theme.ms(360); easing.type: Easing.OutBack } } }
                Rectangle { width: 58 * win.u; height: width; radius: width / 2; y: 12 * win.u; color: Theme.accent; scale: riga.cerchio
                    Txt { anchors.centerIn: parent; text: "✓"; size: 34 * win.u; font.weight: Font.Bold; color: Theme.crust } }
                Txt { x: 86 * win.u; anchors.verticalCenter: parent.verticalCenter; text: riga.modelData; display: true; size: 62 * win.u
                      font.weight: Font.DemiBold; font.letterSpacing: -1.4 * win.u; color: "white"; style: Text.Raised; styleColor: Theme.alpha(Theme.crust, 0.35) }
            }
        }
    }
}
