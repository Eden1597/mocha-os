import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import "Lingua.js" as Lingua

// L'intestazione di tutte le finestre: icona 48, titolo 28, una riga che dice lo stato, azioni e X sulla stessa linea.
// I pulsanti messi dentro Testata { } finiscono fra il titolo e la X.
RowLayout {
    id: t
    property string icona: ""
    property string segno: ""              // al posto di `icona`: un'icona a linea in un riquadro tinto (Impostazioni)
    property string ritorno: !ospitata && typeof tornaA !== "undefined" && tornaA !== null ? tornaA.nome : ""     // una freccia riporta lì
    signal indietro()
    property string titolo
    property string sotto: ""
    property bool aCapo: false             // titoli lunghi, come i verdetti: vanno su più righe
    property int taglio: Text.ElideRight   // dove si accorcia la riga sotto (i nomi dei file: ElideMiddle)
    property color stato: "transparent"   // pallino sull'icona: verde, arancio o rosso
    property bool pulsa: false             // pulsa quando c'è qualcosa da guardare
    default property alias azioni: az.data
    signal chiudi()
    readonly property bool ospitata: !!Window.window && Window.window.cornice === true      // dentro il layout unico: anche riduci e ingrandisci
    Layout.fillWidth: true
    spacing: 16
    // aperta da «Salute» o da «Giornata»: una freccia riporta lì
    Rectangle {
        id: torna
        visible: t.ritorno !== ""
        function vai() { if (t.ospitata) t.indietro(); else tornaA.vai() }
        implicitWidth: 36; implicitHeight: 36; radius: 18
        color: tm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
        border.width: activeFocus ? 2 : 0; border.color: Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        activeFocusOnTab: visible
        Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Torna a %1", t.ritorno); Accessible.onPressAction: vai()
        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
        Repeater { model: [-45, 45]
            Rectangle { required property real modelData
                width: 11; height: 2.4; radius: 1.2; antialiasing: true; color: Theme.text; rotation: modelData
                x: 12; y: 17 + (modelData < 0 ? -3.5 : 3.5) - 0.2 } }
        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: torna.vai() }
    }
    Rectangle { visible: t.segno !== ""; implicitWidth: 48; implicitHeight: 48; radius: 14; color: Theme.alpha(Theme.accent, 0.18)
        Ico { anchors.centerIn: parent; name: t.segno; px: 24; tinta: Theme.accent } }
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
    Chiudi { visible: !t.ospitata; onClicked: t.chiudi() }
    Loader { active: t.ospitata; visible: active; sourceComponent: PulsantiFinestra { onChiudi: t.chiudi() } }
}
