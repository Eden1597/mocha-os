import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Prima finestra della sessione live: due scelte e basta.
Window {
    id: win
    width: 620; height: 410; visible: true; color: "transparent"
    title: "Mocha OS"
    flags: Qt.Window | Qt.FramelessWindowHint
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    readonly property color fondo: Qt.tint(Theme.mantle, Theme.alpha(Theme.accent, 0.07))

    component Scheda: Rectangle {
        id: s
        property string titolo
        property string sotto
        property bool pieno: false
        signal premuta()
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 104; radius: 20
        color: pieno ? (m.containsMouse ? Qt.lighter(Theme.accent, 1.08) : Theme.accent) : Qt.tint(m.containsMouse ? Theme.rigaSopra : Theme.riga, Theme.alpha(Theme.accent, 0.10))
        scale: m.pressed ? 0.97 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        ColumnLayout { anchors.centerIn: parent; spacing: 4
            Txt { Layout.alignment: Qt.AlignHCenter; text: s.titolo; size: 20; display: true; font.weight: Font.DemiBold; color: s.pieno ? Theme.crust : Theme.text }
            Txt { Layout.alignment: Qt.AlignHCenter; text: s.sotto; size: 13; color: s.pieno ? Theme.alpha(Theme.crust, 0.75) : Theme.subtext } }
        Tocca { id: m; pieno: s.pieno; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.premuta() }
    }

    Rectangle {
        id: base
        anchors.fill: parent; radius: 32; color: win.fondo; border.width: 1; border.color: Theme.alpha(Theme.accent, 0.3)
        opacity: 0; scale: 0.94
        ParallelAnimation { running: true
            NumberAnimation { target: base; property: "opacity"; to: 1; duration: Theme.ms(240) }
            NumberAnimation { target: base; property: "scale"; to: 1; duration: Theme.ms(480); easing.type: Easing.OutBack } }
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 44; spacing: 14
            Item { Layout.fillHeight: true }
            Rectangle { Layout.alignment: Qt.AlignHCenter; width: 76; height: 76; radius: 24; color: "transparent"; border.width: 5; border.color: Theme.accent
                Text { anchors.centerIn: parent; text: "M"; color: Theme.text; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 42 } }
            Txt { Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 14; text: "Mocha OS"; size: 28; display: true; font.weight: Font.DemiBold }
            RowLayout { Layout.fillWidth: true; spacing: 14
                Scheda { titolo: Lingua.t("Prova"); sotto: Lingua.t("Il PC resta com'è"); onPremuta: Qt.quit() }
                Scheda { titolo: Lingua.t("Installa"); sotto: Lingua.t("Su questo PC"); pieno: true; onPremuta: { api.installa(); Qt.quit() } } }
            Item { Layout.fillHeight: true }
            // avviso chiesto da Fedora a chi distribuisce un sistema derivato
            Txt { Layout.fillWidth: true; Layout.bottomMargin: -14; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 12; color: Theme.subtext
                  text: Lingua.t("Basato su Fedora Linux, ma non fornito né assistito dal Progetto Fedora.\nFedora originale: fedoraproject.org") }
        }
    }
}
