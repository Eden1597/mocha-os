import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Lingua.js" as Lingua

// Anteprima della sezione Generale: accento e palette applicati a una piccola finestra.
Item {
    id: pp
    readonly property var d: win.v
    function v(k, def) { const x = d[k]; return (x === undefined || x === null) ? def : x }
    readonly property color accent: win.accentNow
    implicitHeight: col.implicitHeight

    ColumnLayout {
        id: col
        width: parent.width
        spacing: 14
        RowLayout {
            spacing: 14
            Rectangle {
                width: 64; height: 64; radius: 32; color: pp.accent
                border.width: 3; border.color: Qt.rgba(1, 1, 1, 0.25)
            }
            ColumnLayout {
                spacing: 2
                Text { text: Lingua.t("Accento"); color: "#cdd6f4"; font.weight: Font.DemiBold; font.pixelSize: 15 }
                Text { text: String(pp.accent).toUpperCase(); color: "#a6adc8"; font.family: "monospace"; font.pixelSize: 12 }
                Text {
                    text: ({ auto: Lingua.t("Calcolato dallo sfondo"), tuned: Lingua.t("Dallo sfondo, corretto a mano"), fixed: Lingua.t("Colore fisso") })[pp.v("accent.mode", "auto")]
                    color: "#a6adc8"; font.pixelSize: 12
                }
            }
        }
        // finestra d'esempio con i colori della palette
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 260
            radius: 12
            color: pp.v("palette.window", "#181825")
            border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
            clip: true
            Rectangle {
                id: hdr
                width: parent.width; height: 38; color: pp.v("palette.header", "#181825")
                Text { anchors.centerIn: parent; text: Lingua.t("Finestra d'esempio"); color: pp.v("palette.text", "#cdd6f4"); font.pixelSize: 13; font.weight: Font.DemiBold }
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: pp.v("palette.crust", "#11111b") }
            }
            Rectangle {
                x: 14; y: hdr.height + 14; width: parent.width - 28; height: parent.height - hdr.height - 28
                radius: 8; color: pp.v("palette.base", "#1e1e2e")
                Column {
                    x: 12; y: 12; spacing: 8
                    Text { text: Lingua.t("Testo normale"); color: pp.v("palette.text", "#cdd6f4"); font.pixelSize: 13 }
                    Text { text: Lingua.t("Testo secondario"); color: pp.v("palette.subtext", "#a6adc8"); font.pixelSize: 12 }
                    Text { text: Lingua.t("Un collegamento"); color: pp.v("palette.link", "#b4befe"); font.pixelSize: 12; font.underline: true }
                    Row {
                        spacing: 8
                        Repeater {
                            model: [[Lingua.t("Errore"), "palette.negative", "#f38ba8"], [Lingua.t("Fatto"), "palette.positive", "#a6e3a1"], [Lingua.t("Attenzione"), "palette.neutral", "#f9e2af"]]
                            Rectangle {
                                required property var modelData
                                width: lab.implicitWidth + 18; height: 24; radius: 12
                                color: Qt.alpha(pp.v(modelData[1], modelData[2]), 0.2)
                                Text { id: lab; anchors.centerIn: parent; text: modelData[0]; color: pp.v(modelData[1], modelData[2]); font.pixelSize: 12 }
                            }
                        }
                    }
                    Flow {
                        width: parent.width; spacing: 8
                        Rectangle { width: 90; height: 30; radius: 8; color: pp.v("palette.button", "#313244")
                                    Text { anchors.centerIn: parent; text: Lingua.t("Pulsante"); color: pp.v("palette.text", "#cdd6f4"); font.pixelSize: 12 } }
                        Rectangle { width: 90; height: 30; radius: 8; color: pp.accent
                                    Text { anchors.centerIn: parent; text: Lingua.t("Selezione"); color: "#11111b"; font.pixelSize: 12; font.weight: Font.DemiBold } }
                        Rectangle { width: 110; height: 30; radius: 8; color: pp.v("palette.tooltip", "#1e1e2e"); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
                                    Text { anchors.centerIn: parent; text: Lingua.t("Suggerimento"); color: pp.v("palette.text", "#cdd6f4"); font.pixelSize: 12 } }
                    }
                }
            }
        }
        Text {
            Layout.fillWidth: true; wrapMode: Text.WordWrap; color: "#a6adc8"; font.pixelSize: 12
            text: Lingua.t("Cartelle, cursore e app (Konsole, Firefox) prendono l'accento quando premi Applica.")
        }
    }
}
