import QtQuick

// «09:41» grande, su una riga o con i minuti sotto. È l'aspetto di partenza.
Cambio {
    required property var quadro
    readonly property string coda: (quadro.ss ? ":" + quadro.ss : "") + (quadro.ap ? " " + quadro.ap : "")
    testo: quadro.hh + (quadro.stacked ? "\n" : ":") + quadro.mm + coda
    da2: quadro.hh.length + 1
    a2: da2 + 2 + (quadro.ss ? 3 : 0)
    fermi: coda.length
    colore: quadro.hourColor; colore2: quadro.minColor
    ritmo: quadro.passo
    font: quadro.fontOra
    horizontalAlignment: quadro.halign
    lineHeight: quadro.stacked ? 0.82 : 1.0
}
