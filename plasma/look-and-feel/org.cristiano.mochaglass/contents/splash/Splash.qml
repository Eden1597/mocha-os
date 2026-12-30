// Mocha OS: quello che si vede tra la password e la scrivania. Nessuna scritta: resta l'immagine dell'accesso, con l'orologio
// già diventato isola, e sfuma nello sfondo di questo monitor. Quando la scrivania è pronta Plasma chiude questa finestra e KWin
// (effetto «login») la dissolve: sotto ci sono lo stesso sfondo e la stessa isola.
// Dati.js lo scrive splash-dati.py a ogni accesso, prima che questa finestra parta. Se è vuoto resta il fondo scuro.
import QtQuick
import QtQuick.Window
import "Dati.js" as D

Rectangle {
    id: root
    color: "#11111b"
    property int stage                       // la scrive ksplashqml

    Image {                                  // l'ultima immagine vista: quella dell'accesso
        anchors.fill: parent
        source: D.accesso
        fillMode: Image.PreserveAspectCrop
    }
    Image {                                  // lo sfondo vero di questo monitor
        id: mio
        anchors.fill: parent
        source: D.schermi[Screen.name] ?? ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        opacity: status === Image.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 450; easing.type: Easing.InOutQuad } }
    }
    Isoletta {
        ora: adesso.ora
        stile: D.stile
        opacity: D.monitor !== "" && D.monitor === Screen.name ? 1 : 0
    }
    Timer { id: adesso; property date ora: new Date(); interval: 1000; repeat: true; running: true; onTriggered: ora = new Date() }
}
