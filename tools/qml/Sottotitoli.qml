import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Striscia dei sottotitoli: in basso al centro, sopra tutto (anche i video a schermo intero). Non prende mai la tastiera.
Window {
    id: win
    width: 980; height: 150
    color: "transparent"
    title: Lingua.t("Sottotitoli dal vivo")
    LayerShell.Window.scope: "mochaglass-sottotitoli"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.margins.bottom: 84
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    Component.onCompleted: { visible = true; api.parti() }

    property string prima: ""
    property string ora: ""
    property string st: "avvio"
    property bool lento: false
    property int px: 24
    readonly property bool vuoto: prima === "" && ora === ""
    // dopo un po' di silenzio la riga vecchia se ne va
    Timer { id: via; interval: 6000; onTriggered: { win.prima = ""; win.ora = "" } }
    Connections { target: api
        function onTesto(t, chiusa) {
            via.restart()
            if (chiusa) { if (t !== "") win.prima = t; win.ora = "" } else win.ora = t }
        function onStato(s) { if (s === "lento") win.lento = true; else win.st = s } }

    Glass {
        id: lastra
        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 8
        width: Math.min(win.width - 16, Math.max(300, testi.implicitWidth + 96)); height: Math.max(52, testi.implicitHeight + 24)
        opacityLevel: 0.88; ariaOmbra: 6
        opacity: 0
        Component.onCompleted: opacity = 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
        Behavior on width { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Behavior on height { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Item {
            anchors.fill: parent
            Column {
                id: testi
                anchors.centerIn: parent; anchors.horizontalCenterOffset: -14; spacing: 2
                Txt { visible: win.vuoto; anchors.horizontalCenter: parent.horizontalCenter; size: 14; alpha: 0.65
                      text: win.st === "manca" ? Lingua.t("Manca il motore della voce. Aprilo da Impostazioni › Mocha AI") : win.st === "errore" ? Lingua.t("Non riesco ad ascoltare il suono del PC")
                            : win.st === "avvio" ? Lingua.t("Preparo i sottotitoli…") : win.lento ? Lingua.t("In ascolto · su questo PC il testo arriva in ritardo") : Lingua.t("In ascolto…") }
                Txt { visible: win.prima !== ""; width: Math.min(implicitWidth, win.width - 120); anchors.horizontalCenter: parent.horizontalCenter
                      text: win.prima; size: win.ora !== "" ? win.px - 5 : win.px; alpha: win.ora !== "" ? 0.6 : 1
                      wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; maximumLineCount: win.ora !== "" ? 1 : 3; elide: win.ora !== "" ? Text.ElideLeft : Text.ElideRight }
                Txt { visible: win.ora !== ""; width: Math.min(implicitWidth, win.width - 120); anchors.horizontalCenter: parent.horizontalCenter
                      text: win.ora; size: win.px; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; maximumLineCount: 3; elide: Text.ElideRight }
            }
            Chiudi { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; scale: 0.8; opacity: sopra.hovered || win.vuoto ? 1 : 0.25
                     onClicked: { api.ferma(); Qt.quit() } }
            HoverHandler { id: sopra }
        }
    }
}
