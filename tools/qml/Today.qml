import QtQuick
import QtQuick.Layouts
import org.kde.plasma.workspace.calendar as PlasmaCalendar
import Mocha

// Oggi — al primo accesso del mattino: saluto, meteo, impegni, cose da fare, aggiornamenti, musica.
Window {
    id: win
    width: 1000; height: 640
    visible: true
    color: "transparent"
    title: "Oggi"
    flags: Qt.Window | Qt.FramelessWindowHint
    property var head: api.head()
    property var w: ({})
    property int updates: -1
    property var todo: api.todo()
    property var music: api.music()
    property var events: []
    Component.onCompleted: api.load()
    Connections { target: api
        function onWeatherReady(j) { win.w = j }
        function onUpdatesReady(n) { win.updates = n } }
    Shortcut { sequences: ["Escape", "Return"]; onActivated: Qt.quit() }

    PlasmaCalendar.EventPluginsManager { id: plugins; enabledPlugins: ["pimevents", "holidaysevents"] }
    PlasmaCalendar.Calendar { id: cal; days: 7; weeks: 6; firstDayOfWeek: 1; today: new Date()
        Component.onCompleted: daysModel.setPluginsManager(plugins) }
    Timer { interval: 2500; running: true; repeat: true; property int n: 0
        onTriggered: {
            const d = new Date(), out = []
            for (let i = 0; i < 2; i++) {
                const day = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i)
                for (const e of (cal.daysModel.eventsForDate(day) || []))
                    out.push({ when: i === 0 ? (e.isAllDay ? "Oggi" : Qt.formatTime(e.startDateTime, "HH:mm")) : "Domani",
                               title: e.title, color: e.eventColor })
            }
            for (const r of api.reminders())
                if (!out.some(e => e.title === r.title)) out.push(r)
            win.events = out.slice(0, 4)
            if (++n >= 3) stop()
        } }

    component Tile: Glass {
        id: tile
        property string label
        default property alias body: col.data
        opacityLevel: 0.9; padding: 22
        ColumnLayout { id: col; anchors.fill: parent; spacing: 10
            Txt { text: tile.label; size: 12; alpha: 0.6; font.weight: Font.Medium; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 } }
    }

    Item {
        anchors.fill: parent; anchors.margins: 12
        opacity: 0; scale: 0.97
        Component.onCompleted: { opacity = 1; scale = 1 }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }

        GridLayout {
            anchors.fill: parent
            columns: 3; rowSpacing: 14; columnSpacing: 14
            // saluto + meteo (doppia larghezza)
            Glass {
                Layout.columnSpan: 2; Layout.fillWidth: true; Layout.preferredHeight: 210
                opacityLevel: 0.9; padding: 28; strength: 0.22
                RowLayout {
                    anchors.fill: parent; spacing: 20
                    ColumnLayout { Layout.fillWidth: true; spacing: 6
                        Txt { text: win.head.hello; size: 34; display: true; font.weight: Font.Bold; Layout.fillWidth: true; elide: Text.ElideRight }
                        Txt { text: win.head.date; size: 16; alpha: 0.75 }
                        Item { Layout.fillHeight: true }
                        Txt { visible: !!win.w.text; size: 14; alpha: 0.85; Layout.fillWidth: true; wrapMode: Text.WordWrap
                              text: win.w.text ? win.w.text + (win.w.days && win.w.days.length ? " · max " + win.w.days[0].max + "° min " + win.w.days[0].min + "°" : "") : "" }
                    }
                    ColumnLayout { spacing: 0; visible: win.w.temp !== undefined
                        Ico { name: win.w.icon || "weather-none-available"; px: 84; Layout.alignment: Qt.AlignHCenter }
                        Txt { text: (win.w.temp !== undefined ? win.w.temp : "") + "°"; size: 44; display: true; font.weight: Font.Light; Layout.alignment: Qt.AlignHCenter }
                    }
                }
            }
            Tile {
                label: "Aggiornamenti"; Layout.fillWidth: true; Layout.preferredHeight: 210
                Txt { text: win.updates === -2 ? "Controllo non riuscito" : win.updates < 0 ? "Controllo…" : win.updates === 0 ? "Tutto aggiornato" : win.updates + (win.updates === 1 ? " aggiornamento" : " aggiornamenti")
                      size: 20; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Txt { text: win.updates === -2 ? "Sei collegato a Internet? Riprovo la prossima volta." : win.updates < 0 ? "Guardo se ci sono novità…" : win.updates > 0 ? "Installali quando vuoi da Mocha Store." : "Il sistema è a posto."; size: 13; alpha: 0.65; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Item { Layout.fillHeight: true }
                Btn { visible: win.updates > 0; text: "Apri lo Store"; onClicked: { api.launch("store"); Qt.quit() } }
            }
            Tile {
                label: "Impegni"; Layout.fillWidth: true; Layout.fillHeight: true
                Repeater { model: win.events
                    delegate: RowLayout { required property var modelData; spacing: 10; Layout.fillWidth: true
                        Rectangle { width: 4; height: 30; radius: 2; color: modelData.color && modelData.color !== "" ? modelData.color : Theme.accent }
                        ColumnLayout { spacing: 0; Layout.fillWidth: true
                            Txt { text: modelData.title; size: 14; elide: Text.ElideRight; Layout.fillWidth: true }
                            Txt { text: modelData.when; size: 12; alpha: 0.6 } } } }
                Txt { visible: win.events.length === 0; text: "Niente in agenda oggi e domani."; size: 14; alpha: 0.7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Item { Layout.fillHeight: true }
            }
            Tile {
                label: "Da fare"; Layout.fillWidth: true; Layout.fillHeight: true
                Repeater { model: win.todo
                    delegate: RowLayout { required property var modelData; spacing: 10; Layout.fillWidth: true
                        Rectangle { width: 16; height: 16; radius: 8; color: "transparent"; border.width: 2; border.color: Theme.overlay }
                        Txt { text: modelData.text; size: 14; elide: Text.ElideRight; Layout.fillWidth: true } } }
                Txt { visible: win.todo.length === 0; text: "Nessuna nota in sospeso."; size: 14; alpha: 0.7 }
                Item { Layout.fillHeight: true }
                Txt { text: "Apri le note"; size: 13; color: Theme.accent
                      MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { api.launch("note"); Qt.quit() } } }
            }
            Tile {
                label: "Musica"; Layout.fillWidth: true; Layout.fillHeight: true
                Rectangle {     // copertina del brano, se il lettore la dà
                    visible: !!win.music.art; Layout.fillWidth: true; Layout.preferredHeight: width * 0.62; Layout.bottomMargin: 6
                    radius: 16; clip: true; color: Qt.rgba(1, 1, 1, 0.05)
                    Image { anchors.fill: parent; source: win.music.art || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true
                            opacity: status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } } }
                }
                Txt { visible: !!win.music.title; text: win.music.title || ""; size: 16; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                Txt { visible: !!win.music.artist; text: win.music.artist || ""; size: 13; alpha: 0.65; elide: Text.ElideRight; Layout.fillWidth: true }
                Txt { visible: !win.music.title; text: "Nessun brano in sospeso."; size: 14; alpha: 0.7 }
                Item { Layout.fillHeight: true }
                Btn { visible: !!win.music.title; text: "▶  Riprendi"; primary: true; onClicked: { api.play(win.music.bus); Qt.quit() } }
            }
            RowLayout {
                Layout.columnSpan: 3; Layout.fillWidth: true
                Txt { text: "Questa schermata compare al primo accesso del mattino · Meta+Alt+O per riaprirla"; size: 12; alpha: 0.6; Layout.fillWidth: true }
                Btn { text: "Iniziamo"; primary: true; onClicked: Qt.quit() }
            }
        }
    }
}
