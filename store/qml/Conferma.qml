import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import "."
import "Lingua.js" as Lingua

// Conferma di ciò che non si annulla: il pulsante rosso dice l'azione, il fuoco parte da «Annulla».
QQC2.Dialog {
    id: d
    property string testo
    property string azione: Lingua.t("Rimuovi")
    parent: QQC2.Overlay.overlay; anchors.centerIn: parent
    modal: true; padding: 20; implicitWidth: 420
    background: Rectangle { radius: 20; color: Theme.mantle; border.width: 1; border.color: Theme.line }
    header: QQC2.Label { text: d.title; padding: 20; bottomPadding: 0; font.pixelSize: 20; font.weight: Font.Bold; color: Theme.text; elide: Text.ElideRight }
    onOpened: annulla.forceActiveFocus()
    QQC2.Label { text: d.testo; color: Theme.text; wrapMode: Text.Wrap; width: 380 }
    footer: Item {
        implicitHeight: riga.implicitHeight + 32
        RowLayout {
            id: riga
            anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter }
            spacing: 8
            GlassButton { id: annulla; text: Lingua.t("Annulla"); onClicked: d.reject(); Keys.onReturnPressed: d.reject() }
            GlassButton { text: d.azione; primary: true; danger: true; onClicked: d.accept(); Keys.onReturnPressed: d.accept() }
        }
    }
}
