import QtQuick
import QtCore
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import "Lingua.js" as Lingua

// Aggiornamenti Mocha: icona dello store con un pallino che conta gli aggiornamenti.
// Clic: apre Mocha Store sulla pagina Aggiornamenti. Controlla ogni 2 ore e a ogni clic col tasto centrale.
PlasmoidItem {
    id: root
    // clic destro › Personalizza: prende il posto di «Configura…» di Plasma
    PlasmaCore.Action { id: mochaConfigura; text: Lingua.t("Apri Mocha Store"); icon.name: "configure"; onTriggered: mochaApri.connectSource("python3 \"$HOME/.local/share/mochaglass-store/store.py\" #" + Date.now()) }
    P5Support.DataSource { id: mochaApri; engine: "executable"; onNewData: (s) => disconnectSource(s) }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mochaConfigura) }
    readonly property string codeDir: Qt.resolvedUrl("../code/").toString().replace("file://", "")
    property int rpm: 0
    property int flatpak: 0
    property int offline: 0
    property string error: ""
    property bool checking: false
    property bool visto: false       // finché non ha controllato almeno una volta non dice «Tutto aggiornato»
    onExpandedChanged: if (expanded && !visto) check()
    readonly property int total: rpm + flatpak
    property string accent: Kirigami.Theme.highlightColor
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: if (error !== "") check()

    preferredRepresentation: compactRepresentation
    Plasmoid.icon: "mochaglass-store"
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    toolTipMainText: Lingua.t("Aggiornamenti")
    toolTipSubText: (checking || !visto) && total === 0 && error === "" ? Lingua.t("Controllo in corso…")
        : offline > 0 ? Lingua.t("%1 aggiornamenti pronti: verranno installati al prossimo riavvio", offline)
        : total === 0 ? (error !== "" ? Lingua.t("Non sono riuscito a controllare (%1)", error) : Lingua.t("Tutto aggiornato"))
        : Lingua.t("%1\nClic per i dettagli", [rpm > 0 ? Lingua.t("%1 di sistema", rpm) : "", flatpak > 0 ? Lingua.t("%1 app Flatpak", flatpak) : ""].filter(s => s).join(" · "))

    function openStore() { root.expanded = false; exec.connectSource("sh '" + codeDir + "open.sh'") }
    function check(subito) {
        if (checking) return
        checking = true
        exec.connectSource("sh '" + codeDir + "check.sh'" + (subito ? " subito" : ""))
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
                root.offline = r.offline || 0; root.error = r.error || ""; root.visto = true
            } catch (e) { root.error = Lingua.t("risposta non valida") }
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
        Layout.minimumWidth: Kirigami.Units.iconSizes.medium
        Layout.preferredWidth: Kirigami.Units.iconSizes.medium
        Layout.minimumHeight: Kirigami.Units.iconSizes.small
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        onClicked: mouse => {
            if (mouse.button === Qt.MiddleButton) { root.check(true); return }
            root.expanded = !root.expanded
        }
        Kirigami.Icon {
            anchors.fill: parent
            source: "mochaglass-store"
            active: area.containsMouse
            opacity: root.total > 0 || root.offline > 0 ? 1 : 0.75
        }
        Rectangle {
            visible: root.total > 0 || root.offline > 0
            anchors.right: parent.right; anchors.bottom: parent.bottom
            width: Math.max(height, badge.implicitWidth + 8); height: Math.round(parent.height * 0.48)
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
            anchors.right: parent.right; anchors.top: parent.top
            width: parent.width * 0.42; height: width
        }
    }

    // pulsante a pillola come negli strumenti; pieno d'accento quello principale
    component Pillola: Rectangle {
        id: pl
        property string testo
        property string icona
        property bool pieno: false
        signal premuto()
        readonly property color inchiostro: pieno ? "#1e1e2e" : Kirigami.Theme.textColor
        implicitHeight: 36; implicitWidth: riga.implicitWidth + 28; radius: 18
        opacity: enabled ? 1 : 0.5
        color: pieno ? (area.containsMouse ? Qt.lighter(root.accent, 1.08) : root.accent)
                     : Qt.rgba(1, 1, 1, area.containsMouse ? 0.13 : 0.07)
        scale: area.pressed ? 0.97 : 1
        Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
        Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
        Row { id: riga; anchors.centerIn: parent; spacing: 7
            Kirigami.Icon { visible: pl.icona !== ""; anchors.verticalCenter: parent.verticalCenter; width: 16; height: 16; source: pl.icona; isMask: true; color: pl.inchiostro }
            PC3.Label { anchors.verticalCenter: parent.verticalCenter; text: pl.testo; color: pl.inchiostro; font.weight: Font.DemiBold } }
        MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pl.premuto() }
        Premi { nome: pl.testo; tinta: root.accent; onPremuto: pl.premuto() }
    }
    function quanti(n, uno, tanti) { return n + " " + (n === 1 ? uno : tanti) }

    fullRepresentation: Item {
        Layout.minimumWidth: 320; Layout.preferredWidth: 340
        Layout.minimumHeight: colonna.implicitHeight + 28; Layout.preferredHeight: Layout.minimumHeight; Layout.maximumHeight: Layout.minimumHeight
        ColumnLayout {
            id: colonna
            anchors.fill: parent; anchors.margins: 14; spacing: 6
            PC3.Label { text: Lingua.t("Aggiornamenti"); font.pixelSize: 16; font.weight: Font.Bold; Layout.fillWidth: true }
            PC3.Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.75
                text: root.checking || (!root.visto && root.error === "") ? Lingua.t("Controllo in corso…")
                    : root.offline > 0 ? (root.offline === 1 ? Lingua.t("1 aggiornamento di sistema pronto: si installa al prossimo riavvio.") : Lingua.t("%1 aggiornamenti di sistema pronti: si installano al prossimo riavvio.", root.offline))
                    : root.total === 0 ? (root.error !== "" ? Lingua.t("Non sono riuscito a controllare (%1). Riprova tra poco.", root.error) : Lingua.t("Tutto aggiornato."))
                    : Lingua.t("Da installare quando vuoi: %1.", [root.rpm > 0 ? root.quanti(root.rpm, Lingua.t("pacchetto di sistema"), Lingua.t("pacchetti di sistema")) : "",
                                         root.flatpak > 0 ? root.quanti(root.flatpak, Lingua.t("app Flatpak"), Lingua.t("app Flatpak")) : ""].filter(s => s).join(Lingua.t(" e ")))
            }
            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: 8; spacing: 8
                Item { Layout.fillWidth: true }
                Pillola { testo: Lingua.t("Controlla ora"); icona: "view-refresh-symbolic"; enabled: !root.checking; onPremuto: root.check(true) }
                Pillola { testo: Lingua.t("Apri lo Store"); pieno: root.total > 0; onPremuto: root.openStore() }
            }
        }
    }
}
