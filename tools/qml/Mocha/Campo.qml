import QtQuick
import "Lingua.js" as Lingua

// Campo di testo. `segreto`: puntini, con l'occhio per guardare. `accettato` arriva con Invio.
Rectangle {
    id: c
    property alias text: t.text
    property string esempio
    property string nome
    property bool segreto: false
    property bool visto: false
    readonly property bool scrive: t.activeFocus
    signal accettato()
    function prendiFuoco() { t.forceActiveFocus() }
    implicitHeight: 40; implicitWidth: 240; radius: 16
    color: Qt.rgba(0, 0, 0, 0.25)
    border.width: t.activeFocus ? 2 : 1; border.color: t.activeFocus ? Theme.accent : Qt.rgba(1, 1, 1, 0.08)
    TextInput {
        Destro {}
        id: t
        anchors.left: parent.left; anchors.leftMargin: 14; anchors.right: occhio.visible ? occhio.left : parent.right; anchors.rightMargin: occhio.visible ? 6 : 14
        height: parent.height; verticalAlignment: TextInput.AlignVCenter; clip: true      // risponde al clic su tutta l'altezza
        color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5)
        echoMode: c.segreto && !c.visto ? TextInput.Password : TextInput.Normal
        activeFocusOnTab: true
        Accessible.name: c.nome
        onAccepted: c.accettato()
        Txt { visible: t.text === ""; anchors.verticalCenter: parent.verticalCenter; width: parent.width; text: c.esempio; size: 14; alpha: 0.6 }
    }
    Item {
        id: occhio
        visible: c.segreto; width: 36; height: parent.height; anchors.right: parent.right
        Ico { anchors.centerIn: parent; px: 16; name: c.visto ? "view-hidden-symbolic" : "view-visible-symbolic"; tinta: Theme.text; opacity: 0.8 }
        Tocca { nome: c.visto ? Lingua.t("Nascondi") : Lingua.t("Mostra"); raggio: 12; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: c.visto = !c.visto }
    }
}
