import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// I messaggi dell'iPhone: conversazioni a sinistra, quella aperta a destra.
RowLayout {
    id: m
    property var lista: []
    property var st: ({})
    property string aperta: ""                 // chiave della conversazione
    property bool nuovo: false                 // sto scrivendo a qualcun altro
    property var trovati: []
    property var scelto: null                  // { nome, indirizzo }
    property bool parte: false                 // un messaggio sta partendo
    readonly property var c: nuovo ? null : (lista.find(x => x.chiave === aperta) || null)
    readonly property bool puo: !!st.messaggi && !parte && (nuovo ? scelto !== null : !!c && c.risponde)
    signal avanti()                            // porta ai permessi dell'iPhone
    spacing: 16
    function apri(k) { if (parte) return; nuovo = false; aperta = k; campo.text = ""; segna(); if (campo.enabled) campo.forceActiveFocus() }
    function segna() { if (visible && c && c.nuovi) tel.letta(c.chiave) }
    function manda() {
        const t = campo.text.trim()
        if (!t || !puo) return
        parte = true
        if (nuovo) tel.scrivi(scelto.indirizzo, t); else tel.rispondi(c.chiave, t)
    }
    function quando(s) {
        const d = new Date(s); if (isNaN(d)) return ""
        const o = new Date(), g = Math.round((new Date(o.getFullYear(), o.getMonth(), o.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5)
        return g <= 0 ? Qt.formatTime(d, "HH:mm") : g === 1 ? Lingua.t("ieri") : Qt.formatDate(d, "d/M")
    }
    // se la conversazione aperta sparisce non si passa da soli a un'altra col testo già scritto
    onListaChanged: { if (!nuovo && !c && lista.length) { campo.text = ""; aperta = lista[0].chiave } segna() }
    onVisibleChanged: segna()
    Connections { target: tel
        function onContatti(v) { m.trovati = v }
        function onMandato(ok) { m.parte = false; if (ok) { campo.text = ""; if (m.nuovo) { m.nuovo = false; m.scelto = null; m.aperta = "" } } } }

    // ---- conversazioni
    ColumnLayout {
        Layout.preferredWidth: 250; Layout.maximumWidth: 250; Layout.fillHeight: true; spacing: 8
        TelTasto { Layout.fillWidth: true; text: Lingua.t("Nuovo messaggio"); icon: "document-edit"; spento: !m.st.messaggi || m.parte; onClicked: { m.nuovo = true; m.scelto = null; m.trovati = []; campo.text = ""; chi.text = ""; chi.forceActiveFocus() } }
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds
            model: m.lista.length
            delegate: Rectangle {
                id: r
                required property int index
                readonly property var d: m.lista[index] || ({ nome: "", ultimo: "", quando: "", chiave: "" })
                readonly property bool scelta: !m.nuovo && m.aperta === d.chiave
                width: ListView.view.width; height: 56; radius: 16
                color: scelta ? Theme.alpha(Theme.accent, 0.2) : rm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                activeFocusOnTab: true; Keys.onReturnPressed: m.apri(d.chiave); Keys.onSpacePressed: m.apri(d.chiave)
                Accessible.role: Accessible.Button; Accessible.name: d.nome + (d.nuovi ? Lingua.t(", da leggere") : "")
                ColumnLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; anchors.topMargin: 9; anchors.bottomMargin: 9; spacing: 2
                    RowLayout { Layout.fillWidth: true; spacing: 8
                        Rectangle { visible: !!r.d.nuovi; implicitWidth: 8; implicitHeight: 8; radius: 4; color: Theme.accent }
                        Txt { Layout.fillWidth: true; text: r.d.nome; size: 14; font.weight: r.d.nuovi ? Font.Bold : Font.DemiBold }
                        Txt { text: m.quando(r.d.quando); size: 12; alpha: 0.6; font.features: { "tnum": 1 } } }
                    Txt { Layout.fillWidth: true; text: r.d.ultimo; size: 12; alpha: r.d.nuovi ? 0.9 : 0.6; maximumLineCount: 1; textFormat: Text.PlainText } }
                MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.apri(r.d.chiave) }
            }
        }
    }

    // ---- la conversazione, o a chi scrivere
    Rectangle {
        Layout.fillWidth: true; Layout.fillHeight: true; radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 14; spacing: 12
            Txt { Layout.fillWidth: true; visible: !!m.c; text: m.c ? m.c.nome : ""; size: 16; font.weight: Font.Bold; textFormat: Text.PlainText }
            Rectangle {
                visible: m.nuovo; Layout.fillWidth: true; implicitHeight: 40; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                border.width: chi.activeFocus ? 2 : 0; border.color: Theme.accent
                RowLayout { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 6; spacing: 8
                    Txt { text: "A:"; size: 14; alpha: 0.6 }
                    TextInput { Destro {} id: chi; selectionColor: Theme.alpha(Theme.accent, 0.5); Layout.fillWidth: true; visible: !m.scelto; color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); clip: true; activeFocusOnTab: true
                        Accessible.name: Lingua.t("Cerca un contatto o scrivi un numero")
                        onTextChanged: cerca.restart()
                        Timer { id: cerca; interval: 250; onTriggered: { if (chi.text.trim().length > 1) tel.cerca(chi.text.trim()); else m.trovati = [] } }
                        Txt { visible: chi.text === ""; text: Lingua.t("Un nome o un numero"); size: 14; alpha: 0.6 } }
                    Txt { visible: !!m.scelto; Layout.fillWidth: true; text: !m.scelto ? "" : m.scelto.nome === m.scelto.indirizzo ? m.scelto.nome : m.scelto.nome + " · " + m.scelto.indirizzo; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                    TelTasto { visible: !!m.scelto; implicitHeight: 28; size: 13; text: Lingua.t("Cambia"); spento: m.parte; onClicked: { m.scelto = null; chi.forceActiveFocus() } } }
            }
            ListView {
                visible: m.nuovo; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds
                readonly property bool numero: /^\+?[0-9 ]{5,}$/.test(chi.text.trim())
                readonly property var voci: m.scelto ? [] : (numero ? [{ nuovo: true, nome: Lingua.t("Scrivi a %1", chi.text.trim()), indirizzo: chi.text.replace(/ /g, "") }] : []).concat(m.trovati)
                model: voci.length
                delegate: Rectangle {
                    id: v
                    required property int index
                    readonly property var d: ListView.view.voci[index] || ({ nome: "", indirizzo: "" })
                    function scegli() { m.scelto = d.nuovo ? { nome: d.indirizzo, indirizzo: d.indirizzo } : d; campo.forceActiveFocus() }
                    width: ListView.view.width; height: 48; radius: 12; color: vm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : "transparent"
                    activeFocusOnTab: true; Keys.onReturnPressed: scegli(); Accessible.role: Accessible.Button; Accessible.name: d.nome
                    ColumnLayout { anchors.fill: parent; anchors.margins: 6; anchors.leftMargin: 10; spacing: 2
                        Txt { Layout.fillWidth: true; text: v.d.nome; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                        Txt { Layout.fillWidth: true; text: v.d.indirizzo; size: 12; alpha: 0.6; textFormat: Text.PlainText } }
                    MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: v.scegli() }
                }
            }
            ListView {
                id: filo
                visible: !!m.c; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 6; boundsBehavior: Flickable.StopAtBounds
                readonly property var mm: m.c ? m.c.messaggi : []
                verticalLayoutDirection: ListView.BottomToTop      // l'ultimo sempre in vista
                model: mm.length
                delegate: Item {
                    id: b
                    required property int index
                    readonly property var d: filo.mm[filo.mm.length - 1 - index] || ({ testo: "", mio: false, da: "", quando: "" })
                    width: ListView.view.width; height: bolla.height
                    Rectangle {
                        id: bolla
                        anchors.right: b.d.mio ? parent.right : undefined
                        width: Math.min(parent.width * 0.78, Math.max(t.implicitWidth, ora.implicitWidth) + 28); height: dentro.implicitHeight + 18; radius: 16
                        color: b.d.mio ? Theme.alpha(Theme.accent, 0.28) : Qt.rgba(1, 1, 1, 0.09)
                        Column { id: dentro; x: 14; y: 9; width: parent.width - 28; spacing: 2
                            Txt { visible: text !== ""; width: parent.width; text: b.d.da; size: 12; font.weight: Font.DemiBold; color: Theme.accent; textFormat: Text.PlainText }
                            // testo semplice: un messaggio non può disegnare niente, né caricare immagini dalla rete
                            TextEdit { Destro {} id: t; width: parent.width; text: b.d.testo || Lingua.t("Allegato: aprilo sull'iPhone"); font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); color: Theme.text
                                       wrapMode: Text.Wrap; readOnly: true; selectByMouse: true; textFormat: TextEdit.PlainText; selectionColor: Theme.accent; selectedTextColor: Theme.crust }
                            Txt { id: ora; anchors.right: parent.right; text: m.quando(b.d.quando); size: 12; alpha: 0.6; font.features: { "tnum": 1 } } }
                    }
                }
            }
            // ---- niente da mostrare
            ColumnLayout {
                visible: !m.nuovo && !m.c; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Item { Layout.fillHeight: true }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 20; display: true; font.weight: Font.Bold
                      text: m.st.messaggi ? Lingua.t("Ancora nessun messaggio") : !m.st.qui ? Lingua.t("L'iPhone è lontano") : m.st.permesso ? Lingua.t("Mi ricollego…") : Lingua.t("Manca un permesso") }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 14; alpha: 0.75; lineHeight: 1.2
                      text: m.st.messaggi ? Lingua.t("Qui vedi quelli che arrivano da adesso in poi. Per scrivere tu, premi «Nuovo messaggio».")
                          : !m.st.qui ? Lingua.t("Avvicinalo al PC e tieni acceso il suo Bluetooth.") : m.st.permesso ? Lingua.t("Ci vuole qualche secondo.") : Lingua.t("L'iPhone non fa ancora leggere i messaggi al PC.") }
                TelTasto { Layout.alignment: Qt.AlignHCenter; visible: !m.st.messaggi && !m.st.permesso && !!m.st.qui; primary: true; text: Lingua.t("Fammi vedere come"); onClicked: m.avanti() }
                TelTasto { Layout.alignment: Qt.AlignHCenter; visible: !m.st.messaggi && !m.st.qui; text: Lingua.t("Riprova"); onClicked: tel.riprova() }
                Item { Layout.fillHeight: true }
            }
            Txt { Layout.fillWidth: true; visible: !!m.c && !m.c.risponde; wrapMode: Text.WordWrap; size: 13; alpha: 0.75
                  text: m.c && m.c.gruppo ? Lingua.t("Ai gruppi si risponde dall'iPhone.") : Lingua.t("A questo mittente non si può rispondere.") }
            RowLayout {
                visible: m.nuovo ? !!m.scelto : !!m.c && m.c.risponde
                Layout.fillWidth: true; spacing: 8
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: Math.min(110, Math.max(40, campo.contentHeight + 20)); radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                    border.width: campo.activeFocus ? 2 : 0; border.color: Theme.accent
                    Flickable { id: scorri; anchors.fill: parent; anchors.margins: 10; anchors.leftMargin: 14; anchors.rightMargin: 14; clip: true; contentHeight: campo.contentHeight; boundsBehavior: Flickable.StopAtBounds
                        TextEdit { Destro {} id: campo; width: scorri.width; height: Math.max(implicitHeight, scorri.height); enabled: !!m.st.messaggi && !m.parte; textFormat: TextEdit.PlainText
                            font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); color: Theme.text; wrapMode: Text.Wrap; selectByMouse: true; selectionColor: Theme.accent; selectedTextColor: Theme.crust; activeFocusOnTab: true
                            Accessible.name: Lingua.t("Scrivi un messaggio")
                            onCursorRectangleChanged: { const c = cursorRectangle; if (c.y < scorri.contentY) scorri.contentY = c.y; else if (c.y + c.height > scorri.contentY + scorri.height) scorri.contentY = c.y + c.height - scorri.height }
                            Keys.onReturnPressed: e => { if (e.modifiers & Qt.ShiftModifier) e.accepted = false; else m.manda() }
                            Keys.onTabPressed: nextItemInFocusChain().forceActiveFocus()
                            Txt { visible: campo.text === ""; text: m.st.messaggi ? Lingua.t("Scrivi un messaggio") : Lingua.t("L'iPhone non è collegato"); size: 14; alpha: 0.6 } } } }
                TelTasto { Layout.alignment: Qt.AlignBottom; primary: true; spento: !m.puo || campo.text.trim() === ""; text: m.parte ? Lingua.t("Parte…") : Lingua.t("Manda"); onClicked: m.manda() }
            }
        }
    }
}
