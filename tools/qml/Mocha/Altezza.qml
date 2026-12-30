import QtQuick
import QtQuick.Window

// Quanto dev'essere alta una finestra di strumento: come il suo contenuto, mai più di `massima` né dello schermo.
// Nasce alta quanto può e si stringe quando i dati sono pronti: così, accorciandosi, non esce mai dallo schermo.
// Dopo cresce soltanto, altrimenti a ogni aggiornamento dell'elenco i pulsanti si sposterebbero sotto il puntatore.
// Torna a stringersi solo quando cambia `vistaScelta`: la scheda che hai aperto tu.
//   Altezza { id: misura; massima: 720; serve: colonna.implicitHeight; pronta: !!win.info }
Item {
    id: m
    property real massima: 700
    property real minima: 320
    property real serve: 0            // il contenuto, senza i margini di Glass
    property bool pronta: true
    property real contorno: 76        // margini di Glass: 12 + 26 per lato
    property var vistaScelta
    property bool daCapo: false
    property real vista: 0
    // dentro la finestra «Strumenti» l'altezza la decide lei: qui conta solo quanto spazio c'è
    readonly property bool ospitata: !!Window.window && Window.window.cornice === true
    readonly property real tetto: ospitata ? (parent ? parent.height : 0) + contorno : Math.min(massima, (Screen.height > 0 ? Screen.height : 9999) - 60)     // 60: barra e respiro
    readonly property real alta: (vista > 0 ? Math.min(tetto, vista) : tetto) + ritocco
    property int ritocco: 0
    onAltaChanged: if (!ritocco && !ospitata) verifica.restart()
    // appena aperta, KWin può rispondere con la misura di prima e la finestra resterebbe alta: si ricontrolla e si richiede
    Timer { id: verifica; interval: 250; property int volte: 0
        onTriggered: { const f = m.Window.window
            if (!f || !m.mostrata || Math.abs(f.height - m.alta) < 2) { volte = 0; return }
            if (++volte > 4) { volte = 0; return }      // non la vuole così il gestore delle finestre: basta insistere
            m.ritocco = 1; m.ritocco = 0; restart() } }
    visible: false
    // finché la finestra è nascosta l'impaginazione non è vera (testi a capo in zero spazio): la misura presa lì non vale come minimo
    readonly property bool mostrata: Window.visibility !== Window.Hidden
    onMostrataChanged: if (mostrata) { daCapo = true; attesa.restart() }
    onServeChanged: attesa.restart()
    onProntaChanged: attesa.restart()
    onVistaSceltaChanged: { daCapo = true; attesa.restart() }
    Timer { id: attesa; interval: m.daCapo ? 8 : 60; running: true       // cambio di scheda: subito, o per qualche fotogramma il contenuto esce dal vetro
        onTriggered: if (m.pronta && m.serve > 0) { m.vista = Math.max(m.daCapo ? 0 : m.vista, m.minima, Math.ceil(m.serve + m.contorno)); m.daCapo = !m.mostrata } }
}
