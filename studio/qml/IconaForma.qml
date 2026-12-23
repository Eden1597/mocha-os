import QtQuick
import Mocha
import "../../plasma/plasmoids/io.github.daydve.fancytasksng/contents/ui" as Dock

// Un'icona nella forma scelta. Quando la forma cambia passa dall'una all'altra: il disegno è lo stesso del dock.
Dock.FormaIcona {
    id: ic
    property string forma: "squircle"
    property real raggio: 24
    property string vecchia: ""
    accento: win.accentNow
    fontePrima: vecchia !== "" ? temi.tessera(vecchia, app) : ""
    fonteDopo: temi.appProva.length ? temi.tessera(forma, app) : ""
    forme: QtObject {
        property bool inCorso: true
        property bool primaTutte: false
        property int giro: 0
        property string cartella: ""
        property real x01: 1
        property var da: []
        property var verso: temi.raggi(ic.forma, ic.raggio)
        readonly property var contorno: {
            const n = verso.length, p = [], inizio = da.length === n ? da : verso
            for (let i = 0; i <= n && n; i++) {
                const k = i % n, t = 2 * Math.PI * k / n, r = 46 * (inizio[k] + (verso[k] - inizio[k]) * x01)
                p.push(Qt.point(50 + r * Math.cos(t), 50 + r * Math.sin(t)))
            }
            return p
        }
    }
    // da qui passa ogni cambio: prima si ricorda la forma di adesso, poi si anima
    function passa(nuova, r) {
        if (nuova === forma && r === raggio) return
        const da = temi.raggi(forma, raggio)
        vecchia = forma; forma = nuova; raggio = r
        forme.da = da; forme.verso = temi.raggi(nuova, r)
        anima.restart()
    }
    NumberAnimation { id: anima; target: ic.forme; property: "x01"; from: 0; to: 1; duration: Theme.ms(460)
                      easing.type: Easing.OutBack; easing.overshoot: 1.2 }
}
