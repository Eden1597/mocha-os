import QtQuick
import org.kde.kirigami as Kirigami

// Icona monocromatica (simboliche Adwaita per il meteo, Breeze per il resto), colorabile.
Kirigami.Icon {
    property string name
    property color tint: "white"
    readonly property string adw: "/usr/share/icons/Adwaita/symbolic/status/" + name + "-symbolic.svg"
    // Sopra i 22 px il tema dà la tessera piena di queste icone: colorata, diventerebbe una macchia. Si chiede il disegno a linea.
    readonly property bool tessera: /^(appointment-soon|battery-(good|full|low|caution)(-charging)?|checkmark|cpu|dialog-information|drive-harddisk|find-location|folder-open|image-x-generic|input-(gaming|mouse|keyboard|tablet|touchpad)|media-optical-audio|network-(wired|wireless)|smartphone|phone|audio-(headset|headphones|card))$/.test(name)
    source: name.indexOf("weather-") === 0 ? "file://" + adw : name === "memory" ? "media-memory-symbolic" : tessera ? name + "-symbolic" : name
    isMask: true; color: tint
}
