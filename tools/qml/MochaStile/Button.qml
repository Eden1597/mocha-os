import QtQuick
import QtQuick.Templates as T
import Mocha

// Stile di Mocha OS per i controlli di Qt: lo caricano Mocha Studio e Mocha Store (QQuickStyle.setStyle, mai la variabile: passerebbe ai programmi che aprono).
// Quello che non c'è in questa cartella resta di org.kde.desktop. Le misure sono quelle di `Btn`, `Interruttore`, `Scelta` e `Cursore`.
T.Button {
    id: b
    property bool pericolo: false           // cancella o non si annulla: rosso, come `danger` in `Btn`
    readonly property color tinta: pericolo ? Theme.red : Theme.accent
    readonly property bool pieno: highlighted || checked
    readonly property color scritta: pieno ? Theme.crust : pericolo ? Theme.red : Theme.text
    readonly property bool conIcona: icon.name !== "" && display !== T.AbstractButton.TextOnly
    readonly property bool conTesto: text !== "" && display !== T.AbstractButton.IconOnly
    implicitWidth: conTesto ? testo.implicitWidth + (conIcona ? 26 : 0) + leftPadding + rightPadding : implicitHeight
    implicitHeight: 36
    leftPadding: 16; rightPadding: 16
    font.family: "Inter"; font.pixelSize: 14; font.weight: Font.DemiBold
    opacity: enabled ? 1 : 0.45
    scale: down ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.name: text || T.ToolTip.text
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: height / 2
        color: b.pieno ? b.tinta : b.hovered || b.visualFocus ? Qt.rgba(1, 1, 1, 0.12) : b.flat ? "transparent" : Qt.rgba(1, 1, 1, 0.06)
        border.width: b.visualFocus ? 2 : 0; border.color: b.pieno ? Theme.text : b.tinta
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    }
    contentItem: Item {
        Row {
            anchors.centerIn: parent; spacing: 8
            Icona { visible: b.conIcona; nome: b.icon.name; color: b.scritta; anchors.verticalCenter: parent.verticalCenter }
            Text { id: testo; visible: b.conTesto; text: b.text; font: b.font; color: b.scritta; anchors.verticalCenter: parent.verticalCenter
                   elide: Text.ElideRight; width: Math.min(implicitWidth, Math.max(0, b.width - b.leftPadding - b.rightPadding - (b.conIcona ? 26 : 0))) }
        }
    }
}
