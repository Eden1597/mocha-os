import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Post-it a vetro: le note veloci (le stesse di Hover «nota …» e di Meta+Alt+N).
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgnotes #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string mt: "python3 \"$HOME/.local/share/mochaglass-tools/mt.py\" "
    property var notes: []

    P5Support.DataSource {
        id: reader
        engine: "executable"; interval: 4000
        connectedSources: ["cat \"$HOME/.local/share/mochaglass-notes/note.json\" 2>/dev/null"]
        onNewData: (s, d) => { try { root.notes = JSON.parse(d["stdout"] || "[]") } catch (e) { root.notes = [] } }
    }
    P5Support.DataSource {
        id: sh; engine: "executable"
        onNewData: (s, d) => { disconnectSource(s); reader.disconnectSource(reader.connectedSources[0]);
                               reader.connectSource("cat \"$HOME/.local/share/mochaglass-notes/note.json\" 2>/dev/null") }
    }
    function q(t) { return "'" + t.replace(/'/g, "'\\''") + "'" }
    function run(args) { sh.connectSource(root.mt + args) }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › notes)
        Hint { card: card; chiave: "notes" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 240; Layout.minimumHeight: 200
        Layout.preferredWidth: 320; Layout.preferredHeight: 360
        tint: acc.color
        ColumnLayout {
            anchors.fill: parent; spacing: 8
            RowLayout {
                Txt { text: Lingua.t("Note"); size: 13; alpha: 0.6; font.weight: Font.Medium; Layout.fillWidth: true }
                Txt { text: Lingua.t("Apri"); size: 12; color: acc.color
                      MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                  onClicked: root.run("note") } }
            }
            Rectangle {
                Layout.fillWidth: true; height: 34; radius: 17; color: Qt.rgba(1, 1, 1, 0.07)
                border.width: field.activeFocus ? 1 : 0; border.color: acc.color
                TextField {
                    id: field
                    anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12
                    placeholderText: Lingua.t("Nuova nota…"); color: "#cdd6f4"; placeholderTextColor: "#7f849c"
                    font.family: "Inter"; font.pixelSize: 13 * card.testo; background: null
                    onAccepted: { if (text.trim() !== "") { root.run("note aggiungi " + root.q(text)); text = "" } }
                }
            }
            ListView {
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 4
                model: root.notes
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width; spacing: 10
                    Rectangle {
                        width: 18; height: 18; radius: 9
                        color: modelData.done ? acc.color : "transparent"
                        border.width: 2; border.color: modelData.done ? acc.color : "#7f849c"
                        Txt { anchors.centerIn: parent; visible: modelData.done; text: "✓"; size: 12; color: "#11111b"; font.weight: Font.Bold }
                        MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                    onClicked: root.run("note spunta " + modelData.id) }
                    }
                    Txt { Layout.fillWidth: true; text: modelData.text; size: 13; wrapMode: Text.WordWrap
                          alpha: modelData.done ? 0.45 : 1; font.strikeout: modelData.done
                          topPadding: 4; bottomPadding: 4 }
                }
                Txt { anchors.centerIn: parent; width: parent.width; visible: root.notes.length === 0
                      horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 12; alpha: 0.6
                      text: Lingua.t("Scrivi qui sopra, oppure in Hover: «nota …»") }
            }
        }
    }
}
