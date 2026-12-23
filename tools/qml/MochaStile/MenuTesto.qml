import QtQuick

// Tasto destro in un campo di testo.
Menu {
    id: m
    property var campo
    MenuItem { text: "Taglia"; icon.name: "edit-cut"; enabled: !!m.campo && !m.campo.readOnly && m.campo.selectedText !== "" && !nascosto; onTriggered: m.campo.cut() }
    MenuItem { text: "Copia"; icon.name: "edit-copy"; enabled: !!m.campo && m.campo.selectedText !== "" && !nascosto; onTriggered: m.campo.copy() }
    MenuItem { text: "Incolla"; icon.name: "edit-paste"; enabled: !!m.campo && m.campo.canPaste; onTriggered: m.campo.paste() }
    MenuSeparator {}
    MenuItem { text: "Seleziona tutto"; icon.name: "edit-select-all"; enabled: !!m.campo && m.campo.length > 0; onTriggered: m.campo.selectAll() }
    readonly property bool nascosto: !!campo && campo.echoMode !== undefined && campo.echoMode !== TextInput.Normal      // le password non si copiano
}
