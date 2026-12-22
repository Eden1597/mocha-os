pragma Singleton
import QtQuick

QtObject {
    readonly property color base: "#11111b"
    readonly property color mantle: "#181825"
    readonly property color surface: "#1e1e2e"
    readonly property color text: "#cdd6f4"
    readonly property color subtext: "#a6adc8"
    readonly property color overlay: "#6c7086"
    readonly property color lilac: "#cba6f7"
    readonly property color red: "#f38ba8"
    readonly property color green: "#a6e3a1"
    readonly property color yellow: "#f9e2af"
    readonly property color glass: Qt.rgba(1, 1, 1, 0.05)
    readonly property color glassHover: Qt.rgba(1, 1, 1, 0.09)
    readonly property color line: Qt.rgba(1, 1, 1, 0.08)
    readonly property int radius: 16
    readonly property var sourceColors: ({
        flathub: "#89dceb", fedora: "#89b4fa", rpmfusion: "#fab387", terra: "#a6e3a1",
        copr: "#f9e2af", appimage: "#cba6f7", kdestore: "#f5c2e7", github: "#bac2de" })
    readonly property var sourceNames: ({
        flathub: "Flathub", fedora: "Fedora", rpmfusion: "RPM Fusion", terra: "Terra",
        copr: "COPR", appimage: "AppImage", kdestore: "KDE Store", github: "GitHub" })
}
