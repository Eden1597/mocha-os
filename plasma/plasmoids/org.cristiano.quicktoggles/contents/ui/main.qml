import QtQuick
import QtCore
import Qt5Compat.GraphicalEffects
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import org.kde.notificationmanager as NotificationManager

PlasmoidItem {
    id: root
    // clic destro › Personalizza: prende il posto di «Configura…» di Plasma
    PlasmaCore.Action { id: mochaConfigura; text: "Personalizza…"; icon.name: "configure"; onTriggered: mochaApri.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Impostazioni rapide\" #" + Date.now()) }
    P5Support.DataSource { id: mochaApri; engine: "executable"; onNewData: (s) => disconnectSource(s) }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mochaConfigura) }

    readonly property string codeDir: Qt.resolvedUrl("../code/").toString().replace("file://", "")
    readonly property var cfg: Plasmoid.configuration
    // preferenze degli sfondi a rotazione -> timer systemd (wallpapers.py config)
    function syncWallpapers() { act("wall", "config", cfg.wallRotate ? "on" : "off", String(cfg.wallMinutes), cfg.wallFolder) }
    Timer { id: wallSync; interval: 400; onTriggered: root.syncWallpapers() }
    Connections {
        target: Plasmoid.configuration
        function onWallRotateChanged() { wallSync.restart() }
        function onWallMinutesChanged() { wallSync.restart() }
        function onWallFolderChanged() { wallSync.restart() }
    }
    // accento esatto di Mocha OS (scritto da accent.sh), riletto ogni secondo:
    // non dipende dalla cache dei colori di Plasma, che non sempre si aggiorna da sola
    property string mgAccent: ""
    // accento esatto di Mocha OS: letto direttamente dal file, senza lanciare processi
    Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            // prima l'accento "dal vivo" (musica), altrimenti quello degli sfondi
            const dir = StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.local/share/mochaglass-accent/"
            const rd = n => { const x = new XMLHttpRequest(); x.open("GET", dir + n, false); x.send(); return (x.responseText || "").trim() }
            let v = rd("live")
            if (!/^#[0-9a-fA-F]{6}$/.test(v)) v = rd("current")
            // Mocha OS: l'accento "respira" verso il caldo quando il PC lavora sodo (file "calore", da 0 a 1)
            const heat = Math.min(1, Math.max(0, parseFloat(rd("calore")) || 0))
            if (heat > 0.02 && /^#[0-9a-fA-F]{6}$/.test(v)) v = Qt.tint(v, Qt.rgba(0.953, 0.545, 0.659, heat * 0.55)).toString()
            if (/^#[0-9a-fA-F]{6}$/.test(v)) root.mgAccent = v
        }
    }
    readonly property color accent: cfg.useSystemAccent ? (mgAccent !== "" ? mgAccent : Kirigami.Theme.highlightColor) : cfg.accentColor
    readonly property color accentFg: sv("accentFg", "#1e1e2e")
    // ---- stile da Mocha Studio (chiave studioStyle, JSON); ripieghi = aspetto originale
    readonly property var ms: { try { return JSON.parse(cfg.studioStyle || "{}") || {} } catch (e) { return {} } }
    function sv(k, d) { const x = ms[k]; return (x === undefined || x === null) ? d : x }
    readonly property int anim: sv("anim", 160) * Kirigami.Units.longDuration / 250

    property var st: ({})
    property var cbs: ({})

    // ---- stato derivato
    readonly property bool wifiOn: st.wifi === "enabled"
    readonly property bool soloCavo: st.wific === "no"      // PC senza Wi-Fi
    readonly property bool cavoStaccato: soloCavo && st.cavo === "no"
    property bool scorre: false      // pannello più alto dello schermo: la rotella scorre e non tocca i cursori
    readonly property bool btOn: st.bt === "on"
    readonly property bool nightOn: st.night === "true"
    readonly property bool dayOn: st.day === "on"
    readonly property var dayNames: ({ alba: "Alba", giorno: "Giorno", tramonto: "Tramonto", notte: "Notte" })
    readonly property var dayIcons: ({ alba: "weather-few-clouds", giorno: "weather-clear", tramonto: "weather-few-clouds-night", notte: "weather-clear-night" })
    readonly property bool cafOn: st.caf === "on"
    readonly property bool vpnOn: st.vpn === "on"
    readonly property int volPct: st.vol ? Math.round(parseFloat(st.vol.split(" ")[1]) * 100) : 0
    readonly property bool volMuted: (st.vol || "").indexOf("MUTED") >= 0
    readonly property bool micMuted: (st.mic || "").indexOf("MUTED") >= 0
    readonly property int briPct: st.bri ? Math.round(parseInt(st.bri) / 100) : 0
    readonly property bool kcHas: (st.kcid || "") !== ""
    readonly property bool kcOn: st.kcreach === "true"
    readonly property bool mirrorOn: st.mirror === "active"
    readonly property bool padOn: st.pad === "on"
    // telefono: iPhone via Bluetooth, oppure KDE Connect (vedi mochaglass-tools/tools/telefono.py)
    readonly property bool telC: st.tel === "si"
    readonly property bool telQui: st.telbt === "si" || kcOn
    readonly property int telBat: parseInt(st.telbat || "-1")
    readonly property int telNuovi: parseInt(st.telnuovi || "0")
    function telefono(...a) { aperto = false; act("mt", "telefono", ...a) }
    readonly property int kcBat: parseInt(st.kcbat || "-1")
    readonly property bool kcCharging: st.kccharging === "true"
    function kc(cmd, ...files) { act("kc", cmd, st.kcid, ...files) }
    function localSend(...files) { aperto = false; act("ls", ...files) }
    property date now: new Date()
    readonly property bool dndOn: !isNaN(notifSettings.notificationsInhibitedUntil) && notifSettings.notificationsInhibitedUntil > now

    readonly property var profiles: ["power-saver", "balanced", "performance"]
    readonly property var profileNames: ({ "power-saver": "Risparmio", "balanced": "Bilanciato", "performance": "Prestazioni" })
    readonly property var profileIcons: ({ "power-saver": "battery-profile-powersave", "balanced": "speedometer", "performance": "battery-profile-performance" })

    toolTipMainText: "Impostazioni rapide"
    toolTipSubText: (cavoStaccato ? "Cavo di rete scollegato" : soloCavo ? "Rete via cavo" : wifiOn ? (st.ssid || "Wi‑Fi attivo") : "Wi‑Fi spento") + " · Volume " + volPct + "%"
    Plasmoid.icon: "preferences-system"
    preferredRepresentation: compactRepresentation

    NotificationManager.Settings { id: notifSettings; live: true }
    // notifiche recenti per il Centro di controllo (le stesse dell'applet di Plasma)
    NotificationManager.Notifications {
        id: notifModel
        showExpired: true; showDismissed: true; showJobs: false; showNotifications: true
        sortMode: NotificationManager.Notifications.SortByDate
        groupMode: NotificationManager.Notifications.GroupDisabled
        blacklistedDesktopEntries: notifSettings.historyBlacklistedApplications
        blacklistedNotifyRcNames: notifSettings.historyBlacklistedServices
        urgencies: NotificationManager.Notifications.CriticalUrgency | NotificationManager.Notifications.NormalUrgency
    }
    NotificationManager.Notifications {
        id: replyModel
        showExpired: true; showDismissed: true; showJobs: false; showNotifications: true
        urgencies: NotificationManager.Notifications.LowUrgency | NotificationManager.Notifications.NormalUrgency | NotificationManager.Notifications.CriticalUrgency
        onCountChanged: console.log("Mocha: notifiche nel modello risposte", count)
    }
    // risposte scritte nell'isola di Mocha: l'isola scrive {id, text} in replyRequest e qui la si consegna
    // con il modello delle notifiche di Plasma (l'unico che puo' rispondere davvero all'app)
    Connections {
        target: Plasmoid.configuration
        function onReplyRequestChanged() {
            let r
            try { r = JSON.parse(Plasmoid.configuration.replyRequest) } catch (e) { return }
            if (!r || !r.text || Date.now() / 1000 - r.t > 30) return
            for (let i = 0; i < replyModel.count; ++i) {
                const ix = replyModel.index(i, 0)
                if (replyModel.data(ix, NotificationManager.Notifications.IdRole) === r.id) {
                    replyModel.reply(ix, r.text, NotificationManager.Notifications.Close)
                    console.log("Mocha: risposta inviata alla notifica", r.id)
                    return
                }
            }
            let ids = []
            for (let i = 0; i < replyModel.count; ++i) ids.push(replyModel.data(replyModel.index(i, 0), NotificationManager.Notifications.IdRole))
            console.warn("Mocha: notifica da rispondere non trovata", r.id, "tra", replyModel.count, JSON.stringify(ids))
        }
    }
    function ago(d) {
        const m = Math.round((new Date() - d) / 60000)
        return m < 1 ? "ora" : m < 60 ? m + " min" : m < 1440 ? Math.round(m / 60) + " h" : Math.round(m / 1440) + " g"
    }
    // il testo delle notifiche va a Mocha AI solo quando premi «Riassumi»
    function summarizeNotifications() {
        let lines = []
        for (let i = 0; i < Math.min(notifModel.rowCount(), 25); ++i) {
            const ix = notifModel.index(i, 0)
            const app = notifModel.data(ix, NotificationManager.Notifications.ApplicationNameRole) || ""
            const sum = notifModel.data(ix, NotificationManager.Notifications.SummaryRole) || ""
            const body = (notifModel.data(ix, NotificationManager.Notifications.BodyRole) || "").replace(/<[^>]*>/g, "").slice(0, 300)
            lines.push("- " + app + ": " + sum + (body ? " — " + body : ""))
        }
        root.aperto = false
        act("mt", "chiedi", "Riassumi in poche righe queste notifiche, raggruppate per importanza, e dimmi se c'è qualcosa da fare:\n" + lines.join("\n"))
    }

    P5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            const cb = root.cbs[source]
            delete root.cbs[source]
            disconnectSource(source)
            if (cb) cb(data["stdout"] || "")
        }
    }

    function run(cmd, cb) {
        // il nome si riusa appena il comando è finito: Plasma non dimentica mai i nomi delle fonti, e con uno nuovo
        // ogni volta la memoria cresceva di circa 3 MB al minuto
        let n = 0
        while (cbs[cmd + " #" + n] !== undefined) n++
        const s = cmd + " #" + n
        cbs[s] = cb || null
        exec.connectSource(s)
    }
    function q(a) { return "'" + String(a).replace(/'/g, "'\\''") + "'" }
    function act(...args) {
        run("bash " + q(codeDir + "action.sh") + " " + args.map(q).join(" "), () => refreshSoon.restart())
    }
    function setLocal(k, v) { const o = Object.assign({}, st); o[k] = v; st = o }
    // chiuso serve solo quello che si vede nella barra (4 comandi invece di 40 ogni 8 secondi);
    // aperto si legge tutto, e il telefono a parte perché può metterci di più
    function refresh(tutto) {
        now = new Date()
        for (const parte of (tutto || aperto ? ["pc", "telefono"] : ["barra"])) leggi(parte)
    }
    function leggi(parte) {
        run("bash " + q(codeDir + "status.sh") + " " + parte, out => {
            const o = Object.assign({}, st)
            if (parte === "telefono") Object.keys(o).filter(k => k.startsWith("kc") || k.startsWith("tel")).forEach(k => delete o[k])
            out.split("\n").forEach(l => { const i = l.indexOf("="); if (i > 0) o[l.slice(0, i)] = l.slice(i + 1) })
            if (JSON.stringify(o) !== JSON.stringify(st)) st = o
        })
    }
    function setDnd(on) {
        if (on) {
            const d = new Date(); d.setFullYear(d.getFullYear() + 1)
            notifSettings.notificationsInhibitedUntil = d
        } else {
            notifSettings.notificationsInhibitedUntil = new Date(0)
        }
        notifSettings.save()
        now = new Date()
    }

    Timer { id: refreshSoon; interval: 400; onTriggered: root.refresh() }
    Component.onCompleted: root.refresh(true)
    // nessuno davanti al PC (lo scrive mochaglass-auto, con l'ora: un segno vecchio non vale): niente da aggiornare finché non si torna
    function assente() {
        const x = new XMLHttpRequest()
        try {
            x.open("GET", StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.cache/mochaglass-assente", false); x.send()
            const da = parseInt(x.responseText) || 0
            return da > 0 && Date.now() / 1000 - da < 300
        } catch (e) { return false }
    }
    Timer { interval: root.aperto ? 2500 : 6000; running: true; repeat: true; triggeredOnStart: true; onTriggered: if (root.aperto || !root.assente()) root.refresh() }

    // ================= apertura come l'isola =================
    // il riquadro standard di Plasma non si usa: si apre IslandPopup (la forma nasce dal pulsante)
    property bool aperto: false
    signal aprendo()
    // scorciatoia (Alt+F1 ecc.): Plasma aprirebbe il suo riquadro; lo richiudo subito e apro quello a isola
    // scorciatoia: Plasma non deve creare il suo riquadro (costava tempo alla prima apertura): la gestiamo noi
    activationTogglesExpanded: false
    property real attivatoAt: 0
    Connections { target: Plasmoid; function onActivated() { root.attivatoAt = Date.now(); root.aperto = !root.aperto } }
    // se Plasma espande lo stesso: richiudo il suo riquadro (vuoto) senza contare due volte
    onExpandedChanged: if (root.expanded) { Qt.callLater(() => { root.expanded = false }); if (Date.now() - attivatoAt > 400) aperto = !aperto }
    onApertoChanged: if (aperto) { aprendo(); refresh() }
    property Item compactItem: null
    property Item pillItem: null
    IslandPopup {
        id: isl
        anchorItem: root.pillItem
        edge: Qt.alpha(Kirigami.Theme.highlightColor, 0.35)
        fromRight: true
        cresce: true
        open: root.aperto
        onClosed: root.aperto = false
        fullW: fullLoader.item ? fullLoader.item.Layout.preferredWidth : 420
        // sugli schermi bassi il pannello non esce dal bordo: dentro si scorre
        fullH: Math.min(fullLoader.item ? fullLoader.item.Layout.preferredHeight : 420, height > 300 ? height - cy - 10 : 9999)
        Loader { id: fullLoader; anchors.fill: parent; active: true; sourceComponent: root.pannello }
    }

    // ================= icona nel pannello =================
    compactRepresentation: MouseArea {
        id: compact
        Component.onCompleted: { root.compactItem = compact; root.pillItem = pill }
        Layout.minimumWidth: pill.implicitWidth
        Layout.preferredWidth: pill.implicitWidth
        hoverEnabled: true
        onClicked: if (root.aperto || Date.now() - isl.closedAt > 300) root.aperto = !root.aperto
        readonly property int isz: Math.min(18, Math.round(height * 0.5))

        Rectangle {
            id: pill
            anchors.centerIn: parent
            implicitWidth: row.implicitWidth + 26
            height: Math.min(28, compact.height)
            radius: height / 2
            // la capsula e' il pannello intero (vetro dell'isola): qui solo un velo al passaggio
            color: compact.containsMouse && !root.aperto ? Qt.rgba(1, 1, 1, 0.10) : "transparent"
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            RowLayout {
                id: row
                anchors.centerIn: parent
                spacing: root.sv("compactSpacing", 8)
                Kirigami.Icon { visible: root.vpnOn; source: "network-vpn"; implicitWidth: compact.isz; implicitHeight: compact.isz; isMask: true; color: Kirigami.Theme.textColor }
                Kirigami.Icon { source: root.cavoStaccato ? "network-wired-disconnected-symbolic" : root.soloCavo ? "network-wired-symbolic" : root.wifiOn ? "network-wireless" : "network-wireless-disconnected"; implicitWidth: compact.isz; implicitHeight: compact.isz; isMask: true; color: Kirigami.Theme.textColor }
                Kirigami.Icon { visible: root.btOn; source: "network-bluetooth"; implicitWidth: compact.isz; implicitHeight: compact.isz; isMask: true; color: Kirigami.Theme.textColor }
                // Non disturbare: la campana barrata c'è già, accanto, fra le icone di sistema
                Kirigami.Icon { source: root.volMuted ? "audio-volume-muted" : (root.volPct > 66 ? "audio-volume-high" : root.volPct > 33 ? "audio-volume-medium" : "audio-volume-low"); implicitWidth: compact.isz; implicitHeight: compact.isz; isMask: true; color: Kirigami.Theme.textColor }
            }
        }
    }

    // ================= pannello a comparsa =================
    component Tile: Rectangle {
        id: t
        property string icon
        property string title
        property string subtitle
        property bool active
        property string kcm: ""
        signal toggled()
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.preferredHeight: root.sv("tileHeight", 68)
        radius: root.sv("tileRadius", 22)
        readonly property string activeStyle: root.sv("activeStyle", "fill")
        readonly property color glass: Qt.rgba(1, 1, 1, ma.containsMouse && tfx.lightens ? root.sv("hover", 0.13) : root.sv("glass", 0.07))
        readonly property bool solid: activeStyle === "fill" || activeStyle === "gradient"
        color: !active ? glass : activeStyle === "fill" ? root.accent : activeStyle === "tint" ? Qt.alpha(root.accent, 0.28)
             : activeStyle === "glow" ? Qt.alpha(root.accent, 0.18) : activeStyle === "gradient" ? "transparent" : glass
        gradient: active && activeStyle === "gradient" ? tgrad : null
        Gradient {
            id: tgrad; orientation: Gradient.Horizontal
            GradientStop { position: 0; color: root.accent }
            GradientStop { position: 1; color: Qt.alpha(Qt.lighter(root.accent, 1.25), 0.55) }
        }
        border.width: active && (activeStyle === "outline" || activeStyle === "glow") ? 2 : 1
        border.color: active ? (t.solid ? "transparent" : root.accent) : Qt.rgba(1, 1, 1, root.sv("border", 0.08))
        Behavior on color { ColorAnimation { duration: root.anim } }
        readonly property color fg: active && t.solid ? root.accentFg : Kirigami.Theme.textColor
        scale: tfx.scaleV * (ma.pressed ? 0.97 : 1)
        Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        transform: Translate { y: tfx.liftY }
        HoverFx { id: tfx; style: root.sv("hoverFx", "lighten"); click: root.sv("clickFx", "none"); hovered: ma.containsMouse; accent: root.accent; radius: t.radius }
        RectangularGlow {
            z: -2; anchors.fill: parent; visible: t.active && t.activeStyle === "glow"
            glowRadius: 9; spread: 0.1; cornerRadius: t.radius + glowRadius; color: Qt.alpha(root.accent, 0.5)
        }

        MouseArea {
            id: ma
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onPressed: mouse => tfx.trigger(mouse.x, mouse.y)
            onClicked: mouse => {
                if (mouse.button === Qt.RightButton && t.kcm !== "") root.act("open", t.kcm)
                else t.toggled()
            }
        }
        Premi { nome: t.title + (t.subtitle ? ", " + t.subtitle : ""); tinta: root.accent; onPremuto: t.toggled() }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: Math.max(10, (t.height - icoBox.height) / 2)
            anchors.rightMargin: 10
            spacing: 12
            // icona in un "quadrato morbido" (Material 3): sul riquadro acceso diventa scuro, l'icona resta leggibile
            Rectangle {
                id: icoBox
                readonly property int c: Math.max(root.sv("iconCircle", 40), root.sv("iconSize", 20) + 8)
                implicitWidth: c; implicitHeight: c; radius: Math.round(c * 0.36)
                color: t.active && t.solid ? Qt.rgba(0, 0, 0, 0.16) : t.active ? Qt.alpha(root.accent, 0.22) : Qt.rgba(1, 1, 1, 0.08)
                Behavior on color { ColorAnimation { duration: root.anim } }
                Kirigami.Icon { anchors.centerIn: parent; width: root.sv("iconSize", 20); height: width; source: t.icon
                                color: t.active && !t.solid ? root.accent : t.fg; isMask: true }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1
                PC3.Label { Layout.fillWidth: true; text: t.title; color: t.fg; font.weight: Font.DemiBold; elide: Text.ElideRight }
                PC3.Label { Layout.fillWidth: true; text: t.subtitle; color: t.fg; opacity: root.sv("subtitle", 0.72); visible: text !== "" && root.sv("showSubtitle", true); elide: Text.ElideRight
                            font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) }
            }
            // freccia per le impostazioni: compare solo passandoci sopra (anche clic destro sul riquadro)
            Rectangle {
                // da nascosta non occupa posto: prima tagliava i nomi («Non distu…»)
                visible: t.kcm !== "" && (ma.containsMouse || chev.containsMouse)
                implicitWidth: 26; implicitHeight: 26; radius: 13
                color: chev.containsMouse ? Qt.rgba(t.active ? 0 : 1, t.active ? 0 : 1, t.active ? 0 : 1, 0.14) : "transparent"
                Kirigami.Icon { anchors.centerIn: parent; width: 14; height: 14; source: "go-next-symbolic"; color: t.fg; isMask: true; opacity: 0.8 }
                MouseArea { id: chev; anchors.fill: parent; hoverEnabled: true; onClicked: root.act("open", t.kcm) }
            }
        }
    }

    component SliderRow: Rectangle {
        id: sr
        property string icon
        property int value
        property bool dim: false
        property int shown: value
        property string nome
        signal moved(int v)
        signal iconClicked()
        Layout.fillWidth: true
        implicitHeight: root.sv("sliderHeight", 46)
        radius: height / 2
        color: Qt.rgba(1, 1, 1, sm.containsMouse ? root.sv("hover", 0.13) : root.sv("glass", 0.07))
        border.width: 1; border.color: Qt.rgba(1, 1, 1, root.sv("border", 0.08))
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        Binding on shown { value: sr.value; when: !sm.pressed; restoreMode: Binding.RestoreNone }
        // riempimento: parte sempre da un cerchio pieno attorno all'icona
        Rectangle {
            id: fill
            anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
            width: sr.height + (sr.width - sr.height) * sr.shown / 100
            radius: sr.radius
            color: sr.dim ? Qt.rgba(1, 1, 1, 0.22) : root.accent
            Behavior on width { enabled: !sm.pressed; NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            // manopola sottile, come Material 3
            Rectangle { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        width: 4; height: sr.height * 0.42; radius: 2; color: root.accentFg; opacity: sr.dim ? 0 : 0.55 }
        }
        Kirigami.Icon {
            anchors { left: parent.left; leftMargin: (sr.height - width) / 2; verticalCenter: parent.verticalCenter }
            width: root.sv("iconSize", 20); height: width; source: sr.icon; isMask: true
            color: sr.dim ? Kirigami.Theme.textColor : root.accentFg
        }
        PC3.Label {
            // vicino alla fine il numero sta dentro il riempimento, prima della manopola: mai a cavallo del bordo
            readonly property bool dentro: fill.width > sr.width - 60
            anchors { right: parent.right; rightMargin: dentro ? sr.width - fill.width + 18 : 16; verticalCenter: parent.verticalCenter }
            text: sr.shown + "%"; font.weight: Font.DemiBold; font.features: { "tnum": 1 }
            color: dentro && !sr.dim ? root.accentFg : Kirigami.Theme.textColor; opacity: 0.85
        }
        MouseArea {
            id: sm
            anchors.fill: parent
            preventStealing: true
            hoverEnabled: true
            property real px: 0
            property bool dragged: false
            function pct(x) { return Math.max(0, Math.min(100, Math.round((x - sr.height / 2) * 100 / (sr.width - sr.height)))) }
            onPressed: m => { px = m.x; dragged = false }
            onPositionChanged: m => { if (!pressed) return; if (Math.abs(m.x - px) > 4) dragged = true
                                      if (dragged) { sr.shown = pct(m.x); sr.moved(sr.shown) } }
            onReleased: m => {
                if (!dragged && m.x < sr.height) { sr.iconClicked(); return }
                sr.shown = pct(m.x); sr.moved(sr.shown)
            }
            onWheel: w => { if (root.scorre) { w.accepted = false; return }
                            sr.shown = Math.max(0, Math.min(100, sr.shown + (w.angleDelta.y > 0 ? 5 : -5))); sr.moved(sr.shown) }
        }
        // frecce: 5% alla volta; Invio: come il clic sull'icona
        Premi { nome: sr.nome; tinta: root.accent; onPremuto: sr.iconClicked()
                Accessible.role: Accessible.Slider
                function sposta(d) { sr.shown = Math.max(0, Math.min(100, sr.shown + d)); sr.moved(sr.shown) }
                Keys.onLeftPressed: sposta(-5); Keys.onRightPressed: sposta(5) }
    }

    component PhoneButton: ColumnLayout {
        id: pb
        property string icon
        property string label
        property bool enabled: true
        property bool active: false
        signal clicked()
        spacing: 4
        width: parent ? parent.width / 5 : 60
        opacity: enabled ? 1 : 0.4
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: 40; implicitHeight: 40; radius: 20
            color: pb.active ? root.accent : pbm.containsMouse && pb.enabled ? Qt.alpha(root.accent, 0.30) : Qt.rgba(1, 1, 1, 0.07)
            border.width: 1
            border.color: pbm.containsMouse && pb.enabled ? root.accent : Qt.rgba(1, 1, 1, 0.08)
            scale: pbm.pressed && pb.enabled ? 0.92 : 1
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            Kirigami.Icon { anchors.centerIn: parent; width: 18; height: 18; source: pb.icon; isMask: true; color: pb.active ? root.accentFg : Kirigami.Theme.textColor }
            MouseArea { id: pbm; anchors.fill: parent; hoverEnabled: true; enabled: pb.enabled; onClicked: pb.clicked() }
            Premi { nome: pb.label; tinta: root.accent; enabled: pb.enabled; onPremuto: pb.clicked() }
        }
        PC3.Label { Layout.alignment: Qt.AlignHCenter; text: pb.label; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); opacity: 0.8 }
    }

    component PillToggle: Rectangle {
        id: pt
        property string icon
        property string label
        property bool active: false
        signal clicked()
        Layout.fillWidth: true
        implicitHeight: 38; radius: 19
        color: active ? root.accent : ptm.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.07)
        border.width: 1
        border.color: active ? root.accent : Qt.rgba(1, 1, 1, 0.08)
        scale: ptm.pressed ? 0.97 : 1
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        Row {
            anchors.centerIn: parent
            spacing: 8
            Kirigami.Icon { anchors.verticalCenter: parent.verticalCenter; width: 16; height: 16; source: pt.icon; isMask: true
                            color: pt.active ? root.accentFg : Kirigami.Theme.textColor }
            PC3.Label { anchors.verticalCenter: parent.verticalCenter; text: pt.label; font.weight: Font.DemiBold
                        color: pt.active ? root.accentFg : Kirigami.Theme.textColor }
        }
        MouseArea { id: ptm; anchors.fill: parent; hoverEnabled: true; onClicked: pt.clicked() }
        Premi { nome: pt.label; tinta: root.accent; onPremuto: pt.clicked() }
    }

    component CircleButton: Rectangle {
        id: cb
        property string icon
        property string tip
        signal clicked()
        implicitWidth: 38; implicitHeight: 38; radius: 19
        color: cbm.containsMouse ? Qt.rgba(1, 1, 1, root.sv("hover", 0.13) + 0.03) : Qt.rgba(1, 1, 1, root.sv("glass", 0.07))
        border.width: 1; border.color: Qt.rgba(1, 1, 1, root.sv("border", 0.08))
        scale: cbm.pressed ? 0.92 : 1
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        Kirigami.Icon { anchors.centerIn: parent; width: 18; height: 18; source: cb.icon; isMask: true; color: Kirigami.Theme.textColor }
        MouseArea { id: cbm; anchors.fill: parent; hoverEnabled: true; onClicked: cb.clicked() }
        Premi { nome: cb.tip; tinta: root.accent; onPremuto: cb.clicked() }
        PC3.ToolTip.text: cb.tip
        PC3.ToolTip.visible: cbm.containsMouse
        PC3.ToolTip.delay: 500
    }

    component ModeButton: ColumnLayout {
        id: mb
        property string icon
        property string label
        property bool active: false
        signal clicked()
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        spacing: 6
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: 52; implicitHeight: 52; radius: mb.active ? 18 : 26
            color: mb.active ? root.accent : mbm.containsMouse ? Qt.rgba(1, 1, 1, root.sv("hover", 0.13)) : Qt.rgba(1, 1, 1, root.sv("glass", 0.07))
            border.width: 1; border.color: mb.active ? "transparent" : Qt.rgba(1, 1, 1, root.sv("border", 0.08))
            scale: mbm.pressed ? 0.92 : 1
            Behavior on color { ColorAnimation { duration: root.anim } }
            Behavior on radius { NumberAnimation { duration: root.anim; easing.type: Easing.OutCubic } }
            Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            Kirigami.Icon { anchors.centerIn: parent; width: 22; height: 22; source: mb.icon; isMask: true
                            color: mb.active ? root.accentFg : Kirigami.Theme.textColor }
            MouseArea { id: mbm; anchors.fill: parent; hoverEnabled: true; onClicked: mb.clicked() }
            Premi { nome: mb.label; tinta: root.accent; onPremuto: mb.clicked() }
        }
        PC3.Label { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                    text: mb.label; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); opacity: mb.active ? 1 : 0.75
                    font.weight: mb.active ? Font.DemiBold : Font.Normal }
    }

    component ActionButton: Rectangle {
        id: ab
        property string icon
        property string tip
        signal clicked()
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        implicitHeight: root.sv("actionSize", 48); radius: Math.min(implicitHeight / 2, root.sv("actionRadius", 16))
        color: am.containsMouse && afx.lightens ? Qt.rgba(1, 1, 1, root.sv("hover", 0.13) + 0.03) : Qt.rgba(1, 1, 1, root.sv("glass", 0.07))
        border.width: 1; border.color: Qt.rgba(1, 1, 1, root.sv("border", 0.08))
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        scale: afx.scaleV * (am.pressed ? 0.96 : 1)
        transform: Translate { y: afx.liftY }
        HoverFx { id: afx; style: root.sv("hoverFx", "lighten"); click: root.sv("clickFx", "none"); hovered: am.containsMouse; accent: root.accent; radius: ab.radius }
        Row {
            anchors.centerIn: parent
            spacing: 8
            Kirigami.Icon { anchors.verticalCenter: parent.verticalCenter; width: 18; height: 18; source: ab.icon; isMask: true; color: Kirigami.Theme.textColor }
            PC3.Label { anchors.verticalCenter: parent.verticalCenter; text: ab.tip; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); font.weight: Font.DemiBold
                        visible: ab.width > 110 }
        }
        MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; onPressed: m => afx.trigger(m.x, m.y); onClicked: ab.clicked() }
        Premi { nome: ab.tip; tinta: root.accent; onPremuto: ab.clicked() }
        PC3.ToolTip.text: ab.tip
        PC3.ToolTip.visible: am.containsMouse && ab.width <= 110
        PC3.ToolTip.delay: 500
    }

    fullRepresentation: Item { implicitWidth: 1; implicitHeight: 1 }
    // contenuto del pannello a isola (non è il fullRepresentation di Plasma: niente doppione nascosto)
    property Component pannello: Item {
        id: full
        Item { id: inizio }       // a ogni apertura si riparte da qui: nessun pulsante già scelto
        OpenFx { id: ofx; style: root.sv("openFx", "isola") === "isola" ? "none" : root.sv("openFx", "isola"); duration: 260 * Kirigami.Units.longDuration / 250 }
        Connections { target: root; function onAprendo() { inizio.forceActiveFocus(); if (ofx.style !== "none") ofx.play() } }
        Layout.preferredWidth: root.sv("width", 420)
        Layout.minimumWidth: root.sv("width", 420)
        Layout.preferredHeight: col.implicitHeight + 2 * root.sv("margin", 16)
        Layout.minimumHeight: col.implicitHeight + 2 * root.sv("margin", 16)

        Connections {
            target: full.Window.window
            function onActiveFocusItemChanged() {            // col Tab si scorre fino al pulsante scelto
                const i = full.Window.window ? full.Window.window.activeFocusItem : null
                if (!i || i.height > scorri.height) return
                const p = i.mapToItem(col, 0, 0), m = root.sv("margin", 16)
                if (p.y < 0 || p.y > col.height || !scorri.interactive) return
                if (p.y < scorri.contentY) scorri.contentY = Math.max(0, p.y - m)
                else if (p.y + m + i.height > scorri.contentY + scorri.height) scorri.contentY = Math.min(scorri.contentHeight - scorri.height, p.y + 2 * m + i.height - scorri.height)
            }
        }
        // segno sottile di quanto resta: disegnato qui, quello di Plasma è una fascia larga
        Rectangle {
            visible: scorri.interactive; z: 2
            anchors { right: parent.right; rightMargin: 5 }
            width: 3; radius: 1.5; color: Qt.rgba(1, 1, 1, 0.28)
            height: Math.max(40, (scorri.height - 48) * scorri.visibleArea.heightRatio)
            y: 24 + (scorri.height - 48 - height) * Math.max(0, Math.min(1, scorri.contentY / Math.max(1, scorri.contentHeight - scorri.height)))
        }
        Flickable {
            id: scorri
            anchors.fill: parent
            contentWidth: width; contentHeight: full.Layout.preferredHeight
            interactive: contentHeight > height + 1; clip: interactive
            onInteractiveChanged: root.scorre = interactive
            boundsBehavior: Flickable.StopAtBounds
            Connections { target: root; function onAprendo() { scorri.contentY = 0 } }
        ColumnLayout {
            id: col
            opacity: ofx.op; scale: ofx.sc
            transform: [Scale { origin.x: width; xScale: ofx.sx; yScale: ofx.sy }, Translate { y: ofx.dy }]
            x: root.sv("margin", 16); y: x; width: scorri.width - 2 * x
            spacing: root.sv("spacing", 14)

            // intestazione: ora e data grandi a sinistra, scorciatoie tonde a destra
            RowLayout {
                Layout.fillWidth: true
                Layout.bottomMargin: 2
                spacing: 8
                ColumnLayout {
                    visible: root.sv("showTitle", true)
                    spacing: -2
                    PC3.Label { text: Qt.formatTime(clock.now, "HH:mm"); font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2.1 * root.sv("titleScale", 1.15) / 1.15
                                font.weight: Font.Light; font.features: { "tnum": 1 } }
                    PC3.Label { readonly property string d: clock.now.toLocaleDateString(Qt.locale("it_IT"), "dddd d MMMM")
                                text: d.charAt(0).toUpperCase() + d.slice(1); opacity: 0.7
                                font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) }
                    Timer { id: clock; property date now: new Date(); interval: 1000; running: root.aperto; repeat: true; triggeredOnStart: true; onTriggered: now = new Date() }
                }
                Item { Layout.fillWidth: true }
                CircleButton { icon: "draw-brush"; tip: "Mocha Studio"; onClicked: { root.aperto = false; root.act("studio") } }
                CircleButton { icon: "mochaglass-ai-symbolic"; tip: "Mocha AI (Windows + X)"; onClicked: { root.aperto = false; root.act("mt", "chiedi") } }
                CircleButton { icon: "configure"; tip: "Impostazioni (Windows + I)"; onClicked: { root.aperto = false; root.act("mt", "impostazioni") } }
                CircleButton { icon: "system-lock-screen"; tip: "Blocca"; onClicked: { root.aperto = false; root.act("lock") } }
                CircleButton { icon: "system-shutdown"; tip: "Spegni / Esci"; onClicked: { root.aperto = false; root.act("power") } }
            }

            GridLayout {
                Layout.fillWidth: true
                columns: root.sv("columns", 2)
                columnSpacing: root.sv("tileGap", 10)
                rowSpacing: root.sv("tileGap", 10)

                Tile { visible: root.cfg.showWifi && !root.soloCavo; active: root.wifiOn; icon: "network-wireless"; title: "Wi‑Fi"; kcm: "kcm_networkmanagement"
                       subtitle: root.wifiOn ? (root.st.ssid || "Non connesso") : "Spento"
                       onToggled: { root.setLocal("wifi", root.wifiOn ? "disabled" : "enabled"); root.act("wifi", root.wifiOn ? "on" : "off") } }
                Tile { visible: root.cfg.showBluetooth && root.st.btc !== "no"; active: root.btOn; icon: "network-bluetooth"; title: "Bluetooth"; kcm: "kcm_bluetooth"
                       subtitle: root.btOn ? (root.st.btdev || "Acceso") : "Spento"
                       onToggled: { root.setLocal("bt", root.btOn ? "off" : "on"); root.act("bt", root.btOn ? "on" : "off") } }
                Tile { visible: root.cfg.showDnd; active: root.dndOn; icon: root.dndOn ? "notifications-disabled" : "notifications"; title: "Non disturbare"; kcm: "kcm_notifications"
                       subtitle: root.dndOn ? "Attivo" : "Disattivato"
                       onToggled: root.setDnd(!root.dndOn) }
                Tile { visible: root.cfg.showNight; active: root.nightOn; icon: "redshift-status-on"; title: "Luce notturna"; kcm: "kcm_nightlight"
                       subtitle: root.nightOn ? "Programmata" : "Spenta"
                       onToggled: { root.setLocal("night", root.nightOn ? "false" : "true"); root.act("night", root.nightOn ? "true" : "false") } }
                Tile { visible: root.cfg.showDay !== false; active: root.dayOn; icon: root.dayIcons[root.st.dayphase] || "weather-clear"; title: "Giornata"
                       subtitle: !root.dayOn ? "Sfondi di sempre"
                               : root.st.daylock ? (root.dayNames[root.st.dayphase] || "—") + " (fisso)"
                               : root.st.dayphase === "notte" || root.st.dayphase === "alba" ? "Alba alle " + root.st.dayrise : "Buio dalle " + root.st.dayset
                       onToggled: { root.setLocal("day", root.dayOn ? "off" : "on"); root.act("day", root.dayOn ? "off" : "on") } }
                Tile { visible: root.cfg.showDay !== false && !root.dayOn; active: root.st.dayglass === "chiaro"
                       icon: "edit-opacity-symbolic"; title: "Vetro"
                       subtitle: root.st.dayglass === "chiaro" ? "Chiaro" : "Scuro"
                       onToggled: { const g = root.st.dayglass === "chiaro" ? "scuro" : "chiaro"; root.setLocal("dayglass", g); root.act("day", "glass", g) } }
                Tile { visible: root.cfg.showVpn && (root.st.vpnname || "") !== ""; active: root.vpnOn; icon: "network-vpn"; title: "VPN"; kcm: "kcm_networkmanagement"
                       subtitle: root.vpnOn ? "Connessa" : "Disconnessa"
                       onToggled: { root.setLocal("vpn", root.vpnOn ? "off" : "on"); root.act("vpn", root.vpnOn ? "on" : "off", root.st.vpnname) } }
                Tile { visible: root.cfg.showProfile; active: root.st.profile === "performance"
                       icon: root.profileIcons[root.st.profile] || "speedometer"; title: "Energia"; kcm: "kcm_powerdevilprofilesconfig"
                       subtitle: root.profileNames[root.st.profile] || "—"
                       onToggled: {
                           const i = root.profiles.indexOf(root.st.profile)
                           const n = root.profiles[(i + 1) % root.profiles.length]
                           root.setLocal("profile", n); root.act("profile", n)
                       } }
                Tile { visible: root.cfg.showCaffeine; active: root.cafOn; icon: root.cafOn ? "system-suspend-inhibited" : "system-suspend-uninhibited"; title: "Caffeina"
                       subtitle: root.cafOn ? "Niente sospensione" : "Spenta"
                       onToggled: { root.setLocal("caf", root.cafOn ? "off" : "on"); root.act("caf", root.cafOn ? "on" : "off") } }
                Tile { visible: root.cfg.showMic; active: !root.micMuted; icon: root.micMuted ? "microphone-sensitivity-muted" : "microphone-sensitivity-high"; title: "Microfono"; kcm: "kcm_pulseaudio"
                       subtitle: root.micMuted ? "Muto" : "Attivo"
                       onToggled: { root.setLocal("mic", root.micMuted ? "Volume: 1" : "Volume: 1 [MUTED]"); root.act("mic") } }
                // clic: spegne o riaccende quelli scelti (la prima volta apre la finestra) · freccia o clic destro: i tempi
                Tile { visible: root.cfg.showPause !== false; active: root.st.ben === "on"; icon: "mochaglass-acqua-symbolic"; title: "Acqua e pause"; kcm: "benessere"
                       subtitle: root.st.bent || "Spenti"
                       onToggled: { if (!root.st.ben) root.aperto = false; root.act("mt", "benessere", "interruttore") } }
            }

            // modalità con un clic (mochaglass-modes): un clic accende, un altro spegne e rimette tutto com'era
            RowLayout {
                Layout.fillWidth: true
                visible: root.cfg.showModes !== false
                spacing: 4
                Repeater {
                    // icone simboliche Adwaita per percorso: quelle del tema a questa misura diventano macchie piene
                    model: [{ id: "concentrazione", label: "Concentrazione", icon: "file:///usr/share/icons/Adwaita/symbolic/actions/view-reveal-symbolic.svg" },
                            { id: "gioco", label: "Gioco", icon: "file:///usr/share/icons/Adwaita/symbolic/devices/input-gaming-symbolic.svg" },
                            { id: "presentazione", label: "Presentazione", icon: "file:///usr/share/icons/Adwaita/symbolic/mimetypes/x-office-presentation-symbolic.svg" },
                            { id: "relax", label: "Relax", icon: "file:///usr/share/icons/Adwaita/symbolic/status/weather-clear-night-symbolic.svg" }]
                    ModeButton {
                        required property var modelData
                        icon: modelData.icon; label: modelData.label
                        active: root.st.mode === modelData.id
                        onClicked: { root.setLocal("mode", active ? "" : modelData.id); root.act("mode", modelData.id) }
                    }
                }
            }

            ColumnLayout { Layout.maximumWidth: 9999;
                Layout.fillWidth: true
                visible: root.cfg.showVolume || root.cfg.showBrightness
                spacing: root.sv("tileGap", 10)
                SliderRow { nome: "Volume"; visible: root.cfg.showVolume; icon: root.volMuted ? "audio-volume-muted" : root.volPct > 66 ? "audio-volume-high" : root.volPct > 33 ? "audio-volume-medium" : "audio-volume-low"
                            dim: root.volMuted; value: root.volPct
                            onMoved: v => { root.setLocal("vol", "Volume: " + (v / 100)); volTimer.v = v; volTimer.restart() }
                            onIconClicked: root.act("mute") }
                SliderRow { nome: "Luminosità"; visible: root.cfg.showBrightness; icon: "brightness-high"; value: root.briPct
                            onMoved: v => { root.setLocal("bri", String(v * 100)); briTimer.v = v; briTimer.restart() } }
                Timer { id: volTimer; property int v; interval: 60; onTriggered: root.act("vol", v) }
                Timer { id: briTimer; property int v; interval: 350; onTriggered: root.act("bri", v) }
            }

            // ---- Telefono: la scheda porta alla finestra «Telefono»; i file si trascinano qui
            Rectangle {
                id: phoneCard
                Layout.fillWidth: true
                visible: root.cfg.showPhone
                implicitHeight: phoneCol.implicitHeight + 24
                radius: root.sv("cardRadius", 24)
                color: drop.containsDrag ? Qt.alpha(root.accent, 0.18) : Qt.rgba(1, 1, 1, root.sv("cardGlass", 0.05))
                border.width: drop.containsDrag ? 2 : 1
                border.color: drop.containsDrag ? root.accent : Qt.rgba(1, 1, 1, 0.07)
                Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
                DropArea {
                    id: drop
                    anchors.fill: parent
                    onDropped: d => {
                        const files = (d.urls || []).map(u => decodeURIComponent(String(u).replace("file://", "")))
                        if (!files.length) return
                        if (root.kcOn) { root.kc("share", ...files); phoneCard.detto = "Mandato" }
                        else { root.act("mt", "telefono", "manda", ...files); phoneCard.detto = "Preparo i file…" }
                        zitto.restart()
                    }
                }
                property string detto: ""
                Timer { id: zitto; interval: 5000; onTriggered: phoneCard.detto = "" }

                ColumnLayout {
                    id: phoneCol
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                    spacing: 12
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        Rectangle {
                            implicitWidth: 40; implicitHeight: 40; radius: 20
                            color: root.telQui ? root.accent : Qt.rgba(1, 1, 1, 0.08)
                            Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
                            Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: root.st.kctype === "tablet" ? "tablet" : "smartphone"
                                            isMask: true; color: root.telQui ? root.accentFg : Kirigami.Theme.textColor }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            PC3.Label { Layout.fillWidth: true; text: root.telC ? root.st.telnome : "Telefono"; textFormat: Text.PlainText; font.weight: Font.DemiBold; elide: Text.ElideRight }
                            PC3.Label {
                                Layout.fillWidth: true; opacity: 0.75; elide: Text.ElideRight
                                font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize)
                                text: drop.containsDrag ? "Rilascia per mandarlo al telefono" : phoneCard.detto !== "" ? phoneCard.detto
                                     : !root.telC ? "Messaggi, schermo, foto e file" : !root.telQui ? "Lontano o con il Bluetooth spento"
                                     : (root.telBat >= 0 ? "Batteria " + root.telBat + "%" : "Collegato") + (root.kcOn && root.kcCharging ? " · in carica" : "")
                            }
                        }
                        Rectangle {
                            visible: root.telQui && root.telBat >= 0
                            implicitWidth: 34; implicitHeight: 14; radius: 7
                            color: Qt.rgba(1, 1, 1, 0.12)
                            Rectangle {
                                anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 2 }
                                width: Math.max(radius * 2, (parent.width - 4) * root.telBat / 100)
                                radius: 5
                                color: root.telBat <= 20 && !(root.kcOn && root.kcCharging) ? "#f38ba8" : root.accent
                            }
                        }
                    }
                    // l'ultimo messaggio: un clic apre la conversazione
                    Rectangle {
                        visible: root.telC && (root.st.telda || "") !== ""
                        Layout.fillWidth: true; implicitHeight: 48; radius: 14
                        color: tma.containsMouse ? Qt.rgba(1, 1, 1, 0.10) : Qt.rgba(1, 1, 1, 0.05)
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; spacing: 10
                            Rectangle { visible: root.telNuovi > 0; implicitWidth: 8; implicitHeight: 8; radius: 4; color: root.accent }
                            ColumnLayout { Layout.fillWidth: true; spacing: 0
                                PC3.Label { Layout.fillWidth: true; text: root.st.telda || ""; textFormat: Text.PlainText; elide: Text.ElideRight; font.weight: Font.DemiBold }
                                PC3.Label { Layout.fillWidth: true; text: root.st.teltesto || ""; textFormat: Text.PlainText; elide: Text.ElideRight; maximumLineCount: 1; opacity: 0.75; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) } } }
                        MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.telefono("--message=" + (root.st.telchiave || "")) }
                        Premi { nome: "Messaggio di " + (root.st.telda || ""); tinta: root.accent; onPremuto: root.telefono("--message=" + (root.st.telchiave || "")) }
                    }
                    RowLayout {
                        visible: root.telC
                        Layout.fillWidth: true
                        spacing: 0
                        PhoneButton { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.maximumWidth: 9999; visible: root.st.telmotore === "si" && root.st.telandroid !== "si"; icon: "dialog-messages"; label: root.telNuovi > 0 ? "Messaggi · " + root.telNuovi : "Messaggi"; onClicked: root.telefono("messaggi") }
                        PhoneButton { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.maximumWidth: 9999; icon: "screen-shared-symbolic"; label: "Schermo"; active: root.padOn
                                      onClicked: { if (root.st.telandroid === "si") root.telefono("schermo"); else { root.aperto = false; root.act("pad") } } }
                        PhoneButton { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.maximumWidth: 9999; icon: "document-send"; label: "Manda file"; onClicked: { root.aperto = false; if (root.kcOn) root.kc("share"); else root.act("mt", "telefono", "scegli") } }
                        PhoneButton { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.maximumWidth: 9999; visible: root.kcOn; icon: "find-location-symbolic"; label: "Trova"; onClicked: root.kc("ring") }
                        PhoneButton { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.maximumWidth: 9999; icon: "go-next-symbolic"; label: "Altro"; onClicked: root.telefono() }
                    }
                    PillToggle { visible: !root.telC; icon: "smartphone"; label: "Collega il telefono"; onClicked: root.telefono("collega") }
                }
            }

            // Notifiche recenti
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                RowLayout {
                    Layout.fillWidth: true
                    PC3.Label { text: "Notifiche" + (avvisi.count ? "  ·  " + avvisi.count : ""); font.weight: Font.DemiBold; opacity: 0.85; Layout.fillWidth: true }
                    PC3.ToolButton { visible: avvisi.count > 1; text: "Riassumi"; icon.name: "mochaglass-ai-symbolic"; display: PC3.AbstractButton.TextBesideIcon
                                     onClicked: root.summarizeNotifications() }
                    PC3.ToolButton { visible: avvisi.count > 0; text: "Cancella"; icon.name: "edit-clear-history"; display: PC3.AbstractButton.TextBesideIcon
                                     onClicked: notifModel.clear(NotificationManager.Notifications.ClearExpired) }
                }
                PC3.Label { visible: avvisi.count === 0; text: root.dndOn ? "Non disturbare è acceso: le notifiche arrivano in silenzio." : "Nessuna notifica. Tutto tranquillo."
                            opacity: 0.55; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                Repeater {
                    id: avvisi      // il conto si prende da qui: quello del modello a volte resta a zero
                    model: notifModel
                    delegate: Rectangle {
                        required property int index
                        required property var model
                        visible: index < 4
                        Layout.fillWidth: true
                        implicitHeight: visible ? nrow.implicitHeight + 16 : 0
                        radius: 14
                        color: nma.containsMouse ? Qt.rgba(1, 1, 1, 0.10) : Qt.rgba(1, 1, 1, 0.05)
                        RowLayout {
                            id: nrow
                            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 10; rightMargin: 6 }
                            spacing: 10
                            Kirigami.Icon { source: model.applicationIconName || model.iconName || "preferences-desktop-notification-bell"
                                            implicitWidth: 26; implicitHeight: 26; Layout.alignment: Qt.AlignTop }
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 0
                                RowLayout { Layout.fillWidth: true
                                    PC3.Label { text: model.summary || model.applicationName || ""; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                                    PC3.Label { text: root.ago(model.updated || model.created); opacity: 0.5; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) } }
                                PC3.Label { visible: text !== ""; text: (model.body || "").replace(/<[^>]*>/g, "").replace(/\s+/g, " ")
                                            elide: Text.ElideRight; maximumLineCount: 2; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                            opacity: 0.7; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) }
                            }
                            PC3.ToolButton { icon.name: "window-close"; implicitWidth: 26; implicitHeight: 26; opacity: activeFocus ? 1 : nma.containsMouse ? 0.8 : 0
                                             onClicked: notifModel.close(notifModel.index(index, 0)) }
                        }
                        MouseArea { id: nma; anchors.fill: parent; hoverEnabled: true; z: -1; acceptedButtons: Qt.LeftButton
                                    onClicked: apri()
                                    function apri() { if (model.hasDefaultAction) { notifModel.invokeDefaultAction(notifModel.index(index, 0)); root.aperto = false } } }
                        Premi { z: -1; activeFocusOnTab: !!model.hasDefaultAction && parent.visible; nome: model.summary || model.applicationName || ""; tinta: root.accent; onPremuto: nma.apri() }
                    }
                }
                PC3.Label { visible: avvisi.count > 4; text: "e altre " + (avvisi.count - 4) + "…"; opacity: 0.5; font.pointSize: Math.max(9, Kirigami.Theme.smallFont.pointSize) }
            }

            RowLayout {
                visible: root.cfg.showActions
                Layout.fillWidth: true
                spacing: root.sv("tileGap", 10)
                ActionButton { icon: "accessories-screenshot-symbolic"; tip: "Screenshot"; onClicked: { root.aperto = false; root.act("shot") } }
                // registra solo il riquadro che disegni; mentre registra diventa «Ferma» (anche dall'isola)
                ActionButton { icon: root.st.rec === "1" ? "media-playback-stop-symbolic" : "media-record-symbolic"
                               tip: root.st.rec === "1" ? "Ferma" : "Registra"; onClicked: { root.aperto = false; root.act("rec") } }
                ActionButton { icon: "preferences-desktop-wallpaper-symbolic"; tip: "Altro sfondo"; onClicked: root.act("wall", "next")
                               Layout.fillWidth: false; Layout.preferredWidth: implicitHeight }
                ActionButton { icon: "view-split-left-right"; tip: "Sfondi"; onClicked: { root.aperto = false; root.act("studio", "Sfondi") }
                               Layout.fillWidth: false; Layout.preferredWidth: implicitHeight }
            }
        }
        }
    }
}
