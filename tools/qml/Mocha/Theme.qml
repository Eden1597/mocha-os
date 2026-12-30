pragma Singleton
import QtQuick

// Colori Mocha OS (Catppuccin Mocha) e accento attuale.
// È l'unico elenco dei colori: lo usano gli strumenti, Mocha Store e Mocha Studio. Un colore nuovo si aggiunge qui.
QtObject {
    property color accent: typeof accentHex !== "undefined" ? accentHex : "#b4befe"
    // forma scelta per le icone del tema, e raggio di «Quadrato»: la usano le icone degli utenti (Utente.qml)
    property var icone: typeof iconeForma !== "undefined" ? iconeForma : ["squircle", 24]
    readonly property color base: "#1e1e2e"
    readonly property color mantle: "#181825"
    readonly property color crust: "#11111b"
    readonly property color surface0: "#313244"
    readonly property color surface1: "#45475a"
    readonly property color text: "#cdd6f4"
    readonly property color subtext: "#a6adc8"
    readonly property color overlay: "#7f849c"
    readonly property color red: "#f38ba8"
    readonly property color green: "#a6e3a1"
    readonly property color yellow: "#f9e2af"
    readonly property color peach: "#fab387"
    readonly property color blue: "#89b4fa"
    readonly property color mauve: "#cba6f7"
    readonly property color pink: "#f5c2e7"
    readonly property color sky: "#89dceb"
    readonly property color subtext1: "#bac2de"
    readonly property color notte: "#0b0b12"      // fondo della TV
    readonly property color riga: "#242436"       // righe e riquadri pieni, poi tinti d'accento
    readonly property color rigaSopra: "#35354c"  // gli stessi col mouse sopra
    readonly property real radius: 24
    // durate: seguono «Lentezza animazioni» di Studio e Impostazioni (0 = nessuna animazione); 1,25 è il valore di serie di Mocha OS
    readonly property real passo: typeof animFactor !== "undefined" ? animFactor : 1
    // testo: segue la grandezza del carattere scelta nelle impostazioni di sistema (1 = di serie)
    readonly property real testo: typeof testoFactor !== "undefined" ? testoFactor : 1
    function ms(n) { return Math.round(n * passo) }
    function alpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
}
