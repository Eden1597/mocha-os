// Mocha OS: le app che hai appena chiesto di aprire, dal clic fino alla loro finestra.
// Sta nella dock e non nell'icona, perché l'icona viene ricreata quando il lancio diventa finestra.
import QtQuick

Item {
    id: avvii
    visible: false
    property var attese: ({})           // indirizzo dell'app -> quando l'hai premuta
    readonly property int limite: 8000  // se la finestra non arriva l'icona torna ferma

    function chiave(url: var): string { return String(url || "").split("?")[0] }
    function inAttesa(url: var): bool { return avvii.attese[chiave(url)] !== undefined }
    // premuta da pochissimo: l'icona ricreata per l'avvio fa ancora in tempo a fare il salto
    function appena(url: var): bool { return Date.now() - (avvii.attese[chiave(url)] || 0) < 250 }
    function parte(url: var): void {
        const k = chiave(url)
        if (k === "") return
        avvii.attese = Object.assign({}, avvii.attese, { [k]: Date.now() })
        scadenza.restart()
    }
    function arrivata(url: var): void {
        const k = chiave(url)
        if (avvii.attese[k] === undefined) return
        const a = Object.assign({}, avvii.attese)
        delete a[k]
        avvii.attese = a
    }
    Timer {
        id: scadenza
        interval: 1000; repeat: true
        onTriggered: {
            const a = {}
            for (const k in avvii.attese) if (Date.now() - avvii.attese[k] < avvii.limite) a[k] = avvii.attese[k]
            if (Object.keys(a).length !== Object.keys(avvii.attese).length) avvii.attese = a
            if (Object.keys(a).length === 0) stop()
        }
    }
}
