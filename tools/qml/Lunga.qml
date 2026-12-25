import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha

// Cattura lunga: conto alla rovescia, avanzamento, risultato. Non prende la tastiera finché cattura: la finestra attiva resta la tua.
Window {
    id: win
    width: 440; height: fase === "fatto" ? 250 : 166
    color: "transparent"
    title: "Cattura lunga"
    readonly property string demo: demoFile
    LayerShell.Window.scope: "mochaglass-lunga"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorRight
    LayerShell.Window.margins.bottom: 70
    LayerShell.Window.margins.right: 12
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone

    property string fase: "conto"      // conto | lavora | fatto | male
    property int conto: 3
    property int px: 0
    property var r: ({})
    property string msg: ""
    Component.onCompleted: {
        visible = true
        if (demo) { fase = "fatto"; r = { file: demo, w: 1543, h: 9200, nota: "" } }
        else if (!api.puo()) { fase = "male"; r = { nota: "Manca ydotool, che gira la rotella al posto tuo" } } }
    Timer { interval: 1000; repeat: true; running: win.fase === "conto" && !win.demo
            onTriggered: if (--win.conto === 0) { win.fase = "lavora"; api.parti() } }
    Timer { id: life; interval: 20000; running: (win.fase === "fatto" || win.fase === "male") && !sopra.hovered; onTriggered: Qt.quit() }
    Connections { target: api
        function onAvanza(p) { win.px = p }
        function onDetto(t) { win.msg = t }
        function onFinito(m) { win.r = m; win.fase = m.ok ? "fatto" : "male" } }

    Glass {
        anchors.fill: parent; anchors.margins: 8
        opacityLevel: 0.94
        opacity: 0; x: 30
        Component.onCompleted: { opacity = 1; x = 0 }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        Behavior on x { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        HoverHandler { id: sopra }
        RowLayout {
            anchors.fill: parent; spacing: 16
            Rectangle {
                Layout.preferredWidth: win.fase === "fatto" ? 96 : 52; Layout.preferredHeight: win.fase === "fatto" ? 200 : 52
                Layout.alignment: Qt.AlignTop; radius: 16; color: Theme.alpha(Theme.accent, 0.2); clip: true
                Txt { visible: win.fase === "conto"; anchors.centerIn: parent; text: win.conto; size: 26; font.weight: Font.DemiBold }
                Ico { visible: win.fase === "lavora" || win.fase === "male"; anchors.centerIn: parent; name: "camera-photo-symbolic"; px: 26 }
                Image { visible: win.fase === "fatto"; anchors.fill: parent; anchors.margins: 6; fillMode: Image.PreserveAspectCrop; verticalAlignment: Image.AlignTop
                        asynchronous: true; sourceSize.width: 180; source: win.fase === "fatto" ? "file://" + encodeURI(win.r.file).replace(/#/g, "%23").replace(/\?/g, "%3F") : "" }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 8
                RowLayout {
                    Txt { Layout.fillWidth: true; size: 16; font.weight: Font.DemiBold
                          text: win.fase === "conto" ? "Metti il puntatore sulla pagina" : win.fase === "lavora" ? "Scorro la pagina…" : win.fase === "fatto" ? "Cattura lunga pronta" : "Non ci sono riuscito" }
                    Chiudi { onClicked: { api.ferma(); Qt.quit() } }
                }
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12; alpha: 0.7
                      text: win.fase === "conto" ? "Parto fra un attimo. Poi non toccare il mouse finché scorro."
                            : win.fase === "lavora" ? (win.px ? win.px.toLocaleString(Qt.locale("it_IT"), "f", 0) + " punti finora" : "Prima foto…")
                            : win.msg || win.r.nota || (win.r.w + " × " + win.r.h + " · salvata in Immagini") }
                Item { Layout.fillHeight: true }
                Btn { visible: win.fase === "lavora"; text: "Basta così"; onClicked: api.ferma() }
                GridLayout { visible: win.fase === "fatto"; columns: 2; rowSpacing: 8; columnSpacing: 8
                    Btn { text: "Apri"; primary: true; onClicked: { api.fai("apri"); Qt.quit() } }
                    Btn { text: "Copia"; onClicked: api.fai("copia") }
                    Btn { text: "Salva PDF"; onClicked: { win.msg = "Preparo il PDF…"; api.fai("pdf") } }
                    Btn { text: "Cartella"; onClicked: { api.fai("cartella"); Qt.quit() } }
                }
            }
        }
    }
}
