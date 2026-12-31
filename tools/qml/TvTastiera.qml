import QtQuick
import Mocha
import "Lingua.js" as Lingua

// Tastiera a schermo di Mocha TV, per chi ha in mano solo il controller. Non prende mai il fuoco: scrive nel campo
// che ce l'ha già (qui o dentro un sito), quindi si può usare insieme a una tastiera vera.
// Croce: muove · A: scrive · B: chiude · X: cancella · Y: spazio · dorsali: cursore · Start: invio
Item {
    id: kb
    visible: opacity > 0
    opacity: aperta ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
    property real u: 1
    property color acc: Theme.accent
    property bool aperta: false
    property string pad: ""                    // il controller che l'ha aperta
    property bool ps: false                    // controller PlayStation: altri simboli sui tasti
    property int maiusc: 0                     // 0 no · 1 una lettera · 2 fisse
    property int simboli: 0                    // 0 lettere · 1 numeri e accenti · 2 segni rari (servono nelle password)
    readonly property real cima: height - carta.height - 40 * u     // dove comincia la tastiera, quando è aperta
    property int riga: 1
    property int col: 0
    signal inviato()
    signal telefono()

    readonly property var lettere: [
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"],
        ["a", "s", "d", "f", "g", "h", "j", "k", "l", "@"],
        ["z", "x", "c", "v", "b", "n", "m", ".", "-", "_"]]
    readonly property var segni: [
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        ["!", "?", "#", "$", "%", "&", "*", "+", "=", "/"],
        ["à", "è", "é", "ì", "ò", "ù", ":", ";", ",", "'"],
        ["(", ")", "[", "]", "{", "}", "\"", "\\", "|", "~"]]
    readonly property var rari: [
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        ["<", ">", "^", "`", "´", "€", "£", "§", "°", "ç"],
        ["á", "í", "ó", "ú", "ä", "ë", "ï", "ö", "ü", "ñ"],
        ["«", "»", "“", "”", "‘", "’", "–", "…", "¿", "¡"]]
    // ultima riga: tasti larghi (larghezza in colonne)
    readonly property var comandi: [
        { id: "maiusc", t: "⇧", w: 1 }, { id: "simboli", t: ["#è&", "<^€", "abc"][simboli], w: 1 }, { id: "incolla", t: Lingua.t("Incolla"), w: 2 }, { id: "telefono", t: Lingua.t("Telefono"), w: 2 },
        { id: "spazio", t: Lingua.t("Spazio"), w: 2 }, { id: "cancella", t: "⌫", w: 1 }, { id: "invio", t: Lingua.t("Invio"), w: 1 }]
    readonly property var righe: [lettere, segni, rari][simboli]

    function isPs(pad) { return !/xbox|nintendo/i.test(pad) && /sony|playstation|dualsense|dualshock|wireless controller/i.test(pad) }
    function apri(nome) {
        pad = nome; ps = isPs(nome)
        riga = 1; col = 0; maiusc = 0; simboli = 0; aperta = true; api.tastieraAperta = true
    }
    function chiudi() { aperta = false; api.tastieraAperta = false }
    function inComandi(c) { let x = 0; for (let i = 0; i < comandi.length; i++) { x += comandi[i].w; if (c < x) return i } return comandi.length - 1 }
    function primaCol(i) { let x = 0; for (let k = 0; k < i; k++) x += comandi[k].w; return x }
    function muovi(d) {
        if (d === "Up") riga = (riga + 4) % 5
        else if (d === "Down") riga = (riga + 1) % 5
        else if (riga < 4) col = (col + (d === "Left" ? 9 : 1)) % 10
        else col = primaCol((inComandi(col) + (d === "Left" ? comandi.length - 1 : 1)) % comandi.length)
    }
    function premi(r, c) {
        if (r < 4) {
            const t = righe[r][c]
            api.scrivi(maiusc ? t.toUpperCase() : t)
            if (maiusc === 1) maiusc = 0
            return
        }
        fai(comandi[inComandi(c)].id)
    }
    function fai(id) {
        if (id === "maiusc") maiusc = (maiusc + 1) % 3
        else if (id === "simboli") simboli = (simboli + 1) % 3
        else if (id === "incolla") api.incolla()
        else if (id === "telefono") { chiudi(); telefono() }
        else if (id === "spazio") api.scrivi(" ")
        else if (id === "cancella") api.tasto("cancella")
        else if (id === "invio") { chiudi(); api.tasto("invio"); api.dopoInvio(pad); inviato() }
    }
    Connections {
        target: api
        function onApriTastiera(pad) { kb.apri(pad) }
        function onPadTastiera(k) {
            if (["Up", "Down", "Left", "Right"].indexOf(k) >= 0) kb.muovi(k)
            else if (k === "Return") { kb.premi(kb.riga, kb.col); tocco.restart() }
            else if (k === "X") kb.fai("cancella")
            else if (k === "Y") kb.fai("spazio")
            else if (k === "LB") api.tasto("sinistra")
            else if (k === "RB") api.tasto("destra")
            else if (k === "Start") kb.fai("invio")
            else if (k === "Back") kb.chiudi()
        }
    }

    Rectangle {
        id: carta
        readonly property real passo: 88 * kb.u
        width: passo * 10 + 48 * kb.u; height: 24 * kb.u + 5 * 72 * kb.u + 56 * kb.u
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height - height - 40 * kb.u + (1 - kb.opacity) * 60 * kb.u
        radius: 32 * kb.u; color: Theme.alpha(Theme.mantle, 0.95); border.width: 1; border.color: Theme.alpha(kb.acc, 0.35)
        MouseArea { anchors.fill: parent }          // i clic sulla carta non passano al sito sotto

        component Tasto: Rectangle {
            id: tk
            property string testo
            property bool scelto: false
            property bool acceso: false
            property real grande: 28
            signal premuto()
            height: 64 * kb.u; radius: 16 * kb.u
            color: scelto ? kb.acc : acceso ? Theme.alpha(kb.acc, 0.3) : Qt.rgba(1, 1, 1, 0.07)
            Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
            scale: scelto ? (tocco.running ? 0.95 : 1.05) : 1
            Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
            Txt { anchors.centerIn: parent; text: tk.testo; size: tk.grande * kb.u; font.weight: Font.DemiBold; color: tk.scelto ? Theme.crust : "white" }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: tk.premuto() }
        }
        Timer { id: tocco; interval: 90 }
        Repeater {
            model: 40
            Tasto {
                required property int index
                readonly property int r: Math.floor(index / 10)
                readonly property int c: index % 10
                x: 24 * kb.u + c * carta.passo + 4 * kb.u; y: 24 * kb.u + r * 72 * kb.u; width: carta.passo - 8 * kb.u
                testo: kb.maiusc ? kb.righe[r][c].toUpperCase() : kb.righe[r][c]
                scelto: kb.riga === r && kb.col === c
                onPremuto: { kb.riga = r; kb.col = c; kb.premi(r, c) }
            }
        }
        Repeater {
            model: kb.comandi
            Tasto {
                required property var modelData
                required property int index
                x: 24 * kb.u + kb.primaCol(index) * carta.passo + 4 * kb.u; y: 24 * kb.u + 4 * 72 * kb.u
                width: modelData.w * carta.passo - 8 * kb.u
                testo: modelData.t; grande: modelData.w > 1 ? 24 : 26
                acceso: modelData.id === "maiusc" && kb.maiusc > 0
                scelto: kb.riga === 4 && kb.inComandi(kb.col) === index
                onPremuto: kb.fai(modelData.id)
            }
        }
        Txt {
            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 16 * kb.u
            text: (kb.ps ? Lingua.t("✕ scrive   ·   △ cancella   ·   □ spazio   ·   ○ chiude   ·   Start invio") : Lingua.t("A scrive   ·   X cancella   ·   Y spazio   ·   B chiude   ·   Start invio"))
            size: 18 * kb.u; color: Theme.subtext
        }
    }
}
