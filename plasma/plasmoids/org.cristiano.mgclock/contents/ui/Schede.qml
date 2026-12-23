import QtQuick

// Ogni cifra sulla sua scheda di vetro.
Item {
    id: t
    required property var quadro
    readonly property int px: quadro.px
    implicitWidth: riga.width
    implicitHeight: riga.height
    Row {
        id: riga
        x: t.quadro.al === "right" ? t.width - width : t.quadro.al === "center" ? (t.width - width) / 2 : 0
        spacing: t.px * 0.07
        Repeater {
            // due punti tra i gruppi; con le 12 ore l'ora può avere una cifra sola
            model: (t.quadro.hh.length === 1 ? ["h0"] : ["h0", "h1"]).concat([":", "m0", "m1"], t.quadro.secondi ? [":", "s0", "s1"] : [], t.quadro.ap ? ["ap"] : [])
            Item {
                id: posto
                required property string modelData
                readonly property bool punti: modelData === ":"
                readonly property bool sigla: modelData === "ap"
                readonly property string gruppo: modelData[0]
                width: punti ? t.px * 0.13 : sigla ? siglaT.implicitWidth : t.px * 0.8
                height: t.px * 1.14
                Rectangle {
                    visible: !posto.punti && !posto.sigla
                    anchors.fill: parent; radius: t.px * 0.2
                    color: t.quadro.vetro; border.width: 1; border.color: t.quadro.bordo
                }
                Cambio {
                    visible: !posto.punti && !posto.sigla
                    anchors.centerIn: parent
                    testo: posto.punti || posto.sigla ? "" : (posto.gruppo === "h" ? t.quadro.hh : posto.gruppo === "m" ? t.quadro.mm : t.quadro.ss)[Number(posto.modelData[1])] || ""
                    colore: posto.gruppo === "h" ? t.quadro.hourColor : t.quadro.minColor
                    font: Qt.font({ family: t.quadro.fontOra.family, weight: t.quadro.fontOra.weight, pixelSize: Math.max(1, t.px), features: { "tnum": 1 } })
                    ritmo: posto.gruppo === "s" ? 0 : t.quadro.passo
                    passo: t.px * 0.2
                }
                Column {
                    visible: posto.punti
                    anchors.centerIn: parent; spacing: t.px * 0.16
                    Repeater { model: 2; Rectangle { width: t.px * 0.11; height: width; radius: width / 2; color: t.quadro.hourColor } }
                }
                Text {
                    id: siglaT
                    visible: posto.sigla
                    anchors.bottom: parent.bottom
                    text: t.quadro.ap; color: t.quadro.minColor
                    font.family: t.quadro.fontOra.family; font.weight: t.quadro.fontOra.weight; font.pixelSize: Math.max(1, t.px * 0.26)
                }
            }
        }
    }
}
