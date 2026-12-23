import QtQuick

// Le ore in una capsula d'accento, i minuti in una di vetro.
Item {
    id: t
    required property var quadro
    readonly property int px: quadro.px
    implicitWidth: riga.width
    implicitHeight: riga.height
    component Capsula: Rectangle {
        id: cap
        property string testo
        property color inchiostro
        property bool fermo: false
        width: cifre.implicitWidth + t.px * 0.76; height: t.px * 1.22; radius: height / 2
        Cambio {
            id: cifre
            anchors.centerIn: parent
            testo: cap.testo; colore: cap.inchiostro
            ritmo: cap.fermo ? 0 : t.quadro.passo
            passo: t.px * 0.2
            font: t.quadro.fontOra
        }
    }
    Row {
        id: riga
        x: t.quadro.al === "right" ? t.width - width : t.quadro.al === "center" ? (t.width - width) / 2 : 0
        spacing: t.px * 0.08
        Capsula { testo: t.quadro.hh; color: t.quadro.acc; inchiostro: t.quadro.scuro }
        Capsula { testo: t.quadro.mm; color: t.quadro.vetro; border.width: 1; border.color: t.quadro.bordo; inchiostro: t.quadro.minColor }
        Capsula { visible: t.quadro.secondi; testo: t.quadro.ss; fermo: true; color: t.quadro.vetro; border.width: 1; border.color: t.quadro.bordo; inchiostro: t.quadro.minColor }
        Text {
            visible: t.quadro.ap !== ""
            anchors.bottom: parent.bottom; anchors.bottomMargin: t.px * 0.16
            text: t.quadro.ap; color: t.quadro.minColor
            font.family: t.quadro.fontOra.family; font.weight: t.quadro.fontOra.weight; font.pixelSize: Math.max(1, t.px * 0.26)
        }
    }
}
