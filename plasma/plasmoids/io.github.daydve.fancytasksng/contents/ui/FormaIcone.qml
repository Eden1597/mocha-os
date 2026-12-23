// Mocha OS: quando cambia la forma delle icone (Temi, Mocha Studio) il dock le fa passare da una all'altra.
// shapes.py scrive forma.json con le due forme e l'ora di partenza: qui si calcola il contorno intermedio,
// una volta sola per tutte le icone, e FormaIcona.qml lo usa come maschera.
import QtQuick
import QtCore

Item {
    id: root
    visible: false
    readonly property string cartella: StandardPaths.writableLocation(StandardPaths.GenericCacheLocation) + "/mochaglass-accent/"
    property bool pronta: false           // le immagini vanno caricate: si parte fra poco
    property bool inCorso: false          // le icone sono coperte dal passaggio
    property bool primaTutte: false
    property real x01: 0                  // 0 = forma di prima, 1 = forma nuova
    property var da: []
    property var verso: []
    property real ultimo: 0
    property int giro: 0                  // cambia a ogni passaggio: ricarica le immagini
    // contorno su un quadrato 100×100; il margine è quello delle tessere (4% per lato)
    readonly property var contorno: {
        const n = da.length, p = []
        for (let i = 0; i <= n && n; i++) {
            const k = i % n, t = 2 * Math.PI * k / n, r = 46 * (da[k] + (verso[k] - da[k]) * x01)
            p.push(Qt.point(50 + r * Math.cos(t), 50 + r * Math.sin(t)))
        }
        return p
    }

    Timer {
        interval: 1000; running: !root.pronta; repeat: true
        onTriggered: {
            try {
                const f = new XMLHttpRequest()
                f.open("GET", root.cartella + "forma.json", false); f.send()
                const d = JSON.parse(f.responseText), manca = d.avvio * 1000 - Date.now()
                if (!d.avvio || d.avvio === root.ultimo) return
                root.ultimo = d.avvio
                if (manca < -300 || manca > 5000) return      // già passato: le icone sono a posto
                root.da = d.da; root.verso = d.verso; root.primaTutte = d.primaTutte
                root.x01 = 0; root.giro++; root.pronta = true
                parti.interval = Math.max(1, manca); parti.start()
            } catch (e) {}
        }
    }
    Timer { id: parti; onTriggered: { root.inCorso = true; anima.start() } }
    SequentialAnimation {
        id: anima
        NumberAnimation { target: root; property: "x01"; from: 0; to: 1; duration: 460; easing.type: Easing.OutBack; easing.overshoot: 1.2 }
        PauseAnimation { duration: 700 }                      // sotto, intanto, arrivano le icone nuove
        ScriptAction { script: { root.inCorso = false; root.pronta = false } }
    }
}
