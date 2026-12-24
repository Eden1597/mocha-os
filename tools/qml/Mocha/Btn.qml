import QtQuick

// Pulsante a pillola: `primary` pieno d'accento, altrimenti vetro tenue.
// Le icone a linea prendono il colore della scritta; quelle a tessera o a colori no, perché diventerebbero una sagoma piena.
// `conferma` per ciò che non si annulla e non ha una sua domanda: il primo clic chiede «Sicuro?», il secondo agisce, dopo 3 secondi torna com'era.
// `danger` per ciò che cancella o non si annulla: scritta rossa, e rosso pieno se è anche `primary`.
Rectangle {
    id: b
    property string text
    property string icon: ""
    property bool primary: false
    property bool selected: false
    property bool danger: false
    property bool conferma: false
    property bool sicuro: false                // sta chiedendo «Sicuro?»
    readonly property bool pieno: primary || sicuro
    readonly property color tinta: danger ? Theme.red : Theme.accent
    readonly property bool aLinea: /^(document|edit|folder|go|list|media|view)-|^(download|update-none|unlock|system-reboot)$|-symbolic$/.test(icon)
    property real size: 14
    signal clicked()
    function premi() { if (conferma && !sicuro) { sicuro = true; ripensa.restart() } else { sicuro = false; b.clicked() } }
    Timer { id: ripensa; interval: 3000; onTriggered: b.sicuro = false }
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: scritta.text; Accessible.onPressAction: b.premi()
    implicitHeight: 40; implicitWidth: scritta.implicitWidth + (icon !== "" ? 26 : 0) + 32
    radius: height / 2
    color: pieno || selected ? tinta : (ma.containsMouse || activeFocus ? (danger ? Theme.alpha(Theme.red, 0.2) : Qt.rgba(1, 1, 1, 0.12)) : Qt.rgba(1, 1, 1, 0.06))
    border.width: activeFocus ? 2 : 0; border.color: pieno || selected ? Theme.text : tinta
    scale: ma.pressed ? 0.96 : 1
    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
    // Invio e Spazio premono questo pulsante, anche dove la finestra li usa come scorciatoia
    Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space
    Keys.onReturnPressed: b.premi()
    Keys.onEnterPressed: b.premi()
    Keys.onSpacePressed: b.premi()
    Row {
        id: row; anchors.centerIn: parent; spacing: 8
        Ico { visible: b.icon !== ""; name: b.icon; px: 18; tinta: aLinea ? scritta.color : "transparent"; anchors.verticalCenter: parent.verticalCenter }
        Txt { id: scritta; text: b.sicuro ? "Sicuro?" : b.text; textFormat: Text.PlainText; size: b.size; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter
              width: Math.min(implicitWidth, Math.max(0, b.width - 24 - (b.icon !== "" ? 26 : 0))); elide: Text.ElideRight      // un nome lungo non esce dal pulsante
              color: b.pieno || b.selected ? Theme.crust : b.danger ? Theme.red : Theme.text }
    }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.premi() }
}
