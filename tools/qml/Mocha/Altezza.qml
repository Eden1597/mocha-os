import QtQuick
import QtQuick.Window

// Quanto dev'essere alta una finestra di strumento: come il suo contenuto, mai più di `massima` né dello schermo.
// Nasce alta quanto può e si stringe quando i dati sono pronti: così, accorciandosi, non esce mai dallo schermo.
// Dopo cresce soltanto, altrimenti a ogni aggiornamento dell'elenco i pulsanti si sposterebbero sotto il puntatore.
//   Altezza { id: misura; finestra: win; massima: 720; serve: colonna.implicitHeight; pronta: !!win.info }
Item {
    id: m
    property var finestra
    property real massima: 700
    property real minima: 320
    property real serve: 0            // il contenuto, senza i margini di Glass
    property bool pronta: true
    property real contorno: 76        // margini di Glass: 12 + 26 per lato
    property real vista: 0
    readonly property real tetto: Math.min(massima, (Screen.height > 0 ? Screen.height : 9999) - 60)     // 60: barra e respiro
    readonly property real alta: vista > 0 ? Math.min(tetto, vista) : tetto
    visible: false
    onServeChanged: attesa.restart()
    onProntaChanged: attesa.restart()
    Timer { id: attesa; interval: 60; running: true
        onTriggered: if (m.pronta && m.serve > 0) m.vista = Math.max(m.vista, m.minima, Math.ceil(m.serve + m.contorno)) }
}
