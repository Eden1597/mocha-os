import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// «Incolla come…»: accanto al puntatore, le forme utili di quello che hai copiato. Numero, frecce o clic; Esc chiude.
Window {
    id: win
    color: "transparent"
    title: Lingua.t("Incolla come")
    LayerShell.Window.scope: "mochaglass-incolla"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; tasti.forceActiveFocus() }

    readonly property var d: api.dati()
    property int sel: 0
    property bool messa: false
    function scegli(i) { if (i < 0 || i >= d.forme.length) return; if (api.scegli(i)) Qt.quit(); else visible = false }
    // la finestra copre lo schermo: il primo posto in cui vede il puntatore è dove nasce la scheda
    function metti(x, y) {
        if (messa) return
        messa = true
        card.x = Math.max(10, Math.min(width - card.width - 10, x - 40))
        card.y = y + card.height + 24 < height ? y + 12 : Math.max(10, y - card.height - 12)
    }
    Timer { interval: 160; running: true; onTriggered: win.metti(win.width / 2 - card.width / 2 + 40, win.height / 2 - card.height / 2) }

    Item {
        id: tasti
        anchors.fill: parent; focus: true
        Keys.onPressed: (e) => {
            const n = win.d.forme.length
            if (e.key === Qt.Key_Escape) Qt.quit()
            else if (e.key >= Qt.Key_1 && e.key <= Qt.Key_9) win.scegli(e.key - Qt.Key_1)
            else if (e.key === Qt.Key_Down || e.key === Qt.Key_Tab) win.sel = n ? (win.sel + 1) % n : 0
            else if (e.key === Qt.Key_Up) win.sel = n ? (win.sel + n - 1) % n : 0
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) win.scegli(win.sel)
            e.accepted = true
        }
    }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onPositionChanged: (e) => win.metti(e.x, e.y); onEntered: win.metti(mouseX, mouseY); onClicked: Qt.quit() }

    Glass {
        id: card
        width: 430; height: col.implicitHeight + 28
        radius: 26; opacityLevel: 0.95; padding: 14
        scale: win.messa ? 1 : 0.94; opacity: win.messa ? 1 : 0
        transformOrigin: Item.TopLeft
        Behavior on scale { NumberAnimation { duration: Theme.ms(220); easing.type: Easing.OutBack } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(120) } }
        MouseArea { anchors.fill: parent }
        ColumnLayout {
            id: col
            width: parent.width; spacing: 4
            ColumnLayout {
                Layout.fillWidth: true; Layout.leftMargin: 10; Layout.rightMargin: 10; Layout.topMargin: 4; Layout.bottomMargin: 6; spacing: 1
                Txt { text: Lingua.t("Incolla come…"); size: 16; font.weight: Font.Bold }
                Txt { Layout.fillWidth: true; text: win.d.titolo; size: 12; alpha: 0.6; elide: Text.ElideRight; maximumLineCount: 1 }
            }
            Repeater {
                model: win.d.forme
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true; implicitHeight: 50; radius: 16
                    color: index === win.sel ? Theme.alpha(Theme.accent, 0.22) : "transparent"
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; spacing: 12
                        Ico { name: modelData.icona; px: 20 }
                        ColumnLayout { Layout.fillWidth: true; spacing: 0
                            Txt { Layout.fillWidth: true; text: modelData.nome; size: 14; font.weight: Font.DemiBold }
                            Txt { Layout.fillWidth: true; visible: !!modelData.anteprima; text: modelData.anteprima || ""; size: 12; alpha: 0.6; elide: Text.ElideRight; maximumLineCount: 1; textFormat: Text.PlainText } }
                        Rectangle { implicitWidth: 24; implicitHeight: 24; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.08)
                            Txt { anchors.centerIn: parent; text: index + 1; size: 12; alpha: 0.7 } }
                    }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onPositionChanged: win.sel = index
                        onClicked: win.scegli(index) }
                }
            }
            Txt { visible: !win.d.forme.length; Layout.leftMargin: 10; Layout.bottomMargin: 8; size: 13; alpha: 0.7
                  text: win.d.tipo === "segreto" ? Lingua.t("Non la mostro e non la cambio.") : win.d.tipo === "vuoto" ? Lingua.t("Copia qualcosa e riprova.") : Lingua.t("È già nella forma più semplice.") }
        }
    }
}
