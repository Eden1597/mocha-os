import QtQuick
import QtQuick.Window

// La radice di ogni strumento: una pagina dentro la finestra «Strumenti» (qml/Strumenti.qml, ospite.py).
// Ha i nomi di una finestra perché prima lo era: `title`, raise(), requestActivate(), startSystemMove().
FocusScope {
    id: s
    property string title
    property bool occupato: false          // c'è un lavoro a metà: cambiando voce la pagina resta, invece di ripartire da capo
    property bool attendeTe: false         // è a metà perché aspetta te, non perché lavora: la finestra si può chiudere
    property bool suUnFile: false          // aperto su un file: dalla colonna si torna allo strumento normale
    property var puoiChiudere: null        // funzione: false trattiene la finestra
    property bool mostrata: true           // la finestra si vede; Cattura e Windows la nascondono mentre lavorano
    readonly property bool active: visible && Window.active
    focus: visible
    function startSystemMove() { s.Window.window.startSystemMove() }
    function nascondi() { mostrata = false; if (s.Window.window) s.Window.window.visible = false }
    function mostra() { mostrata = true; ospite.davanti(title) }
    function raise() { ospite.davanti(title) }
    function requestActivate() { if (s.Window.window) s.Window.window.requestActivate() }
}
