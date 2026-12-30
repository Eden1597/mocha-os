import QtQuick

// Lo spazio di uno strumento dentro la Cornice: il vetro lo mette la finestra. Ogni volta che la pagina compare, entra con una piccola salita.
Item {
    id: f
    default property alias content: dentro.data
    readonly property real radius: 20
    readonly property real padding: 0
    Item {
        id: dentro
        width: parent.width; height: parent.height
        opacity: 0
        transform: Translate { id: salita; y: 8 }
        onVisibleChanged: if (visible) entra.restart()
        Component.onCompleted: entra.start()
        ParallelAnimation { id: entra
            NumberAnimation { target: dentro; property: "opacity"; from: 0; to: 1; duration: Theme.ms(180); easing.type: Easing.OutCubic }
            NumberAnimation { target: salita; property: "y"; from: 8; to: 0; duration: Theme.ms(240); easing.type: Easing.OutCubic } }
    }
}
