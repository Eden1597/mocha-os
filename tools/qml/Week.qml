import QtQuick
import QtQuick.Layouts
import Mocha

// Tempo d'uso degli ultimi 7 giorni: barre per giorno, app piu' usate, confronto con la settimana prima.
Window {
    id: win
    width: 760; height: 560
    visible: true
    color: "transparent"
    title: d.title
    flags: Qt.Window | Qt.FramelessWindowHint
    property var d: api.data()
    readonly property int maxDay: Math.max(1, ...d.days.map(x => x.secs))
    function fmt(s) { const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60)
                      return h > 0 ? h + " h " + (m < 10 ? "0" : "") + m : m + " min" }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        opacityLevel: 0.95; padding: 28
        opacity: 0; Component.onCompleted: opacity = 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        ColumnLayout {
            anchors.fill: parent; spacing: 18
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout { Layout.maximumWidth: 9999; spacing: 2; Layout.fillWidth: true
                    Txt { text: win.d.title; size: 28; display: true; font.weight: Font.Bold }
                    Txt { text: "Ultimi 7 giorni"; size: 13; alpha: 0.6 } }
                Item { Layout.fillWidth: true }
                Chiudi { onClicked: Qt.quit() }
            }
            RowLayout {
                spacing: 34
                ColumnLayout { spacing: 0
                    Txt { text: win.fmt(win.d.total); size: 30; display: true; font.weight: Font.DemiBold; color: Theme.accent }
                    Txt { text: "in totale"; size: 12; alpha: 0.6 } }
                ColumnLayout { spacing: 0
                    Txt { text: win.fmt(win.d.avg); size: 30; display: true; font.weight: Font.DemiBold }
                    Txt { text: "media al giorno"; size: 12; alpha: 0.6 } }
                ColumnLayout { spacing: 0; visible: win.d.prev > 0
                    readonly property real diff: (win.d.total - win.d.prev) / Math.max(1, win.d.prev)
                    Txt { text: (parent.diff >= 0 ? "▲ " : "▼ ") + Math.abs(Math.round(parent.diff * 100)) + "%"; size: 30; display: true
                          font.weight: Font.DemiBold; color: parent.diff > 0 ? Theme.yellow : Theme.green }
                    Txt { text: "rispetto alla settimana prima"; size: 12; alpha: 0.6 } }
            }
            // barre per giorno
            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: 150; spacing: 14
                Repeater { model: win.d.days
                    delegate: ColumnLayout { required property var modelData; required property int index
                        Layout.fillWidth: true; Layout.fillHeight: true; spacing: 6
                        Item { Layout.fillWidth: true; Layout.fillHeight: true
                            Rectangle {
                                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                                width: Math.min(46, parent.width); radius: 10
                                property real grow: 0
                                Component.onCompleted: grow = 1
                                Behavior on grow { NumberAnimation { duration: Theme.ms(500 + index * 60); easing.type: Easing.OutCubic } }
                                height: Math.max(6, parent.height * modelData.secs / win.maxDay * grow)
                                color: index === 6 ? Theme.accent : Theme.alpha(Theme.accent, 0.4)
                            }
                            Txt { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom
                                  anchors.bottomMargin: Math.max(6, parent.height * modelData.secs / win.maxDay) + 4
                                  visible: modelData.secs >= 60; text: win.fmt(modelData.secs); size: 11; alpha: 0.7 }
                        }
                        Txt { text: modelData.label; size: 12; alpha: index === 6 ? 1 : 0.6; Layout.alignment: Qt.AlignHCenter
                              font.weight: index === 6 ? Font.DemiBold : Font.Normal }
                    } }
            }
            Txt { text: "App più usate"; size: 12; alpha: 0.6; font.weight: Font.Medium; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 }
            GridLayout {
                Layout.fillWidth: true; columns: 2; columnSpacing: 28; rowSpacing: 10
                Repeater { model: win.d.apps
                    delegate: RowLayout { required property var modelData; Layout.fillWidth: true; spacing: 10
                        Ico { name: modelData.icon || "application-x-executable"; px: 22 }
                        ColumnLayout { spacing: 3; Layout.fillWidth: true
                            RowLayout { Txt { text: modelData.name; size: 13; Layout.fillWidth: true; elide: Text.ElideRight }
                                        Txt { text: win.fmt(modelData.secs); size: 12; alpha: 0.65 } }
                            Rectangle { Layout.fillWidth: true; height: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.08)
                                Rectangle { height: 4; radius: 2; color: Theme.accent; width: parent.width * modelData.secs / Math.max(1, win.d.apps[0].secs) } } } } }
            }
            Txt { visible: win.d.apps.length === 0; text: "Ancora pochi dati: torna tra qualche giorno."; size: 14; alpha: 0.7 }
            Item { Layout.fillHeight: true }
        }
    }
}
