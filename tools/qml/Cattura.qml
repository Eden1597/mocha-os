import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Shapes
import Mocha

// «Cattura»: sei cose da prendere dallo schermo. La finestra sparisce mentre scegli la zona, poi torna e chiede cosa farne.
Window {
    id: win
    width: Math.round(640 * Theme.testo); height: misura.alta
    visible: false
    color: "transparent"
    title: "Cattura"
    flags: Qt.Window | Qt.FramelessWindowHint
    property string scelta: "foto"         // l'ultima usata: Invio la ripete
    property string parte: "zona"
    property var r: ({ cosa: "" })         // cosa è uscito: foto, testo, colore, male; vuoto: si sceglie
    property var tel: ({})
    property string avviso: ""
    property bool bene: true
    readonly property bool esito: r.cosa !== ""
    readonly property var voci: [
        { id: "foto", nome: "Foto", sotto: "Salvata in Immagini", segno: "M4 9 a2.5 2.5 0 0 1 2.5 -2.5 H8 L9.5 4.5 H14.5 L16 6.5 H17.5 A2.5 2.5 0 0 1 20 9 V16.5 A2.5 2.5 0 0 1 17.5 19 H6.5 A2.5 2.5 0 0 1 4 16.5 Z M15.3 12.5 A3.3 3.3 0 1 1 8.7 12.5 A3.3 3.3 0 1 1 15.3 12.5" },
        { id: "video", nome: "Video", sotto: "Registra lo schermo", segno: "M3.5 8.5 A2.5 2.5 0 0 1 6 6 H13 A2.5 2.5 0 0 1 15.5 8.5 V15.5 A2.5 2.5 0 0 1 13 18 H6 A2.5 2.5 0 0 1 3.5 15.5 Z M15.5 10.8 L20.5 7.8 V16.2 L15.5 13.2" },
        { id: "testo", nome: "Testo", sotto: "Lo legge e lo copia", segno: "M5 8 V5 H19 V8 M12 5 V19 M9 19 H15" },
        { id: "pagina", nome: "Pagina", sotto: "Intera, scorre da sola", segno: "M6 3.5 H18 M6 3.5 V20.5 M18 3.5 V20.5 M12 7.5 V16.5 M8.8 13.5 L12 16.7 L15.2 13.5" },
        { id: "colore", nome: "Colore", sotto: "Di un punto qualsiasi", segno: "M12 3.8 C12 3.8 6 10.3 6 14.4 A6 6 0 0 0 18 14.4 C18 10.3 12 3.8 12 3.8 Z M9 14.8 A3 3 0 0 0 12 17.6" },
        { id: "chiedi", nome: "Chiedi", sotto: "Con Mocha Lens", segno: "M16.5 10.5 A6 6 0 1 1 4.5 10.5 A6 6 0 1 1 16.5 10.5 M15 15 L20 20" }]
    function fai(cosa) { scelta = cosa; avviso = ""; tel = {}; api.resta(true); visible = false; api.fai(cosa, parte) }
    function ancora() { fai(r.cosa === "male" ? scelta : r.cosa) }
    function torna() { r = { cosa: "" }; avviso = ""; Qt.callLater(fuoco) }
    function fuoco() { for (let i = 0; i < griglia.children.length; i++) if (griglia.children[i].d && griglia.children[i].d.id === scelta) griglia.children[i].forceActiveFocus() }
    function di(t, ok) { avviso = t; bene = ok; if (ok) pulito.restart(); else pulito.stop() }
    function mostra() { visible = true; raise(); requestActivate() }
    Component.onCompleted: {
        const i = api.inizio(); scelta = i.scelta; parte = i.parte
        if (i.subito) fai(i.subito); else { mostra(); fuoco() }
    }
    Shortcut { sequence: "Escape"; onActivated: win.esito ? win.torna() : Qt.quit() }
    Timer { id: pulito; interval: 5000; onTriggered: win.avviso = "" }
    Connections { target: api
        function onEsito(m) {
            if (m.cosa === "" || m.cosa === "via") { Qt.quit(); return }       // hai premuto Esc, o continua un altro strumento
            win.r = m; win.mostra(); api.resta(false)
        }
        function onDetto(t, ok) { win.di(t, ok) }
        function onPronto(t) { win.tel = t }
    }

    component Tessera: Rectangle {
        id: ts
        required property var modelData
        required property int index
        readonly property var d: modelData
        readonly property bool su: win.scelta === d.id
        function vai() { win.fai(d.id) }
        function sposta(n) { if (n >= 0 && n < 6) griglia.children[n].forceActiveFocus() }
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 112; radius: 20
        color: su ? Theme.accent : tm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
        border.width: activeFocus ? 2 : 0; border.color: su ? Theme.text : Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        activeFocusOnTab: true
        Accessible.role: Accessible.Button; Accessible.name: d.nome + ": " + d.sotto; Accessible.onPressAction: vai()
        Keys.onReturnPressed: vai(); Keys.onEnterPressed: vai(); Keys.onSpacePressed: vai()
        Keys.onLeftPressed: sposta(index - 1); Keys.onRightPressed: sposta(index + 1); Keys.onUpPressed: sposta(index - 3); Keys.onDownPressed: sposta(index + 3)
        ColumnLayout { anchors.fill: parent; anchors.margins: 16; spacing: 2
            Shape { implicitWidth: 24; implicitHeight: 24; preferredRendererType: Shape.CurveRenderer      // disegni su una griglia di 24×24
                ShapePath { strokeWidth: 2; strokeColor: ts.su ? Theme.crust : Theme.accent; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                    PathSvg { path: ts.d.segno } } }
            Item { Layout.fillHeight: true }
            Txt { Layout.fillWidth: true; text: ts.d.nome; size: 16; font.weight: Font.Bold; color: ts.su ? Theme.crust : Theme.text }
            Txt { Layout.fillWidth: true; text: ts.d.sotto; size: 12; color: ts.su ? Theme.alpha(Theme.crust, 0.86) : Theme.alpha(Theme.text, 0.75) } }
        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ts.vai() }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 720; serve: colonna.implicitHeight; vistaScelta: win.r.cosa }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                icona: "mochaglass-cattura"; titolo: "Cattura"
                sotto: win.r.cosa === "foto" ? "Cosa ne faccio?" : win.esito ? "" : "Cosa prendi dallo schermo?"
                onChiudi: Qt.quit()
            }
            // ---- la scelta
            GridLayout {
                id: griglia
                visible: !win.esito
                Layout.fillWidth: true; columns: 3; columnSpacing: 12; rowSpacing: 12; uniformCellWidths: true
                Repeater { model: win.voci; Tessera {} }
            }
            Rectangle {
                visible: !win.esito
                Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                RowLayout { anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 8; spacing: 8
                    Txt { Layout.fillWidth: true; text: "Foto e video di"; size: 14 }
                    Repeater { model: [["zona", "Una zona"], ["finestra", "Una finestra"], ["schermo", "Tutto lo schermo"]]
                        Rectangle {
                            id: sg
                            required property var modelData
                            readonly property bool su: win.parte === modelData[0]
                            function vai() { win.parte = modelData[0] }
                            implicitWidth: st.implicitWidth + 28; implicitHeight: 40; radius: 20
                            color: su ? Theme.alpha(Theme.accent, 0.22) : sm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : "transparent"
                            border.width: activeFocus ? 2 : 0; border.color: Theme.accent
                            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                            activeFocusOnTab: true
                            Accessible.role: Accessible.RadioButton; Accessible.name: modelData[1]; Accessible.checked: su; Accessible.onPressAction: vai()
                            Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
                            Txt { id: st; anchors.centerIn: parent; text: sg.modelData[1]; size: 13; font.weight: Font.DemiBold; color: sg.su ? Theme.accent : Theme.text }
                            MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sg.vai() }
                        } }
                }
            }
            // ---- la foto
            Rectangle {
                visible: win.r.cosa === "foto"
                Layout.fillWidth: true; implicitHeight: 240; radius: 20; color: Qt.rgba(0, 0, 0, 0.25)
                Image { anchors.fill: parent; anchors.margins: 12; fillMode: Image.PreserveAspectFit; asynchronous: true; cache: false; sourceSize.width: 1100
                        source: win.r.cosa === "foto" ? "file://" + win.r.file.split("/").map(encodeURIComponent).join("/") : "" }
            }
            Protagonista {
                visible: win.r.cosa === "foto"
                titolo: "Schermata pronta"
                sotto: win.r.cosa !== "foto" ? "" : win.avviso !== "" ? win.avviso : win.r.w + " × " + win.r.h + ", salvata in Immagini"
                Btn { inverso: true; primary: true; text: "Copia"; onClicked: api.poi("copia") }
                Btn { inverso: true; text: "Disegna"; onClicked: { api.poi("disegna"); Qt.quit() } }
                Btn { inverso: true; visible: win.tel.id !== undefined; text: "Al telefono"; onClicked: api.poi("telefono") }
                Btn { inverso: true; text: "Cartella"; onClicked: { api.poi("cartella"); Qt.quit() } }
            }
            // ---- il testo
            Protagonista {
                visible: win.r.cosa === "testo"
                titolo: win.r.testo ? "Testo copiato" : "Qui non trovo testo"
                sotto: win.avviso !== "" ? win.avviso : win.r.testo ? "Incollalo dove vuoi." : "Prova con una zona più grande o più nitida."
            }
            Rectangle {
                visible: win.r.cosa === "testo" && !!win.r.testo
                Layout.fillWidth: true; implicitHeight: Math.min(220, letto.implicitHeight + 32); radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                Flickable { anchors.fill: parent; anchors.margins: 16; clip: true; contentHeight: letto.implicitHeight; boundsBehavior: Flickable.StopAtBounds
                    TextEdit { id: letto; width: parent.width; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText
                        text: win.r.testo || ""; color: Theme.text; selectionColor: Theme.accent; selectedTextColor: Theme.crust; font.pixelSize: Math.round(14 * Theme.testo); font.family: prova.font.family } }
                Txt { id: prova; visible: false }
            }
            // ---- il colore
            Rectangle {
                visible: win.r.cosa === "colore"
                Layout.fillWidth: true; implicitHeight: 112; radius: 20; color: win.r.hex || "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14)
                readonly property bool chiaro: color.r * 0.299 + color.g * 0.587 + color.b * 0.114 > 0.55
                ColumnLayout { anchors.fill: parent; anchors.margins: 22; spacing: 2
                    Txt { Layout.fillWidth: true; text: win.r.hex || ""; size: 28; display: true; font.weight: Font.Bold; color: parent.parent.chiaro ? "#11111b" : "#ffffff" }
                    Txt { Layout.fillWidth: true; text: win.avviso !== "" ? win.avviso : "Copiato"; size: 14; color: parent.parent.chiaro ? "#11111b" : "#ffffff" } }
            }
            RowLayout {
                visible: win.r.cosa === "colore"; spacing: 8
                Repeater { model: win.r.cosa === "colore" ? [win.r.hex, win.r.rgb, win.r.hsl] : []
                    Btn { required property string modelData; text: modelData; size: 13; onClicked: api.copia(modelData) } }
            }
            RowLayout {
                visible: win.r.cosa === "colore" && win.r.ultimi.length > 1; spacing: 8
                Txt { text: "Ultimi"; size: 13; alpha: 0.75; Layout.rightMargin: 4 }
                Repeater { model: win.r.cosa === "colore" ? win.r.ultimi.slice(1) : []
                    Rectangle { id: cp; required property string modelData
                        function vai() { api.copia(modelData); win.di(modelData + " copiato", true) }
                        implicitWidth: 32; implicitHeight: 32; radius: 16; color: modelData; border.width: activeFocus || cm.containsMouse ? 2 : 1; border.color: activeFocus || cm.containsMouse ? Theme.text : Qt.rgba(1, 1, 1, 0.2)
                        activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: "Copia " + modelData; Accessible.onPressAction: vai()
                        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
                        MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cp.vai() } } }
            }
            // ---- non riuscito
            Protagonista {
                visible: win.r.cosa === "male"
                titolo: "Non ci sono riuscito"; sotto: win.r.frase || ""
            }
            RowLayout {
                visible: win.esito; spacing: 8
                Btn { text: win.r.cosa === "male" ? "Riprova" : win.r.cosa === "foto" ? "Un'altra foto" : win.r.cosa === "testo" ? "Un altro testo" : "Un altro colore"; onClicked: win.ancora() }
                Btn { text: "Altre catture"; onClicked: win.torna() }
            }
        }
    }
}
