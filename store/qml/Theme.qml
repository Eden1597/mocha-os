pragma Singleton
import QtQuick
import Mocha as Comune

// I colori vengono dall'elenco comune (mochaglass-tools/qml/Mocha/Theme.qml): qui restano solo i nomi usati dallo Store.

QtObject {
    readonly property color base: Comune.Theme.crust
    readonly property color mantle: Comune.Theme.mantle
    readonly property color surface: Comune.Theme.base
    readonly property color text: Comune.Theme.text
    readonly property color subtext: Comune.Theme.subtext
    readonly property color overlay: Comune.Theme.overlay
    readonly property color lilac: Comune.Theme.mauve
    readonly property color red: Comune.Theme.red
    readonly property color peach: Comune.Theme.peach
    readonly property color green: Comune.Theme.green
    readonly property color yellow: Comune.Theme.yellow
    readonly property color glass: Qt.rgba(1, 1, 1, 0.05)
    readonly property color glassHover: Qt.rgba(1, 1, 1, 0.09)
    readonly property color line: Qt.rgba(1, 1, 1, 0.08)
    readonly property int radius: 16
    readonly property var sourceColors: ({
        flathub: Comune.Theme.sky, fedora: Comune.Theme.blue, rpmfusion: Comune.Theme.peach, terra: Comune.Theme.green,
        copr: Comune.Theme.yellow, appimage: Comune.Theme.mauve, kdestore: Comune.Theme.pink, github: Comune.Theme.subtext1 })
    readonly property var sourceNames: ({
        flathub: "Flathub", fedora: "Fedora", rpmfusion: "RPM Fusion", terra: "Terra",
        copr: "COPR", appimage: "AppImage", kdestore: "KDE Store", github: "GitHub" })
}
