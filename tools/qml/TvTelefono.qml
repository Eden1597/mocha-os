import QtQuick
import org.kde.prison as Prison
import Mocha
import "Lingua.js" as Lingua

// «Usa il telefono»: un codice da inquadrare, e il telefono fa da telecomando e tastiera finché Mocha TV è aperta.
Item {
    id: t
    property real u: 1
    property color acc: Theme.accent
    property bool aperta: false
    property string url: ""
    property bool porta: true
    property string rete: ""
    property string avviso: ""
    property bool collegato: false
    signal chiuso()
    visible: opacity > 0
    opacity: aperta ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }

    function apri() { url = ""; avviso = ""; collegato = false; aperta = true; forceActiveFocus(); api.telCodice() }
    function chiudi() { if (!aperta) return; aperta = false; chiuso() }
    Timer { interval: 100000; running: t.aperta && !t.collegato; repeat: true; onTriggered: api.telCodice() }      // il codice vale due minuti
    Timer { id: via; interval: 1300; onTriggered: t.chiudi() }
    Connections {
        target: api
        function onTelefono(m) {
            if (!t.aperta) return
            if (m.op === "codice") { t.url = m.url; t.porta = m.porta; t.rete = m.rete; if (!m.url) t.avviso = Lingua.t("Collega il PC a una rete per usare il telefono") }
            else if (m.op === "abbinato" && m.ospite) { t.collegato = true; via.restart() }
            else if (m.op === "porta") { t.avviso = m.frase; if (m.ok) { t.porta = true; api.telCodice() } }
        }
    }
    Keys.onPressed: e => {
        if (e.key === Qt.Key_Escape || e.key === Qt.Key_Back || e.key === Qt.Key_Home) chiudi()
        else if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space)) { if (!porta) api.telPorta(); else chiudi() }
        e.accepted = true
    }
    Rectangle { anchors.fill: parent; color: Theme.alpha(Theme.notte, 0.98) }
    MouseArea { anchors.fill: parent; hoverEnabled: true }
    Row {
        anchors.centerIn: parent; spacing: 90 * t.u
        Rectangle {
            width: 440 * t.u; height: width; radius: 40 * t.u; color: "white"
            anchors.verticalCenter: parent.verticalCenter
            scale: t.collegato ? 0.92 : 1; opacity: t.url ? 1 : 0.15
            Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
            Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
            Prison.Barcode { visible: t.url !== "" && !t.collegato; anchors.fill: parent; anchors.margins: 22 * t.u; barcodeType: Prison.Barcode.QRCode; content: t.url
                             foregroundColor: "#11111b"; backgroundColor: "white" }
            Txt { visible: t.collegato; anchors.centerIn: parent; text: "✓"; size: 200 * t.u; font.weight: Font.Bold; color: Theme.crust }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter; spacing: 22 * t.u; width: 760 * t.u
            Txt { width: parent.width; text: t.collegato ? Lingua.t("Telefono collegato") : Lingua.t("Inquadra col telefono"); display: true; size: 60 * t.u; font.weight: Font.Black; color: "white" }
            Txt { width: parent.width; wrapMode: Text.WordWrap; size: 26 * t.u; lineHeight: 1.25; color: Theme.subtext
                  text: t.collegato ? Lingua.t("Ora fa da telecomando e da tastiera.") : Lingua.t("Apri la fotocamera e tocca il link. Il telefono diventa telecomando e tastiera, anche per le password. Non serve un'app.") }
            Txt { width: parent.width; wrapMode: Text.WordWrap; visible: !t.collegato && t.rete !== ""; size: 22 * t.u; color: Theme.subtext
                  text: Lingua.t("Il telefono deve essere nella rete «%1». Vale finché Mocha TV resta aperta.", t.rete) }
            Txt { width: parent.width; wrapMode: Text.WordWrap; visible: text !== ""; size: 22 * t.u; color: Theme.peach
                  text: t.avviso || (!t.porta ? Lingua.t("Il firewall di questo PC blocca il telefono. Va aperta una porta, solo per la rete di casa. Chiede la password una volta sola.") : "") }
            Rectangle {
                width: pt.implicitWidth + 80 * t.u; height: 80 * t.u; radius: height / 2; color: t.acc
                Txt { id: pt; anchors.centerIn: parent; text: t.porta ? Lingua.t("Chiudi") : Lingua.t("Apri la porta"); size: 26 * t.u; font.weight: Font.Bold; color: Theme.crust }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: t.porta ? t.chiudi() : api.telPorta() }
            }
        }
    }
}
