import QtQuick
import Mocha
import "Lingua.js" as Lingua

// Tutti gli strumenti in una finestra sola: la colonna per passare dall'uno all'altro, a destra lo strumento (lo monta ospite.py).
Window {
    id: win
    readonly property bool cornice: true
    property alias posto: posto
    width: 1120; height: 760
    minimumWidth: 640; minimumHeight: 480
    visible: false
    color: "transparent"
    title: ospite.titolo
    flags: Qt.Window | Qt.FramelessWindowHint
    // sui portatili piccoli nasce più piccola, invece di uscire dallo schermo
    Component.onCompleted: if (Screen.height > 0) { width = Math.min(width, Screen.width - 40); height = Math.min(height, Screen.height - 60) }
    onClosing: e => { if (!ospite.puoiChiudere()) e.accepted = false }
    readonly property var trovate: {
        const q = cornice_.query.trim().toLowerCase()
        return q === "" ? ospite.voci : ospite.voci.filter(v => (v.title + " " + v.parole).toLowerCase().includes(q))
    }
    Cornice {
        id: cornice_
        anchors.fill: parent
        nome: Lingua.t("Strumenti"); cerca: Lingua.t("Cerca uno strumento")
        voci: win.trovate; scelta: ospite.corrente
        onVai: id => { query = ""; ospite.vai(id) }
        onCasa: ospite.vai(Lingua.t("oggi"))
        onInvio: if (win.trovate.length) { const id = win.trovate[0].id; query = ""; ospite.vai(id) }
        Item { id: posto; anchors.fill: parent }
        Txt { visible: cornice_.query !== "" && win.trovate.length === 0; parent: cornice_; x: 40; y: 190; width: 180; size: 13; alpha: 0.75; wrapMode: Text.WordWrap; text: Lingua.t("Nessuno strumento con questo nome.") }
    }
}
