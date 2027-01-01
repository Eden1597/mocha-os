import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.calendar as PlasmaCalendar
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Calendario — widget grande: giorno in evidenza e prossimi impegni in alto, mese compatto in basso.
// Piu' alto del normale: mostra piu' impegni. Largo: il mese a sinistra e a destra l'agenda dei prossimi giorni.
// Impegni da KOrganizer / Google (Akonadi) e festivita'.
// Frecce per cambiare mese (clic sul mese: torna a oggi); clic su un giorno: i suoi impegni in alto;
// clic su un impegno: apre Merkuro Calendario (o KOrganizer, se c'e' ancora).
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgcalendar #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    property date now: new Date()
    Timer { interval: 60000; running: true; repeat: true; onTriggered: { root.now = new Date(); cal.today = root.now } }
    // mese mostrato e giorno scelto (null = oggi e prossimi impegni)
    property date view: new Date(now.getFullYear(), now.getMonth(), 1)
    property var selected: null
    readonly property bool onToday: view.getFullYear() === now.getFullYear() && view.getMonth() === now.getMonth()
    function shift(n) { view = new Date(view.getFullYear(), view.getMonth() + n, 1); selected = null; cal.displayedDate = view; reads = 0 }
    function goToday() { view = new Date(now.getFullYear(), now.getMonth(), 1); selected = null; cal.displayedDate = now; reads = 0 }
    function pick(d) {
        const day = new Date(view.getFullYear(), view.getMonth(), d)
        const isNow = day.toDateString() === now.toDateString()
        selected = (isNow || (selected && selected.toDateString() === day.toDateString())) ? null : day
        read()
    }
    // il giorno in alto torna a oggi dopo un po'
    Timer { interval: 30000; running: root.selected !== null || !root.onToday; onTriggered: root.goToday() }
    P5Support.DataSource { id: launcher; engine: "executable"; onNewData: s => disconnectSource(s) }
    function openOrganizer() { launcher.connectSource("setsid -f python3 \"$HOME/.local/share/mochaglass-tools/mt.py\" calendario # " + Date.now()) }

    PlasmaCalendar.EventPluginsManager { id: plugins; enabledPlugins: ["pimevents", "holidaysevents"] }
    PlasmaCalendar.Calendar {
        id: cal; days: 7; weeks: 6; firstDayOfWeek: 1; today: root.now
        Component.onCompleted: cal.daysModel.setPluginsManager(plugins)
    }

    readonly property var weekdays: [1, 2, 3, 4, 5, 6, 0].map(g => Qt.locale(Lingua.regione()).dayName(g, Locale.NarrowFormat).toUpperCase())
    // celle del mese: null per i giorni fuori mese (restano vuote, come nei widget moderni)
    readonly property var cells: {
        const y = view.getFullYear(), m = view.getMonth()
        const first = (new Date(y, m, 1).getDay() + 6) % 7
        const n = new Date(y, m + 1, 0).getDate()
        const out = []
        for (let i = 0; i < first; i++) out.push(null)
        for (let d = 1; d <= n; d++) out.push(d)
        while (out.length % 7) out.push(null)
        return out
    }
    // promemoria («ricordami …»): letti da qui, perché il calendario di KDE può non essere installato
    property var promemoria: []
    MgRun.DataSource {
        engine: "executable"; interval: 60000
        connectedSources: ["python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' promemoria"]
        onNewData: (s, d) => { try { root.promemoria = JSON.parse(d["stdout"] || "[]").map(r => ({ title: r.text, isAllDay: false, startDateTime: new Date(r.at * 1000), eventColor: "" })); root.read() } catch (e) { } }
    }
    function eventi(d) {
        const e = Array.from(cal.daysModel.eventsForDate(d) || []), g = d.toDateString()
        for (const r of root.promemoria)
            if (r.startDateTime.toDateString() === g && !e.some(x => x.title === r.title)) e.push(r)
        return e.sort((a, b) => (b.isAllDay ? 1 : 0) - (a.isAllDay ? 1 : 0) || a.startDateTime - b.startDateTime)
    }
    property var events: []
    property int maxEvents: 3                 // quanti impegni ci stanno: lo decide il widget in base allo spazio
    onMaxEventsChanged: read()
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: read()
    property var eventDays: ({})
    function read() {
        const list = [], marks = {}
        const y = view.getFullYear(), m = view.getMonth()
        for (let d = 1; d <= 31; d++) {
            const day = new Date(y, m, d)
            if (day.getMonth() !== m) break
            if (root.eventi(day).length) marks[d] = true
        }
        if (selected) {
            for (const e of root.eventi(selected).slice(0, root.maxEvents))
                list.push({ when: e.isAllDay ? Lingua.t("Tutto il giorno") : Qt.formatTime(e.startDateTime, "HH:mm"), title: e.title, time: "",
                            color: e.eventColor && e.eventColor !== "" ? e.eventColor : acc.color })
            events = list; eventDays = marks
            return
        }
        for (let i = 0; i < 31 && list.length < root.maxEvents; i++) {
            const day = new Date(now.getFullYear(), now.getMonth(), now.getDate() + i)
            for (const e of root.eventi(day)) {
                if (list.length >= root.maxEvents) break
                // passato da più di mezz'ora: lascia il posto a quello che deve venire
                const fine = e.endDateTime && e.endDateTime > e.startDateTime ? e.endDateTime : e.startDateTime
                if (!e.isAllDay && new Date() - fine > 1800000) continue
                list.push({ when: i === 0 ? Lingua.t("Oggi") : i === 1 ? Lingua.t("Domani") : day.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("ddd d MMM")),
                            title: e.title, time: e.isAllDay ? "" : Qt.formatTime(e.startDateTime, "HH:mm"),
                            color: e.eventColor && e.eventColor !== "" ? e.eventColor : acc.color })
            }
        }
        events = list; eventDays = marks
        suggerisci()
    }
    // suggerimento: il prossimo impegno di oggi poco prima che inizi; la sera, a che ora parte domani
    property var suggerimento: ({})
    function suggerisci() {
        const t = new Date()
        const avviso = (root.opt.avviso !== undefined ? root.opt.avviso : 15) * 60000
        const timed = d => root.eventi(d).filter(e => !e.isAllDay).sort((a, b) => a.startDateTime - b.startDateTime)
        if (root.opt.consigli !== false && avviso > 0) {
            const prossimo = timed(t).find(e => e.startDateTime > t && e.startDateTime - t <= avviso)
            if (prossimo) {
                const min = Math.max(1, Math.round((prossimo.startDateTime - t) / 60000))
                suggerimento = { id: "ev" + prossimo.startDateTime + prossimo.title, testo: Lingua.t("Tra %1 min: %2", min, prossimo.title), icona: "appointment-soon",
                                 azione: { etichetta: Lingua.t("Apri"), tipo: "calendario", arg: "" } }
                return
            }
        }
        if (root.opt.consigli !== false && t.getHours() >= 19) {
            const domani = new Date(t.getFullYear(), t.getMonth(), t.getDate() + 1)
            const primo = timed(domani)[0]
            if (primo) {
                suggerimento = { id: "dom" + primo.startDateTime, testo: Lingua.t("Domani si parte alle %1: %2", Qt.formatTime(primo.startDateTime, "HH:mm"), primo.title),
                                 icona: "view-calendar-day" }
                return
            }
        }
        suggerimento = {}
    }
    property int reads: 0
    Timer { interval: root.reads < 6 ? 2500 : 60000; running: true; repeat: true; triggeredOnStart: true; onTriggered: { root.read(); root.reads++ } }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    onOptChanged: suggerisci()
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › Calendario)
        Hint { card: card; manuale: root.suggerimento
               gestisci: (tipo, arg) => { root.openOrganizer(); return true } }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 300; Layout.minimumHeight: 310
        Layout.preferredWidth: 382; Layout.preferredHeight: 380
        // largo: il mese tiene la sua forma a sinistra, a destra c'e' l'agenda
        readonly property bool wide: width >= height * 1.45 && width >= 560
        scale: wide ? Math.min(1.5, (height - 18) / 380) : Math.min((width - 18) / 364, (height - 18) / 380)
        tint: acc.color
        readonly property real s: scale
        Binding {
            target: root; property: "maxEvents"
            value: card.wide ? Math.max(3, Math.floor((card.height - 18 - 70 * card.s) / (46 * card.s)))
                             : 3 + Math.max(0, Math.floor(((card.height - 18) - 380 * card.s) / (60 * card.s)))
        }
        Item { id: leftArea; anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
               width: card.wide ? 332 * card.s : parent.width }

        // in alto: giorno grande e impegni
        Item {
            id: top; anchors.left: parent.left; anchors.right: leftArea.right; anchors.top: parent.top
            height: Math.max(day.implicitHeight, card.wide ? 0 : evCol.implicitHeight + 4 * card.s)
            readonly property date shown: root.selected || root.now
            Column {
                id: day; anchors.left: parent.left; anchors.top: parent.top
                Txt {
                    text: top.shown.toLocaleDateString(Qt.locale(Lingua.regione()), "dddd").toUpperCase(); color: acc.color
                    size: 12 * card.s; font.weight: Font.Bold; font.letterSpacing: 1 * card.s
                }
                Txt { text: top.shown.getDate(); display: true; size: 50 * card.s; font.weight: Font.DemiBold; lineHeight: 0.9 }
            }
            Column {
                id: evCol
                visible: !card.wide
                anchors.left: day.right; anchors.leftMargin: 18 * card.s; anchors.right: parent.right; anchors.top: parent.top
                anchors.topMargin: 4 * card.s
                spacing: 6 * card.s
                Txt { visible: root.events.length === 0; width: parent.width; wrapMode: Text.WordWrap; size: 12.5 * card.s; alpha: 0.6
                      text: root.selected ? Lingua.t("Niente in programma") : Lingua.t("Nessun impegno in arrivo") }
                Repeater {
                    model: root.events
                    Item {
                      required property var modelData
                      width: parent.width; height: ev.implicitHeight
                      Press { anchors.fill: parent; radius: 6 * card.s; onClicked: root.openOrganizer() }
                      Row {
                        id: ev
                        readonly property var modelData: parent.modelData
                        width: parent.width; spacing: 8 * card.s
                        Rectangle { width: 3 * card.s; height: 30 * card.s; radius: width / 2; color: ev.modelData.color }
                        Column {
                            width: parent.width - 11 * card.s
                            Txt { width: parent.width; text: ev.modelData.title; size: 12.5 * card.s; font.weight: Font.DemiBold }
                            Txt { width: parent.width; text: ev.modelData.when + (ev.modelData.time ? " · " + ev.modelData.time : ""); size: 12 * card.s; alpha: 0.6 }
                        }
                    }
                    }
                }
            }
        }
        // mese: nome (clic = torna a oggi) e frecce
        RowLayout {
            id: monthBar
            anchors.left: parent.left; anchors.right: leftArea.right; anchors.top: top.bottom; anchors.topMargin: 6 * card.s
            height: 24 * card.s
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                Txt { id: mname; anchors.verticalCenter: parent.verticalCenter; text: root.view.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("MMMM yyyy"))
                      size: 12.5 * card.s; font.weight: Font.DemiBold; font.capitalization: Font.Capitalize; alpha: root.onToday ? 0.75 : 1 }
                Txt { anchors.left: mname.right; anchors.leftMargin: 8 * card.s; anchors.verticalCenter: parent.verticalCenter
                      visible: !root.onToday || root.selected !== null; text: Lingua.t("Oggi"); color: acc.color; size: 12 * card.s; font.weight: Font.Bold }
                Press { anchors.fill: parent; anchors.rightMargin: parent.width - mname.width - 50 * card.s; radius: 6 * card.s; onClicked: root.goToday() }
            }
            Repeater {
                model: [["go-previous", -1], ["go-next", 1]]
                Item {
                    required property var modelData
                    Layout.preferredWidth: 24 * card.s; Layout.preferredHeight: 24 * card.s
                    Glyph { anchors.centerIn: parent; name: parent.modelData[0] + "-symbolic"; width: 12 * card.s; height: width }
                    Press { anchors.fill: parent; radius: width / 2; pad: 0; onClicked: root.shift(parent.modelData[1]) }
                }
            }
        }
        GridLayout {
            anchors.left: parent.left; anchors.right: leftArea.right; anchors.top: monthBar.bottom; anchors.bottom: parent.bottom
            anchors.topMargin: 4 * card.s
            columns: 7; rowSpacing: 0; columnSpacing: 0
            Repeater {
                model: root.weekdays
                Txt {
                    required property string modelData
                    required property int index
                    Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter
                    text: modelData; size: 12 * card.s; font.weight: Font.DemiBold; alpha: index >= 5 ? 0.72 : 0.9
                }
            }
            Repeater {
                model: root.cells
                Item {
                    required property var modelData
                    required property int index
                    readonly property bool isToday: root.onToday && modelData === root.now.getDate()
                    readonly property bool isSel: root.selected !== null && modelData === root.selected.getDate()
                                                  && root.selected.getMonth() === root.view.getMonth()
                    Layout.fillWidth: true; Layout.fillHeight: true
                    Rectangle {
                        anchors.centerIn: parent; width: 28 * card.s; height: width; radius: width / 2
                        color: parent.isToday ? acc.color : "transparent"; visible: parent.isToday || parent.isSel
                        border.width: parent.isSel && !parent.isToday ? 1.5 * card.s : 0; border.color: acc.color
                    }
                    Press { anchors.centerIn: parent; width: 28 * card.s; height: width; radius: width / 2; pad: 0
                            visible: modelData !== null; onClicked: root.pick(modelData) }
                    Txt {
                        anchors.centerIn: parent; text: modelData === null ? "" : modelData
                        size: 13 * card.s; font.weight: parent.isToday ? Font.Bold : Font.Medium
                        color: parent.isToday ? "#11111b" : Qt.rgba(1, 1, 1, index % 7 >= 5 ? 0.72 : 0.95)
                    }
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter; anchors.top: parent.verticalCenter; anchors.topMargin: 10 * card.s
                        width: 4 * card.s; height: width; radius: width / 2; color: acc.color
                        visible: modelData !== null && !parent.isToday && !!root.eventDays[modelData]
                    }
                }
            }
        }

        // ---- largo: agenda a destra ----
        Rectangle {
            visible: card.wide
            anchors.left: leftArea.right; anchors.leftMargin: 20 * card.s
            anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
            radius: 18 * card.s; color: Qt.rgba(1, 1, 1, 0.05)
            Column {
                anchors.fill: parent; anchors.margins: 14 * card.s; spacing: 8 * card.s
                Txt { text: root.selected ? root.selected.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("dddd d MMMM")) : Lingua.t("Prossimi impegni")
                      size: 13 * card.s; font.weight: Font.DemiBold; font.capitalization: root.selected ? Font.Capitalize : Font.MixedCase }
                Txt { visible: root.events.length === 0; width: parent.width; wrapMode: Text.WordWrap; size: 12.5 * card.s; alpha: 0.6
                      text: root.selected ? Lingua.t("Niente in programma") : Lingua.t("Nessun impegno nel prossimo mese") }
                Repeater {
                    model: root.events
                    Item {
                        id: ag
                        required property var modelData
                        required property int index
                        // il giorno si scrive solo quando cambia rispetto all'impegno sopra
                        readonly property bool newDay: index === 0 || root.events[index - 1].when !== modelData.when
                        width: parent.width; height: agRow.implicitHeight + (newDay && !root.selected ? 0 : 0)
                        Press { anchors.fill: parent; radius: 8 * card.s; onClicked: root.openOrganizer() }
                        Row {
                            id: agRow; width: parent.width; spacing: 10 * card.s
                            Txt { width: 74 * card.s; text: root.selected ? "" : (ag.newDay ? ag.modelData.when : ""); size: 12 * card.s
                                  color: acc.color; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter; visible: !root.selected }
                            Rectangle { width: 3 * card.s; height: 36 * card.s; radius: width / 2; color: ag.modelData.color }
                            Column {
                                anchors.verticalCenter: parent.verticalCenter
                                width: parent.width - (root.selected ? 13 : 87) * card.s
                                Txt { width: parent.width; text: ag.modelData.title; size: 13 * card.s; font.weight: Font.DemiBold }
                                Txt { width: parent.width; size: 12 * card.s; alpha: 0.6
                                      text: root.selected ? ag.modelData.when : (ag.modelData.time || Lingua.t("Tutto il giorno")) }
                            }
                        }
                    }
                }
            }
        }
    }
}
