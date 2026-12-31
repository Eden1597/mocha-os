import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import org.kde.kirigami as Kirigami
import "Lingua.js" as Lingua

// Anteprima dei widget del desktop: tre widget finti sullo sfondo vero, disegnati con le stesse
// regole di mochaglass-widgets/common/Card.qml (stile, trasparenza, angoli, ombra, eccezioni).
Item {
    id: root
    property var v: ({})
    property color acc: "#b4befe"
    implicitHeight: width * 0.78

    function styleOf(key) {
        const own = v["wid." + key + ".stile"]
        return own && own !== "tutti" ? own : (v["wid.stile"] || "vetro")
    }
    function surface(sty) {
        const see = (v["wid.trasparenza"] !== undefined ? v["wid.trasparenza"] : 13) / 100
        const k = sty === "colore" ? 0.45 : sty === "pieno" ? 0.084 : 0.14
        if (sty === "nudo") return "transparent"
        if (sty === "pieno") return Qt.tint(Qt.rgba(0.118, 0.118, 0.18, 1), Qt.alpha(acc, k))
        if (sty === "fumo") return Qt.tint(Qt.rgba(0.36, 0.37, 0.47, (1 - see) * 0.6), Qt.alpha(acc, k * 0.6))
        return Qt.tint(Qt.rgba(0.094, 0.094, 0.145, 1 - see), Qt.alpha(acc, k))
    }

    Rectangle {
        anchors.fill: parent; radius: 14; clip: true; color: "#11111b"
        Image { anchors.fill: parent; source: win.lockWall; fillMode: Image.PreserveAspectCrop; asynchronous: true
                sourceSize.width: 900 }

        GridLayout {
            anchors.fill: parent; anchors.margins: 18
            columns: 2; rowSpacing: 14; columnSpacing: 14

            // Meteo
            Card { key: "weather"; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: root.height * 0.36
                RowLayout { anchors.fill: parent; spacing: 10
                    Kirigami.Icon { source: "weather-few-clouds"; implicitWidth: 44; implicitHeight: 44 }
                    ColumnLayout { spacing: 0
                        Text { text: "8°"; color: "#cdd6f4"; font.pixelSize: 30; font.weight: Font.Bold }
                        Text { text: Lingua.t("Nuvoloso"); color: "#a6adc8"; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true } } } }
            // Musica
            Card { key: "music"; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: root.height * 0.36
                RowLayout { anchors.fill: parent; spacing: 10
                    Rectangle { implicitWidth: 52; implicitHeight: 52; radius: 12; color: Qt.alpha(root.acc, 0.6)
                        Kirigami.Icon { anchors.centerIn: parent; source: "media-playback-start"; width: 22; height: 22 } }
                    ColumnLayout { spacing: 2; Layout.fillWidth: true
                        Text { text: "Moonlit Harbor"; color: "#cdd6f4"; font.pixelSize: 14; font.weight: Font.Bold; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { text: "Paper Kites Trio"; color: "#a6adc8"; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                        Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; implicitHeight: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.15)
                            Rectangle { width: parent.width * 0.4; height: 4; radius: 2; color: root.acc } } } } }
            // Sistema
            Card { key: "system"; Layout.columnSpan: 2; Layout.fillWidth: true; Layout.fillHeight: true
                RowLayout { anchors.fill: parent; spacing: 14
                    Repeater { model: [[Lingua.t("Processore"), 0.12], [Lingua.t("Memoria"), 0.35], [Lingua.t("Disco"), 0.12], [Lingua.t("Temperatura"), 0.39]]
                        ColumnLayout { required property var modelData; Layout.fillWidth: true; spacing: 4
                            Text { text: Math.round(modelData[1] * 100) + (modelData[0] === Lingua.t("Temperatura") ? "°" : "%"); color: "#cdd6f4"; font.pixelSize: 20; font.weight: Font.Bold }
                            Rectangle { Layout.fillWidth: true; implicitHeight: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.15)
                                Rectangle { width: parent.width * modelData[1]; height: 4; radius: 2; color: root.acc } }
                            Text { text: modelData[0]; color: "#a6adc8"; font.pixelSize: 12 } } } } }
        }
    }

    component Card: Item {
        id: c
        property string key: ""
        default property alias content: inner.data
        readonly property string sty: root.styleOf(key)
        readonly property real rad: (root.v["wid.angoli"] !== undefined ? root.v["wid.angoli"] : 26) * 0.7
        Rectangle {
            id: shape; anchors.fill: parent; radius: c.rad; color: root.surface(c.sty)
            border.width: c.sty === "nudo" ? 0 : 1; border.color: Qt.rgba(1, 1, 1, c.sty === "fumo" ? 0.18 : 0.07)
            layer.enabled: root.v["wid.ombra"] !== false && c.sty !== "nudo"
            layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#99000000"; shadowBlur: 0.8; shadowVerticalOffset: 4; autoPaddingEnabled: true }
        }
        Item { id: inner; anchors.fill: parent; anchors.margins: 14 }
    }
}
