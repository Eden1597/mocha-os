import QtQuick
import QtQuick.Layouts
import Mocha

// «Perché non si apre»: il motivo in una frase, cosa fare, e quello che l'app ha scritto prima di chiudersi.
Window {
    id: win
    width: 680; height: 560
    visible: true
    color: "transparent"
    title: "Perché non si apre"
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property var d: api.dati()
    property string stato: ""
    property bool lavoro: false
    property bool andata: false
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    Connections { target: api; function onEsito(ok, frase) { win.lavoro = false; win.stato = frase; win.andata = ok } }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        ColumnLayout {
            anchors.fill: parent; spacing: 16
            RowLayout {
                Layout.fillWidth: true; spacing: 16
                Ico { name: win.d.icona; px: 48 }
                ColumnLayout { Layout.fillWidth: true; spacing: 2
                    Txt { Layout.fillWidth: true; text: win.d.motivo; size: 22; display: true; font.weight: Font.Bold; wrapMode: Text.WordWrap }
                    Txt { Layout.fillWidth: true; text: win.d.nome + " non si apre · " + win.d.quandoTesto; size: 12; alpha: 0.5 } }
                Chiudi { Layout.alignment: Qt.AlignTop; onClicked: Qt.quit() }
            }
            Txt { Layout.fillWidth: true; visible: !!text; text: win.stato || win.d.aiuto; size: 14; wrapMode: Text.WordWrap
                  color: win.stato ? (win.andata ? Theme.green : Theme.peach) : Theme.text }
            Rectangle {
                Layout.fillWidth: true; Layout.fillHeight: true; radius: 16; color: Qt.rgba(0, 0, 0, 0.28); clip: true
                Flickable {
                    anchors.fill: parent; anchors.margins: 14; contentHeight: reg.implicitHeight; contentY: Math.max(0, contentHeight - height)
                    boundsBehavior: Flickable.StopAtBounds
                    TextEdit { id: reg; width: parent.width; readOnly: true; selectByMouse: true; wrapMode: TextEdit.WrapAnywhere; textFormat: TextEdit.PlainText
                        font.family: "monospace"; font.pixelSize: 12; color: Theme.text; opacity: 0.8
                        text: win.d.registro.length ? win.d.registro.join("\n") : "Non ha scritto niente prima di chiudersi." }
                }
            }
            Txt { Layout.fillWidth: true; visible: !!win.d.comando; text: "Ripara esegue: " + win.d.comando; size: 11; alpha: 0.45; elide: Text.ElideRight }
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Btn { text: "Copia"; icon: "edit-copy"; onClicked: { api.copia(); win.andata = true; win.stato = "Copiato" } }
                Btn { text: "Chiedi a Mocha AI"; icon: "mochaglass-ai"; onClicked: api.chiedi() }
                Item { Layout.fillWidth: true }
                Btn { text: "Riprova"; primary: !win.d.pulsante || win.andata; onClicked: { api.riprova(); Qt.quit() } }
                Btn { visible: !!win.d.pulsante; enabled: !win.lavoro; opacity: enabled ? 1 : 0.5; primary: !win.andata; text: win.lavoro ? "Riparo…" : win.d.pulsante
                      onClicked: { win.lavoro = true; win.stato = ""; api.ripara() } }
            }
        }
    }
}
