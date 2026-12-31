import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Mixer di vetro in alto a destra: uscita audio, volume generale e volume di ogni app.
Window {
    id: win
    width: 420; height: Math.min(720, body.implicitHeight + 56)
    color: "transparent"
    title: Lingua.t("Mixer audio")
    LayerShell.Window.scope: "mochaglass-mixer"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorRight
    LayerShell.Window.margins.top: 12
    LayerShell.Window.margins.right: 12
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    Component.onCompleted: visible = true
    onActiveChanged: if (!active && seen) Qt.quit()
    property bool seen: false
    Timer { interval: 600; running: true; onTriggered: win.seen = true }

    property var outs: api.outputs()
    property var apps: api.streams()
    property var def: outs.find(o => o.default) || null
    Timer { interval: 1500; running: true; repeat: true; onTriggered: { if (!drag) { win.outs = segui(righeUscite, outs, api.outputs(), "name"); win.apps = segui(righeApp, apps, api.streams(), "index") } } }
    property bool drag: false
    // un'app che si chiude fa salire quelle sotto: il punto della tastiera resta sull'app, non sulla posizione
    function segui(righe, prima, ora, chiave) {
        for (let i = 0; i < righe.count; i++) {
            const parte = righe.itemAt(i) ? righe.itemAt(i).parti.findIndex(p => p.activeFocus) : -1
            if (parte < 0 || !prima[i] || ora[i] && ora[i][chiave] === prima[i][chiave]) continue
            const j = ora.findIndex(o => o[chiave] === prima[i][chiave])
            righe.itemAt(i).parti[parte].focus = false
            if (j >= 0) Qt.callLater(() => { const r = righe.itemAt(j); if (r) r.parti[parte].forceActiveFocus() })
            break
        }
        return ora
    }
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }

    component Slide: Slider {
        id: sl
        from: 0; to: 100; stepSize: 1
        onPressedChanged: win.drag = pressed
        background: Rectangle {
            x: sl.leftPadding; y: sl.topPadding + sl.availableHeight / 2 - height / 2
            width: sl.availableWidth; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, 0.12)
            Rectangle { width: sl.visualPosition * parent.width; height: parent.height; radius: 4; color: Theme.accent }
        }
        handle: Rectangle {
            x: sl.leftPadding + sl.visualPosition * (sl.availableWidth - width); y: sl.topPadding + sl.availableHeight / 2 - height / 2
            width: 20; height: 20; radius: 10; color: Theme.text
            Rectangle { visible: sl.activeFocus; anchors.fill: parent; anchors.margins: -4; radius: 14; color: "transparent"; border.width: 2; border.color: Theme.accent }
        }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 8
        opacityLevel: 0.94
        opacity: 0; Component.onCompleted: opacity = 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        ColumnLayout {
            id: body
            anchors.left: parent.left; anchors.right: parent.right
            spacing: 12
            Txt { text: Lingua.t("Uscita audio"); size: 13; alpha: 0.6; font.weight: Font.Medium }
            Repeater {
                id: righeUscite
                model: win.outs.length      // le righe restano, cambiano i valori: chi usa la tastiera non perde il punto
                delegate: Rectangle {
                    required property int index; readonly property var modelData: win.outs[index] || ({}); readonly property var parti: [oa]
                    Layout.fillWidth: true; height: 48; radius: 16
                    color: modelData.default ? Theme.alpha(Theme.accent, 0.22) : (oa.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(1, 1, 1, 0.04))
                    border.width: modelData.default ? 1 : 0; border.color: Theme.alpha(Theme.accent, 0.6)
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                        Ico { name: modelData.icon || ""; px: 22 }
                        Txt { Layout.fillWidth: true; text: modelData.label || ""; size: 14; font.weight: modelData.default ? Font.DemiBold : Font.Normal }
                        Txt { visible: modelData.default; text: "✓"; color: Theme.accent; size: 16 }
                    }
                    Tocca { id: oa; anchors.fill: parent; hoverEnabled: true; onClicked: { api.setDefault(modelData.name); win.outs = api.outputs() } }
                }
            }
            RowLayout {
                visible: win.def !== null
                Layout.fillWidth: true; spacing: 10
                Ico { name: win.def && win.def.muted ? "audio-volume-muted" : "audio-volume-high"; px: 20
                      Tocca { nome: win.def && win.def.muted ? Lingua.t("Riattiva l'audio") : Lingua.t("Silenzia"); anchors.fill: parent; onClicked: api.muteSink(win.def.index, !win.def.muted) } }
                Slide { Layout.fillWidth: true; value: win.def ? win.def.volume : 0; onMoved: api.setSinkVolume(win.def.index, value) }
                Txt { text: win.def ? win.def.volume + "%" : ""; size: 13; alpha: 0.7; Layout.preferredWidth: 40 }
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: Qt.rgba(1, 1, 1, 0.08); visible: win.apps.length > 0 }
            Txt { visible: win.apps.length > 0; text: Lingua.t("App"); size: 13; alpha: 0.6; font.weight: Font.Medium }
            Txt { visible: win.apps.length === 0; text: Lingua.t("Nessuna app sta riproducendo audio."); size: 13; alpha: 0.6 }
            Repeater {
                id: righeApp
                model: win.apps.length      // le righe restano, cambiano i valori: chi usa la tastiera non perde il punto
                delegate: ColumnLayout {
                    required property int index; readonly property var modelData: win.apps[index] || ({}); readonly property var parti: [muto, corsa]
                    Layout.fillWidth: true; spacing: 2
                    RowLayout {
                        Layout.fillWidth: true; spacing: 10
                        Ico { name: modelData.icon || ""; px: 20 }
                        Txt { Layout.fillWidth: true; text: modelData.app + (modelData.media && modelData.media !== modelData.app ? " · " + modelData.media : ""); size: 13 }
                        Txt { text: modelData.muted ? Lingua.t("muto") : (modelData.volume || 0) + "%"; size: 12; alpha: 0.7
                              Tocca { id: muto; nome: (modelData.muted ? Lingua.t("Riattiva ") : Lingua.t("Silenzia ")) + modelData.app; anchors.fill: parent; onClicked: api.muteStream(modelData.index, !modelData.muted) } }
                    }
                    Slide { id: corsa; Layout.fillWidth: true; value: modelData.volume || 0; onMoved: api.setStreamVolume(modelData.index, value) }
                }
            }
        }
    }
}
