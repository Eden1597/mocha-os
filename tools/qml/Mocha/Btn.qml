import QtQuick

// Pulsante a pillola: `primary` pieno d'accento, altrimenti vetro tenue.
// Le icone a linea prendono il colore della scritta; quelle a tessera o a colori no, perché diventerebbero una sagoma piena.
// `danger` per ciò che cancella o non si annulla: scritta rossa, e rosso pieno se è anche `primary`.
Rectangle {
    id: b
    property string text
    property string icon: ""
    property bool primary: false
    property bool selected: false
    property bool danger: false
    readonly property color tinta: danger ? Theme.red : Theme.accent
    readonly property bool aLinea: /^(document|edit|folder|go|list|media|view)-|^(download|update-none|unlock|system-reboot)$|-symbolic$/.test(icon)
    property real size: 14
    signal clicked()
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: text; Accessible.onPressAction: b.clicked()
    implicitHeight: 40; implicitWidth: row.implicitWidth + 32
    radius: height / 2
    color: primary || selected ? tinta : (ma.containsMouse || activeFocus ? (danger ? Theme.alpha(Theme.red, 0.2) : Qt.rgba(1, 1, 1, 0.12)) : Qt.rgba(1, 1, 1, 0.06))
    border.width: activeFocus ? 2 : 0; border.color: primary || selected ? Theme.text : tinta
    scale: ma.pressed ? 0.96 : 1
    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
    Keys.onReturnPressed: b.clicked()
    Keys.onEnterPressed: b.clicked()
    Keys.onSpacePressed: b.clicked()
    Row {
        id: row; anchors.centerIn: parent; spacing: 8
        Ico { visible: b.icon !== ""; name: b.icon; px: 18; tinta: aLinea ? scritta.color : "transparent"; anchors.verticalCenter: parent.verticalCenter }
        Txt { id: scritta; text: b.text; size: b.size; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter
              color: b.primary || b.selected ? Theme.crust : b.danger ? Theme.red : Theme.text }
    }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
