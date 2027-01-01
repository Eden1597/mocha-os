import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Layouts
import QtQuick.Effects
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Giochi recenti: le copertine Steam, dal piu' recente. Un clic e il gioco parte.
// Piccolo: una fila di copertine. Grande: il gioco di ieri sera in evidenza e una griglia sotto.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mggames #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    property var games: []
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: if (games.length) { const s = root.hub + "giochi"; src.disconnectSource(s); src.connectSource(s) }

    P5Support.DataSource {
        id: src; engine: "executable"; interval: 300000
        connectedSources: [root.hub + "giochi"]
        onNewData: (s, d) => { try { root.games = JSON.parse(d["stdout"] || "[]") } catch (e) { } }
    }
    P5Support.DataSource { id: sh; engine: "executable"; onNewData: (s, d) => disconnectSource(s) }
    function play(g) { sh.connectSource("xdg-open steam://rungameid/" + g.appid) }
    function ago(ts) {
        if (!ts) return Lingua.t("mai giocato")
        const d = Math.floor((Date.now() / 1000 - ts) / 86400)
        return d <= 0 ? Lingua.t("giocato oggi") : d === 1 ? Lingua.t("giocato ieri") : d < 30 ? Lingua.t("giocato %1 giorni fa", d) : Lingua.t("giocato a %1", new Date(ts * 1000).toLocaleDateString(Qt.locale(Lingua.regione()), "MMMM"))
    }

    // copertina verticale (o il titolo su un fondo d'accento se Steam non l'ha scaricata)
    component Cover: Item {
        id: cv
        property var g
        property real s: 1
        property bool hero: false
        readonly property string src: (cv.hero ? (g.hero || g.cover) : (g.cover || g.hero)) || ""
        Rectangle {
            id: base; anchors.fill: parent; radius: 12 * cv.s; color: Qt.tint("#313244", Qt.alpha(acc.color, 0.25))
            visible: img.status !== Image.Ready
            Txt { anchors.fill: parent; anchors.margins: 8 * cv.s; text: cv.g.name || ""; wrapMode: Text.WordWrap; size: 12 * cv.s
                  font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; maximumLineCount: 4 }
        }
        Image {
            id: img; anchors.fill: parent; source: cv.src ? "file://" + cv.src : ""; fillMode: Image.PreserveAspectCrop
            asynchronous: true; sourceSize.width: cv.hero ? 900 : 300; visible: false
        }
        MultiEffect { anchors.fill: parent; source: img; visible: img.status === Image.Ready
                      maskEnabled: true; maskSource: mask; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0
                      shadowEnabled: false }
        Rectangle { id: mask; anchors.fill: parent; radius: 12 * cv.s; visible: false; layer.enabled: true; layer.smooth: true }
        Rectangle { anchors.fill: parent; radius: 12 * cv.s; color: "transparent"; border.width: pr.containsMouse ? 2 : 1
                    border.color: pr.containsMouse ? acc.color : Qt.rgba(1, 1, 1, 0.08) }
        scale: pr.pressed ? 0.96 : pr.containsMouse ? 1.03 : 1
        Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        // al passaggio: nome e ore giocate in basso
        Rectangle {
            visible: pr.containsMouse && !cv.hero
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: info.implicitHeight + 12 * cv.s
            radius: 12 * cv.s; color: "#e611111b"
            Column { id: info; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6 * cv.s
                Txt { width: parent.width; text: cv.g.name || ""; size: 12 * cv.s; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; maximumLineCount: 2 }
                Txt { width: parent.width; visible: !!cv.g.played; text: cv.g.played || ""; size: 12 * cv.s; alpha: 0.6 } }
        }
        Press { id: pr; anchors.fill: parent; radius: 12 * cv.s; pad: 0; onClicked: root.play(cv.g) }
    }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › games)
        Hint { card: card; chiave: "games" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 300; Layout.minimumHeight: 180
        Layout.preferredWidth: 400; Layout.preferredHeight: 200
        tint: acc.color
        readonly property bool big: height >= 300
        scale: big ? Math.max(1, Math.min(1.4, Math.min(width, height) / 440)) : Math.max(0.85, Math.min(1.2, height / 200))
        readonly property real s: scale
        readonly property var first: root.games.length ? root.games[0] : null

        ColumnLayout {
            anchors.fill: parent; spacing: 10 * card.s
            RowLayout {
                Layout.fillWidth: true; spacing: 8 * card.s
                Glyph { name: "input-gaming"; tint: acc.color; implicitWidth: 18 * card.s; implicitHeight: implicitWidth }
                Txt { text: Lingua.t("Giochi"); size: 13 * card.s; alpha: 0.7; font.weight: Font.Medium; Layout.fillWidth: true }
                Txt { text: "Steam"; size: 12 * card.s; color: acc.color
                      Press { anchors.fill: parent; anchors.margins: -6; radius: 8; onClicked: sh.connectSource("xdg-open steam://open/games") } }
            }
            // grande: l'ultimo gioco in evidenza, con l'immagine larga
            Item {
                visible: card.big && card.first !== null
                Layout.fillWidth: true; Layout.preferredHeight: card.big ? Math.min(width * 0.43, parent.height * 0.42) : 0
                Cover { id: heroC; anchors.fill: parent; g: card.first || ({}); s: card.s; hero: true }
                Rectangle {
                    anchors.fill: parent; radius: 12 * card.s
                    gradient: Gradient { GradientStop { position: 0.45; color: "transparent" } GradientStop { position: 1; color: "#ee11111b" } }
                }
                ColumnLayout {
                    anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 14 * card.s; spacing: 2
                    Txt { Layout.fillWidth: true; text: card.first ? card.first.name : ""; size: 19 * card.s; display: true; font.weight: Font.Bold }
                    RowLayout { spacing: 10 * card.s
                        Txt { text: card.first ? root.ago(card.first.last) + (card.first.played ? " · " + card.first.played : "") : ""; size: 12 * card.s; alpha: 0.7 }
                        Item { Layout.fillWidth: true }
                    }
                }
                Rectangle {
                    anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 14 * card.s
                    width: playT.implicitWidth + 30 * card.s; height: 34 * card.s; radius: height / 2; color: acc.color
                    Txt { id: playT; anchors.centerIn: parent; text: Lingua.t("▶  Gioca"); size: 13 * card.s; color: "#11111b"; font.weight: Font.Bold }
                    Press { anchors.fill: parent; radius: parent.radius; pad: 0; onClicked: root.play(card.first) }
                }
            }
            // copertine: una fila (piccolo) o una griglia (grande)
            GridView {
                id: grid
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true; interactive: card.big; boundsBehavior: Flickable.StopAtBounds
                flow: card.big ? GridView.FlowLeftToRight : GridView.FlowTopToBottom
                readonly property real coverH: card.big ? Math.max(130 * card.s, 150 * card.s) : height
                readonly property int cols: Math.max(1, Math.round(width / (coverH / 1.5 + 10 * card.s)))
                cellWidth: card.big ? width / cols : coverH / 1.5 + 10 * card.s
                cellHeight: card.big ? cellWidth * 1.5 : height
                model: card.big ? root.games.slice(1) : root.games
                delegate: Item {
                    required property var modelData
                    width: grid.cellWidth; height: grid.cellHeight
                    Cover { anchors.fill: parent; anchors.rightMargin: 10 * card.s; anchors.bottomMargin: card.big ? 10 * card.s : 0
                            g: modelData; s: card.s }
                }
            }
            Txt { visible: root.games.length === 0; Layout.fillWidth: true; Layout.fillHeight: true
                  horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; wrapMode: Text.WordWrap
                  text: Lingua.t("Nessun gioco Steam ancora: apri Steam e installane uno."); size: 12.5 * card.s; alpha: 0.6 }
        }
    }
}
