import QtQuick
import QtQuick.Layouts

// Il protagonista della finestra: la cosa importante in un riquadro pieno d'accento, con il suo rimedio. Uno solo per vista.
// I pulsanti messi dentro Protagonista { } vanno a capo se non ci stanno. Usa Btn con `inverso: true`: si leggono sull'accento.
Rectangle {
    id: p
    property string sopra: ""
    property string utente: ""            // nome di una persona: la sua icona, a destra
    property string foto: ""              // percorso della sua foto; senza, le iniziali
    property string titolo
    property string sotto: ""
    property real quota: -1                // da 0 a 1: una barra (batteria, spazio); sotto zero non c'è
    property bool allarme: false           // la barra diventa rossa
    default property alias azioni: az.data
    Layout.fillWidth: true
    implicitHeight: col.implicitHeight + 44
    radius: 20; color: Theme.accent
    Behavior on color { ColorAnimation { duration: Theme.ms(240) } }
    Utente {
        id: ritratto; visible: p.utente !== ""
        anchors { right: parent.right; rightMargin: 22; verticalCenter: parent.verticalCenter }
        width: 76; height: 76
        nome: p.utente; foto: p.foto; forma: Theme.icone[0]; raggio: Theme.icone[1]
        accento: Theme.crust; alto: Theme.alpha(Theme.crust, 0.9); basso: Theme.crust; scritta: Theme.accent     // il fondo qui è l'accento
    }
    ColumnLayout {
        id: col
        anchors { left: parent.left; right: ritratto.visible ? ritratto.left : parent.right; top: parent.top; margins: 22 }
        spacing: 8
        Txt { Layout.fillWidth: true; visible: text !== ""; text: p.sopra; size: 13; color: Theme.alpha(Theme.crust, 0.82); textFormat: Text.PlainText }
        Txt { Layout.fillWidth: true; text: p.titolo; size: 32; display: true; font.weight: Font.Bold; color: Theme.crust; textFormat: Text.PlainText
              wrapMode: Text.Wrap; maximumLineCount: 2; lineHeight: 1.05 }
        Txt { Layout.fillWidth: true; visible: text !== ""; text: p.sotto; size: 14; color: Theme.alpha(Theme.crust, 0.86); textFormat: Text.PlainText
              wrapMode: Text.WordWrap; maximumLineCount: 4; lineHeight: 1.15 }
        Rectangle { visible: p.quota >= 0; Layout.fillWidth: true; Layout.topMargin: 4; implicitHeight: 8; radius: 4; color: Theme.alpha(Theme.crust, 0.18)
            Rectangle { height: parent.height; radius: 4; width: parent.width * Math.max(0, Math.min(1, p.quota)); color: p.allarme ? "#a3123a" : Theme.crust
                Behavior on width { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } } } }
        Flow {                              // senza pulsanti non lascia un vuoto
            id: az
            readonly property bool ci: { for (let i = 0; i < children.length; i++) if (children[i].visible) return true; return false }
            Layout.fillWidth: true; Layout.topMargin: ci ? 8 : -col.spacing; Layout.preferredHeight: ci ? implicitHeight : 0; spacing: 8
        }
    }
}
