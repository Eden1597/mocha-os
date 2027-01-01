import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

// Pagina "Check-up": stato del sistema in un colpo d'occhio, cosa e' cambiato, azioni per sistemare.
Item {
    id: page
    readonly property color accent: win.accentNow
    readonly property var r: chk.report
    readonly property var sum: r.summary || {}
    readonly property var stateColor: ({ ok: Theme.green, warn: Theme.yellow, bad: Theme.red, info: Theme.blue })
    // icone simboliche Adwaita per percorso: il tema MochaAccent ne ridisegna alcune in modo poco chiaro
    readonly property string adw: "file:///usr/share/icons/Adwaita/symbolic/"
    readonly property var stateIcon: ({ ok: adw + "actions/object-select-symbolic.svg", warn: adw + "status/dialog-warning-symbolic.svg",
                                        bad: adw + "status/dialog-error-symbolic.svg", info: adw + "status/dialog-information-symbolic.svg" })
    readonly property var itemIcon: ({ disk: "drive-harddisk", space: "drive-harddisk-root", updates: "mochaglass-store",
                                       snap: "document-save-all", services: "system-run", mocha: "preferences-desktop-theme",
                                       firewall: "security-high", backup: "folder-sync", boot: "system-reboot" })
    property bool loaded: false
    function start() { if (visible && !loaded) { loaded = true; chk.refresh() } }
    onVisibleChanged: start()
    Component.onCompleted: start()

    function act(a) {
        if (a === "store") sysm.openStore()
        else if (a === "snapshot") sysm.snapshotNow()
        else if (a === "repair") chk.repair()
    }
    readonly property var actionText: ({ store: Lingua.t("Apri Mocha Store"), snapshot: Lingua.t("Fai una snapshot"), repair: Lingua.t("Riavvia i servizi") })

    QQC2.ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth; rightPadding: 0
        ColumnLayout {
            width: parent.width - 44
            x: 22
            spacing: 16
            Protagonista {
                sopra: page.r.checkedAt ? Lingua.t("Controllato alle %1", new Date(page.r.checkedAt * 1000).toLocaleTimeString(Qt.locale(Lingua.regione()), "HH:mm")) : ""
                titolo: chk.headline
                sotto: page.r.versions ? Lingua.t("Fedora %1, Plasma %2, kernel %3", page.r.versions.fedora, page.r.versions.plasma, page.r.versions.kernel) : ""
                Btn { inverso: true; primary: true; text: chk.busy ? Lingua.t("Controllo…") : Lingua.t("Ricontrolla"); enabled: !chk.busy; opacity: enabled ? 1 : 0.45; onClicked: chk.refresh() }
            }

            // ---- cosa e' cambiato (dopo un aggiornamento grosso)
            Rectangle {
                visible: (page.r.changes || []).length > 0
                Layout.fillWidth: true
                implicitHeight: chg.implicitHeight + 28
                radius: 16; color: Qt.alpha(page.accent, 0.10); border.color: Qt.alpha(page.accent, 0.35)
                ColumnLayout {
                    id: chg
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    spacing: 4
                    QQC2.Label {
                        font.pixelSize: 16; font.weight: Font.Bold; color: Theme.text
                        text: (page.r.changedAt ? Lingua.t("Cosa è cambiato (%1)", new Date(page.r.changedAt * 1000).toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMMM"))) : Lingua.t("Cosa è cambiato"))
                    }
                    Repeater { model: page.r.changes || []; QQC2.Label { required property string modelData; text: "•  " + modelData } }
                }
            }

            // ---- controlli
            GridLayout {
                Layout.fillWidth: true
                columns: width > 760 ? 2 : 1
                columnSpacing: 12; rowSpacing: 12
                Repeater {
                    model: page.r.items || []
                    Rectangle {
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: row.implicitHeight + 28
                        radius: 16; color: Qt.rgba(1, 1, 1, 0.05); border.color: Qt.rgba(1, 1, 1, 0.08)
                        RowLayout {
                            id: row
                            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 14 }
                            spacing: 12
                            Rectangle {
                                implicitWidth: 40; implicitHeight: 40; radius: 20
                                color: Qt.alpha(page.stateColor[modelData.state] || page.accent, 0.18)
                                Kirigami.Icon { anchors.centerIn: parent; implicitWidth: 22; implicitHeight: 22; source: page.itemIcon[modelData.id] || "dialog-information" }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                RowLayout {
                                    spacing: 6
                                    QQC2.Label { text: modelData.title; font.weight: Font.DemiBold }
                                    Kirigami.Icon {
                                        implicitWidth: 14; implicitHeight: 14; isMask: true
                                        source: page.stateIcon[modelData.state]; color: page.stateColor[modelData.state]
                                    }
                                }
                                QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.75; text: modelData.detail }
                            }
                            QQC2.Button {
                                visible: modelData.action !== "" && modelData.state !== "ok"
                                text: page.actionText[modelData.action] || ""
                                onClicked: page.act(modelData.action)
                            }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                QQC2.Switch {
                    text: Lingua.t("Avvisami all'accesso")
                    checked: chk.notify
                    onToggled: chk.setNotify(checked)
                }
                QQC2.Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.6
                    text: chk.notify ? Lingua.t("Il check-up gira da solo a ogni accesso: ti avvisa solo se trova un problema o se Plasma o Fedora sono stati aggiornati.")
                                     : Lingua.t("Il check-up gira comunque a ogni accesso e annota cosa è cambiato, ma senza notifiche: lo vedi qui.")
                }
            }
            Item { implicitHeight: 16 }
        }
    }
}
