import QtQuick
import QtCore
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Orologio grande della scrivania, digitale o analogico, in diversi modelli (elenco in modelli.js, disegno in
// Quadrante.qml, che è lo stesso usato dalle anteprime). Le dimensioni seguono quelle del widget.
// Lo stile (modello, carattere, colori, formato, data, allineamento, effetti) si sceglie in
// Mocha Studio › Orologio della scrivania, che scrive ~/.config/mochaglass/orologio.json:
// qui si rilegge ogni 2 secondi, quindi i cambi si vedono subito.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Orologio della scrivania\" --widget=org.cristiano.mgclock #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    preferredRepresentation: fullRepresentation
    property date now: new Date()
    property var s: ({})
    property string _raw: ""
    readonly property bool secondi: root.s.seconds === true
    Accent { id: accent }

    // L'ora si aggiorna solo quando cambia quello che si vede: al minuto esatto, o al secondo se i secondi sono accesi.
    function segna() {
        root.now = new Date()
        const p = root.secondi ? 1000 : 60000
        orario.interval = p - Date.now() % p + 15
        orario.restart()
    }
    onSecondiChanged: segna()
    Component.onCompleted: segna()
    Timer { id: orario; onTriggered: root.segna() }
    Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            // dopo una sospensione, o se l'orologio del PC viene corretto, il conto al minuto è vecchio
            if (Math.floor(Date.now() / 60000) !== Math.floor(root.now.getTime() / 60000)) root.segna()
            const x = new XMLHttpRequest()
            try {
                x.open("GET", StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.config/mochaglass/orologio.json", false)
                x.send()
                const t = (x.responseText || "").trim()
                if (t && t !== root._raw) { root._raw = t; root.s = JSON.parse(t) }
            } catch (e) {}
        }
    }

    fullRepresentation: Item {
        Layout.minimumWidth: 320; Layout.minimumHeight: 150
        Layout.preferredWidth: 560; Layout.preferredHeight: 230
        Quadrante {
            id: quadrante
            anchors.fill: parent
            s: root.s; now: root.now; acc: accent.color
            // con le animazioni di KDE spente longDuration vale quasi zero: l'ora cambia e basta
            ritmo: Kirigami.Units.longDuration < 10 ? 0 : Kirigami.Units.longDuration / 250
            // il suggerimento sale dal fondo, dove sta la data: finché c'è, l'orologio gli fa posto
            transform: Translate {
                y: sugg.aperto ? -Math.max(0, quadrante.fondo + 8 - sugg.y) : 0      // solo quanto serve
                Behavior on y { NumberAnimation { duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            }
        }
        // suggerimento intelligente: spegnimento programmato, cambio dell'ora legale, ore piccole
        Hint { id: sugg; chiave: "clock" }
    }
}
