import QtQuick

// Ore sopra e minuti sotto, vicini; la data sta di fianco, in basso.
Item {
    id: t
    required property var quadro
    implicitWidth: riga.width
    implicitHeight: riga.height
    Row {
        id: riga
        x: t.quadro.al === "right" ? t.width - width : t.quadro.al === "center" ? (t.width - width) / 2 : 0
        spacing: t.quadro.px * 0.16
        Cambio {
            id: ora
            testo: t.quadro.hh + "\n" + t.quadro.mm
            da2: t.quadro.hh.length + 1; a2: da2 + 2
            colore: t.quadro.hourColor; colore2: t.quadro.minColor
            ritmo: t.quadro.passo
            font: t.quadro.fontOra
            horizontalAlignment: Text.AlignRight
            lineHeight: 0.8
        }
        Column {
            anchors.bottom: ora.bottom; anchors.bottomMargin: t.quadro.px * 0.16
            visible: t.quadro.conData || t.quadro.ss !== "" || t.quadro.ap !== ""
            Text {
                visible: text !== ""
                text: [t.quadro.ss, t.quadro.ap].filter(x => x).join(" ")
                color: t.quadro.minColor
                font.family: t.quadro.fontOra.family; font.weight: t.quadro.fontOra.weight; font.features: { "tnum": 1 }
                font.pixelSize: t.quadro.px * 0.3
            }
            Text {
                visible: t.quadro.conData
                // una parola per riga: «Mercoledì», «23 dicembre»
                text: t.quadro.giorno.replace(" ", "\n")
                color: t.quadro.dateColor
                font.family: t.quadro.o("date.font", "Inter"); font.weight: Font.Medium
                font.pixelSize: Math.max(12 * t.quadro.k, Math.round(t.quadro.px * 0.22 * t.quadro.dataRel))
            }
        }
    }
}
