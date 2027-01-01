import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.ksysguard.sensors as Sensors
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Sistema — widget medio: quattro valori grandi con una barra sottile ciascuno, rete in basso.
// Ingrandito (oltre 300 px di altezza): sotto i valori l'andamento degli ultimi 2 minuti e i programmi piu' attivi.
// Passando sopra una colonna l'etichetta mostra i dettagli; un clic apre Monitor di sistema.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgsystem #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }

    Sensors.Sensor { id: cpu; sensorId: "cpu/all/usage"; updateRateLimit: 1500 }
    Sensors.Sensor { id: mem; sensorId: "memory/physical/usedPercent"; updateRateLimit: 1500 }
    Sensors.Sensor { id: disk; sensorId: "disk/all/usedPercent"; updateRateLimit: 10000 }
    Sensors.Sensor { id: temp; sensorId: "cpu/all/maximumTemperature"; updateRateLimit: 2000 }
    Sensors.Sensor { id: down; sensorId: "network/all/download"; updateRateLimit: 1500 }
    Sensors.Sensor { id: up; sensorId: "network/all/upload"; updateRateLimit: 1500 }
    Sensors.Sensor { id: memUsed; sensorId: "memory/physical/used"; updateRateLimit: 3000 }
    Sensors.Sensor { id: memTotal; sensorId: "memory/physical/total"; updateRateLimit: 60000 }
    Sensors.Sensor { id: diskFree; sensorId: "disk/all/free"; updateRateLimit: 30000 }
    Sensors.Sensor { id: diskTotal; sensorId: "disk/all/total"; updateRateLimit: 60000 }
    Sensors.Sensor { id: freq; sensorId: "cpu/all/averageFrequency"; updateRateLimit: 3000 }
    Sensors.Sensor { id: gpuTemp; sensorId: "gpu/gpu0/temperature"; updateRateLimit: 3000 }

    function gb(b) { return (b / 1073741824).toLocaleString(Qt.locale(Lingua.regione()), "f", 1) }
    P5Support.DataSource { id: launcher; engine: "executable"; onNewData: s => disconnectSource(s) }
    function openMonitor(page) { launcher.connectSource("setsid -f plasma-systemmonitor" + (page ? " --page-name " + page : "") + " # " + Date.now()) }

    function speed(b) {
        if (!(b > 0)) return Lingua.misura("0 KB/s")
        return b > 1048576 ? Lingua.misura((b / 1048576).toFixed(1) + " MB/s") : Lingua.misura(Math.round(b / 1024) + " KB/s")
    }
    function warm(t) { return t > 80 ? "#f38ba8" : t > 65 ? "#fab387" : acc.color }

    component Stat: Item {
        id: st
        property string icon
        property string label
        property real value: 0                 // 0..100 per la barra
        property string text
        property string detail
        property color color: acc.color
        property real s: 1
        property string page: ""
        Layout.fillWidth: true; Layout.preferredWidth: 1     // colonne tutte uguali
        implicitHeight: col.implicitHeight
        Column {
            id: col
            width: parent.width
            spacing: 6 * st.s
            Rectangle {
                width: 30 * st.s; height: width; radius: width / 2; color: Qt.alpha(st.color, sm.containsMouse ? 0.32 : 0.2)
                Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                Glyph { anchors.centerIn: parent; name: st.icon; width: 16 * st.s; height: width; tint: st.color }
            }
            Txt { text: st.text; display: true; size: 24 * st.s; font.weight: Font.DemiBold }
            Rectangle {
                width: st.width - 12 * st.s; height: 4 * st.s; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.12)
                Rectangle {
                    height: parent.height; radius: parent.radius; color: st.color
                    // la barra si muove solo per variazioni che si vedono: i tremolii di uno 0,5% tenevano il desktop in continuo ridisegno
                    property real mostrato: 0
                    readonly property real vero: st.value
                    onVeroChanged: if (Math.abs(vero - mostrato) >= 2) mostrato = vero
                    width: parent.width * Math.max(0.02, Math.min(1, mostrato / 100))
                    Behavior on width { NumberAnimation { duration: 600 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                }
            }
            // passando sopra, l'etichetta diventa il dettaglio
            Txt { width: st.width + 6 * st.s; text: sm.containsMouse && st.detail !== "" ? st.detail : st.label; size: 12 * st.s
                  alpha: sm.containsMouse ? 0.9 : 0.6; font.weight: Font.Medium }
        }
        Press { id: sm; anchors.fill: parent; radius: 12 * st.s; pad: 5 * st.s; onClicked: root.openMonitor(st.page) }
    }

    // ---- storico (ultimi 60 campioni, uno ogni 2 s) e programmi piu' attivi: servono solo al widget grande ----
    property bool bigShown: false
    property var hCpu: []
    property var hMem: []
    property var hDown: []
    property var hUp: []
    function push(arr, v) { const a = arr.slice(-59); a.push(v || 0); return a }
    Timer {
        interval: 2000; repeat: true; running: true; triggeredOnStart: true
        onTriggered: {
            root.hCpu = root.push(root.hCpu, cpu.value); root.hMem = root.push(root.hMem, mem.value)
            root.hDown = root.push(root.hDown, down.value); root.hUp = root.push(root.hUp, up.value)
        }
    }
    property var procs: []
    P5Support.DataSource {
        id: top; engine: "executable"
        onNewData: (src, d) => {
            disconnectSource(src)
            const seen = {}, out = []
            // righe di top: PID USER PR NI VIRT RES SHR S %CPU %MEM TIME+ COMANDO (RES in KiB)
            for (const line of (d["stdout"] || "").split("\n")) {
                const f = line.trim().split(/\s+/)
                if (f.length < 12 || !/^\d+$/.test(f[0])) continue
                const cmd = f.slice(11).join(" ")
                if (cmd.startsWith("[")) continue                       // thread del kernel
                if (/^(\S*\/)?(top|awk|head)( |$)/.test(cmd)) continue   // la misura stessa
                const comm = cmd.split(" ")[0].split("/").pop()
                const name = root.niceName(cmd, comm), cpu = parseFloat(f[8]) || 0, mem = parseFloat(f[5]) || 0
                if (seen[name]) { seen[name].cpu += cpu; seen[name].mem += mem; continue }
                seen[name] = { name: name, cpu: cpu, mem: mem }; out.push(seen[name])
            }
            out.sort((a, b) => b.cpu - a.cpu)
            root.procs = out.filter(p => p.cpu >= 0.5).slice(0, 6)
        }
    }
    // nomi leggibili per i processi piu' comuni
    readonly property var names: ({ "firefox": "Firefox", "Isolated Web Co": "Firefox", "Web Content": "Firefox", "plasmashell": "Desktop",
        "kwin_wayland": Lingua.t("Finestre (KWin)"), "chrome": "Chrome", "chromium": "Chromium", "code": "VS Code", "steam": "Steam",
        "Xwayland": Lingua.t("App X11"), "pipewire": Lingua.t("Audio"), "wireplumber": Lingua.t("Audio"), "baloo_file": Lingua.t("Indicizzazione file"),
        "dolphin": "Dolphin", "konsole": "Konsole", "ghostty": "Ghostty", "spotify": "Spotify", "telegram-deskto": "Telegram", "electron": Lingua.t("App Electron"),
        "claude": "Claude", "claude-desktop": "Claude", "python3": "Python", "kded6": Lingua.t("Servizi KDE"), "krunner": "KRunner" })
    function niceName(cmd, comm) {
        if (cmd.indexOf("mochaglass") >= 0) return "Mocha OS"
        if (cmd.indexOf("claude") >= 0 || cmd.indexOf("Claude") >= 0) return "Claude"
        return names[comm] || comm
    }
    Timer {
        interval: 3000; repeat: true; triggeredOnStart: true; running: root.bigShown
        // due giri di top a 1 s: il secondo e' il consumo di adesso (ps darebbe la media da quando e' partito)
        onTriggered: top.connectSource("LC_ALL=C top -b -n 2 -d 1 -o %CPU -e k -w 512 -c | awk '/^ *PID/{b++} b==2' | head -n 40 # lettura")
    }

    // grafico ad area morbida; max fisso (percentuali) o automatico (rete)
    component Spark: Canvas {
        id: sp
        property var values: []
        property var values2: []
        property color color: acc.color
        property color color2: "#cba6f7"
        property real max: 0
        onValuesChanged: requestPaint(); onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
        function line(c, vals, top, col, fill) {
            if (vals.length < 2) return
            const w = width, h = height, n = 60, dx = w / (n - 1), x0 = w - (vals.length - 1) * dx
            const y = v => h - 2 - (h - 4) * Math.min(1, v / top)
            c.beginPath(); c.moveTo(x0, y(vals[0]))
            for (let i = 1; i < vals.length; i++) {
                const xa = x0 + (i - 1) * dx, xb = x0 + i * dx, xm = (xa + xb) / 2
                c.bezierCurveTo(xm, y(vals[i - 1]), xm, y(vals[i]), xb, y(vals[i]))
            }
            c.lineWidth = 2; c.strokeStyle = col; c.stroke()
            if (fill) {
                c.lineTo(w, h); c.lineTo(x0, h); c.closePath()
                const g = c.createLinearGradient(0, 0, 0, h)
                g.addColorStop(0, Qt.alpha(col, 0.35)); g.addColorStop(1, Qt.alpha(col, 0))
                c.fillStyle = g; c.fill()
            }
        }
        onPaint: {
            const c = getContext("2d"); c.reset()
            const top = max > 0 ? max : Math.max(1024 * 50, ...values, ...values2) * 1.15
            line(c, values2, top, color2, false)
            line(c, values, top, color, true)
        }
    }
    component Panel: Rectangle {
        id: pn
        property real s: 1
        property string title
        property string value
        property string value2
        property color c1: acc.color
        property color c2: "#cba6f7"
        default property alias content: box.data
        radius: 16 * s; color: Qt.rgba(1, 1, 1, 0.06)
        Row {
            id: ph; anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 12 * pn.s; spacing: 10 * pn.s
            Txt { text: pn.title; size: 12 * pn.s; alpha: 0.7; font.weight: Font.DemiBold }
            Txt { text: pn.value; size: 12 * pn.s; color: pn.c1; font.weight: Font.Bold; visible: pn.value !== "" }
            Txt { text: pn.value2; size: 12 * pn.s; color: pn.c2; font.weight: Font.Bold; visible: pn.value2 !== "" }
        }
        Item { id: box; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.top: ph.bottom
               anchors.margins: 10 * pn.s; anchors.topMargin: 6 * pn.s }
    }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › system)
        Hint { card: card; chiave: "system" }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 300; Layout.minimumHeight: 140
        Layout.preferredWidth: 382; Layout.preferredHeight: 188
        readonly property bool big: height >= 300
        readonly property bool wide: big && width >= height * 1.45
        scale: big ? Math.max(1, Math.min(1.4, width / (wide ? 720 : 420)))
                   : Math.min((width - 18) / 364, (height - 18) / 170)
        tint: acc.color
        readonly property real s: scale
        Binding { target: root; property: "bigShown"; value: card.big }

        RowLayout {
            id: stats
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            spacing: 8 * card.s
            Stat { s: card.s; icon: "cpu-symbolic"; label: width < 78 * card.s * card.testo ? "CPU" : Lingua.t("Processore"); value: cpu.value || 0; text: Math.round(cpu.value || 0) + "%"
                   detail: ((freq.value || 0) / 1000).toLocaleString(Qt.locale(Lingua.regione()), "f", 1) + " GHz" }
            Stat { s: card.s; icon: "memory"; label: Lingua.t("Memoria"); value: mem.value || 0; text: Math.round(mem.value || 0) + "%"
                   detail: Lingua.t("%1 di %2 GB", root.gb(memUsed.value || 0), Math.round((memTotal.value || 0) / 1073741824)) }
            Stat { s: card.s; icon: "drive-harddisk-symbolic"; label: Lingua.t("Disco"); value: disk.value || 0; text: Math.round(disk.value || 0) + "%"
                   detail: Lingua.t("%1 GB liberi", Math.round((diskFree.value || 0) / 1073741824)) }
            Stat { s: card.s; icon: "temperature-normal-symbolic"; label: width < 78 * card.s * card.testo ? Lingua.t("Calore") : Lingua.t("Temperatura"); value: temp.value || 0; text: Math.round(temp.value || 0) + "°"; color: root.warm(temp.value || 0)
                   detail: gpuTemp.value > 0 ? Lingua.t("Grafica %1°", Math.round(gpuTemp.value)) : Lingua.t("Processore") }
        }
        Press { anchors.fill: net; radius: 8 * card.s; visible: !card.big; onClicked: root.openMonitor("") }
        Row {
            id: net
            visible: !card.big
            anchors.left: parent.left; anchors.bottom: parent.bottom; spacing: 14 * card.s
            Row {
                spacing: 4 * card.s
                Glyph { name: "go-down-symbolic"; width: 13 * card.s; height: width; tint: acc.color; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: root.speed(down.value); size: 12 * card.s; alpha: 0.8 }
            }
            Row {
                spacing: 4 * card.s
                Glyph { name: "go-up-symbolic"; width: 13 * card.s; height: width; tint: acc.color; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: root.speed(up.value); size: 12 * card.s; alpha: 0.8 }
            }
        }

        // ---- grande: andamento e programmi piu' attivi ----
        GridLayout {
            id: griglia
            visible: card.big
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            anchors.top: stats.bottom; anchors.topMargin: 16 * card.s
            columns: card.wide ? 3 : 1
            rowSpacing: 10 * card.s; columnSpacing: 10 * card.s
            // da alto: i due grafici hanno un'altezza fissa e i programmi prendono il resto
            Panel {
                Layout.fillWidth: true; Layout.fillHeight: card.wide; Layout.preferredWidth: 1; s: card.s
                Layout.preferredHeight: card.wide ? -1 : Math.min(120 * card.s, (griglia.height - griglia.rowSpacing) / 2)
                title: Lingua.t("Processore e memoria"); value: Math.round(cpu.value || 0) + "%"; value2: Math.round(mem.value || 0) + "%"
                Spark { anchors.fill: parent; values: root.hCpu; values2: root.hMem; max: 100 }
            }
            Panel {
                Layout.fillWidth: true; Layout.fillHeight: card.wide; Layout.preferredWidth: 1; s: card.s
                Layout.preferredHeight: card.wide ? -1 : Math.min(120 * card.s, (griglia.height - griglia.rowSpacing) / 2)
                title: Lingua.t("Rete"); value: "↓ " + root.speed(down.value); value2: "↑ " + root.speed(up.value); c2: "#a6e3a1"
                Spark { anchors.fill: parent; values: root.hDown; values2: root.hUp; color2: "#a6e3a1" }
            }
            Panel {
                id: procPanel
                visible: card.wide || y0 >= 70 * card.s        // senza posto per almeno un programma non si mostra
                readonly property real y0: parent.height - 2 * (120 + 10) * card.s
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; s: card.s
                title: Lingua.t("Più attivi adesso")
                Column {
                    anchors.fill: parent; spacing: 2 * card.s
                    Repeater {
                        model: root.procs.slice(0, Math.max(1, Math.floor(procPanel.height / (24 * card.s)) - 1))
                        RowLayout {
                            required property var modelData
                            width: parent.width; height: 22 * card.s; spacing: 8 * card.s
                            Txt { Layout.fillWidth: true; text: modelData.name; size: 12.5 * card.s; font.weight: Font.Medium }
                            Txt { text: Lingua.t("%1 GB", (modelData.mem / 1048576).toLocaleString(Qt.locale(Lingua.regione()), "f", 1)); size: 12 * card.s; alpha: 0.6
                                  visible: modelData.mem > 1048576 / 2 }
                            Txt { Layout.preferredWidth: 44 * card.s; horizontalAlignment: Text.AlignRight
                                  text: Math.round(modelData.cpu) + "%"; size: 12.5 * card.s; font.weight: Font.DemiBold
                                  color: modelData.cpu > 50 ? "#fab387" : "white" }
                        }
                    }
                }
                Press { anchors.fill: parent; radius: 16 * card.s; pad: 0; onClicked: root.openMonitor("") }
            }
        }
    }
}
