import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Tempo d'uso — anello con le app piu' usate oggi e il totale al centro, elenco a destra.
// Ingrandito (oltre 300 px di altezza): anello piu' grande, la giornata ora per ora e tutte le app con la loro barra.
// I dati li scrive il servizio mochaglass-auto in ~/.local/state/mochaglass-screentime/.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgscreentime #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }

    property var apps: []          // [{name, icon, secs}] in ordine decrescente
    property int total: 0
    property var hours: []         // 24 valori: secondi d'uso in ciascuna ora di oggi
    property int firstUse: -1      // ora del primo utilizzo (per il riepilogo)
    readonly property var shades: [1.0, 0.72, 0.5, 0.34]

    P5Support.DataSource {
        engine: "executable"; interval: 60000
        connectedSources: ["cat \"$HOME/.local/state/mochaglass-screentime/$(date +%F).json\" 2>/dev/null"]
        onNewData: (s, d) => {
            let j = {}
            try { j = JSON.parse(d["stdout"] || "{}") } catch (e) { j = {} }
            const list = Object.values(j.apps || {}).filter(a => a.secs >= 60).sort((a, b) => b.secs - a.secs)
            root.total = list.reduce((t, a) => t + a.secs, 0)
            root.apps = list
            root.hours = root.perHour(j.timeline || [])
        }
    }
    // timeline = [[app, inizio, fine], ...] in secondi epoch: si spalma ogni tratto sulle ore che attraversa
    function perHour(tl) {
        const h = new Array(24).fill(0)
        let first = -1
        for (const t of tl) {
            let a = t[1], b = t[2]
            while (a < b) {
                const d = new Date(a * 1000)
                const next = new Date(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours() + 1).getTime() / 1000
                const end = Math.min(b, next)
                h[d.getHours()] += end - a
                if (first < 0 || d.getHours() < first) first = d.getHours()
                a = end
            }
        }
        firstUse = first
        return h
    }
    P5Support.DataSource { id: sh; engine: "executable"; onNewData: (s, d) => disconnectSource(s) }
    function fmt(s) {
        const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60)
        return h > 0 ? (m < 10 ? Lingua.t("%1 h 0%2 min", h, m) : Lingua.t("%1 h %2 min", h, m)) : Lingua.t("%1 min", m)
    }
    function shade(i) { return i < 4 ? Qt.alpha(acc.color, root.shades[i]) : Qt.rgba(1, 1, 1, 0.18) }

    // anello: le 4 app principali con l'accento a intensita' calante, il resto in grigio
    component Ring: Item {
        id: rg
        property real s: 1
        property real thick: 12
        Connections { target: root; function onAppsChanged() { cv.requestPaint() } }
        Canvas {
            id: cv
            anchors.fill: parent
            property color base: acc.color
            onBaseChanged: requestPaint(); onWidthChanged: requestPaint()
            onPaint: {
                const c = getContext("2d"); c.reset()
                const r = width / 2, lw = rg.thick * rg.s, R = r - lw / 2
                c.lineCap = "round"; c.lineWidth = lw
                c.strokeStyle = "rgba(255,255,255,0.10)"
                c.beginPath(); c.arc(r, r, R, 0, 2 * Math.PI); c.stroke()
                if (root.total <= 0) return
                let a = -Math.PI / 2
                const gap = root.apps.length > 1 ? 0.09 : 0
                const top = root.apps.slice(0, 4)
                const rest = root.apps.slice(4).reduce((t, x) => t + x.secs, 0)
                const parts = top.map((x, i) => ({ v: x.secs, col: root.shade(i) }))
                if (rest > 0) parts.push({ v: rest, col: Qt.rgba(1, 1, 1, 0.22) })
                for (const p of parts) {
                    const sweep = 2 * Math.PI * p.v / root.total
                    if (sweep - gap > 0.01) {
                        c.strokeStyle = p.col
                        c.beginPath(); c.arc(r, r, R, a + gap / 2, a + sweep - gap / 2); c.stroke()
                    }
                    a += sweep
                }
            }
        }
        Column {
            anchors.centerIn: parent; spacing: 0
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: root.fmt(root.total); display: true
                  size: (root.total >= 3600 ? 17 : 20) * rg.s * rg.width / (128 * rg.s); font.weight: Font.DemiBold }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; text: Lingua.t("oggi"); size: 12 * rg.s; alpha: 0.6 }
        }
    }
    component AppRow: RowLayout {
        id: ar
        required property var modelData
        required property int index
        property real s: 1
        property bool bar: false
        spacing: 8 * s
        Rectangle {
            Layout.preferredWidth: 24 * ar.s; Layout.preferredHeight: 24 * ar.s; radius: 8 * ar.s
            color: Qt.alpha(root.shade(ar.index), 0.22)
            Kirigami.Icon { anchors.centerIn: parent; width: 16 * ar.s; height: width; source: ar.modelData.icon }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 3 * ar.s
            Txt { Layout.fillWidth: true; text: ar.modelData.name; size: 13 * ar.s }
            // barra proporzionale all'app piu' usata (solo nel widget grande)
            Rectangle {
                visible: ar.bar; Layout.fillWidth: true; implicitHeight: 4 * ar.s; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.10)
                Rectangle { height: parent.height; radius: height / 2; color: root.shade(Math.min(ar.index, 3))
                            width: parent.width * (root.apps.length ? ar.modelData.secs / root.apps[0].secs : 0) }
            }
        }
        Txt { text: root.fmt(ar.modelData.secs); size: 12 * ar.s; alpha: 0.7; color: root.shade(ar.index) }
    }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › screentime)
        Hint { card: card; chiave: "screentime" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 300; Layout.minimumHeight: 140
        Layout.preferredWidth: 382; Layout.preferredHeight: 188
        readonly property bool big: height >= 300
        readonly property bool wide: big && width >= height * 1.45
        scale: big ? Math.max(1, Math.min(1.4, width / (wide ? 760 : 420)))
                   : Math.min((width - 18) / 364, (height - 18) / 170)
        tint: acc.color
        readonly property real s: scale
        // clic: il pannello degli ultimi 7 giorni
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; z: 10
                    onClicked: sh.connectSource("python3 \"$HOME/.local/share/mochaglass-tools/mt.py\" tempo") }

        // ---- piccolo ----
        Item {
            anchors.fill: parent; visible: !card.big
            Ring { id: ringBox; anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; width: 128 * card.s; height: width; s: card.s }
            Column {
                anchors.left: ringBox.right; anchors.leftMargin: 18 * card.s
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                spacing: 9 * card.s
                Txt { text: Lingua.t("Tempo d'uso"); size: 12 * card.s; alpha: 0.6; font.weight: Font.Medium }
                Txt { visible: root.apps.length === 0; width: parent.width; wrapMode: Text.WordWrap
                      text: Lingua.t("Le app che usi oggi compariranno qui."); size: 12 * card.s; alpha: 0.75 }
                Repeater { model: root.apps.slice(0, 3); delegate: AppRow { width: parent.width; s: card.s } }
            }
        }

        // ---- grande ----
        Item {
            id: bigView
            anchors.fill: parent; visible: card.big
            readonly property real s: card.s
            // in alto (o a sinistra se largo): anello e riepilogo
            Item {
                id: summary
                anchors.left: parent.left; anchors.top: parent.top
                width: card.wide ? Math.min(parent.width * 0.4, 320 * bigView.s) : parent.width
                height: card.wide ? parent.height : bigRing.height
                Ring { id: bigRing; anchors.left: parent.left; anchors.top: parent.top; width: (card.wide ? 170 : 150) * bigView.s; height: width; s: bigView.s; thick: 14 }
                Column {
                    anchors.left: card.wide ? parent.left : bigRing.right; anchors.leftMargin: card.wide ? 0 : 20 * bigView.s
                    y: card.wide ? bigRing.height + 18 * bigView.s : (bigRing.height - height) / 2       // non con gli anchors: cambiandoli restava attaccato sotto
                    anchors.right: parent.right
                    spacing: 6 * bigView.s
                    Txt { width: parent.width; text: Lingua.t("TEMPO D'USO"); size: 12 * bigView.s; font.weight: Font.Bold; font.letterSpacing: 0.8 * bigView.s; color: Qt.lighter(acc.color, 1.2) }
                    Txt { width: parent.width; text: root.apps.length ? root.apps.length + (root.apps.length === 1 ? Lingua.t(" app usata") : Lingua.t(" app usate")) : Lingua.t("Nessuna app ancora")
                          size: 15 * bigView.s; font.weight: Font.DemiBold }
                    Txt { width: parent.width; visible: root.firstUse >= 0; text: Lingua.t("Primo uso alle %1", root.firstUse); size: 12.5 * bigView.s; alpha: 0.7 }
                    Txt { width: parent.width; visible: root.apps.length > 0; text: Lingua.t("La più usata: %1", root.apps.length ? root.apps[0].name : ""); size: 12.5 * bigView.s; alpha: 0.7 }
                    Txt { width: parent.width; text: Lingua.t("Clic per la settimana"); size: 12 * bigView.s; alpha: 0.72 }
                }
            }
            ColumnLayout {
                anchors.left: card.wide ? summary.right : parent.left; anchors.leftMargin: card.wide ? 26 * bigView.s : 0
                anchors.right: parent.right; anchors.bottom: parent.bottom
                anchors.top: card.wide ? parent.top : summary.bottom; anchors.topMargin: card.wide ? 0 : 18 * bigView.s
                spacing: 10 * bigView.s
                // la giornata ora per ora: dall'ora del primo uso (o dalle 6) fino a adesso
                Txt { text: Lingua.t("Durante la giornata"); size: 12 * bigView.s; alpha: 0.6; font.weight: Font.Medium }
                Item {
                    id: day
                    Layout.fillWidth: true; Layout.preferredHeight: 70 * bigView.s
                    readonly property int from: Math.max(0, Math.min(6, root.firstUse >= 0 ? root.firstUse : 6))
                    readonly property int to: Math.max(from + 6, new Date().getHours() + 1)
                    readonly property real peak: Math.max(600, ...root.hours.slice(from, to))
                    Row {
                        id: bars; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: hourLbl.top
                        anchors.bottomMargin: 4 * bigView.s
                        readonly property int n: day.to - day.from
                        spacing: 3 * bigView.s
                        Repeater {
                            model: bars.n
                            Item {
                                required property int index
                                width: (bars.width - bars.spacing * (bars.n - 1)) / bars.n; height: bars.height
                                readonly property real v: root.hours.length ? root.hours[day.from + index] : 0
                                Rectangle { anchors.fill: parent; radius: 3 * bigView.s; color: Qt.rgba(1, 1, 1, 0.05) }
                                Rectangle {
                                    anchors.bottom: parent.bottom; width: parent.width; radius: 3 * bigView.s
                                    height: Math.max(v > 0 ? 3 * bigView.s : 0, parent.height * v / day.peak)
                                    color: Qt.alpha(acc.color, 0.35 + 0.65 * v / day.peak)
                                }
                            }
                        }
                    }
                    Item {
                        id: hourLbl; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 14 * bigView.s
                        Repeater {
                            model: [day.from, Math.round((day.from + day.to) / 2), day.to - 1]
                            Txt { required property var modelData; required property int index
                                  x: index === 0 ? 0 : index === 2 ? parent.width - width : (parent.width - width) / 2
                                  text: modelData + ":00"; size: 12 * bigView.s; alpha: 0.6 }
                        }
                    }
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: Qt.rgba(1, 1, 1, 0.10) }
                // tutte le app che ci stanno
                Column {
                    id: appList
                    Layout.fillWidth: true; Layout.fillHeight: true; spacing: 9 * bigView.s; clip: true
                    Txt { visible: root.apps.length === 0; text: Lingua.t("Le app che usi oggi compariranno qui."); size: 12.5 * bigView.s; alpha: 0.75 }
                    Repeater {
                        model: root.apps.slice(0, Math.max(1, Math.floor((appList.height + 9 * bigView.s) / (40 * bigView.s))))
                        delegate: AppRow { width: appList.width; s: bigView.s; bar: true }
                    }
                }
            }
        }
    }
}
