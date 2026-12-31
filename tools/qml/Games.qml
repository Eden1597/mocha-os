import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Effects
import Mocha
import "Lingua.js" as Lingua

// Mocha Giochi — a tutto schermo. Frecce/croce: scegli · Invio/A: gioca · Esc/B: esci · scrivi per cercare.
Window {
    id: win
    width: 1600; height: 900
    visible: true
    visibility: Window.FullScreen
    color: Theme.crust
    title: Lingua.t("Mocha Giochi")

    property var all: api.games()
    property string filter: "recenti"
    property string query: ""
    function store() { api.apriStore(); Qt.quit() }
    property var shown: {
        let l = all.filter(g => query === "" || g.name.toLowerCase().indexOf(query.toLowerCase()) >= 0)
        if (filter === "installati") l = l.filter(g => g.installed)
        if (filter === "az") l = l.slice().sort((a, b) => a.name.localeCompare(b.name))
        return l
    }
    property var cur: shown.length ? shown[Math.min(list.currentIndex, shown.length - 1)] : null

    // sfondo: immagine grande del gioco scelto, sfocata e scurita, con dissolvenza
    Item {
        anchors.fill: parent
        Image {
            id: hero; anchors.fill: parent
            source: cur && (cur.hero || cur.cover) ? "image://blur/" + (cur.hero || cur.cover).replace("file://", "") : ""
            fillMode: Image.PreserveAspectCrop; asynchronous: true
            opacity: status === Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } }
        }
        Rectangle { anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(0.07, 0.07, 0.11, 0.15) }
                GradientStop { position: 0.55; color: Qt.rgba(0.07, 0.07, 0.11, 0.55) }
                GradientStop { position: 1.0; color: Theme.crust }
            }
        }
    }

    // intestazione: filtri, ricerca, orologio
    RowLayout {
        id: top
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 48 }
        spacing: 10
        Txt { text: Lingua.t("Giochi"); size: 30; display: true; font.weight: Font.Bold }
        Item { width: 18 }
        Repeater {
            model: [["recenti", Lingua.t("Recenti")], ["installati", Lingua.t("Installati")], ["az", Lingua.t("Tutti A–Z")]]
            Btn { required property var modelData; text: modelData[1]; selected: win.filter === modelData[0]
                  onClicked: { win.filter = modelData[0]; list.currentIndex = 0 } }
        }
        Item { Layout.fillWidth: true }
        Rectangle {
            visible: win.query !== ""
            implicitWidth: qt.implicitWidth + 36; implicitHeight: 40; radius: 20; color: Qt.rgba(1, 1, 1, 0.1)
            Txt { id: qt; anchors.centerIn: parent; text: Lingua.t("Cerca: %1", win.query); size: 15 }
        }
        Txt { id: clock; size: 18; alpha: 0.8; text: Qt.formatTime(new Date(), "HH:mm")
              Timer { interval: 10000; running: true; repeat: true; onTriggered: clock.text = Qt.formatTime(new Date(), "HH:mm") } }
        Btn { text: Lingua.t("Esci"); onClicked: Qt.quit() }
    }

    // scheda del gioco scelto
    ColumnLayout {
        anchors { left: parent.left; right: parent.right; bottom: list.top; margins: 48; bottomMargin: 36 }
        spacing: 12
        visible: cur !== null
        Item {
            Layout.preferredHeight: 130; Layout.fillWidth: true
            Image { id: logo; anchors.left: parent.left; anchors.bottom: parent.bottom
                    height: 130; width: Math.min(560, parent.width); fillMode: Image.PreserveAspectFit
                    horizontalAlignment: Image.AlignLeft; verticalAlignment: Image.AlignBottom
                    source: cur ? cur.logo : ""; visible: status === Image.Ready }
            Txt { anchors.bottom: parent.bottom; visible: !logo.visible; width: parent.width
                  text: cur ? cur.name : ""; size: 54; display: true; font.weight: Font.Bold; wrapMode: Text.WordWrap; maximumLineCount: 2 }
        }
        RowLayout {
            spacing: 22
            Txt { text: cur ? (cur.installed ? Lingua.t("● Installato") : Lingua.t("○ Non installato")) : ""; size: 15; color: cur && cur.installed ? Theme.green : Theme.subtext }
            Txt { text: cur && cur.hours ? "⏱  " + cur.hours : ""; size: 15; alpha: 0.85 }
            Txt { text: cur ? Lingua.t("Ultima partita: %1", cur.ago) : ""; size: 15; alpha: 0.85 }
        }
        RowLayout {
            spacing: 12
            Btn { id: playBtn; text: cur && cur.installed ? Lingua.t("▶  Gioca") : Lingua.t("Installa"); primary: true; size: 17; implicitHeight: 52; implicitWidth: 180
                  onClicked: win.launch() }
            Btn { text: Lingua.t("Apri in Steam"); implicitHeight: 52; onClicked: { api.store(cur.appid); Qt.quit() } }
        }
    }
    function launch() { if (!cur) return; api.play(cur.appid, cur.installed); Qt.quit() }

    // carosello delle copertine
    ListView {
        id: list
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: 56 }
        height: 330
        orientation: ListView.Horizontal
        leftMargin: 48; rightMargin: 48; spacing: 18
        model: win.shown
        focus: true
        highlightMoveDuration: 220
        preferredHighlightBegin: 48; preferredHighlightEnd: 48 + 220; highlightRangeMode: ListView.ApplyRange
        clip: false
        delegate: Item {
            id: d
            required property var modelData
            required property int index
            readonly property bool sel: ListView.isCurrentItem
            width: 200; height: 300; y: list.height - height - 10
            z: sel ? 2 : 1
            // ombra (o alone d'accento per il gioco scelto)
            Rectangle {
                anchors.fill: card; radius: 18; color: Theme.crust; scale: card.scale; transformOrigin: Item.Bottom
                layer.enabled: true
                layer.effect: MultiEffect { shadowEnabled: true; shadowColor: d.sel ? Theme.alpha(Theme.accent, 0.75) : "#aa000000"
                                            shadowBlur: 1.0; shadowVerticalOffset: d.sel ? 10 : 6; autoPaddingEnabled: true }
            }
            Rectangle {
                id: card
                anchors.fill: parent
                radius: 18; color: Theme.surface0
                scale: d.sel ? 1.1 : (ma.containsMouse ? 1.04 : 1)
                transformOrigin: Item.Bottom
                Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
                Image {
                    id: cov; anchors.fill: parent
                    source: (d.modelData.cover || d.modelData.hero) ? "image://round/" + (d.modelData.cover || d.modelData.hero).replace("file://", "") : ""
                    asynchronous: true; sourceSize.width: 400; sourceSize.height: 600
                    opacity: d.modelData.installed ? 1 : 0.55
                }
                // senza copertina verticale: nome sopra all'immagine larga
                Rectangle { anchors.fill: parent; radius: 18; visible: !d.modelData.cover; color: Qt.rgba(0.07, 0.07, 0.11, 0.55)
                    Txt { anchors.fill: parent; anchors.margins: 14; text: d.modelData.name; size: 17; font.weight: Font.DemiBold
                          wrapMode: Text.WordWrap; verticalAlignment: Text.AlignBottom; elide: Text.ElideRight } }
                Rectangle { anchors.fill: parent; radius: 18; color: "transparent"; border.width: d.sel ? 3 : 1
                            border.color: d.sel ? Theme.accent : Qt.rgba(1, 1, 1, 0.08) }
            }
            MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true
                        onClicked: { if (d.sel) win.launch(); else list.currentIndex = d.index } }
        }
        Keys.onReturnPressed: win.all.length ? win.launch() : win.store()
        Keys.onEnterPressed: win.all.length ? win.launch() : win.store()
        Keys.onEscapePressed: { if (win.query !== "") win.query = ""; else Qt.quit() }
        Keys.onUpPressed: if (win.shown.length) playBtn.forceActiveFocus()
        Keys.onPressed: e => {
            if (e.key === Qt.Key_Backspace) { win.query = win.query.slice(0, -1); currentIndex = 0; e.accepted = true }
            else if (e.text.length === 1 && e.text.match(/[\w\s'.:-]/) && e.modifiers === Qt.NoModifier) {
                win.query += e.text; currentIndex = 0; e.accepted = true }
        }
    }
    Shortcut { sequence: "Escape"; enabled: !list.activeFocus; onActivated: list.forceActiveFocus() }      // da «Gioca» si torna ai giochi
    Shortcut { sequence: "Down"; enabled: !list.activeFocus; onActivated: list.forceActiveFocus() }
    Shortcut { sequence: "Tab"; onActivated: win.filter = win.filter === "recenti" ? "installati" : win.filter === "installati" ? "az" : "recenti" }

    Txt {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 18 }
        text: win.all.length === 0 ? Lingua.t("Invio  apri Mocha Store      Esc  esci") : Lingua.t("←  →  scegli      Invio  gioca      Tab  filtro      scrivi per cercare      Esc  esci")
        size: 13; alpha: 0.6
    }
    Column {
        anchors.centerIn: parent; spacing: 12; visible: win.shown.length === 0
        Txt { anchors.horizontalCenter: parent.horizontalCenter; size: 22; font.weight: Font.Bold
              text: win.all.length === 0 ? Lingua.t("Ancora nessun gioco") : win.query !== "" ? Lingua.t("Nessun gioco trovato") : Lingua.t("Qui non c'è niente") }
        Txt { anchors.horizontalCenter: parent.horizontalCenter; size: 15; alpha: 0.72
              text: win.all.length === 0 ? Lingua.t("Installa Steam e accedi: i tuoi giochi compaiono qui.") : win.query !== "" ? Lingua.t("Premi Esc per togliere la ricerca, o Tab per cambiare elenco.") : Lingua.t("Premi Tab per cambiare elenco.") }
        Btn { anchors.horizontalCenter: parent.horizontalCenter; visible: win.all.length === 0; primary: true; text: Lingua.t("Apri Mocha Store")
              onClicked: win.store() }
    }
}
