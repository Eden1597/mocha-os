import QtQuick
import QtQuick.Layouts
import Mocha

// Una pagina di Impostazioni scritta in tools/pagine: qui c'è solo il disegno.
// I Repeater contano le righe e i delegati leggono i dati per posizione: quando la pagina si rilegge non si ricrea niente,
// così gli interruttori scorrono e il testo che stai scrivendo resta.
ColumnLayout {
    id: pg
    property var dati: ({})
    property string lavoro: ""
    property string categoria: ""                 // per tornare indietro
    readonly property var sezioni: dati.sezioni || []
    property var aperte: ({})                     // voci con i dettagli aperti
    property bool scrive: false                   // sta scrivendo: la pagina non si rilegge
    property string ultima: ""
    signal indietro()
    spacing: 18
    onDatiChanged: if ((dati.id || "") !== ultima) { ultima = dati.id || ""; aperte = ({}); scrive = false; cerca.text = "" }
    function apri(id) { const a = Object.assign({}, aperte); a[id] = !a[id]; aperte = a }

    RowLayout {
        Layout.fillWidth: true; spacing: 14
        Rectangle {
            width: 40; height: 40; radius: 20; color: ima.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
            border.width: activeFocus ? 2 : 0; border.color: Theme.accent
            activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: "Torna a " + pg.categoria
            Keys.onReturnPressed: pg.indietro()
            Keys.onSpacePressed: pg.indietro()
            Ico { anchors.centerIn: parent; name: "go-previous-symbolic"; px: 18; tinta: Theme.text }
            MouseArea { id: ima; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pg.indietro() }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Txt { Layout.fillWidth: true; text: pg.dati.titolo || ""; size: 28; display: true; font.weight: Font.Bold }
            Txt { Layout.fillWidth: true; text: pg.dati.sotto || ""; size: 14; alpha: 0.6 }
        }
    }
    Campo { id: cerca; visible: !!pg.dati.cerca; Layout.fillWidth: true; esempio: pg.dati.cerca || ""; nome: esempio; onTextChanged: quando.restart()
            Timer { id: quando; interval: 250; onTriggered: api.cercaPagina(cerca.text.trim()) } }
    Txt { visible: !pg.dati.sezioni; text: "Un momento…"; size: 14; alpha: 0.6; opacity: visible ? 1 : 0
          Behavior on opacity { SequentialAnimation { PauseAnimation { duration: Theme.ms(180) } NumberAnimation { duration: Theme.ms(180) } } } }

    Repeater {
        model: pg.sezioni.length
        ColumnLayout {
            id: sz
            required property int index
            readonly property var s: pg.sezioni[index] || ({ righe: [] })
            readonly property int quante: s.righe.length
            Layout.fillWidth: true; spacing: 8
            Txt { visible: text !== ""; Layout.fillWidth: true; Layout.topMargin: 4; text: (sz.s.titolo || "").toUpperCase(); size: 12; font.weight: Font.Bold; font.letterSpacing: 1.0; color: Qt.lighter(Theme.accent, 1.15); textFormat: Text.PlainText }
            Txt { visible: text !== ""; Layout.fillWidth: true; text: sz.s.nota || ""; size: 13; alpha: 0.6; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
            Rectangle {
                visible: sz.quante > 0
                Layout.fillWidth: true; implicitHeight: righe.implicitHeight + 16; radius: 20
                color: Qt.rgba(0.11, 0.11, 0.17, 0.72); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07)
                ColumnLayout {
                    id: righe
                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8; anchors.leftMargin: 20; anchors.rightMargin: 20; spacing: 0
                    Repeater {
                        model: sz.quante
                        ColumnLayout {
                            id: rg
                            required property int index
                            Layout.fillWidth: true; spacing: 0
                            Rectangle { visible: rg.index > 0; Layout.fillWidth: true; implicitHeight: 1; color: Qt.rgba(1, 1, 1, 0.06) }
                            PaginaRiga { Layout.fillWidth: true; madre: pg; d: sz.s.righe[rg.index] || ({}) }
                        }
                    }
                }
            }
        }
    }
    // la pagina di KDE resta per le regolazioni rare
    Txt { visible: !!pg.dati.completa && !!pg.dati.sezioni; Layout.topMargin: 2; text: "Apri la pagina completa di KDE  ↗"; size: 13; color: kma.containsMouse || activeFocus ? Theme.text : Theme.accent
          activeFocusOnTab: true; Accessible.role: Accessible.Link; Accessible.name: text; Keys.onReturnPressed: api.open("kde-pagina", pg.dati.id)
          MouseArea { id: kma; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: api.open("kde-pagina", pg.dati.id) } }
}
