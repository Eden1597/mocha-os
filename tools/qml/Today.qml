import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Mocha

// «Giornata»: in alto quello che stavi facendo, con «Riprendi»; sotto la giornata di oggi, impegni, cose da fare e musica.
// Un riquadro senza contenuto non compare. Si apre da sola al primo accesso del mattino.
Window {
    id: win
    width: 820; height: misura.alta
    visible: true
    color: "transparent"
    title: "Giornata"
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property var head: api.head()
    readonly property var r: api.ripresa()
    readonly property var g: api.giorno()
    readonly property string acqua: api.acqua()
    property var w: ({})
    property int updates: -1
    property var todo: api.todo()
    property var music: ({})
    property var events: []
    readonly property bool puoi: !!r.titolo
    readonly property real t0: g.segments.length ? g.segments[0].start : 0
    readonly property real t1: g.segments.length ? Math.max(g.segments[g.segments.length - 1].end, t0 + 60) : 1
    function ora(t) { return Qt.formatTime(new Date(t * 1000), "HH:mm") }
    function apri(cosa) { api.launch(cosa); if (cosa !== "iltuomocha") Qt.quit() }       // «Il tuo Mocha» è a tutto schermo: chiuso quello, si torna qui
    Component.onCompleted: api.load()
    Connections { target: api
        function onWeatherReady(j) { win.w = j }
        function onUpdatesReady(n) { win.updates = n }
        function onMusicReady(m) { win.music = m } }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    Loader { id: cal; asynchronous: true; active: false; source: "GiornataEventi.qml" }
    Timer { interval: 60; running: true; onTriggered: cal.active = true }      // prima il disegno della finestra
    Timer { interval: 700; running: true; repeat: true; triggeredOnStart: true; property int n: 0      // il calendario di KDE arriva un po' alla volta
        onTriggered: {
            const d = new Date(), out = []
            // in ordine di orario, con i giorni interi in testa; ciò che è passato da più di mezz'ora lascia il posto al resto
            const metti = (i, tutto, inizio, fine, titolo) => {
                if ((tutto || d - fine <= 1800000) && !out.some(e => e.title === titolo))
                    out.push({ i: i, at: tutto ? 0 : inizio.getTime(), title: titolo, when: (i === 0 ? "Oggi" : "Domani") + (tutto ? "" : " alle " + Qt.formatTime(inizio, "HH:mm")) }) }
            for (let i = 0; i < 2; i++) {
                const day = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i)
                for (const e of (cal.item ? cal.item.del(day) : []))
                    metti(i, e.isAllDay, e.startDateTime, e.endDateTime > e.startDateTime ? e.endDateTime : e.startDateTime, e.title)
            }
            for (const p of api.reminders()) metti(p.giorno, false, new Date(p.at), new Date(p.at), p.title)
            out.sort((a, b) => a.i - b.i || a.at - b.at)
            if (JSON.stringify(out.slice(0, 3)) !== JSON.stringify(win.events)) win.events = out.slice(0, 3)
            if (cal.status === Loader.Ready || cal.status === Loader.Error) { if (++n >= 10) stop() }      // si conta da quando il calendario c'è
        } }

    component Riga: Rectangle {
        id: rg
        property string titolo; property string sotto: ""
        default property alias fine: coda.data
        Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
        RowLayout { id: coda; anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 12; spacing: 12
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Txt { Layout.fillWidth: true; text: rg.titolo; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: rg.sotto; size: 12; alpha: 0.75; textFormat: Text.PlainText } } }
    }
    component Voce: Rectangle {          // porta a un'altra finestra, che ha la freccia per tornare
        id: vc
        property string nome; property string sotto; property string cosa
        function vai() { win.apri(cosa) }
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 72; radius: 20
        color: vm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
        border.width: activeFocus ? 2 : 0; border.color: Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        activeFocusOnTab: true
        Accessible.role: Accessible.Button; Accessible.name: nome + ", " + sotto; Accessible.onPressAction: vai()
        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
        ColumnLayout { anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 16 } spacing: 2
            Txt { Layout.fillWidth: true; text: vc.nome; size: 14; font.weight: Font.DemiBold }
            Txt { Layout.fillWidth: true; text: vc.sotto; size: 12; alpha: 0.75 } }
        MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vc.vai() }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 820; serve: colonna.implicitHeight; vistaScelta: "" + win.todo.length + win.events.length }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                id: testa
                icona: "mochaglass-oggi"; titolo: "Giornata"
                sotto: win.head.date + (win.w.text ? ", " + win.w.text.charAt(0).toLowerCase() + win.w.text.slice(1) : "")
                onChiudi: Qt.quit()
                Ico { visible: win.w.temp !== undefined; name: win.w.icon || "weather-none-available"; px: 36 }
                Txt { visible: win.w.temp !== undefined; text: win.w.temp !== undefined ? win.w.temp + "°" : ""; size: 20; display: true; font.weight: Font.DemiBold; Layout.rightMargin: 8 }
            }
            Flickable {
                Layout.fillWidth: true; clip: true; boundsBehavior: Flickable.StopAtBounds
                Layout.preferredHeight: Math.min(corpo.implicitHeight, misura.tetto - 76 - testa.implicitHeight - 16)
                contentHeight: corpo.implicitHeight; interactive: contentHeight > height + 1
                ColumnLayout {
                    id: corpo
                    width: parent.width; spacing: 12
                    Protagonista {
                        sopra: win.puoi ? win.r.sopra : ""
                        titolo: win.puoi ? win.r.titolo : win.head.hello
                        sotto: win.puoi ? win.r.sotto : "Dopo un po' di lavoro, da qui riprendi da dove eri."
                        Btn { visible: win.puoi; inverso: true; primary: true; text: "Riprendi"; onClicked: { api.riprendi(win.r); Qt.quit() } }
                        Btn { inverso: true; text: win.puoi ? "Altri momenti" : "Dove eravamo"; onClicked: win.apri("dove") }
                    }
                    // la giornata in una striscia: un colore per app, i vuoti sono le pause
                    ColumnLayout {
                        visible: win.t1 - win.t0 >= 600 && win.g.segments.length > 0      // appena acceso non c'è ancora niente da raccontare
                        Layout.fillWidth: true; Layout.topMargin: 4; Layout.bottomMargin: 4; spacing: 8
                        Txt { text: "Oggi, dalle " + win.ora(win.t0) + " alle " + win.ora(win.t1) + ": " + (win.g.total || "meno di un minuto") + " al PC"; size: 13; alpha: 0.75 }
                        Rectangle {
                            id: striscia
                            Layout.fillWidth: true; implicitHeight: 24; radius: 12; color: Qt.rgba(1, 1, 1, 0.05)
                            Repeater { model: win.g.segments
                                Rectangle { required property var modelData
                                    x: (modelData.start - win.t0) / (win.t1 - win.t0) * striscia.width
                                    width: Math.max(4, (modelData.end - modelData.start) / (win.t1 - win.t0) * striscia.width - 2)
                                    height: 24; radius: Math.min(12, width / 2); color: modelData.color } }
                        }
                    }
                    GridLayout {
                        Layout.fillWidth: true; Layout.topMargin: 4; columns: 2; columnSpacing: 12; uniformCellWidths: win.events.length > 0
                        ColumnLayout {
                            visible: win.events.length > 0
                            Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignTop; spacing: 8
                            Txt { text: "Impegni"; size: 16; font.weight: Font.Bold }
                            Repeater { model: win.events
                                Riga { required property var modelData; titolo: modelData.title; sotto: modelData.when } }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignTop; spacing: 8
                            Txt { text: "Da fare"; size: 16; font.weight: Font.Bold }
                            Repeater { model: win.todo.slice(0, 2)
                                Riga { required property var modelData; titolo: modelData.text
                                    Btn { text: "Fatto"; size: 13; onClicked: { api.fatta(modelData.id); win.todo = api.todo() } } } }
                            Rectangle {
                                Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                                border.width: campo.activeFocus ? 2 : 0; border.color: Theme.accent
                                TextField {
                                    id: campo
                                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; leftPadding: 0
                                    placeholderText: "Aggiungi e premi Invio"; placeholderTextColor: Theme.alpha(Theme.text, 0.6)
                                    color: Theme.text; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo)
                                    background: null; selectionColor: Theme.alpha(Theme.accent, 0.5); ContextMenu.menu: MenuTesto { campo: campo }
                                    onAccepted: { if (text.trim() !== "") { api.nota(text); text = ""; win.todo = api.todo() } }
                                }
                            }
                        }
                    }
                    Riga {
                        visible: !!win.music.title; titolo: win.music.title || ""; sotto: win.music.artist || "Musica"
                        Btn { text: "Ascolta"; size: 13; onClicked: { api.play(win.music.bus); Qt.quit() } }
                    }
                    Riga {
                        visible: win.updates > 0; titolo: win.updates === 1 ? "1 aggiornamento pronto" : win.updates + " aggiornamenti pronti"; sotto: "Installali quando vuoi"
                        Btn { text: "Apri lo Store"; size: 13; onClicked: { api.launch("store"); Qt.quit() } }
                    }
                    RowLayout {
                        Layout.fillWidth: true; spacing: 12
                        Voce { nome: "Note"; cosa: "note"; sotto: win.todo.length === 0 ? "Niente da fare" : win.todo.length === 1 ? "1 da fare" : win.todo.length + " da fare" }
                        Voce { nome: "Settimana"; cosa: "tempo"; sotto: "Tempo d'uso" }
                        Voce { nome: "Anno"; cosa: "iltuomocha"; sotto: "Il tuo Mocha" }
                        Voce { nome: "Acqua e pause"; cosa: "benessere"; sotto: win.acqua }
                    }
                }
            }
        }
    }
}
