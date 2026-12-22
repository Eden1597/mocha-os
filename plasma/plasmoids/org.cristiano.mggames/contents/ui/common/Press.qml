import QtQuick
import org.kde.kirigami as Kirigami

// Zona cliccabile dei widget: al passaggio si illumina appena, al clic si "schiaccia".
// Va messa sopra a cio' che rende cliccabile (anchors.fill) con lo stesso arrotondamento.
MouseArea {
    id: p
    property real radius: 10
    property real pad: 4                  // l'alone sborda un po' attorno al contenuto
    property real wheelStep: 0
    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    Rectangle {
        anchors.fill: parent; anchors.margins: -p.pad; radius: p.radius + p.pad
        color: Qt.rgba(1, 1, 1, p.pressed ? 0.14 : p.containsMouse ? 0.08 : 0)
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
    }
}
