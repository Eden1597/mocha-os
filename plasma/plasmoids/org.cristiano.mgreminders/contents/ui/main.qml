import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Promemoria da fare: gli stessi di «ricordami …» (Hover e Meta+Alt+R), con la spunta.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgreminders #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    readonly property string mt: "python3 \"$HOME/.local/share/mochaglass-tools/mt.py\" "
    property var items: []
    property var gone: ({})                  // spuntati adesso: spariscono con un'animazione

    P5Support.DataSource {
        id: src; engine: "executable"; interval: 30000
        connectedSources: [root.hub + "promemoria"]
        onNewData: (s, d) => { try { root.items = JSON.parse(d["stdout"] || "[]") } catch (e) { } }
    }
    P5Support.DataSource {
        id: sh; engine: "executable"
        onNewData: (s, d) => { disconnectSource(s); root.reload() }
    }
    function reload() { src.disconnectSource(src.connectedSources[0]); src.connectSource(root.hub + "promemoria # " + Date.now()) }
    function q(t) { return "'" + t.replace(/'/g, "'\\''") + "'" }
    function run(args) { sh.connectSource(root.mt + args) }

    function when(at) {
        const d = new Date(at * 1000), now = new Date()
        const day = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000)
        const hh = Qt.formatTime(d, "HH:mm")
        if (day < 0) return Lingua.t("ieri %1", hh)
        if (day === 0) return d < now ? Lingua.t("in ritardo · %1", hh) : Lingua.t("oggi %1", hh)
        if (day === 1) return Lingua.t("domani %1", hh)
        if (day < 7) return d.toLocaleDateString(Qt.locale(Lingua.regione()), "dddd") + " " + hh
        return d.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMM")) + " " + hh
    }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › reminders)
        Hint { card: card; chiave: "reminders" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 240; Layout.minimumHeight: 180
        Layout.preferredWidth: 340; Layout.preferredHeight: 340
        tint: acc.color
        scale: Math.max(0.9, Math.min(1.3, Math.min(width, height) / 340))
        readonly property real s: scale
        readonly property var shown: root.items.filter(i => !root.gone[i.id])

        ColumnLayout {
            anchors.fill: parent; spacing: 10 * card.s
            RowLayout {
                Layout.fillWidth: true; spacing: 8 * card.s
                Glyph { name: "view-task"; tint: acc.color; implicitWidth: 18 * card.s; implicitHeight: implicitWidth }
                Txt { text: Lingua.t("Promemoria"); size: 13 * card.s; alpha: 0.7; font.weight: Font.Medium; Layout.fillWidth: true }
                Txt { visible: card.shown.length > 0; text: card.shown.length; size: 13 * card.s; color: acc.color; font.weight: Font.DemiBold }
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 36 * card.s; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.07)
                border.width: field.activeFocus ? 1 : 0; border.color: acc.color
                TextField {
                    id: field
                    anchors.fill: parent; anchors.leftMargin: 14 * card.s; anchors.rightMargin: 14 * card.s
                    placeholderText: Lingua.t("Ricordami… domani alle 9 chiama il medico")
                    color: "#cdd6f4"; placeholderTextColor: "#7f849c"
                    font.family: "Inter"; font.pixelSize: 13 * card.s * card.testo; background: null
                    onAccepted: { if (text.trim() !== "") { root.run("ricordami " + root.q(text)); text = "" } }
                }
            }
            ListView {
                id: list
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; spacing: 2 * card.s; boundsBehavior: Flickable.StopAtBounds
                model: card.shown
                remove: Transition { NumberAnimation { property: "opacity"; to: 0; duration: 180 * Kirigami.Units.longDuration / 250 } }
                delegate: Item {
                    id: row
                    required property var modelData
                    width: ListView.view.width; height: Math.max(44 * card.s, col.implicitHeight + 12 * card.s)
                    HoverHandler { id: sopra }
                    RowLayout {
                        anchors.fill: parent; spacing: 12 * card.s
                        Rectangle {
                            id: tick
                            property bool done: false
                            width: 22 * card.s; height: width; radius: width / 2
                            color: done ? acc.color : "transparent"
                            border.width: 2; border.color: done ? acc.color : (row.modelData.late ? "#f38ba8" : "#7f849c")
                            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                            Txt { anchors.centerIn: parent; visible: tick.done; text: "✓"; size: 13 * card.s; color: "#11111b"; font.weight: Font.Bold }
                            Press {
                                anchors.fill: parent; anchors.margins: -6; radius: width / 2
                                onClicked: {
                                    tick.done = true
                                    root.run("promemoria fatto " + row.modelData.id)
                                    hide.start()
                                }
                            }
                            Timer { id: hide; interval: 450; onTriggered: { const g = Object.assign({}, root.gone); g[row.modelData.id] = true; root.gone = g } }
                        }
                        ColumnLayout {
                            id: col; Layout.fillWidth: true; spacing: 1
                            Txt { Layout.fillWidth: true; text: row.modelData.text; size: 13.5 * card.s; wrapMode: Text.WordWrap; maximumLineCount: 2
                                  font.strikeout: tick.done; alpha: tick.done ? 0.45 : 1 }
                            Txt { Layout.fillWidth: true; text: root.when(row.modelData.at) + (row.modelData.ogni && row.modelData.ogni.detto ? " · " + row.modelData.ogni.detto : ""); size: 12 * card.s
                                  color: row.modelData.late ? "#f38ba8" : Qt.rgba(1, 1, 1, 0.72) }
                        }
                        Txt {
                            id: ferma
                            property double chiesto: 0          // come nelle Note: non basta un clic solo
                            visible: !!row.modelData.ogni && (sopra.hovered || chiesto > 0); Layout.rightMargin: 14 * card.s
                            text: chiesto ? Lingua.t("Sicuro?") : Lingua.t("Non ripetere"); size: 12 * card.s; color: chiesto ? "#f38ba8" : acc.color; font.weight: Font.DemiBold
                            Timer { id: ripensa; interval: 3000; onTriggered: ferma.chiesto = 0 }
                            Press { anchors.fill: parent; anchors.margins: -8; radius: height / 2
                                    onClicked: { if (!ferma.chiesto) { ferma.chiesto = Date.now(); ripensa.restart() }
                                                 else if (Date.now() - ferma.chiesto > 450) root.run("promemoria ferma " + row.modelData.id) } }
                        }
                    }
                }
                ColumnLayout {
                    anchors.centerIn: parent; width: parent.width; spacing: 6 * card.s
                    visible: card.shown.length === 0
                    Glyph { Layout.alignment: Qt.AlignHCenter; name: "checkmark"; tint: acc.color
                            implicitWidth: 30 * card.s; implicitHeight: implicitWidth; opacity: 0.8 }
                    Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: Lingua.t("Niente da ricordare"); size: 14 * card.s; font.weight: Font.DemiBold }
                    Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 12 * card.s; alpha: 0.6
                          text: Lingua.t("Scrivi qui sopra, oppure in Hover") }
                }
            }
        }
    }
}
