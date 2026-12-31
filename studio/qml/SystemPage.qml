import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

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
        QQC2.Button { text: Lingua.t("Copia"); icon.name: "edit-copy"; onClicked: sysm.copy(cmd) }
    }

    QQC2.ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth; rightPadding: 0
        ColumnLayout {
            width: parent.width - 44
            x: 22
            spacing: 16

            // ---- aggiornamenti
            Card {
                title: Lingua.t("Aggiornamenti"); icon: "mochaglass-store"
                Note {
                    text: sysm.checking ? Lingua.t("Controllo in corso…")
                        : (page.c.offline || 0) > 0 ? Lingua.t("%1 aggiornamenti di sistema pronti: verranno installati al prossimo riavvio.", page.c.offline)
                        : page.total === 0 ? ((page.c.error || "") !== "" ? Lingua.t("Non sono riuscito a controllare (%1).", page.c.error) : Lingua.t("Tutto aggiornato."))
                        : Lingua.t("Disponibili: %1.", [page.c.rpm > 0 ? Lingua.t("%1 pacchetti di sistema", page.c.rpm) : "",
                                             page.c.flatpak > 0 ? Lingua.t("%1 app Flatpak", page.c.flatpak) : ""].filter(s => s).join(Lingua.t(" e ")))
                }
                RowLayout {
                    QQC2.Button { text: Lingua.t("Controlla ora"); icon.name: "view-refresh"; enabled: !sysm.checking; onClicked: sysm.checkUpdates() }
                    QQC2.Button { text: Lingua.t("Apri Mocha Store"); icon.name: "mochaglass-store"; highlighted: true; onClicked: sysm.openStore() }
                }
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout { Layout.maximumWidth: 9999;
                        Layout.fillWidth: true; spacing: 2
                        QQC2.Label { text: Lingua.t("Icona degli aggiornamenti nel pannello") }
                        Note { text: Lingua.t("Accanto all'area di notifica: un pallino conta gli aggiornamenti, con un clic vedi i dettagli."); font.pointSize: 9 }
                    }
                    QQC2.Switch { checked: sysm.widgetOn; onToggled: sysm.setWidget(checked) }
                }
            }

            // ---- snapshot
            Card {
                title: Lingua.t("Snapshot del sistema"); icon: "document-save-all"
                Note {
                    text: sysm.snapsReady
                        ? Lingua.t("Attive: prima di ogni aggiornamento (dnf o Mocha Store) viene salvata una fotografia del sistema. I tuoi file in /home non vengono toccati da un ripristino.")
                        : sysm.amministra ? Lingua.t("Non attive. Per attivarle lancia questo comando nel terminale (ti chiederà la password):")
                        : Lingua.t("Le gestisce chi amministra questo PC.")
                }
                CmdRow { visible: !sysm.snapsReady && sysm.amministra; cmd: sysm.snapCmd }
                Repeater {
                    model: sysm.snaps
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        QQC2.Label { text: "#" + modelData.number; opacity: 0.6; Layout.preferredWidth: 40 }
                        QQC2.Label { text: modelData.date; opacity: 0.8; Layout.preferredWidth: 160 }
                        QQC2.Label { text: modelData.description || Lingua.t("(senza descrizione)"); elide: Text.ElideRight; Layout.fillWidth: true }
                        Kirigami.Icon { visible: modelData.important; source: "emblem-important"; implicitWidth: 16; implicitHeight: 16 }
                    }
                }
                RowLayout {
                    visible: sysm.snapsReady
                    QQC2.Button { text: Lingua.t("Crea snapshot ora"); icon.name: "list-add"; enabled: sysm.busy === ""; onClicked: sysm.snapshotNow() }
                    QQC2.Button { text: Lingua.t("Ripristina o gestisci…"); icon.name: "btrfs-assistant"; onClicked: sysm.openSnapshots() }
                }
            }

            // ---- avvio
            Card {
                title: Lingua.t("Avvio"); icon: "system-reboot"
                Note {
                    text: !sysm.boot.installed ? Lingua.t("Menu di avvio e schermata di caricamento sono quelli standard di Fedora.")
                        : sysm.boot.stale ? Lingua.t("Il tema di avvio usa un accento diverso da quello attuale: rigeneralo e reinstallalo.")
                        : Lingua.t("Menu di avvio e schermata di caricamento sono in stile Mocha OS, con l'accento attuale.")
                }
                RowLayout {
                    visible: sysm.boot.installed
                    spacing: 8
                    QQC2.Label { text: Lingua.t("Accento del tema di avvio"); opacity: 0.8 }
                    Rectangle { width: 18; height: 18; radius: 9; color: sysm.boot.accent || "transparent"; border.color: page.line }
                    QQC2.Label { text: Lingua.t("attuale"); opacity: 0.8; leftPadding: 8 }
                    Rectangle { width: 18; height: 18; radius: 9; color: sysm.boot.current || "transparent"; border.color: page.line }
                }
                RowLayout {
                    QQC2.Button {
                        text: Lingua.t("Rigenera con l'accento attuale"); icon.name: "color-management"
                        enabled: sysm.busy === ""; onClicked: sysm.regenerateBoot()
                    }
                }
                Note { text: Lingua.t("Per installarlo (o reinstallarlo dopo averlo rigenerato) lancia nel terminale:"); font.pointSize: 9 }
                CmdRow { cmd: sysm.bootCmd }
                Note { text: Lingua.t("Il menu di avvio compare solo se tieni premuto Maiusc all'accensione. Per tornare all'avvio standard aggiungi --ripristina al comando."); font.pointSize: 9 }
            }

            QQC2.Label { visible: sysm.status !== ""; text: sysm.status; color: page.accent; Layout.fillWidth: true; wrapMode: Text.Wrap }
            Item { implicitHeight: 16 }
        }
    }
}
