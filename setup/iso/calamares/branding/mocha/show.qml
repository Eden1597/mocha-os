import QtQuick
import calamares.slideshow 1.0

// Mentre si installa: gli sfondi di Mocha OS che si danno il cambio, e il segno al centro.
// Niente movimenti continui: senza accelerazione grafica rubano il processore alla copia.
Presentation {
    id: p
    property int n: 0
    Timer { interval: 12000; running: p.activatedInCalamares; repeat: true; onTriggered: p.n = (p.n + 1) % 4 }
    Rectangle { anchors.fill: parent; color: "#181825" }
    Repeater {
        model: 4
        Image { required property int index; anchors.fill: parent; source: "sfondo" + (index + 1) + ".jpg"; fillMode: Image.PreserveAspectCrop; smooth: true
            opacity: p.n === index ? 1 : 0;
            Behavior on opacity { NumberAnimation { duration: 1200; easing.type: Easing.InOutQuad } } }
    }
    Rectangle { anchors.centerIn: parent; width: 132; height: 132; radius: 40; color: "#e6181825"
        Image { anchors.centerIn: parent; width: 100; height: 100; source: "logo.png"; fillMode: Image.PreserveAspectFit; smooth: true } }
    function onActivate() { p.n = 0 }
    function onLeave() {}
}
