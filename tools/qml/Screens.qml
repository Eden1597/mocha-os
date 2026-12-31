import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Al centro: 4 disposizioni degli schermi, e sotto la TV senza cavo. Frecce + Invio, oppure clic. Esc chiude.
Window {
    id: win
    width: 720; height: due ? 262 : 214
    color: "transparent"
    title: Lingua.t("Schermi")
    LayerShell.Window.scope: "mochaglass-screens"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorNone
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; row.forceActiveFocus() }

    readonly property var nomi: api.names()
    readonly property bool due: nomi.length > 1
    property string cur: api.current()
    property var opts: [["entrambi", Lingua.t("Entrambi"), Lingua.t("Schermo esteso")], ["principale", Lingua.t("Solo principale"), nomi[0] || ""],
                        ["duplica", Lingua.t("Duplica"), Lingua.t("Stessa immagine")], ["secondo", Lingua.t("Solo secondo"), nomi[1] || ""]]
    property int sel: due ? Math.max(0, opts.findIndex(o => o[0] === cur)) : 4      // 4 e 5: i due pulsanti sotto
    function pick(i) { if (i < 4) api.choose(opts[i][0]); else api.apri(i === 4 ? "trasmetti" : "schermi"); Qt.quit() }
    function lato(n) { sel = sel > 3 ? 4 + (sel - 4 + 1) % 2 : (sel + n + 4) % 4 }
    Timer { interval: 12000; running: true; onTriggered: Qt.quit() }    // se lasciata aperta

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95
        scale: 0.94; opacity: 0
        Component.onCompleted: { scale = 1; opacity = 1 }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        RowLayout {
            id: row
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: sotto.top; bottomMargin: 12 }
            spacing: 12
            focus: true
            Keys.onLeftPressed: win.lato(-1)
            Keys.onRightPressed: win.lato(1)
            Keys.onDownPressed: if (win.sel < 4) win.sel = win.sel < 2 ? 4 : 5
            Keys.onUpPressed: if (win.due && win.sel > 3) win.sel = win.sel === 4 ? 0 : 3
            Keys.onReturnPressed: win.pick(win.sel)
            Keys.onEnterPressed: win.pick(win.sel)
            Keys.onEscapePressed: Qt.quit()
            ColumnLayout { visible: !win.due; Layout.fillWidth: true; Layout.leftMargin: 16; spacing: 4
                Txt { Layout.fillWidth: true; text: Lingua.t("Un solo schermo collegato"); size: 20; display: true; font.weight: Font.Bold }
                Txt { Layout.fillWidth: true; text: Lingua.t("Collega un monitor per scegliere come usarli insieme."); size: 14; alpha: 0.75 } }
            Repeater {
                model: win.due ? win.opts : []
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool on: win.sel === index
                    Layout.fillWidth: true; Layout.fillHeight: true; radius: 20
                    color: on ? Theme.alpha(Theme.accent, 0.25) : (ma.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04))
                    border.width: on ? 2 : 0; border.color: Theme.accent
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    Column {
                        anchors.centerIn: parent; spacing: 8
                        // disegnino dei due schermi
                        Item {
                            width: 84; height: 44; anchors.horizontalCenter: parent.horizontalCenter
                            readonly property string k: modelData[0]
                            Rectangle { x: parent.k === "duplica" ? 18 : 0; y: parent.k === "duplica" ? 6 : 6; width: 40; height: 28; radius: 5
                                        color: parent.k === "secondo" ? "transparent" : Theme.alpha(Theme.accent, parent.k === "duplica" ? 0.5 : 0.9)
                                        border.width: 2; border.color: parent.k === "secondo" ? Theme.overlay : Theme.accent }
                            Rectangle { x: parent.k === "duplica" ? 26 : 44; y: parent.k === "duplica" ? 12 : 6; width: 40; height: 28; radius: 5
                                        color: parent.k === "principale" ? "transparent" : Theme.alpha(Theme.accent, 0.9)
                                        border.width: 2; border.color: parent.k === "principale" ? Theme.overlay : Theme.accent }
                        }
                        Txt { text: modelData[1]; size: 14; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
                        Txt { text: modelData[2]; size: 12; alpha: 0.6; anchors.horizontalCenter: parent.horizontalCenter }
                    }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onEntered: win.sel = index; onClicked: win.pick(index) }
                }
            }
        }
        RowLayout {
            id: sotto
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 56; spacing: 12
            Repeater {
                model: [[Lingua.t("Trasmetti alla TV"), Lingua.t("Senza cavo, se la TV è vicina")], [Lingua.t("Posizione e misura"), Lingua.t("Anche luminosità e luce notturna")]]
                delegate: Rectangle {
                    id: vo
                    required property var modelData
                    required property int index
                    readonly property bool on: win.sel === index + 4
                    Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.fillHeight: true; radius: 16
                    color: on ? Theme.alpha(Theme.accent, 0.25) : Qt.rgba(1, 1, 1, 0.05)
                    border.width: on ? 2 : 0; border.color: Theme.accent
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    Accessible.role: Accessible.Button; Accessible.name: modelData[0]; Accessible.onPressAction: win.pick(index + 4)
                    ColumnLayout { anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; anchors.topMargin: 8; anchors.bottomMargin: 8; spacing: 0
                        Txt { Layout.fillWidth: true; text: vo.modelData[0]; size: 14; font.weight: Font.DemiBold }
                        Txt { Layout.fillWidth: true; text: vo.modelData[1]; size: 12; alpha: 0.75 } }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: win.sel = vo.index + 4; onClicked: win.pick(vo.index + 4) }
                }
            }
        }
    }
}
