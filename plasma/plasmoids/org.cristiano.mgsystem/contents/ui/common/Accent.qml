import QtQuick
import QtCore
import org.kde.kirigami as Kirigami

// accento esatto di Mocha OS (mochaglass-accent/current), riletto ogni 2 secondi.
// Lettura diretta del file (serve QML_XHR_ALLOW_FILE_READ=1 nell'ambiente di plasmashell):
// prima era un "cat" lanciato come processo, uno ogni 2 secondi per ogni widget.
QtObject {
    id: a
    property string hex: ""
    readonly property color color: hex !== "" ? hex : Kirigami.Theme.highlightColor
    property var _timer: Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            // prima l'accento "dal vivo" (musica), altrimenti quello degli sfondi
            const dir = StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.local/share/mochaglass-accent/"
            const rd = n => { const x = new XMLHttpRequest(); x.open("GET", dir + n, false); x.send(); return (x.responseText || "").trim() }
            let v = rd("live")
            if (!/^#[0-9a-fA-F]{6}$/.test(v)) v = rd("current")
            // Mocha OS: l'accento "respira" verso il caldo quando il PC lavora sodo (file "calore", da 0 a 1)
            const heat = Math.min(1, Math.max(0, parseFloat(rd("calore")) || 0))
            if (heat > 0.02 && /^#[0-9a-fA-F]{6}$/.test(v)) v = Qt.tint(v, Qt.rgba(0.953, 0.545, 0.659, heat * 0.55)).toString()
            if (/^#[0-9a-fA-F]{6}$/.test(v)) a.hex = v
        }
    }
}
