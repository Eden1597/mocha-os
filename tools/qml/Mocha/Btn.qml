import QtQuick
import "Lingua.js" as Lingua

// Pulsante a pillola: `primary` pieno d'accento, altrimenti vetro tenue.
// Le icone a linea prendono il colore della scritta; quelle a tessera o a colori no, perché diventerebbero una sagoma piena.
// `conferma` per ciò che non si annulla e non ha una sua domanda: il primo clic chiede «Sicuro?», il secondo agisce, dopo 3 secondi torna com'era.
// Doppio clic e tasto tenuto premuto non valgono come secondo clic.
// `inverso` dentro Protagonista, cioè su un fondo pieno d'accento: scuro se è `primary`, altrimenti appena più scuro del fondo.
// `danger` per ciò che cancella o non si annulla: scritta rossa, e rosso pieno se è anche `primary`.
Rectangle {
    id: b
    property string text
    property string icon: ""
    property bool primary: false
    property bool selected: false
    property bool danger: false
    property bool inverso: false
    property bool conferma: false
    property bool sicuro: false                // sta chiedendo «Sicuro?»
    readonly property bool pieno: primary || sicuro
    readonly property color tinta: danger ? Theme.red : Theme.accent
    readonly property bool aLinea: /^(document|edit|folder|go|list|media|view)-|^(download|update-none|unlock|system-reboot)$|-symbolic$/.test(icon)
    property real size: 14
    signal clicked()
    property double chiesto: 0
    function premi() {
        if (!conferma) { b.clicked(); return }
        if (!sicuro) { sicuro = true; chiesto = Date.now(); ripensa.restart() }
        else if (Date.now() - chiesto > 450) { sicuro = false; b.clicked() }
    }
    function tasto(e) { if (!(conferma && e.isAutoRepeat)) premi() }
    onVisibleChanged: if (!visible) sicuro = false
    TextMetrics { id: chiede; font: scritta.font; text: Lingua.t("Sicuro?") }
    TextMetrics { id: detto; font: scritta.font; text: b.conferma ? b.text : "" }      // la larghezza non cambia mentre chiede: il secondo clic cade dove il primo
    Timer { id: ripensa; interval: 3000; onTriggered: b.sicuro = false }
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: scritta.text; Accessible.onPressAction: b.premi()
    implicitHeight: 40; implicitWidth: (conferma ? Math.ceil(Math.max(chiede.advanceWidth, detto.advanceWidth)) + 2 : scritta.implicitWidth) + (icon !== "" ? 26 : 0) + 32
    radius: height / 2
    color: inverso ? (pieno || selected ? Theme.crust : Theme.alpha(Theme.crust, ma.containsMouse || activeFocus ? 0.24 : 0.14))
         : pieno ? tinta : selected ? Theme.alpha(tinta, 0.24) : (ma.containsMouse || activeFocus ? (danger ? Theme.alpha(Theme.red, 0.2) : Qt.rgba(1, 1, 1, 0.12)) : Qt.rgba(1, 1, 1, 0.06))
    border.width: activeFocus ? 2 : 0; border.color: inverso ? (pieno || selected ? Theme.text : Theme.crust) : pieno ? Theme.text : tinta
    scale: ma.pressed ? 0.96 : 1
    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
    Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
    // Invio e Spazio premono questo pulsante, anche dove la finestra li usa come scorciatoia
    Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space
    Keys.onReturnPressed: e => b.tasto(e)
    Keys.onEnterPressed: e => b.tasto(e)
    Keys.onSpacePressed: e => b.tasto(e)
    Row {
        id: row; anchors.centerIn: parent; spacing: 8
        Ico { visible: b.icon !== ""; name: b.icon; px: 18; tinta: aLinea ? scritta.color : "transparent"; anchors.verticalCenter: parent.verticalCenter }
        Txt { id: scritta; text: b.sicuro ? Lingua.t("Sicuro?") : b.text; textFormat: Text.PlainText; size: b.size; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter
              width: Math.min(implicitWidth, Math.max(0, b.width - 24 - (b.icon !== "" ? 26 : 0))); elide: Text.ElideRight      // un nome lungo non esce dal pulsante
              color: b.inverso ? (b.pieno || b.selected ? (b.danger ? Theme.red : Theme.accent) : Theme.crust) : b.pieno ? Theme.crust : b.selected ? tinta : b.danger ? Theme.red : Theme.text }
    }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.premi() }
}
