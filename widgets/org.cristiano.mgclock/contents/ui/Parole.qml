import QtQuick
import "modelli.js" as Modelli

// L'ora scritta: «Sono le / nove / e quarantuno». Cambia solo la riga diversa.
Item {
    id: t
    required property var quadro
    readonly property var righe: Modelli.parole(quadro.now.getHours(), quadro.now.getMinutes())
    implicitWidth: Math.max(r0.implicitWidth, r1.implicitWidth, r2.implicitWidth)
    implicitHeight: colonna.height
    component Parola: Cambio {
        property real rel: 1
        width: t.width
        intero: true
        ritmo: t.quadro.passo
        horizontalAlignment: t.quadro.halign
        lineHeight: 0.98
        font: Qt.font({ family: t.quadro.fontOra.family, weight: t.quadro.fontOra.weight, letterSpacing: t.quadro.fontOra.letterSpacing * 0.5,
                        pixelSize: Math.max(1, t.quadro.px * rel) })
    }
    Column {
        id: colonna
        Parola { id: r0; rel: 0.55; testo: t.righe[0]; colore: t.quadro.dateColor }
        Parola { id: r1; testo: t.righe[1]; colore: t.quadro.hourColor }
        Parola { id: r2; testo: t.righe[2]; colore: t.quadro.minColor }
    }
}
