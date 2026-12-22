import QtQuick
import org.kde.kirigami as Kirigami

// Icona monocromatica (simboliche Adwaita per il meteo, Breeze per il resto), colorabile.
Kirigami.Icon {
    property string name
    property color tint: "white"
    readonly property string adw: "/usr/share/icons/Adwaita/symbolic/status/" + name + "-symbolic.svg"
    source: name.indexOf("weather-") === 0 ? "file://" + adw : name
    isMask: true; color: tint
}
