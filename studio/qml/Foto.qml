import QtQuick
import QtQuick.Effects
import Mocha

// Immagine con gli angoli tondi, che compare in dissolvenza
Item {
    id: f
    property alias source: im.source
    property bool mostra: true
    property real raggio: 14
    opacity: mostra && im.status === Image.Ready ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: Theme.ms(600); easing.type: Easing.InOutSine } }
    Image { id: im; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; visible: false; layer.enabled: true }
    Rectangle { id: tondo; anchors.fill: parent; radius: f.raggio; color: "black"; visible: false; layer.enabled: true; layer.smooth: true }
    MultiEffect { anchors.fill: parent; source: im; maskEnabled: true; maskSource: tondo; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0 }
}
