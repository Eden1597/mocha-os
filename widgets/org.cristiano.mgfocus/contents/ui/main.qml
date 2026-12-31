import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Concentrazione: timer delle sessioni. Il via accende la modalita' Concentrazione
// (notifiche in silenzio), alla fine arriva un avviso e la modalita' si spegne da sola.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgfocus #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    property var st: ({ running: false, left: 0, len: 25, today: 0, sessions: 0 })
    property real endAt: 0                 // ms: il conto alla rovescia gira qui, il file lo corregge
    property int secs: 0
    property int choice: 25

    P5Support.DataSource {
        id: src; engine: "executable"; interval: 15000
        connectedSources: [root.hub + "concentrazione"]
        onNewData: (s, d) => root.take(d["stdout"])
    }
    P5Support.DataSource { id: sh; engine: "executable"; onNewData: (s, d) => { disconnectSource(s); root.take(d["stdout"]) } }
    function take(out) {
        try { st = JSON.parse(out || "{}") } catch (e) { return }
        endAt = st.running ? Date.now() + st.left * 1000 : 0
        if (!st.running) choice = st.len || choice
        tick()
    }
    function tick() { secs = endAt ? Math.max(0, Math.round((endAt - Date.now()) / 1000)) : 0 }
    Timer { interval: 1000; repeat: true; running: root.endAt > 0; onTriggered: { root.tick(); if (root.secs === 0) root.endAt = 0 } }
    function start() { sh.connectSource(root.hub + "concentrazione via " + choice) }
    function stop() { sh.connectSource(root.hub + "concentrazione stop") }
    function mmss(t) { const m = Math.floor(t / 60), s = t % 60; return m + ":" + (s < 10 ? "0" : "") + s }
    readonly property bool going: endAt > 0 && secs > 0

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    onOptChanged: if (!st.running && opt.minuti) choice = opt.minuti
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › focus)
        Hint { card: card; chiave: "focus"
               gestisci: (tipo, arg) => { if (tipo !== "focus") return false; root.choice = parseInt(arg) || root.choice; root.start(); return true } }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 220; Layout.minimumHeight: 180
        Layout.preferredWidth: 384; Layout.preferredHeight: 192
        tint: acc.color
        readonly property bool tall: height > width * 0.8
        scale: Math.max(0.85, Math.min(1.4, Math.min(width / 380, height / (tall ? 380 : 190))))
        readonly property real s: scale

        component Pill: Rectangle {
            property string label
            property bool on: false
            signal hit()
            implicitWidth: lt.implicitWidth + 22 * card.s; implicitHeight: 30 * card.s; radius: height / 2
            color: on ? acc.color : Qt.rgba(1, 1, 1, 0.08)
            Txt { id: lt; anchors.centerIn: parent; text: parent.label; size: 12.5 * card.s; color: parent.on ? "#11111b" : "white"; font.weight: Font.DemiBold }
            Press { anchors.fill: parent; radius: parent.radius; pad: 0; onClicked: parent.hit() }
        }
        component Dial: Item {
            id: dial
            implicitWidth: 120 * card.s; implicitHeight: implicitWidth
            Canvas {
                id: cv; anchors.fill: parent
                property real f: root.going ? root.secs / (root.st.len * 60) : 1
                onFChanged: requestPaint()
                Connections { target: acc; function onColorChanged() { cv.requestPaint() } }
                onPaint: {
                    const g = getContext("2d"), r = width / 2 - 6 * card.s
                    g.reset(); g.lineWidth = 8 * card.s; g.lineCap = "round"
                    g.strokeStyle = Qt.rgba(1, 1, 1, 0.1); g.beginPath(); g.arc(width / 2, height / 2, r, 0, Math.PI * 2); g.stroke()
                    g.strokeStyle = acc.color; g.beginPath(); g.arc(width / 2, height / 2, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * f); g.stroke()
                }
            }
            ColumnLayout {
                anchors.centerIn: parent; spacing: 0
                Txt { Layout.alignment: Qt.AlignHCenter; text: root.going ? root.mmss(root.secs) : root.choice + ":00"
                      size: dial.width * 0.22; display: true; font.weight: Font.Bold; font.features: { "tnum": 1 } }
                Txt { Layout.alignment: Qt.AlignHCenter; text: root.going ? Lingua.t("rimasti") : Lingua.t("minuti"); size: 12 * card.s; alpha: 0.6
                      visible: parent.parent.width >= 80 }       // nell'anello piccolo resta solo il tempo
            }
        }
        component Controls: ColumnLayout {
            id: ctl
            property bool center: false
            readonly property int al: center ? Qt.AlignHCenter : Qt.AlignLeft
            spacing: 10 * card.s
            Txt { Layout.alignment: ctl.al; text: root.going ? Lingua.t("Sei concentrato") : card.tall ? Lingua.t("Pronto a concentrarti?") : Lingua.t("Per quanto tempo?"); size: 16 * card.s; font.weight: Font.DemiBold }
            Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12 * card.s; alpha: 0.6
                  visible: card.tall || root.going && card.testo < 1.2          // basso: solo se ci sta
                  horizontalAlignment: ctl.center ? Text.AlignHCenter : Text.AlignLeft
                  text: root.going ? Lingua.t("Notifiche in silenzio fino alla fine.") : Lingua.t("Le notifiche si zittiscono per tutta la sessione.") }
            RowLayout {
                Layout.alignment: ctl.al; visible: !root.going; spacing: 6 * card.s
                Repeater { model: [25, 50, 90]
                    Pill { required property int modelData; label: card.tall ? Lingua.t("%1 min", modelData) : modelData; on: root.choice === modelData; onHit: root.choice = modelData } }
            }
            Rectangle {
                Layout.alignment: ctl.al; implicitWidth: bt.implicitWidth + 36 * card.s; implicitHeight: 36 * card.s; radius: height / 2
                color: root.going ? Qt.rgba(1, 1, 1, 0.1) : acc.color
                Txt { id: bt; anchors.centerIn: parent; text: root.going ? Lingua.t("Interrompi") : Lingua.t("▶  Inizia"); size: 13.5 * card.s
                      color: root.going ? "white" : "#11111b"; font.weight: Font.Bold }
                Press { anchors.fill: parent; radius: parent.radius; pad: 0; onClicked: root.going ? root.stop() : root.start() }
            }
        }

        ColumnLayout {
            anchors.fill: parent; spacing: 10 * card.s
            RowLayout {
                Layout.fillWidth: true; spacing: 8 * card.s
                Glyph { name: "chronometer"; tint: acc.color; implicitWidth: 18 * card.s; implicitHeight: implicitWidth }
                Txt { text: Lingua.t("Concentrazione"); size: 13 * card.s; alpha: 0.7; font.weight: Font.Medium; Layout.fillWidth: true }
                Txt { text: root.st.today ? Lingua.t("Oggi %1 min", root.st.today) : ""; size: 12 * card.s; color: acc.color }
            }
            // largo: quadrante a sinistra, comandi a destra
            RowLayout {
                visible: !card.tall; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 18 * card.s
                Dial { Layout.preferredWidth: Math.min(card.height - 80 * card.s, 130 * card.s); Layout.preferredHeight: Layout.preferredWidth }
                Controls { Layout.fillWidth: true }
            }
            // alto: quadrante grande in mezzo, comandi sotto, il conto della giornata
            ColumnLayout {
                visible: card.tall; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10 * card.s
                Dial { Layout.alignment: Qt.AlignHCenter
                       Layout.preferredWidth: Math.min(card.width * 0.5, card.height * 0.3); Layout.preferredHeight: Layout.preferredWidth }
                Controls { Layout.fillWidth: true; center: true }
                Item { Layout.fillHeight: true }
                Txt { Layout.alignment: Qt.AlignHCenter; size: 12 * card.s; alpha: 0.6; visible: !!root.st.sessions
                      text: root.st.sessions ? root.st.sessions + (root.st.sessions === 1 ? Lingua.t(" sessione completa oggi") : Lingua.t(" sessioni complete oggi")) : "" }
            }
        }
    }
}
