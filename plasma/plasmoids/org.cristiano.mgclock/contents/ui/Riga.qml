import QtQuick

// Ora e data in una sola capsula di vetro, bassa: per chi vuole l'orologio piccolo.
Item {
    id: t
    required property var quadro
    readonly property int px: quadro.px
    implicitWidth: fondo.width
    implicitHeight: fondo.height
    Rectangle {
        id: fondo
        x: t.quadro.al === "right" ? t.width - width : t.quadro.al === "center" ? (t.width - width) / 2 : 0
        width: riga.width + t.px * 1.1; height: t.px * 1.6; radius: height / 2
        color: t.quadro.vetro; border.width: 1; border.color: t.quadro.bordo
        Row {
            id: riga
            anchors.centerIn: parent
            spacing: t.px * 0.4
            Classico { quadro: t.quadro; testo: t.quadro.hh + ":" + t.quadro.mm + coda; horizontalAlignment: Text.AlignLeft; lineHeight: 1 }
            Text {
                visible: t.quadro.conData
                anchors.verticalCenter: parent.verticalCenter
                text: t.quadro.giorno; color: t.quadro.dateColor
                font.family: t.quadro.o("date.font", "Inter"); font.weight: Font.Medium
                font.pixelSize: Math.max(1, Math.round(t.px * 0.42 * t.quadro.dataRel))
            }
        }
    }
}
