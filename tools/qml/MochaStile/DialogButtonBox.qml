import QtQuick
import QtQuick.Templates as T

T.DialogButtonBox {
    id: b
    implicitWidth: contentWidth + leftPadding + rightPadding
    implicitHeight: 36 + topPadding + bottomPadding
    leftPadding: 20; rightPadding: 20; topPadding: 0; bottomPadding: 20
    spacing: 8; alignment: Qt.AlignRight; buttonLayout: T.DialogButtonBox.GnomeLayout       // l'azione per ultima, a destra
    contentWidth: { let w = 0; for (let i = 0; i < count; i++) w += itemAt(i).implicitWidth + (i ? spacing : 0); return w }
    delegate: Button { icon.name: "" }
    // il ruolo arriva dopo che il pulsante è nato: l'evidenza si dà quando ci sono tutti
    function evidenzia() {
        for (let i = 0; i < count; i++) {
            const p = itemAt(i), r = p.T.DialogButtonBox.buttonRole
            p.highlighted = r === T.DialogButtonBox.AcceptRole || r === T.DialogButtonBox.YesRole || r === T.DialogButtonBox.ApplyRole
        }
    }
    onCountChanged: Qt.callLater(evidenzia)
    Component.onCompleted: evidenzia()
    contentItem: ListView { implicitWidth: b.contentWidth; implicitHeight: 36; model: b.contentModel; spacing: b.spacing; orientation: ListView.Horizontal; interactive: false }
}
