import QtQuick
import Mocha
import "Lingua.js" as Lingua

// Mocha TV › Cerca un film o una serie: catalogo TMDB e i servizi (legali) su cui guardarlo in Italia.
// Tastiera o controller: scrivi, ↓ ai risultati, frecce per scegliere, Invio = dove guardarlo,
// Invio su un servizio = lo apre, Esc = indietro.
Item {
    id: cf
    visible: false
    property real u: 1
    property color acc: Theme.accent
    signal apri(var servizio, var film)       // l'apre Tv.qml (lettore o finestra TV)

    property var risultati: []
    property string cercato: ""
    property bool attesa: false
    property string errore: ""
    property var scelto: null
    property var servizi: []
    property bool attesaDove: false
    property string erroreDove: ""
    property string fase: "campo"            // campo | griglia | servizi | chiave

    function show() {
        visible = true
        fase = api.hasKey ? "campo" : "chiave"
        focusFase()
    }
    function close() { visible = false; scelto = null; servizi = [] }
    function refocus() { focusFase() }
    function focusFase() {
        if (fase === "chiave") keyField.forceActiveFocus()
        else if (fase === "campo") field.forceActiveFocus()
        else if (fase === "griglia") grid.forceActiveFocus()
        else lista.forceActiveFocus()
    }
    function indietro() {
        if (fase === "servizi") { fase = "griglia"; scelto = null; focusFase() }
        else if (fase === "griglia") { fase = "campo"; focusFase() }
        else close()
    }
    function vai() {
        const t = field.text.trim()
        if (!t) return
        cercato = t; attesa = true; errore = ""
        api.cerca(t)
    }
    function scegli(it) {
        if (!it) return
        scelto = it; servizi = []; erroreDove = ""; attesaDove = true
        fase = "servizi"; lista.currentIndex = 0; focusFase()
        api.dove(it.kind, it.id, it.name)
    }
    readonly property var corrente: fase === "servizi" ? scelto : (risultati[grid.currentIndex] || null)

    Connections {
        target: api
        function onTrovati(testo, items, err) {
            if (testo !== cf.cercato) return
            cf.attesa = false; cf.errore = err; cf.risultati = items
            if (err.indexOf("chiave") >= 0) { cf.fase = "chiave"; cf.focusFase(); return }
            grid.currentIndex = 0
            if (items.length) { cf.fase = "griglia"; cf.focusFase() }
        }
        function onDoveTrovato(id, list, err) {
            if (!cf.scelto || id !== cf.scelto.id) return
            cf.attesaDove = false; cf.erroreDove = err; cf.servizi = list
        }
        function onChiaveProvata(ok, msg) {
            keyMsg.text = msg; keyMsg.color = ok ? Theme.green : Theme.red
            if (ok) { keyField.text = ""; cf.fase = "campo"; cf.focusFase() }
        }
    }

    // ------------------------------------------------ sfondo: l'immagine del titolo scelto
    Rectangle { anchors.fill: parent; color: Theme.notte }
    Image {
        anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
        source: cf.corrente && cf.corrente.hero ? "file://" + cf.corrente.hero : ""
        opacity: status === Image.Ready ? 0.35 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } }
    }
    Rectangle { anchors.fill: parent
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.alpha(Theme.notte, 0.95) } GradientStop { position: 0.7; color: Theme.alpha(Theme.notte, 0.6) } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.33) } } }

    Txt { x: 96 * u; y: 64 * u; text: Lingua.t("Cerca"); display: true; size: 34 * u; font.weight: Font.Black; color: cf.acc }
    Txt { anchors.right: parent.right; anchors.rightMargin: 96 * u; y: 74 * u
          text: Lingua.t("Dati di TMDB  ·  Esc o B per tornare"); size: 20 * u; color: Theme.subtext }

    // ------------------------------------------------ campo di ricerca
    Rectangle {
        id: box
        visible: cf.fase !== "chiave"
        x: 96 * u; y: 150 * u; width: Math.min(parent.width - 192 * u, 1100 * u); height: 84 * u; radius: height / 2
        color: Qt.rgba(1, 1, 1, field.activeFocus ? 0.12 : 0.07)
        border.width: field.activeFocus ? 3 * u : 1; border.color: field.activeFocus ? cf.acc : Qt.rgba(1, 1, 1, 0.12)
        Txt { x: 36 * u; anchors.verticalCenter: parent.verticalCenter; visible: field.text === ""
              text: Lingua.t("Titolo di un film o di una serie…"); size: 32 * u; color: Theme.alpha(Theme.text, 0.6) }
        TextInput {
            Destro {}
            id: field
            x: 36 * u; width: parent.width - 72 * u; height: parent.height; verticalAlignment: TextInput.AlignVCenter
            font.family: "Inter"; font.pixelSize: 32 * u; color: "white"; clip: true
            selectionColor: cf.acc
            Keys.onReturnPressed: cf.vai()
            Keys.onEnterPressed: cf.vai()
            Keys.onDownPressed: if (cf.risultati.length) { cf.fase = "griglia"; cf.focusFase() }
        }
    }
    Txt {
        visible: cf.fase !== "chiave" && (cf.attesa || cf.errore !== "" || (cf.cercato !== "" && !cf.risultati.length))
        x: 96 * u; y: 260 * u
        text: cf.attesa ? Lingua.t("Cerco…") : cf.errore !== "" ? cf.errore : Lingua.t("Nessun film o serie con «%1»", cf.cercato)
        size: 26 * u; color: cf.errore !== "" ? Theme.red : Theme.subtext
    }

    // ------------------------------------------------ risultati: locandine
    GridView {
        id: grid
        visible: cf.fase !== "chiave" && cf.risultati.length > 0
        opacity: cf.fase === "servizi" ? 0.4 : 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        x: 96 * u; y: 270 * u; width: parent.width * 0.58; height: parent.height - y - 40 * u
        cellWidth: 230 * u; cellHeight: 380 * u
        clip: true; interactive: false; keyNavigationEnabled: true      // senza, Qt spegne anche le frecce
        model: cf.risultati
        highlightMoveDuration: 200
        preferredHighlightBegin: 0; preferredHighlightEnd: cellHeight; highlightRangeMode: GridView.ApplyRange
        Keys.onUpPressed: if (currentIndex < Math.floor(width / cellWidth)) { cf.fase = "campo"; cf.focusFase() } else moveCurrentIndexUp()
        Keys.onReturnPressed: cf.scegli(cf.risultati[currentIndex])
        Keys.onEnterPressed: cf.scegli(cf.risultati[currentIndex])
        Keys.onSpacePressed: cf.scegli(cf.risultati[currentIndex])
        delegate: Item {
            id: card
            required property var modelData
            required property int index
            readonly property bool foc: grid.activeFocus && grid.currentIndex === index
            width: grid.cellWidth; height: grid.cellHeight
            Rectangle {
                id: poster
                x: 8 * cf.u; y: 8 * cf.u; width: parent.width - 30 * cf.u; height: width * 1.5
                radius: 16 * cf.u; color: Theme.base; clip: true
                scale: card.foc ? 1.06 : 1; Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
                Image { anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 342
                        source: card.modelData.cover ? "file://" + card.modelData.cover : "" }
                Txt { visible: !card.modelData.cover; anchors.fill: parent; anchors.margins: 16 * cf.u
                      text: card.modelData.name; wrapMode: Text.WordWrap; size: 24 * cf.u; font.weight: Font.Bold; color: "white"
                      verticalAlignment: Text.AlignBottom; maximumLineCount: 4 }
                Rectangle { anchors.fill: parent; radius: parent.radius; color: "transparent"
                            border.width: 4 * cf.u; border.color: cf.acc; visible: card.foc }
            }
            Txt { x: 8 * cf.u; anchors.top: poster.bottom; anchors.topMargin: 12 * cf.u; width: poster.width
                  text: card.modelData.name; size: 20 * cf.u; font.weight: Font.DemiBold; color: card.foc ? "white" : Theme.subtext }
            Txt { x: 8 * cf.u; anchors.top: poster.bottom; anchors.topMargin: 40 * cf.u; width: poster.width
                  text: card.modelData.tipo + (card.modelData.year ? "  ·  " + card.modelData.year : ""); size: 17 * cf.u; color: Theme.alpha(Theme.text, 0.6) }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                onClicked: { grid.currentIndex = card.index; cf.scegli(card.modelData) } }
        }
    }

    // ------------------------------------------------ a destra: il titolo e dove guardarlo
    Item {
        id: det
        visible: cf.corrente !== null && cf.fase !== "chiave"
        x: parent.width * 0.62 + 40 * u; y: 270 * u; width: parent.width - x - 96 * u; height: parent.height - y - 40 * u
        Txt { id: dTit; width: parent.width; text: cf.corrente ? cf.corrente.name : ""; display: true; size: 52 * u
              font.weight: Font.Black; color: "white"; wrapMode: Text.WordWrap; maximumLineCount: 2 }
        Txt { id: dSub; anchors.top: dTit.bottom; anchors.topMargin: 10 * u; width: parent.width
              text: cf.corrente ? [cf.corrente.tipo, cf.corrente.year, cf.corrente.voto > 0 ? "★ " + String(cf.corrente.voto).replace(".", ",") : ""].filter(x => x).join("  ·  ") : ""
              size: 24 * u; color: Theme.subtext }
        Txt { id: dTrama; anchors.top: dSub.bottom; anchors.topMargin: 22 * u; width: parent.width
              text: cf.corrente ? (cf.corrente.trama || Lingua.t("Nessuna trama in italiano.")) : ""; size: 22 * u; color: Theme.text
              wrapMode: Text.WordWrap; maximumLineCount: cf.fase === "servizi" ? 5 : 9; lineHeight: 1.15 }
        Txt { visible: cf.fase !== "servizi"; anchors.top: dTrama.bottom; anchors.topMargin: 26 * u
              text: Lingua.t("Invio o A: dove guardarlo"); size: 22 * u; color: cf.acc; font.weight: Font.DemiBold }

        // servizi
        Txt { id: dDove; visible: cf.fase === "servizi"; anchors.top: dTrama.bottom; anchors.topMargin: 30 * u; width: parent.width
              text: cf.attesaDove ? Lingua.t("Cerco dove guardarlo…") : cf.erroreDove !== "" ? cf.erroreDove
                    : cf.servizi.length ? Lingua.t("Dove guardarlo in Italia") : Lingua.t("Al momento non è disponibile su nessun servizio in Italia")
              size: 26 * u; font.weight: Font.Bold; color: cf.erroreDove !== "" ? Theme.red : "white"; wrapMode: Text.WordWrap }
        ListView {
            id: lista
            visible: cf.fase === "servizi"
            anchors.top: dDove.bottom; anchors.topMargin: 18 * u; width: parent.width; height: parent.height - y
            spacing: 12 * u; clip: true; interactive: false; keyNavigationEnabled: true
            model: cf.servizi
            highlightMoveDuration: 150
            Keys.onReturnPressed: if (cf.servizi[currentIndex]) cf.apri(cf.servizi[currentIndex], cf.scelto)
            Keys.onEnterPressed: if (cf.servizi[currentIndex]) cf.apri(cf.servizi[currentIndex], cf.scelto)
            Keys.onSpacePressed: if (cf.servizi[currentIndex]) cf.apri(cf.servizi[currentIndex], cf.scelto)
            Keys.onLeftPressed: cf.indietro()
            delegate: Rectangle {
                id: chip
                required property var modelData
                required property int index
                readonly property bool foc: lista.activeFocus && lista.currentIndex === index
                width: lista.width; height: 76 * cf.u; radius: 20 * cf.u
                color: foc ? Theme.alpha(cf.acc, 0.28) : Qt.rgba(1, 1, 1, 0.07)
                border.width: foc ? 3 * cf.u : 1; border.color: foc ? cf.acc : Qt.rgba(1, 1, 1, 0.1)
                Txt { x: 28 * cf.u; anchors.verticalCenter: parent.verticalCenter; text: chip.modelData.name
                      size: 28 * cf.u; font.weight: Font.Bold; color: "white"; width: parent.width * 0.5 }
                Txt { anchors.right: parent.right; anchors.rightMargin: 28 * cf.u; anchors.verticalCenter: parent.verticalCenter
                      text: chip.modelData.tipo + (chip.modelData.noto ? "" : Lingua.t("  ·  pagina TMDB")); size: 22 * cf.u
                      color: chip.modelData.tipo.indexOf(Lingua.t("Gratis")) === 0 ? Theme.green : Theme.subtext }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                    onClicked: { lista.currentIndex = chip.index; cf.apri(chip.modelData, cf.scelto) } }
            }
        }
    }

    // ------------------------------------------------ prima volta: la chiave TMDB
    Column {
        visible: cf.fase === "chiave"
        x: 96 * u; y: 170 * u; width: Math.min(parent.width - 192 * u, 1200 * u); spacing: 22 * u
        Txt { text: Lingua.t("Serve una chiave gratuita di TMDB"); display: true; size: 56 * u; font.weight: Font.Black; color: "white" }
        Txt { width: parent.width; wrapMode: Text.WordWrap; size: 26 * u; color: Theme.text; lineHeight: 1.2
              text: Lingua.t("TMDB è il catalogo da cui Mocha TV prende titoli, trame, locandine e i servizi su cui guardarli. La chiave si fa una volta sola:") }
        Txt { width: parent.width; wrapMode: Text.WordWrap; size: 24 * u; color: Theme.subtext; lineHeight: 1.3
              text: Lingua.t("1.  Crea un account gratuito su themoviedb.org\n2.  Vai su %1 e chiedi una chiave (uso personale)\n3.  Copia la «Chiave API» (o il «Token di lettura») e incollala qui sotto con Ctrl+V", api.keySignup) }
        Rectangle {
            width: parent.width; height: 80 * u; radius: height / 2
            color: Qt.rgba(1, 1, 1, keyField.activeFocus ? 0.12 : 0.07)
            border.width: keyField.activeFocus ? 3 * u : 1; border.color: keyField.activeFocus ? cf.acc : Qt.rgba(1, 1, 1, 0.12)
            Txt { x: 32 * u; anchors.verticalCenter: parent.verticalCenter; visible: keyField.text === ""
                  text: Lingua.t("Incolla qui la chiave e premi Invio"); size: 26 * u; color: Theme.alpha(Theme.text, 0.6) }
            TextInput {
                Destro {}
                id: keyField
                x: 32 * u; width: parent.width - 64 * u; height: parent.height; verticalAlignment: TextInput.AlignVCenter
                font.family: "Inter"; font.pixelSize: 26 * u; color: "white"; selectionColor: cf.acc; clip: true
                echoMode: TextInput.Password; passwordCharacter: "•"
                Keys.onReturnPressed: { keyMsg.text = Lingua.t("Provo la chiave…"); keyMsg.color = Theme.subtext; api.salvaChiave(text) }
                Keys.onEnterPressed: { keyMsg.text = Lingua.t("Provo la chiave…"); keyMsg.color = Theme.subtext; api.salvaChiave(text) }
            }
        }
        Txt { id: keyMsg; text: ""; size: 24 * u; color: Theme.subtext }
        Txt { text: Lingua.t("La chiave resta solo su questo PC."); size: 20 * u; color: Theme.alpha(Theme.text, 0.6) }
    }

    Keys.onEscapePressed: indietro()
}
