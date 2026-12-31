import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Rete: velocità di download e upload in tempo reale (da /proc/net/dev, ogni secondo, senza programmi esterni),
// con il grafico dell'ultimo minuto; nome della connessione, segnale Wi-Fi e indirizzo del PC.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgnet #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    property var info: ({ nome: "", tipo: "nessuna", segnale: -1, iface: "", ip: "" })
    property real giu: 0            // byte al secondo
    property real su: 0
    property var storiaGiu: []
    property var storiaSu: []
    property var ultimo: null
    readonly property int punti: 60

    P5Support.DataSource {
        id: src; engine: "executable"; interval: 15000
        connectedSources: [root.hub + "rete"]
        onNewData: (s, d) => { try { root.info = JSON.parse(d["stdout"] || "{}") } catch (e) { } }
    }
    function leggi() {
        const x = new XMLHttpRequest()
        x.open("GET", "file:///proc/net/dev")
        x.onreadystatechange = function () {
            if (x.readyState !== XMLHttpRequest.DONE) return
            let rx = 0, tx = 0
            for (const l of (x.responseText || "").split("\n")) {
                const m = l.match(/^\s*([^:\s]+):\s*(\d+)(?:\s+\d+){7}\s+(\d+)/)
                // solo le interfacce vere (niente lo, ponti di container e VPN doppie)
                if (!m || m[1] === "lo" || /^(veth|docker|virbr|br-|tun|tap|p2p)/.test(m[1])) continue
                rx += Number(m[2]); tx += Number(m[3])
            }
            const t = Date.now()
            if (root.ultimo) {
                const dt = Math.max(0.2, (t - root.ultimo.t) / 1000)
                root.giu = Math.max(0, (rx - root.ultimo.rx) / dt)
                root.su = Math.max(0, (tx - root.ultimo.tx) / dt)
                root.storiaGiu = root.storiaGiu.concat([root.giu]).slice(-root.punti)
                root.storiaSu = root.storiaSu.concat([root.su]).slice(-root.punti)
            }
            root.ultimo = { t: t, rx: rx, tx: tx }
        }
        x.send()
    }
    Timer { interval: 1000; running: true; repeat: true; triggeredOnStart: true; onTriggered: root.leggi() }
    function velocita(b) {
        const bit = b * 8
        if (bit >= 1e9) return [(bit / 1e9).toFixed(1).replace(".", ","), "Gbit/s"]
        if (bit >= 1e6) return [(bit / 1e6).toFixed(bit >= 1e8 ? 0 : 1).replace(".", ","), "Mbit/s"]
        if (bit >= 1e3) return [Math.round(bit / 1e3).toString(), "kbit/s"]
        return ["0", "kbit/s"]
    }
    readonly property string icona: info.tipo === "cavo" ? "network-wired"
        : info.tipo === "wifi" ? (info.segnale >= 70 ? "network-wireless-signal-excellent" : info.segnale >= 45 ? "network-wireless-signal-good"
                                   : info.segnale >= 25 ? "network-wireless-signal-ok" : "network-wireless-signal-weak")
        : "network-offline"

    property var opt: ({})
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › Rete): offline, Wi-Fi debole
        Hint { card: card; chiave: "net" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 260; Layout.minimumHeight: 150
        Layout.preferredWidth: 384; Layout.preferredHeight: 192
        tint: acc.color
        readonly property bool big: height >= 300
        scale: Math.max(0.85, Math.min(1.4, Math.min(width / 384, height / (big ? 384 : 192))))
        readonly property real s: scale

        // grafico dell'ultimo minuto: download pieno, upload a linea
        Canvas {
            id: grafico
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            anchors.margins: 9; height: parent.height * (card.big ? 0.42 : 0.5)
            opacity: 0.9
            property var a: root.storiaGiu
            property var b: root.storiaSu
            onAChanged: requestPaint()
            onPaint: {
                const g = getContext("2d"); g.reset()
                const n = root.punti, w = width, h = height
                const mx = Math.max(125000, ...a, ...b) * 1.15       // almeno 1 Mbit/s di scala
                const xy = (arr, i) => [w - (arr.length - 1 - i) * w / (n - 1), h - h * arr[i] / mx]
                if (a.length > 1) {
                    g.beginPath(); g.moveTo(xy(a, 0)[0], h)
                    for (let i = 0; i < a.length; i++) g.lineTo(...xy(a, i))
                    g.lineTo(w, h); g.closePath()
                    const gr = g.createLinearGradient(0, 0, 0, h)
                    gr.addColorStop(0, Qt.alpha(acc.color, 0.45)); gr.addColorStop(1, Qt.alpha(acc.color, 0.0))
                    g.fillStyle = gr; g.fill()
                    g.beginPath(); for (let i = 0; i < a.length; i++) { const p = xy(a, i); i ? g.lineTo(...p) : g.moveTo(...p) }
                    g.strokeStyle = acc.color; g.lineWidth = 2; g.stroke()
                }
                if (b.length > 1) {
                    g.beginPath(); for (let i = 0; i < b.length; i++) { const p = xy(b, i); i ? g.lineTo(...p) : g.moveTo(...p) }
                    g.strokeStyle = Qt.rgba(1, 1, 1, 0.55); g.lineWidth = 1.5; g.setLineDash([4, 3]); g.stroke()
                }
            }
        }

        ColumnLayout {
            anchors.fill: parent; spacing: 10 * card.s
            RowLayout {
                Layout.fillWidth: true; spacing: 8 * card.s
                Glyph { name: root.icona; tint: acc.color; implicitWidth: 18 * card.s; implicitHeight: implicitWidth }
                Txt { Layout.fillWidth: true; size: 13 * card.s; alpha: 0.7; font.weight: Font.Medium
                      text: root.info.tipo === "nessuna" ? Lingua.t("Non connesso") : root.info.nome || Lingua.t("Rete") }
                Txt { visible: root.info.tipo === "wifi" && root.info.segnale >= 0; text: root.info.segnale + "%"; size: 12 * card.s; alpha: 0.6 }
                Txt { visible: root.info.tipo === "cavo"; text: Lingua.t("cavo"); size: 12 * card.s; alpha: 0.6 }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 18 * card.s
                Repeater {
                    model: [["↓", root.giu, Lingua.t("Download"), 1], ["↑", root.su, Lingua.t("Upload"), 0.6]]
                    ColumnLayout {
                        required property var modelData
                        spacing: 0
                        Row { spacing: 4 * card.s
                            Txt { text: modelData[0]; size: 20 * card.s; color: modelData[3] === 1 ? acc.color : Qt.rgba(1, 1, 1, 0.7); anchors.baseline: num.baseline }
                            Txt { id: num; text: root.velocita(modelData[1])[0]; size: (modelData[3] === 1 ? 34 : 24) * card.s; display: true; font.weight: Font.DemiBold }
                            Txt { text: root.velocita(modelData[1])[1]; size: 12 * card.s; alpha: 0.6; anchors.baseline: num.baseline } }
                        Txt { text: modelData[2]; size: 12 * card.s; alpha: 0.6 }
                    }
                }
                Item { Layout.fillWidth: true }
            }
            Txt { visible: card.big && root.info.ip !== ""; text: Lingua.t("Questo PC in casa: %1", root.info.ip); size: 12 * card.s; alpha: 0.6 }
            Item { Layout.fillHeight: true }
        }
        // clic: quale programma sta usando la rete
        Press { anchors.fill: parent; radius: 16 * card.s; pad: 0
                onClicked: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-tools/mt.py\" lento rete") }
    }
}
