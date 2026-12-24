import QtQuick
import QtCore
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support

// Aggiornamenti Mocha: icona dello store con un pallino che conta gli aggiornamenti.
// Clic: apre Mocha Store sulla pagina Aggiornamenti. Controlla ogni 2 ore e a ogni clic col tasto centrale.
PlasmoidItem {
    id: root
    // clic destro › Personalizza: prende il posto di «Configura…» di Plasma
    PlasmaCore.Action { id: mochaConfigura; text: "Apri Mocha Store"; icon.name: "configure"; onTriggered: mochaApri.connectSource("python3 \"$HOME/.local/share/mochaglass-store/store.py\" #" + Date.now()) }
    P5Support.DataSource { id: mochaApri; engine: "executable"; onNewData: (s) => disconnectSource(s) }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mochaConfigura) }
    readonly property string codeDir: Qt.resolvedUrl("../code/").toString().replace("file://", "")
    property int rpm: 0
    property int flatpak: 0
    property int offline: 0
    property string error: ""
    property bool checking: false
    readonly property int total: rpm + flatpak
    property string accent: Kirigami.Theme.highlightColor

    preferredRepresentation: compactRepresentation
    Plasmoid.icon: "mochaglass-store"
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    toolTipMainText: "Aggiornamenti"
    toolTipSubText: checking && total === 0 ? "Controllo in corso…"
        : offline > 0 ? offline + " aggiornamenti pronti: verranno installati al prossimo riavvio"
        : total === 0 ? (error !== "" ? "Non sono riuscito a controllare (" + error + ")" : "Tutto aggiornato")
        : [rpm > 0 ? rpm + " di sistema" : "", flatpak > 0 ? flatpak + " app Flatpak" : ""].filter(s => s).join(" · ")
          + "\nClic per i dettagli"

    function openStore() { root.expanded = false; exec.connectSource("sh '" + codeDir + "open.sh'") }
    function check() {
        if (checking) return
        checking = true
        exec.connectSource("sh '" + codeDir + "check.sh'")
    }

    P5Support.DataSource {
        id: exec
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source)
            if (source.indexOf("check.sh") < 0) return
            root.checking = false
            try {
                const r = JSON.parse((data["stdout"] || "").trim())
                root.rpm = r.rpm || 0; root.flatpak = r.flatpak || 0
                root.offline = r.offline || 0; root.error = r.error || ""
            } catch (e) { root.error = "risposta non valida" }
        }
    }
    // accento esatto di Mocha OS (scritto da accent.sh)
    // accento esatto di Mocha OS: letto direttamente dal file, senza lanciare processi
    Timer {
        interval: 5000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            // prima l'accento "dal vivo" (musica), altrimenti quello degli sfondi
            const dir = StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.local/share/mochaglass-accent/"
            const rd = n => { const x = new XMLHttpRequest(); x.open("GET", dir + n, false); x.send(); return (x.responseText || "").trim() }
            let v = rd("live")
            if (!/^#[0-9a-fA-F]{6}$/.test(v)) v = rd("current")
            // Mocha OS: l'accento "respira" verso il caldo quando il PC lavora sodo (file "calore", da 0 a 1)
            const heat = Math.min(1, Math.max(0, parseFloat(rd("calore")) || 0))
            if (heat > 0.02 && /^#[0-9a-fA-F]{6}$/.test(v)) v = Qt.tint(v, Qt.rgba(0.953, 0.545, 0.659, heat * 0.55)).toString()
            if (/^#[0-9a-fA-F]{6}$/.test(v)) root.accent = v
        }
    }
    Timer { interval: 2 * 60 * 60 * 1000; repeat: true; running: true; triggeredOnStart: false; onTriggered: root.check() }
    Timer { interval: 45 * 1000; running: true; onTriggered: root.check() }   // primo controllo dopo l'avvio

    compactRepresentation: MouseArea {
        id: area
        // compare solo quando c'è qualcosa da aggiornare: nella barra restano le icone di stato, come nella presentazione
        readonly property bool serve: root.total > 0 || root.offline > 0 || root.expanded
        visible: serve
        Layout.minimumWidth: serve ? 36 : 1
        Layout.preferredWidth: serve ? 36 : 1
        Layout.maximumWidth: serve ? 36 : 1
        Layout.minimumHeight: Kirigami.Units.iconSizes.small
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        onClicked: mouse => {
            if (mouse.button === Qt.MiddleButton) { root.check(); return }
            root.expanded = !root.expanded
        }
        Kirigami.Icon {
            id: segno
            anchors.centerIn: parent
            width: Math.min(24, Math.round(parent.height * 0.64)); height: width
            source: "update-none-symbolic"; isMask: true; color: Kirigami.Theme.textColor
            active: area.containsMouse
        }
        Rectangle {
            visible: root.total > 0 || root.offline > 0
            anchors.horizontalCenter: segno.right; anchors.bottom: segno.bottom; anchors.bottomMargin: -3
            width: Math.max(height, badge.implicitWidth + 6); height: 14
            radius: height / 2
            color: root.offline > 0 ? Kirigami.Theme.positiveTextColor : root.accent
            border.color: Qt.rgba(0.07, 0.07, 0.11, 0.9); border.width: 1
            PC3.Label {
                id: badge
                anchors.centerIn: parent
                text: root.offline > 0 ? "↻" : (root.total > 99 ? "99+" : String(root.total))
                color: "#1e1e2e"; font.bold: true
                font.pixelSize: Math.max(8, parent.height * 0.68)
            }
        }
        PC3.BusyIndicator {
            visible: root.checking; running: visible
            anchors.horizontalCenter: segno.right; anchors.verticalCenter: segno.top
            width: 12; height: width
        }
    }

    fullRepresentation: ColumnLayout {
        Layout.minimumWidth: Kirigami.Units.gridUnit * 16
        Layout.preferredWidth: Kirigami.Units.gridUnit * 18
        spacing: Kirigami.Units.smallSpacing * 2
        Kirigami.Heading { level: 3; text: "Aggiornamenti"; Layout.fillWidth: true }
        PC3.Label {
            Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.85
            text: root.checking ? "Controllo in corso…"
                : root.offline > 0 ? root.offline + " aggiornamenti di sistema pronti: verranno installati al prossimo riavvio."
                : root.total === 0 ? (root.error !== "" ? "Non sono riuscito a controllare (" + root.error + "). Riprova tra poco." : "Tutto aggiornato.")
                : "Disponibili: " + [root.rpm > 0 ? root.rpm + " pacchetti di sistema" : "",
                                     root.flatpak > 0 ? root.flatpak + " app Flatpak" : ""].filter(s => s).join(" e ") + "."
        }
        RowLayout {
            Layout.fillWidth: true
            PC3.Button { text: "Controlla ora"; icon.name: "view-refresh"; enabled: !root.checking; onClicked: root.check() }
            Item { Layout.fillWidth: true }
            PC3.Button { text: "Apri Mocha Store"; icon.name: "mochaglass-store"; onClicked: root.openStore() }
        }
    }
}
