import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha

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
    readonly property var actionText: ({ store: "Apri Mocha Store", snapshot: "Fai una snapshot", repair: "Riavvia i servizi" })

    QQC2.ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        ColumnLayout {
            width: Math.min(parent.width - 48, 900)
            x: 24
            spacing: 16
            Item { implicitHeight: 8 }

            // ---- riepilogo
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: head.implicitHeight + 40
                radius: 20
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Qt.alpha(page.stateColor[page.sum.state] || page.accent, 0.22) }
                    GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.04) }
                }
                border.color: Qt.rgba(1, 1, 1, 0.08)
                RowLayout {
                    id: head
                    anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 22 }
                    spacing: 18
                    Rectangle {
                        implicitWidth: 56; implicitHeight: 56; radius: 28
                        color: Qt.alpha(page.stateColor[page.sum.state] || page.accent, 0.25)
                        Kirigami.Icon {
                            id: statoIco
                            anchors.centerIn: parent; implicitWidth: 28; implicitHeight: 28; isMask: true
                            color: page.stateColor[page.sum.state] || page.accent
                            source: chk.busy ? "view-refresh-symbolic" : (page.stateIcon[page.sum.state] || "system-search-symbolic")
                            RotationAnimation on rotation { running: chk.busy; onStopped: statoIco.rotation = 0; from: 0; to: 360; duration: 1200; loops: Animation.Infinite }
                        }
                    }
                    ColumnLayout { Layout.maximumWidth: 9999;
                        Layout.fillWidth: true; spacing: 2
                        QQC2.Label { font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; color: Theme.text; text: chk.headline }
                        QQC2.Label {
                            opacity: 0.75
                            text: page.r.checkedAt ? "Controllato alle " + new Date(page.r.checkedAt * 1000).toLocaleTimeString(Qt.locale(), "HH:mm")
                                                     + (page.r.versions ? "  ·  Fedora " + page.r.versions.fedora + ", Plasma " + page.r.versions.plasma + ", kernel " + page.r.versions.kernel : "")
                                                   : "Disco, aggiornamenti, snapshot, servizi, firewall e Mocha OS"
                        }
                    }
                    QQC2.Button { text: "Ricontrolla"; icon.name: "view-refresh"; enabled: !chk.busy; onClicked: chk.refresh() }
                }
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
                        text: "Cosa è cambiato" + (page.r.changedAt ? " (" + new Date(page.r.changedAt * 1000).toLocaleDateString(Qt.locale(), "d MMMM") + ")" : "")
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
                    text: "Avvisami all'accesso"
                    checked: chk.notify
                    onToggled: chk.setNotify(checked)
                }
                QQC2.Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.6
                    text: chk.notify ? "Il check-up gira da solo a ogni accesso: ti avvisa solo se trova un problema o se Plasma o Fedora sono stati aggiornati."
                                     : "Il check-up gira comunque a ogni accesso e annota cosa è cambiato, ma senza notifiche: lo vedi qui."
                }
            }
            Item { implicitHeight: 16 }
        }
    }
}
