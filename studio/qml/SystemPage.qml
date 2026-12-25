import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha

// Pagina "Store e avvio": aggiornamenti e Mocha Store, icona nel pannello, snapshot, avvio.
Item {
    id: page
    readonly property color accent: win.accentNow
    readonly property color glass: Qt.rgba(1, 1, 1, 0.05)
    readonly property color line: Qt.rgba(1, 1, 1, 0.08)
    readonly property var c: sysm.counts
    readonly property int total: (c.rpm || 0) + (c.flatpak || 0)
    onVisibleChanged: if (visible) sysm.refresh()

    component Card: Rectangle {
        default property alias content: col.data
        property string title
        property string icon
        Layout.fillWidth: true
        implicitHeight: col.implicitHeight + 32
        radius: 16; color: page.glass; border.color: page.line
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
            spacing: 10
            RowLayout {
                spacing: 10
                Kirigami.Icon { source: icon; implicitWidth: 22; implicitHeight: 22 }
                QQC2.Label { font.pixelSize: 16; font.weight: Font.Bold; color: Theme.text; text: title }
            }
        }
    }
    component Note: QQC2.Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.8
    }
    component CmdRow: RowLayout {
        property string cmd
        Layout.fillWidth: true
        QQC2.TextField {
            Layout.fillWidth: true; readOnly: true; text: cmd
            font.family: "JetBrains Mono"; font.pixelSize: 12
        }
        QQC2.Button { text: "Copia"; icon.name: "edit-copy"; onClicked: sysm.copy(cmd) }
    }

    QQC2.ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        ColumnLayout {
            width: Math.min(parent.width - 48, 900)
            x: 24
            spacing: 16
            Item { implicitHeight: 8 }
            QQC2.Label { text: "Store e avvio"; font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; color: Theme.text }
            Note { text: "Aggiornamenti, Mocha Store, snapshot del sistema e aspetto dell'avvio, tutto in un posto." }

            // ---- aggiornamenti
            Card {
                title: "Aggiornamenti"; icon: "mochaglass-store"
                Note {
                    text: sysm.checking ? "Controllo in corso…"
                        : (page.c.offline || 0) > 0 ? page.c.offline + " aggiornamenti di sistema pronti: verranno installati al prossimo riavvio."
                        : page.total === 0 ? ((page.c.error || "") !== "" ? "Non sono riuscito a controllare (" + page.c.error + ")." : "Tutto aggiornato.")
                        : "Disponibili: " + [page.c.rpm > 0 ? page.c.rpm + " pacchetti di sistema" : "",
                                             page.c.flatpak > 0 ? page.c.flatpak + " app Flatpak" : ""].filter(s => s).join(" e ") + "."
                }
                RowLayout {
                    QQC2.Button { text: "Controlla ora"; icon.name: "view-refresh"; enabled: !sysm.checking; onClicked: sysm.checkUpdates() }
                    QQC2.Button { text: "Apri Mocha Store"; icon.name: "mochaglass-store"; highlighted: true; onClicked: sysm.openStore() }
                }
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout { Layout.maximumWidth: 9999;
                        Layout.fillWidth: true; spacing: 2
                        QQC2.Label { text: "Icona degli aggiornamenti nel pannello" }
                        Note { text: "Accanto all'area di notifica: un pallino conta gli aggiornamenti, con un clic vedi i dettagli."; font.pointSize: 9 }
                    }
                    QQC2.Switch { checked: sysm.widgetOn; onToggled: sysm.setWidget(checked) }
                }
            }

            // ---- snapshot
            Card {
                title: "Snapshot del sistema"; icon: "document-save-all"
                Note {
                    text: sysm.snapsReady
                        ? "Attive: prima di ogni aggiornamento (dnf o Mocha Store) viene salvata una fotografia del sistema. I tuoi file in /home non vengono toccati da un ripristino."
                        : sysm.amministra ? "Non attive. Per attivarle lancia questo comando nel terminale (ti chiederà la password):"
                        : "Le gestisce chi amministra questo PC."
                }
                CmdRow { visible: !sysm.snapsReady && sysm.amministra; cmd: sysm.snapCmd }
                Repeater {
                    model: sysm.snaps
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        QQC2.Label { text: "#" + modelData.number; opacity: 0.6; Layout.preferredWidth: 40 }
                        QQC2.Label { text: modelData.date; opacity: 0.8; Layout.preferredWidth: 160 }
                        QQC2.Label { text: modelData.description || "(senza descrizione)"; elide: Text.ElideRight; Layout.fillWidth: true }
                        Kirigami.Icon { visible: modelData.important; source: "emblem-important"; implicitWidth: 16; implicitHeight: 16 }
                    }
                }
                RowLayout {
                    visible: sysm.snapsReady
                    QQC2.Button { text: "Crea snapshot ora"; icon.name: "list-add"; enabled: sysm.busy === ""; onClicked: sysm.snapshotNow() }
                    QQC2.Button { text: "Ripristina o gestisci…"; icon.name: "btrfs-assistant"; onClicked: sysm.openSnapshots() }
                }
            }

            // ---- avvio
            Card {
                title: "Avvio"; icon: "system-reboot"
                Note {
                    text: !sysm.boot.installed ? "Menu di avvio e schermata di caricamento sono quelli standard di Fedora."
                        : sysm.boot.stale ? "Il tema di avvio usa un accento diverso da quello attuale: rigeneralo e reinstallalo."
                        : "Menu di avvio e schermata di caricamento sono in stile Mocha OS, con l'accento attuale."
                }
                RowLayout {
                    visible: sysm.boot.installed
                    spacing: 8
                    QQC2.Label { text: "Accento del tema di avvio"; opacity: 0.8 }
                    Rectangle { width: 18; height: 18; radius: 9; color: sysm.boot.accent || "transparent"; border.color: page.line }
                    QQC2.Label { text: "attuale"; opacity: 0.8; leftPadding: 8 }
                    Rectangle { width: 18; height: 18; radius: 9; color: sysm.boot.current || "transparent"; border.color: page.line }
                }
                RowLayout {
                    QQC2.Button {
                        text: "Rigenera con l'accento attuale"; icon.name: "color-management"
                        enabled: sysm.busy === ""; onClicked: sysm.regenerateBoot()
                    }
                }
                Note { text: "Per installarlo (o reinstallarlo dopo averlo rigenerato) lancia nel terminale:"; font.pointSize: 9 }
                CmdRow { cmd: sysm.bootCmd }
                Note { text: "Il menu di avvio compare solo se tieni premuto Shift all'accensione. Per tornare all'avvio standard aggiungi --ripristina al comando."; font.pointSize: 9 }
            }

            QQC2.Label { visible: sysm.status !== ""; text: sysm.status; color: page.accent; Layout.fillWidth: true; wrapMode: Text.Wrap }
            Item { implicitHeight: 16 }
        }
    }
}
