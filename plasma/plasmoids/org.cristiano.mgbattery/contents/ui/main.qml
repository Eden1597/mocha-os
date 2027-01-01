import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Batterie: mouse, cuffie, controller (UPower, anche Bluetooth) e telefono (KDE Connect).
// Piccolo e largo: anelli affiancati. Alto: righe con barra.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgbattery #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    property var devices: []
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: if (devices.length) { const s = root.hub + "batterie"; src.disconnectSource(s); src.connectSource(s) }

    P5Support.DataSource {
        id: src; engine: "executable"; interval: 60000
        connectedSources: [root.hub + "batterie"]
        onNewData: (s, d) => { try { root.devices = JSON.parse(d["stdout"] || "[]") } catch (e) { } }
    }
    function tone(p) { return p <= 15 ? "#f38ba8" : p <= 30 ? "#fab387" : acc.color }

    component Ring: Canvas {
        property real value: 0
        property color c: acc.color
        property real s: 1
        onValueChanged: requestPaint(); onCChanged: requestPaint()
        onPaint: {
            const g = getContext("2d"), r = width / 2 - 4 * s
            g.reset(); g.lineWidth = 5 * s; g.lineCap = "round"
            g.strokeStyle = Qt.rgba(1, 1, 1, 0.1); g.beginPath(); g.arc(width / 2, height / 2, r, 0, Math.PI * 2); g.stroke()
            g.strokeStyle = c; g.beginPath(); g.arc(width / 2, height / 2, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * value / 100); g.stroke()
        }
    }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › battery)
        Hint { card: card; chiave: "battery" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 220; Layout.minimumHeight: 150
        Layout.preferredWidth: 384; Layout.preferredHeight: 192
        tint: acc.color
        readonly property bool rows: height > width * 0.8
        scale: Math.max(0.85, Math.min(1.3, Math.min(width / 380, height / (rows ? 340 : 190))))
        readonly property real s: scale

        ColumnLayout {
            anchors.fill: parent; spacing: 12 * card.s
            RowLayout {
                Layout.fillWidth: true; spacing: 8 * card.s
                Glyph { name: "battery-good"; tint: acc.color; implicitWidth: 18 * card.s; implicitHeight: implicitWidth }
                Txt { text: Lingua.t("Batterie"); size: 13 * card.s; alpha: 0.7; font.weight: Font.Medium; Layout.fillWidth: true }
            }
            // anelli
            RowLayout {
                visible: !card.rows && root.devices.length > 0
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 8 * card.s
                Repeater {
                    model: root.devices.slice(0, Math.max(1, Math.floor(card.width / (92 * card.s))))
                    ColumnLayout {
                        required property var modelData
                        Layout.fillWidth: true; spacing: 6 * card.s
                        Item {
                            Layout.alignment: Qt.AlignHCenter; implicitWidth: 64 * card.s; implicitHeight: implicitWidth
                            Ring { anchors.fill: parent; value: modelData.pct; c: root.tone(modelData.pct); s: card.s }
                            Glyph { anchors.centerIn: parent; name: modelData.icon; tint: "white"; width: 24 * card.s; height: width }
                            Rectangle { visible: modelData.charging; anchors.right: parent.right; anchors.top: parent.top
                                        width: 18 * card.s; height: width; radius: width / 2; color: "#a6e3a1"
                                        Txt { anchors.centerIn: parent; text: "⚡"; size: 12 * card.s; color: "#11111b" } }
                        }
                        Txt { Layout.alignment: Qt.AlignHCenter; text: modelData.pct + "%"; size: 15 * card.s; font.weight: Font.DemiBold }
                        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: modelData.name; size: 12 * card.s; alpha: 0.6 }
                    }
                }
            }
            // righe
            ColumnLayout {
                visible: card.rows && root.devices.length > 0
                Layout.fillWidth: true; spacing: 12 * card.s
                Repeater {
                    model: root.devices
                    RowLayout {
                        required property var modelData
                        Layout.fillWidth: true; spacing: 12 * card.s
                        Rectangle { implicitWidth: 38 * card.s; implicitHeight: implicitWidth; radius: 12 * card.s; color: Qt.alpha(root.tone(modelData.pct), 0.18)
                            Glyph { anchors.centerIn: parent; name: modelData.icon; tint: "white"; width: 20 * card.s; height: width } }
                        ColumnLayout { Layout.fillWidth: true; spacing: 5 * card.s
                            RowLayout { Layout.fillWidth: true
                                Txt { Layout.fillWidth: true; text: modelData.name; size: 13 * card.s; font.weight: Font.DemiBold }
                                Txt { text: (modelData.charging ? "⚡ " : "") + modelData.pct + "%"; size: 13 * card.s; color: root.tone(modelData.pct); font.weight: Font.DemiBold } }
                            Rectangle { Layout.fillWidth: true; implicitHeight: 6 * card.s; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.1)
                                Rectangle { width: parent.width * modelData.pct / 100; height: parent.height; radius: height / 2; color: root.tone(modelData.pct) } }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
            }
            ColumnLayout {
                visible: root.devices.length === 0
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 4 * card.s
                Item { Layout.fillHeight: true }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: Lingua.t("Nessun dispositivo a batteria"); size: 13.5 * card.s; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 12 * card.s; alpha: 0.6
                      text: Lingua.t("Collega cuffie o mouse Bluetooth, o il telefono dall'app «Telefono».") }
                Item { Layout.fillHeight: true }
            }
        }
    }
}
