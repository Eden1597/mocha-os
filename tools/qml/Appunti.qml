import QtQuick
import QtQuick.Layouts
import Mocha

// «Appunti»: quello che hai copiato e le sue forme, poi copie recenti e frasi pronte in un elenco solo. Si scrive per cercare, Invio incolla.
Window {
    id: win
    width: 640; height: misura.alta
    visible: true
    color: "transparent"
    title: "Appunti"
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property var d: api.dati()
    property var righe: api.cerca("")
    property int sel: 0
    property bool tutte: false             // tutte le forme, non solo le prime
    readonly property bool pieno: d.tipo !== "vuoto" && d.tipo !== "segreto"
    readonly property bool vecchie: d.tipo === "vuoto" && righe.some(r => r.tipo === "copia")
    function forma(i) { if (api.forma(i)) Qt.quit(); else visible = false }
    function scegli(i) { const r = righe[i]; if (!r) return; api.scegli(r.tipo, r.n); Qt.quit() }
    function muovi(n) { sel = Math.max(0, Math.min(righe.length - 1, sel + n)); lista.positionViewAtIndex(sel, ListView.Contain) }
    Component.onCompleted: q.prendiFuoco()
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 780; serve: colonna.implicitHeight; vistaScelta: win.tutte }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata { id: testa; icona: "mochaglass-appunti"; titolo: "Appunti"; sotto: "Scegli e lo incollo dove stavi scrivendo"; onChiudi: Qt.quit() }
            Protagonista {
                id: prot
                visible: q.text === ""
                sopra: win.d.tipo === "testo" ? "Hai copiato" : ""
                titolo: win.vecchie ? "Riprendi una copia" : win.d.titolo
                sotto: win.vecchie ? "Adesso non c'è niente da incollare, ma le copie recenti sono qui sotto." : win.d.tipo === "vuoto" ? "Copia qualcosa con Ctrl+C e lo trovi qui." : win.d.tipo === "segreto" ? "Non la mostro e non la cambio." : win.d.forme.length ? "Incollalo come:" : "È già nella forma più semplice."
                Repeater { model: win.tutte ? win.d.forme : win.d.forme.slice(0, 3)
                    Btn { required property var modelData; inverso: true; text: modelData.nome; size: 13; onClicked: win.forma(modelData.i) } }
                Btn { inverso: true; visible: !win.tutte && win.d.forme.length > 3; text: "Altre " + (win.d.forme.length - 3); size: 13; onClicked: win.tutte = true }
            }
            Campo {
                id: q
                Layout.fillWidth: true
                esempio: "Cerca fra copie e frasi pronte"; nome: esempio
                onTextChanged: { win.sel = 0; win.righe = api.cerca(text) }
                onAccettato: win.scegli(win.sel)
                Keys.onDownPressed: win.muovi(1)
                Keys.onUpPressed: win.muovi(-1)
            }
            ListView {
                id: lista
                Layout.fillWidth: true; visible: win.righe.length > 0
                Layout.preferredHeight: Math.min(contentHeight, Math.max(150, misura.tetto - 76 - testa.implicitHeight - (prot.visible ? prot.implicitHeight + 16 : 0) - q.implicitHeight - coda.implicitHeight - 48))
                clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds
                model: win.righe
                delegate: Column {
                    id: el
                    required property var modelData
                    required property int index
                    width: lista.width
                    Txt { visible: el.index === 0 || win.righe[el.index - 1].gruppo !== el.modelData.gruppo; text: el.modelData.gruppo; size: 13; alpha: 0.75; topPadding: el.index ? 12 : 0; bottomPadding: 8 }
                    Rectangle {
                        width: parent.width; height: 48; radius: 16
                        color: el.index === win.sel ? Theme.alpha(Theme.accent, 0.22) : rh.hovered ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                        Accessible.role: Accessible.Button; Accessible.name: el.modelData.testo; Accessible.onPressAction: win.scegli(el.index)
                        HoverHandler { id: rh; cursorShape: Qt.PointingHandCursor }
                        TapHandler { onTapped: win.scegli(el.index) }
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 12
                            Txt { visible: text !== ""; text: el.modelData.sotto; size: 13; font.weight: Font.DemiBold; color: Theme.accent; textFormat: Text.PlainText }
                            Txt { Layout.fillWidth: true; text: el.modelData.testo; size: 14; textFormat: Text.PlainText } }
                    }
                }
            }
            Txt { visible: win.righe.length === 0; Layout.fillWidth: true; text: q.text ? "Non trovo niente con «" + q.text + "»." : "Quello che copi compare qui."; size: 14; alpha: 0.75; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
            RowLayout {
                id: coda
                Layout.fillWidth: true; spacing: 8
                Txt { Layout.fillWidth: true; text: "Frecce e Invio per incollare"; size: 12; alpha: 0.75 }
                Btn { text: "Gestisci le frasi"; size: 13; onClicked: { api.gestisci(); Qt.quit() } }
            }
        }
    }
}
