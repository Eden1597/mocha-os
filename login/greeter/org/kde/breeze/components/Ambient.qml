// Mocha OS: informazioni "a riposo" della lockscreen, sotto l'orologio.
// Una pillola di vetro con il meteo (copia scritta dal widget meteo del desktop in MochaWeather.js,
// perche' la lockscreen non puo' usare la rete) e il brano in riproduzione (MPRIS, come i controlli di KDE).
// Compare solo a riposo; quando muovi il mouse lascia il posto a password e controlli.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.mpris as Mpris
import "MochaWeather.js" as MW
import "MochaStyleData.js" as MS

Item {
    id: amb
    property bool idle: true
    readonly property var w: MW.w || ({})
    // meteo mostrato solo se recente (meno di 3 ore)
    readonly property bool hasWeather: w.temp !== undefined && (Date.now() - (w.at || 0)) < 3 * 3600 * 1000
    readonly property bool hasMedia: media.count > 0 && media.itemAt(0) && media.itemAt(0).playing
    readonly property color acc: Kirigami.Theme.focusColor
    visible: (MS.s.ambient_visible !== false) && (hasWeather || hasMedia)
    implicitWidth: pill.width
    implicitHeight: pill.height
    opacity: idle ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: 500 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutQuad } }

    // il brano: solo il primo lettore (quello che KDE considera attivo)
    Repeater {
        id: media
        model: Mpris.MultiplexerModel { }
        delegate: Item {
            readonly property bool playing: model.playbackStatus === Mpris.PlaybackStatus.Playing
            readonly property string track: model.track || ""
            readonly property string artist: model.artist || ""
            readonly property string art: model.artUrl || ""
        }
    }

    Rectangle {
        id: pill
        anchors.horizontalCenter: parent.horizontalCenter
        width: row.implicitWidth + 36
        height: 58
        radius: height / 2
        color: Qt.rgba(0.07, 0.07, 0.11, 0.42)
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.10)

        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: 14

            // meteo
            Kirigami.Icon {
                visible: amb.hasWeather
                Layout.preferredWidth: 30; Layout.preferredHeight: 30
                source: (amb.w.icon || "weather-none-available") + (amb.w.day === false ? "" : "")
            }
            Text {
                visible: amb.hasWeather
                text: Math.round(amb.w.temp) + "°"
                color: "#cdd6f4"
                font.pixelSize: 24; font.weight: Font.DemiBold
            }
            Text {
                visible: amb.hasWeather
                text: (amb.w.text || "") + (amb.w.place ? " · " + amb.w.place : "")
                color: Qt.rgba(0.80, 0.84, 0.96, 0.75)
                font.pixelSize: 15
                Layout.maximumWidth: 260
                elide: Text.ElideRight
            }

            // separatore
            Rectangle {
                visible: amb.hasWeather && amb.hasMedia
                Layout.preferredWidth: 1; Layout.preferredHeight: 28
                color: Qt.rgba(1, 1, 1, 0.18)
            }

            // brano in riproduzione
            Rectangle {
                visible: amb.hasMedia
                Layout.preferredWidth: 36; Layout.preferredHeight: 36
                radius: 8
                clip: true
                color: Qt.rgba(amb.acc.r, amb.acc.g, amb.acc.b, 0.25)
                Image {
                    anchors.fill: parent
                    source: amb.hasMedia ? media.itemAt(0).art : ""
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    sourceSize.width: 72; sourceSize.height: 72
                    visible: status === Image.Ready
                }
                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: 18; height: 18
                    source: "media-playback-start"
                    color: amb.acc
                    visible: !amb.hasMedia || media.itemAt(0).art === ""
                }
            }
            ColumnLayout {
                visible: amb.hasMedia
                spacing: 1
                Layout.maximumWidth: 300
                Text {
                    Layout.maximumWidth: 300
                    text: amb.hasMedia ? media.itemAt(0).track : ""
                    color: "#cdd6f4"
                    font.pixelSize: 15; font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
                Text {
                    Layout.maximumWidth: 300
                    visible: text !== ""
                    text: amb.hasMedia ? media.itemAt(0).artist : ""
                    color: Qt.rgba(0.80, 0.84, 0.96, 0.7)
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }
        }
    }
}
