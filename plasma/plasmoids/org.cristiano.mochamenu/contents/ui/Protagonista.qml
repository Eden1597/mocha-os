import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3

// Mocha OS: il riquadro pieno d'accento delle finestre piccole. Uno solo per vista: la cosa che serve adesso, con i suoi pulsanti.
// azioni: [{ nome, fai: () => … }]: la prima è la principale. Dentro si può mettere altro (per esempio un cursore).
// Copia condivisa da Mocha Studio (fx/Protagonista.qml): non modificare le copie nei widget.
Rectangle {
    id: p
    property color accent: Kirigami.Theme.highlightColor
    readonly property color scuro: "#11111b"
    property string sopra: ""
    property string titolo
    property string sotto: ""
    property var icona: ""
    property int righe: 1
    property var azioni: []
    default property alias dentro: extra.data
    signal premuto()
    property bool cliccabile: false
    Layout.fillWidth: true
    implicitHeight: col.implicitHeight + 32
    radius: 20; color: accent
    Behavior on color { ColorAnimation { duration: 240 * Kirigami.Units.longDuration / 250 } }
    MouseArea { anchors.fill: parent; enabled: p.cliccabile; onClicked: p.premuto() }
    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
        spacing: 3
        RowLayout {
            Layout.fillWidth: true; spacing: 12
            Kirigami.Icon { visible: !!p.icona; source: p.icona; implicitWidth: 40; implicitHeight: 40 }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 2
                PC3.Label { Layout.fillWidth: true; visible: text !== ""; text: p.sopra; textFormat: Text.PlainText; elide: Text.ElideRight; color: Qt.alpha(p.scuro, 0.82); font.pixelSize: 12 }
                PC3.Label { Layout.fillWidth: true; text: p.titolo; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.Wrap; maximumLineCount: p.righe
                            color: p.scuro; font.pixelSize: 22; font.weight: Font.Bold; font.features: { "tnum": 1 } }
                PC3.Label { Layout.fillWidth: true; visible: text !== ""; text: p.sotto; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.Wrap; maximumLineCount: 2
                            color: Qt.alpha(p.scuro, 0.86); font.pixelSize: 13 }
            }
        }
        ColumnLayout { id: extra; Layout.fillWidth: true; visible: children.length > 0; spacing: 8 }
        Flow {
            Layout.fillWidth: true; Layout.topMargin: 8; spacing: 8; visible: p.azioni.length > 0
            Repeater {
                model: p.azioni
                Rectangle {
                    id: b
                    required property var modelData
                    required property int index
                    width: t.implicitWidth + 28; height: 34; radius: 17
                    color: index === 0 ? p.scuro : Qt.alpha(p.scuro, bm.containsMouse ? 0.24 : 0.14)
                    opacity: bm.pressed ? 0.8 : 1
                    Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                    PC3.Label { id: t; anchors.centerIn: parent; text: b.modelData.nome; color: b.index === 0 ? p.accent : p.scuro; font.pixelSize: 13; font.weight: Font.DemiBold }
                    MouseArea { id: bm; anchors.fill: parent; hoverEnabled: true; onClicked: b.modelData.fai() }
                    Premi { nome: b.modelData.nome; tinta: p.scuro; onPremuto: b.modelData.fai() }
                }
            }
        }
    }
}
