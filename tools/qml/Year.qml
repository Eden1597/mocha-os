import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Il tuo Mocha: una scheda per volta, a tutto schermo; ← → (o click) per scorrere, Esc per uscire.
Window {
    id: win
    visible: true
    visibility: Window.FullScreen
    color: Theme.crust
    title: Lingua.t("Il tuo Mocha")
    property int i: 0
    readonly property var cards: api.cards
    readonly property var c: cards[i] || ({})
    function next() { if (i < cards.length - 1) i++; else Qt.quit() }
    function prev() { if (i > 0) i-- }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    Shortcut { sequences: ["Right", "Space", "Return"]; onActivated: win.next() }
    Shortcut { sequence: "Left"; onActivated: win.prev() }
    MouseArea { anchors.fill: parent; onClicked: m => m.x < width / 3 ? win.prev() : win.next() }

    // sfondo: due bolle di colore che si spostano a ogni scheda
    Rectangle {
        width: win.width * 0.9; height: width; radius: width / 2; opacity: 0.35
        x: win.width * (win.i % 2 ? 0.45 : -0.2); y: win.height * (win.i % 3 ? -0.3 : 0.25)
        gradient: Gradient { GradientStop { position: 0; color: Theme.accent } GradientStop { position: 1; color: "transparent" } }
        Behavior on x { NumberAnimation { duration: Theme.ms(900); easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: Theme.ms(900); easing.type: Easing.OutCubic } }
    }
    Rectangle {
        width: win.width * 0.6; height: width; radius: width / 2; opacity: 0.22
        x: win.width * (win.i % 2 ? -0.1 : 0.6); y: win.height * (win.i % 2 ? 0.4 : -0.1)
        gradient: Gradient { GradientStop { position: 0; color: Theme.mauve } GradientStop { position: 1; color: "transparent" } }
        Behavior on x { NumberAnimation { duration: Theme.ms(1100); easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: Theme.ms(1100); easing.type: Easing.OutCubic } }
    }
    Image {
        anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
        source: win.c.image ? "file://" + win.c.image : ""; opacity: status === Image.Ready ? 0.28 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(600) } }
    }

    // barre di avanzamento in alto
    Row {
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: 28 }
        spacing: 6
        Repeater {
            model: win.cards.length
            Rectangle { required property int index
                width: (parent.width - (win.cards.length - 1) * 6) / win.cards.length; height: 4; radius: 2
                color: index <= win.i ? Theme.accent : Qt.rgba(1, 1, 1, 0.15)
                Behavior on color { ColorAnimation { duration: Theme.ms(300) } } }
        }
    }

    // la scheda
    Item {
        id: card
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.7, 1100); height: content.implicitHeight
        property int shown: win.i
        onShownChanged: enter.restart()
        ParallelAnimation { id: enter
            NumberAnimation { target: card; property: "opacity"; from: 0; to: 1; duration: Theme.ms(450) }
            NumberAnimation { target: card; property: "anchors.verticalCenterOffset"; from: 40; to: 0; duration: Theme.ms(550); easing.type: Easing.OutCubic } }
        ColumnLayout {
            id: content
            width: parent.width; spacing: 10
            Txt { visible: win.c.kind === "list"; text: win.c.title || ""; size: 56; font.weight: Font.Bold }
            RowLayout {
                visible: win.c.kind !== "list"
                spacing: 18
                Txt { text: win.c.big || ""; size: win.c.kind === "intro" ? 170 : 150; font.weight: Font.Black; color: Theme.accent }
                Txt { visible: !!win.c.unit; text: win.c.unit || ""; size: 54; font.weight: Font.Bold; Layout.alignment: Qt.AlignBaseline }
            }
            Txt { visible: win.c.kind !== "list"; text: win.c.title || ""; size: 44; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Txt { text: win.c.sub || ""; size: 22; alpha: 0.65; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.topMargin: 6 }
            // classifica
            ColumnLayout {
                visible: win.c.kind === "list"
                Layout.fillWidth: true; Layout.topMargin: 24; spacing: 16
                Repeater {
                    model: win.c.list || []
                    RowLayout {
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true; spacing: 18
                        Txt { text: index + 1; size: 34; font.weight: Font.Black; color: Theme.accent; Layout.preferredWidth: 44 }
                        Ico { name: modelData.icon || "application-x-executable"; px: 44 }
                        ColumnLayout { Layout.fillWidth: true; spacing: 6
                            RowLayout { Layout.fillWidth: true
                                Txt { text: modelData.name; size: 24; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                                Txt { text: modelData.value; size: 20; alpha: 0.7 } }
                            Rectangle { Layout.fillWidth: true; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, 0.08)
                                Rectangle { height: parent.height; radius: 4; color: Theme.accent; width: parent.width * modelData.frac
                                            Behavior on width { NumberAnimation { duration: Theme.ms(700); easing.type: Easing.OutCubic } } } } }
                    }
                }
            }
        }
    }
    Txt { anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 30 }
          text: win.i < win.cards.length - 1 ? Lingua.t("→ avanti · Esc per uscire") : Lingua.t("Clicca per chiudere"); size: 14; alpha: 0.6 }
}
