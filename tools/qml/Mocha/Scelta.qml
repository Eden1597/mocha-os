import QtQuick
import QtQuick.Controls.Basic as C
import "Lingua.js" as Lingua

// Scelta da un elenco: una pillola con il valore di adesso; clic e si apre l'elenco, con la ricerca se è lungo.
// opzioni: [{ v: valore, t: testo }]. `campione`: ogni voce è scritta con il carattere che nomina.
Rectangle {
    id: s
    property var opzioni: []
    property string valore
    property string nome                 // per chi usa la lettura dello schermo
    property bool campione: false
    property real larghezza: 280
    readonly property var ora: opzioni.find(o => o.v === valore)
    readonly property bool lunga: opzioni.length > 12
    signal scelto(string v)
    implicitHeight: 40; implicitWidth: Math.min(larghezza, scritta.implicitWidth + 52)
    radius: 20
    color: ma.containsMouse || activeFocus || elenco.visible ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
    border.width: activeFocus ? 2 : 0; border.color: Theme.accent
    activeFocusOnTab: true
    Accessible.role: Accessible.ComboBox; Accessible.name: nome + ": " + (ora ? ora.t : "")
    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    Keys.onSpacePressed: elenco.open()
    Keys.onReturnPressed: elenco.open()
    Keys.onUpPressed: elenco.open()
    Keys.onDownPressed: elenco.open()       // mai cambiare valore senza vederlo
    Txt { id: scritta; anchors.left: parent.left; anchors.leftMargin: 16; anchors.right: freccia.left; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
          text: s.ora ? s.ora.t : ""; size: 14; font.family: s.campione && s.valore ? s.valore : "Inter" }
    Txt { id: freccia; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; text: "▾"; size: 12; alpha: 0.7 }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: elenco.visible ? elenco.close() : elenco.open() }

    C.Popup {
        id: elenco
        property string filtro: ""
        readonly property var voci: filtro === "" ? s.opzioni : s.opzioni.filter(o => o.t.toLowerCase().includes(filtro.toLowerCase()))
        width: Math.max(s.width, s.lunga ? 340 : 240)
        height: Math.min(360, lista.contentHeight + (s.lunga ? 52 : 0) + 16)
        x: s.width - width
        y: s.mapToItem(null, 0, 0).y + s.height + height + 12 > (s.Window.height || 9999) ? -height - 6 : s.height + 6
        padding: 8; modal: false; focus: true
        closePolicy: C.Popup.CloseOnEscape | C.Popup.CloseOnPressOutsideParent
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) } }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
        onAboutToShow: { filtro = ""; cerca.text = ""; lista.currentIndex = Math.max(0, s.opzioni.findIndex(o => o.v === s.valore)) }
        onOpened: { lista.positionViewAtIndex(lista.currentIndex, ListView.Center); (s.lunga ? cerca : lista).forceActiveFocus() }
        onClosed: s.forceActiveFocus()
        function prendi(i) { const o = voci[i]; if (!o) return; close(); if (o.v !== s.valore) s.scelto(o.v) }
        background: Rectangle { radius: 16; color: Theme.mantle; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
        contentItem: Item {
            Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Escape      // Esc chiude l'elenco, non la pagina
            Keys.onEscapePressed: elenco.close()
            Rectangle {
                id: campo; visible: s.lunga; width: parent.width; height: 40; radius: 12; color: Qt.rgba(0, 0, 0, 0.25)
                TextInput {
                    Destro {}
                    id: cerca; anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; verticalAlignment: TextInput.AlignVCenter; clip: true
                    color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); selectByMouse: true; selectionColor: Theme.alpha(Theme.accent, 0.5)
                    onTextChanged: { elenco.filtro = text.trim(); lista.currentIndex = 0 }
                    Keys.onDownPressed: lista.incrementCurrentIndex()
                    Keys.onUpPressed: lista.decrementCurrentIndex()
                    Keys.onReturnPressed: elenco.prendi(lista.currentIndex)
                    Txt { visible: cerca.text === ""; anchors.verticalCenter: parent.verticalCenter; text: Lingua.t("Cerca"); size: 14; alpha: 0.6 }
                }
            }
            ListView {
                id: lista
                anchors.fill: parent; anchors.topMargin: s.lunga ? 48 : 0; clip: true; boundsBehavior: Flickable.StopAtBounds
                model: elenco.voci.length; keyNavigationEnabled: true; highlightMoveDuration: 0
                Keys.onReturnPressed: elenco.prendi(currentIndex)
                Keys.onSpacePressed: elenco.prendi(currentIndex)
                delegate: Rectangle {
                    id: v
                    required property int index
                    readonly property var o: elenco.voci[index] || ({ v: "", t: "" })
                    readonly property bool sel: o.v === s.valore
                    width: ListView.view.width; height: 38; radius: 10
                    color: vma.containsMouse || ListView.isCurrentItem ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                    Txt { anchors.left: parent.left; anchors.leftMargin: 12; anchors.right: spunta.left; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                          text: v.o.t; size: 14; font.weight: v.sel ? Font.DemiBold : Font.Normal; font.family: s.campione && v.o.v ? v.o.v : "Inter" }
                    Txt { id: spunta; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: v.sel ? "✓" : ""; size: 14; color: Theme.accent }
                    MouseArea { id: vma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: elenco.prendi(v.index) }
                }
            }
            Txt { visible: !elenco.voci.length; anchors.centerIn: parent; anchors.verticalCenterOffset: 20; text: Lingua.t("Nessun risultato"); size: 13; alpha: 0.6 }
        }
    }
}
