import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Tempo d'uso degli ultimi 7 giorni: barre per giorno, app piu' usate, confronto con la settimana prima.
Strumento {
    id: win
    title: d.title
    property var d: api.data()
    readonly property int maxDay: Math.max(1, ...d.days.map(x => x.secs))
    function fmt(s) { const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60)
                      return h > 0 ? h + " h " + (m < 10 ? "0" : "") + m : Lingua.t("%1 min", m) }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: Qt.quit() }

    Foglio {
        anchors.fill: parent
        ColumnLayout {
            anchors.fill: parent; spacing: 16
            Testata { icona: "mochaglass-tempo"; titolo: win.d.title; sotto: Lingua.t("Ultimi 7 giorni"); onChiudi: Qt.quit() }
            Protagonista {
                readonly property real diff: (win.d.total - win.d.prev) / Math.max(1, win.d.prev)
                readonly property int punti: Math.abs(Math.round(diff * 100))
                titolo: win.fmt(win.d.total)
                sotto: (win.d.prev <= 0 ? Lingua.t("In media %1 al giorno.", win.fmt(win.d.avg)) : (punti === 0 ? Lingua.t("In media %1 al giorno, come la settimana prima.", win.fmt(win.d.avg)) : (diff > 0 ? Lingua.t("In media %1 al giorno, il %2% in più della settimana prima.", win.fmt(win.d.avg), punti) : Lingua.t("In media %1 al giorno, il %2% in meno della settimana prima.", win.fmt(win.d.avg), punti))))
            }
            // barre per giorno
            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: 190; Layout.maximumHeight: 260; spacing: 14
                Repeater { model: win.d.days
                    delegate: ColumnLayout { required property var modelData; required property int index
                        Layout.fillWidth: true; Layout.fillHeight: true; spacing: 6
                        Item { Layout.fillWidth: true; Layout.fillHeight: true
                            Rectangle {
                                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                                width: Math.min(46, parent.width); radius: 12
                                property real grow: 0
                                Component.onCompleted: grow = 1
                                Behavior on grow { NumberAnimation { duration: Theme.ms(500 + index * 60); easing.type: Easing.OutCubic } }
                                height: Math.max(6, (parent.height - 20) * modelData.secs / win.maxDay * grow)
                                color: index === 6 ? Theme.accent : Theme.alpha(Theme.accent, 0.4)
                            }
                            Txt { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom
                                  anchors.bottomMargin: Math.max(6, (parent.height - 20) * modelData.secs / win.maxDay) + 4
                                  visible: modelData.secs >= 60; text: win.fmt(modelData.secs); size: 12; alpha: 0.7 }
                        }
                        Txt { text: modelData.label; size: 12; alpha: index === 6 ? 1 : 0.6; Layout.alignment: Qt.AlignHCenter
                              font.weight: index === 6 ? Font.DemiBold : Font.Normal }
                    } }
            }
            Txt { text: Lingua.t("App più usate"); size: 12; alpha: 0.6; font.weight: Font.Medium; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 }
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
            Txt { visible: win.d.apps.length === 0; text: Lingua.t("Ancora pochi dati: torna tra qualche giorno."); size: 14; alpha: 0.7 }
            Item { Layout.fillHeight: true }
        }
    }
}
