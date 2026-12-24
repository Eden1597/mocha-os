import QtQuick
import QtQuick.Templates as T

// Tasto destro in un campo di testo: Taglia, Copia, Incolla, Seleziona tutto. Lo aprono `Destro` (TextInput, TextEdit) e
// `ContextMenu.menu` (i campi di QtQuick.Controls, che altrimenti mostrano il menu grezzo di Qt).
T.Menu {
    id: m
    property var campo
    readonly property bool scritto: !!campo && campo.selectedText !== "" && (campo.echoMode === undefined || campo.echoMode === TextInput.Normal)      // le password non si copiano
    readonly property bool fisso: !!campo && campo.readOnly
    implicitWidth: 216; implicitHeight: lista.implicitHeight + 16
    margins: 8; padding: 8
    component Voce: T.MenuItem {
        id: v
        property string segno
        width: 200; height: visible ? 36 : 0
        opacity: enabled ? 1 : 0.45
        background: Rectangle { radius: 10; color: v.highlighted ? Qt.rgba(1, 1, 1, 0.08) : "transparent" }
        contentItem: Item {
            Ico { x: 12; anchors.verticalCenter: parent.verticalCenter; px: 18; name: v.segno; tinta: Theme.text }
            Txt { x: 42; anchors.verticalCenter: parent.verticalCenter; text: v.text; size: 14 }
        }
    }
    Voce { text: "Taglia"; segno: "edit-cut"; visible: !m.fisso; enabled: m.scritto; onTriggered: m.campo.cut() }
    Voce { text: "Copia"; segno: "edit-copy"; enabled: m.scritto; onTriggered: m.campo.copy() }
    Voce { text: "Incolla"; segno: "edit-paste-symbolic"; visible: !m.fisso; enabled: !!m.campo && m.campo.canPaste; onTriggered: m.campo.paste() }
    Voce { text: "Seleziona tutto"; segno: "edit-select-all"; enabled: !!m.campo && m.campo.length > 0; onTriggered: m.campo.selectAll() }
    contentItem: ListView {
        focus: true; Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Escape      // Esc chiude il menu, non la finestra
        id: lista; implicitHeight: m.fisso ? 72 : 144; model: m.contentModel; currentIndex: m.currentIndex; interactive: false }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
    background: Rectangle { radius: 16; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
}
