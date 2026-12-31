import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Scheda dell'iPhone collegato col cavo: solo le foto nuove. In basso a destra, come la chiavetta.
Window {
    id: win
    width: 440; height: 236
    color: "transparent"
    title: Lingua.t("Foto dell'iPhone")
    LayerShell.Window.scope: "mochaglass-usb"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorRight
    LayerShell.Window.margins.bottom: 70
    LayerShell.Window.margins.right: 12
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    Component.onCompleted: { if (!api.daSola()) visible = true; api.cerca() }

    property var s: ({ pronto: false, frase: Lingua.t("Cerco l'iPhone…"), nuove: 0 })
    property string msg: ""
    property real prog: -1
    property bool fatto: false
    Timer { id: life; interval: 30000; running: win.s.pronto && win.prog < 0; onTriggered: Qt.quit() }
    Connections { target: api
        function onStato(m) {
            // comparsa da sola: si fa vedere solo se c'è qualcosa da fare (foto nuove, o il telefono da sbloccare)
            if (m.basta || (api.daSola() && m.pronto && !m.nuove)) { Qt.quit(); return }
            win.s = m
            if (m.pronto || !m.via) win.visible = true }
        function onAvanza(i, n) { win.prog = i / n; win.msg = Lingua.t("Importo… %1 di %2", i, n) }
        function onFinito(t, ok) { win.prog = -1; win.msg = t; win.fatto = ok; life.restart() } }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    function gb(b) { return b >= 1e9 ? Lingua.t("%1 GB", (b / 1e9).toFixed(1).replace(".", ",")) : Lingua.t("%1 MB", Math.max(1, Math.round(b / 1e6))) }
    function via(tutte) { prog = 0; msg = Lingua.t("Preparo l'importazione…"); api.importaFoto(tutte) }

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
                    Ico { anchors.centerIn: parent; name: "smartphone"; px: 32 } }
                ColumnLayout { spacing: 2; Layout.fillWidth: true
                    Txt { text: win.s.pronto ? win.s.nome : "iPhone"; size: 16; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                    Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.65
                          text: !win.s.pronto ? win.s.frase : win.s.nuove ? win.s.nuove + (win.s.prima ? Lingua.t(" foto e video · ") : Lingua.t(" nuovi · ")) + win.gb(win.s.peso) : Lingua.t("Niente di nuovo: le hai già tutte") } }
                Chiudi { onClicked: { api.ferma(); Qt.quit() } }
            }
            Rectangle { visible: win.prog >= 0; Layout.fillWidth: true; height: 6; radius: 3; color: Qt.rgba(1, 1, 1, 0.1)
                Rectangle { height: parent.height; radius: 3; color: Theme.accent; width: parent.width * Math.max(0, win.prog)
                            Behavior on width { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } } } }
            Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.8
                  text: win.msg || (win.s.pronto && win.s.nuove ? Lingua.t("Vanno in Immagini › iPhone, una cartella per mese. Sul telefono non tocco niente.") : "") }
            Item { Layout.fillHeight: true }
            RowLayout { spacing: 8; visible: win.s.pronto
                Btn { visible: win.s.nuove > 0 && !win.fatto && win.prog < 0; text: win.s.prima ? Lingua.t("Importa tutto") : Lingua.t("Importa le nuove"); primary: true; onClicked: win.via(true) }
                Btn { visible: win.s.nuove > 0 && !win.fatto && win.prog < 0 && !!win.s.prima; text: Lingua.t("Solo l'ultimo mese"); onClicked: win.via(false) }
                Btn { visible: win.prog >= 0; text: Lingua.t("Ferma"); onClicked: api.ferma() }
                Btn { visible: win.fatto; text: Lingua.t("Apri la cartella"); primary: true; onClicked: { api.apri(); Qt.quit() } }
            }
        }
    }
}
