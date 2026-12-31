import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Frasi pronte: scrivi il codice (";mail") o una parola, Invio = incolla nell'app di prima.
// Frecce su/giu' per scegliere, Ctrl+E (o "Modifica") per cambiare un testo, Esc chiude.
Window {
    id: win
    width: 640; height: 520
    color: "transparent"
    title: Lingua.t("Frasi pronte")
    LayerShell.Window.scope: "mochaglass-snippets"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop
    LayerShell.Window.margins.top: 140
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; q.forceActiveFocus() }

    property var items: api.search("")
    property int sel: 0
    property var editing: null          // {code, text, note, isNew}
    function refresh() { items = api.search(q.text); sel = Math.min(sel, Math.max(0, items.length - 1)) }
    function choose(i) {
        const it = items[i]; if (!it) return
        if (!it.text) { edit(it); return }
        api.choose(it.code); Qt.quit()
    }
    function edit(it) { editing = { code: it ? it.code : ";", text: it ? it.text : "", note: it ? (it.note || "") : "", isNew: !it }
                        codeF.input.text = editing.code; textF.input.text = editing.text; noteF.input.text = editing.note
                        if (it) textF.input.forceActiveFocus(); else codeF.input.forceActiveFocus() }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        scale: 0.96; opacity: 0
        Component.onCompleted: { scale = 1; opacity = 1 }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(120) } }

        Shortcut { sequence: "Escape"; enabled: !!win.activeFocusItem && !("selectedText" in win.activeFocusItem)      // fuoco su un pulsante (Tab)
                   onActivated: { if (win.editing) { win.editing = null; q.forceActiveFocus() } else Qt.quit() } }
        // ---- scelta
        ColumnLayout {
            anchors.fill: parent; spacing: 12
            visible: win.editing === null
            RowLayout {
                spacing: 12
                Ico { name: "mochaglass-testo"; px: 48 }
                TextInput {
                    Destro {}
                    selectionColor: Theme.alpha(Theme.accent, 0.5)
                    id: q
                    Layout.fillWidth: true
                    font.pixelSize: Math.round(20 * Theme.testo); font.family: "Inter"; color: Theme.text
                    onTextChanged: { win.sel = 0; win.refresh() }
                    Keys.onDownPressed: win.sel = Math.min(win.items.length - 1, win.sel + 1)
                    Keys.onUpPressed: win.sel = Math.max(0, win.sel - 1)
                    Keys.onReturnPressed: win.choose(win.sel)
                    Keys.onEnterPressed: win.choose(win.sel)
                    Keys.onEscapePressed: Qt.quit()
                    Keys.onPressed: e => { if (e.key === Qt.Key_E && (e.modifiers & Qt.ControlModifier)) { win.edit(win.items[win.sel]); e.accepted = true } }
                    Txt { visible: !q.text; anchors.verticalCenter: parent.verticalCenter; text: Lingua.t("Scrivi un codice, es. ;mail"); size: 20; alpha: 0.6 }
                }
                Btn { text: Lingua.t("Nuovo"); icon: "list-add"; onClicked: win.edit(null) }
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: Qt.rgba(1, 1, 1, 0.08) }
            ListView {
                id: list
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 4
                model: win.items
                currentIndex: win.sel
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    width: list.width; height: 56; radius: 16
                    color: index === win.sel ? Theme.alpha(Theme.accent, 0.22) : (rh.hovered ? Qt.rgba(1, 1, 1, 0.06) : "transparent")
                    HoverHandler { id: rh }
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 14
                        Rectangle { implicitWidth: Math.max(78, codeT.implicitWidth + 18); implicitHeight: 28; radius: height / 2
                            color: Qt.rgba(1, 1, 1, 0.08)
                            Txt { id: codeT; anchors.centerIn: parent; text: modelData.code; size: 13; font.family: "monospace"; color: Theme.accent } }
                        ColumnLayout { Layout.fillWidth: true; spacing: 0
                            Txt { Layout.fillWidth: true; text: modelData.preview || Lingua.t("— vuoto —"); size: 14; alpha: modelData.text ? 1 : 0.6 }
                            Txt { Layout.fillWidth: true; visible: !!modelData.note; text: modelData.note || ""; size: 12; alpha: 0.6 } }
                        Txt { visible: rh.hovered; text: Lingua.t("Modifica"); size: 12; color: Theme.accent
                              MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: win.edit(modelData) } }
                    }
                    MouseArea { anchors.fill: parent; z: -1; onClicked: win.choose(index) }
                }
            }
            Txt { text: Lingua.t("Invio: incolla · Ctrl+E: modifica · Esc: chiudi"); size: 12; alpha: 0.6; Layout.alignment: Qt.AlignHCenter }
        }

        // ---- modifica
        ColumnLayout {
            anchors.fill: parent; spacing: 12
            visible: win.editing !== null
            Testata { icona: "mochaglass-testo"; titolo: win.editing && win.editing.isNew ? Lingua.t("Nuovo testo rapido") : Lingua.t("Modifica testo rapido"); onChiudi: { win.editing = null; q.forceActiveFocus() } }
            component Field: Rectangle {
                property alias input: inp
                property string hint
                property bool multi: false
                Layout.fillWidth: true; Layout.fillHeight: multi; implicitHeight: multi ? 150 : 44; radius: 16
                color: Qt.rgba(0, 0, 0, 0.25); border.width: inp.activeFocus ? 2 : 0; border.color: Theme.accent
                TextEdit {
                    Destro {}
                    selectionColor: Theme.alpha(Theme.accent, 0.5)
                    id: inp
                    anchors.fill: parent; leftPadding: 12; rightPadding: 12; topPadding: 12; bottomPadding: 12
                    font.pixelSize: Math.round(14 * Theme.testo); font.family: "Inter"; color: Theme.text; wrapMode: TextEdit.Wrap
                    selectByMouse: true
                    Keys.onTabPressed: nextItemInFocusChain().forceActiveFocus()
                    Keys.onEscapePressed: { win.editing = null; q.forceActiveFocus() }
                    Txt { x: 12; y: 12; visible: !inp.text; text: hint; size: 14; alpha: 0.6 }
                }
            }
            Field { id: codeF; hint: Lingua.t("Codice, es. ;mail") }
            Field { id: textF; hint: Lingua.t("Il testo (puoi usare {data}, {oggi}, {ora})"); multi: true }
            Field { id: noteF; hint: Lingua.t("Nota (facoltativa)") }
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Btn { visible: win.editing && !win.editing.isNew; text: Lingua.t("Elimina"); icon: "edit-delete"; danger: true; conferma: true
                      onClicked: { api.remove(win.editing.code); win.editing = null; win.refresh(); q.forceActiveFocus() } }
                Item { Layout.fillWidth: true }
                Btn { text: Lingua.t("Annulla"); onClicked: { win.editing = null; q.forceActiveFocus() } }
                Btn { text: Lingua.t("Salva"); primary: true
                      onClicked: {
                          if (win.editing && !win.editing.isNew && codeF.input.text !== win.editing.code) api.remove(win.editing.code)
                          api.save(codeF.input.text, textF.input.text, noteF.input.text)
                          win.editing = null; win.refresh(); q.forceActiveFocus() } }
            }
        }
    }
}
