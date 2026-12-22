import QtQuick
import QtQuick.Layouts

// L'intestazione di tutte le finestre: icona 48, titolo 28, una riga che dice lo stato, azioni e X sulla stessa linea.
// I pulsanti messi dentro Testata { } finiscono fra il titolo e la X.
RowLayout {
    id: t
    property string icona: ""
    property string titolo
    property string sotto: ""
    property bool aCapo: false             // titoli lunghi, come i verdetti: vanno su più righe
    property int taglio: Text.ElideRight   // dove si accorcia la riga sotto (i nomi dei file: ElideMiddle)
    property color stato: "transparent"   // pallino sull'icona: verde, arancio o rosso
    property bool pulsa: false             // pulsa quando c'è qualcosa da guardare
    default property alias azioni: az.data
    signal chiudi()
    Layout.fillWidth: true
    spacing: 16
    Ico { visible: t.icona !== ""; name: t.icona; px: 48
        Rectangle { visible: t.stato.a > 0; width: 14; height: 14; radius: 7; color: t.stato; border.width: 2; border.color: Theme.crust
            anchors { right: parent.right; bottom: parent.bottom; margins: -3 }
            SequentialAnimation on opacity { running: t.pulsa; loops: Animation.Infinite; onStopped: parent.opacity = 1
                NumberAnimation { to: 0.35; duration: 700 } NumberAnimation { to: 1; duration: 700 } } } }
    ColumnLayout {
        Layout.fillWidth: true; spacing: 2
        Txt { Layout.fillWidth: true; text: t.titolo; size: 28; display: true; font.weight: Font.Bold; wrapMode: t.aCapo ? Text.Wrap : Text.NoWrap; maximumLineCount: t.aCapo ? 3 : 1 }
        Txt { Layout.fillWidth: true; visible: text !== ""; text: t.sotto; size: 13; alpha: 0.6; elide: t.taglio; wrapMode: t.aCapo ? Text.WordWrap : Text.NoWrap; maximumLineCount: t.aCapo ? 2 : 1 }
    }
    RowLayout { id: az; spacing: 8; visible: children.length > 0 }
    Chiudi { onClicked: t.chiudi() }
}
