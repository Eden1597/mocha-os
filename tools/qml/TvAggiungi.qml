import QtQuick
import Mocha
import "Lingua.js" as Lingua

// Mocha TV › Aggiungi una piattaforma: incolli il link, Mocha legge nome, colore e immagine e la mette in «Guarda».
// Sotto, quelle già aggiunte (Invio per toglierle). Esc = indietro.
Item {
    id: ag
    visible: false
    property real u: 1
    property color acc: Theme.accent
    property var anteprima: null
    property bool attesa: false
    property string msg: ""
    property string fase: "link"          // link | nome | elenco

    function show() { visible = true; anteprima = null; msg = ""; daTogliere = ""; link.text = ""; fase = "link"; link.forceActiveFocus() }
    function close() { visible = false }
    // si toglie alla seconda pressione: la prima chiede conferma per tre secondi
    property string daTogliere: ""
    Timer { id: ripensa; interval: 3000; onTriggered: ag.daTogliere = "" }
    function togli(i) {
        const p = api.piattaforme[i]
        if (!p) return
        if (daTogliere !== p.id) { daTogliere = p.id; ripensa.restart(); return }
        daTogliere = ""
        api.rimuoviPiattaforma(p.id)
        msg = Lingua.t("«%1» tolta", p.name)
        if (api.piattaforme.length) mie.currentIndex = Math.min(i, api.piattaforme.length - 1)
    }
    function analizza() {
        if (!link.text.trim()) return
        attesa = true; msg = ""; anteprima = null
        api.analizzaLink(link.text)
    }
    function salva() {
        if (!anteprima) return
        api.aggiungiPiattaforma(anteprima, nome.text)
        msg = Lingua.t("«%1» aggiunta: la trovi in «Guarda»", nome.text.trim() || anteprima.name)
        anteprima = null; link.text = ""; fase = "link"; link.forceActiveFocus()
    }
    Connections {
        target: api
        function onLinkAnalizzato(l, item, err) {
            if (l !== link.text) return
            ag.attesa = false
            if (err) { ag.msg = err; return }
            ag.anteprima = item; nome.text = item.name; ag.fase = "nome"; nome.forceActiveFocus(); nome.selectAll()
        }
    }

    Rectangle { anchors.fill: parent; color: Theme.notte }
    MouseArea { anchors.fill: parent }                    // i clic a vuoto non arrivano alle schede sotto
    Image { anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
            source: ag.anteprima && ag.anteprima.hero ? "file://" + ag.anteprima.hero : ""; opacity: status === Image.Ready ? 0.3 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } } }
    Rectangle { anchors.fill: parent
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.alpha(Theme.notte, 0.95) } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.53) } } }

    Txt { x: 96 * u; y: 64 * u; text: api.piattaforme.length ? Lingua.t("Aggiungi o togli piattaforme") : Lingua.t("Aggiungi una piattaforma"); display: true; size: 34 * u; font.weight: Font.Black; color: ag.acc }
    Txt { anchors.right: parent.right; anchors.rightMargin: 96 * u; y: 74 * u; text: Lingua.t("Esc o B per tornare"); size: 20 * u; color: Theme.subtext }

    Column {
        x: 96 * u; y: 160 * u; width: Math.min(parent.width - 192 * u, 1200 * u); spacing: 22 * u
        Txt { width: parent.width; wrapMode: Text.WordWrap; size: 26 * u; color: Theme.text; lineHeight: 1.2
              text: Lingua.t("Incolla l'indirizzo di un servizio (es. crunchyroll.com, hbomax.com) o del tuo server di casa (es. 192.168.1.20:8096 per Jellyfin). Il nome, il colore e l'immagine li trovo io.") }
        Rectangle {
            width: parent.width; height: 80 * u; radius: height / 2
            color: Qt.rgba(1, 1, 1, link.activeFocus ? 0.12 : 0.07)
            border.width: link.activeFocus ? 3 * u : 1; border.color: link.activeFocus ? ag.acc : Qt.rgba(1, 1, 1, 0.12)
            Txt { x: 32 * u; anchors.verticalCenter: parent.verticalCenter; visible: link.text === ""
                  text: Lingua.t("Link della piattaforma, poi Invio"); size: 26 * u; color: Theme.alpha(Theme.text, 0.6) }
            TextInput {
                Destro {}
                id: link
                x: 32 * u; width: parent.width - 64 * u; height: parent.height; verticalAlignment: TextInput.AlignVCenter
                font.family: "Inter"; font.pixelSize: 26 * u; color: "white"; clip: true; selectionColor: ag.acc
                inputMethodHints: Qt.ImhUrlCharactersOnly
                Keys.onReturnPressed: ag.analizza()
                Keys.onEnterPressed: ag.analizza()
                Keys.onDownPressed: if (api.piattaforme.length) { ag.fase = "elenco"; mie.forceActiveFocus() }
            }
        }
        Txt { visible: ag.attesa || ag.msg !== ""; text: ag.attesa ? Lingua.t("Leggo la pagina…") : ag.msg; size: 24 * u
              color: /» (aggiunta|tolta)/.test(ag.msg) ? Theme.green : ag.attesa ? Theme.subtext : Theme.red }

        // anteprima della scheda, con il nome modificabile
        Row {
            visible: ag.anteprima !== null
            spacing: 36 * u
            Rectangle {
                width: 330 * u; height: 190 * u; radius: 18 * u; clip: true
                color: ag.anteprima ? Theme.alpha(Qt.color(ag.anteprima.tint), 0.5) : Theme.base
                border.width: 4 * u; border.color: ag.acc
                Image { anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 480
                        source: ag.anteprima && ag.anteprima.hero ? "file://" + ag.anteprima.hero : "" }
                Rectangle { anchors.fill: parent
                    gradient: Gradient { GradientStop { position: 0.45; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(Theme.notte, 0.8) } } }
                Txt { x: 22 * u; anchors.bottom: parent.bottom; anchors.bottomMargin: 18 * u; width: parent.width - 44 * u
                      text: nome.text || (ag.anteprima ? ag.anteprima.name : ""); display: true; size: 30 * u; font.weight: Font.Bold; color: "white" }
            }
            Column {
                spacing: 14 * u; anchors.verticalCenter: parent.verticalCenter
                Txt { text: Lingua.t("Nome"); size: 22 * u; color: Theme.subtext }
                Rectangle {
                    width: 520 * u; height: 70 * u; radius: height / 2
                    color: Qt.rgba(1, 1, 1, nome.activeFocus ? 0.12 : 0.07)
                    border.width: nome.activeFocus ? 3 * u : 1; border.color: nome.activeFocus ? ag.acc : Qt.rgba(1, 1, 1, 0.12)
                    TextInput {
                        Destro {}
                        id: nome
                        x: 28 * u; width: parent.width - 56 * u; height: parent.height; verticalAlignment: TextInput.AlignVCenter
                        font.family: "Inter"; font.pixelSize: 26 * u; color: "white"; clip: true; selectionColor: ag.acc; maximumLength: 40
                        Keys.onReturnPressed: ag.salva()
                        Keys.onEnterPressed: ag.salva()
                        Keys.onUpPressed: { ag.fase = "link"; link.forceActiveFocus() }
                    }
                }
                Txt { text: Lingua.t("Invio per aggiungerla  ·  %1", ag.anteprima ? ag.anteprima.id : ""); size: 20 * u; color: ag.acc }
            }
        }

        // quelle già aggiunte
        Txt { visible: api.piattaforme.length > 0; topPadding: 20 * u; text: Lingua.t("Aggiunte da te  ·  ↓, poi Invio o A per togliere")
              size: 24 * u; font.weight: Font.Bold; color: "white" }
        ListView {
            id: mie
            visible: api.piattaforme.length > 0
            width: parent.width; height: Math.min(count, 5) * 72 * u; spacing: 10 * u; interactive: false; keyNavigationEnabled: true; clip: true
            model: api.piattaforme
            Keys.onUpPressed: if (currentIndex === 0) { ag.fase = "link"; link.forceActiveFocus() } else decrementCurrentIndex()
            Keys.onReturnPressed: e => { if (!e.isAutoRepeat) ag.togli(currentIndex) }
            Keys.onEnterPressed: e => { if (!e.isAutoRepeat) ag.togli(currentIndex) }
            onCurrentIndexChanged: ag.daTogliere = ""
            onCountChanged: if (count === 0 && activeFocus) { ag.fase = "link"; link.forceActiveFocus() }
            delegate: Rectangle {
                id: riga
                required property var modelData
                required property int index
                readonly property bool foc: mie.activeFocus && mie.currentIndex === index
                width: mie.width; height: 62 * ag.u; radius: height / 2
                color: foc ? Theme.alpha(Theme.red, 0.22) : Qt.rgba(1, 1, 1, 0.06)
                border.width: foc ? 3 * ag.u : 0; border.color: Theme.red
                Rectangle { x: 22 * ag.u; anchors.verticalCenter: parent.verticalCenter; width: 18 * ag.u; height: width; radius: width / 2
                            color: riga.modelData.tint || ag.acc }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: { ag.fase = "elenco"; mie.currentIndex = riga.index; mie.forceActiveFocus(); ag.togli(riga.index) } }
                Txt { x: 56 * ag.u; anchors.verticalCenter: parent.verticalCenter; text: riga.modelData.name; size: 24 * ag.u; color: "white"
                      font.weight: Font.DemiBold; width: parent.width * 0.4 }
                Txt { anchors.right: parent.right; anchors.rightMargin: 28 * ag.u; anchors.verticalCenter: parent.verticalCenter
                      text: riga.foc && ag.daTogliere === riga.modelData.id ? Lingua.t("Sicuro? Premi di nuovo per toglierla") : riga.foc ? Lingua.t("Invio o A per togliere") : riga.modelData.id; size: 20 * ag.u; color: riga.foc ? Theme.red : Theme.alpha(Theme.text, 0.6) }
            }
        }
    }
    Keys.onEscapePressed: close()
}
