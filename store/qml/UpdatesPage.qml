import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

ColumnLayout {
    id: page
    spacing: 14
    function ensure() { if (visible && !store.updatesChecked && !store.updatesLoading) store.refreshUpdates() }
    onVisibleChanged: ensure()
    Component.onCompleted: ensure()
    readonly property var flat: store.updates.filter(u => u.kind === "flatpak")
    readonly property var rpms: store.updates.filter(u => u.kind === "rpm")

    RowLayout {
        Layout.topMargin: 24; Layout.leftMargin: 28; Layout.rightMargin: 28
        SectionTitle {
            Layout.fillWidth: true
            title: "Aggiornamenti"
            subtitle: store.updatesLoading ? "Controllo gli aggiornamenti… puoi continuare a usare lo store."
                    : store.updatesError !== "" ? store.updatesError
                    : !store.updatesChecked ? "Premi Controlla per cercare aggiornamenti."
                    : store.updates.length === 0 ? "Tutto aggiornato." : store.updates.length + " aggiornamenti disponibili."
        }
        GlassButton { text: "Controlla"; iconName: "view-refresh"; enabled: !store.updatesLoading; onClicked: store.refreshUpdates() }
        GlassButton {
            text: "Al riavvio"; iconName: "system-reboot"
            visible: page.rpms.length > 0
            enabled: !store.busy["updates"] && !store.busy["download"] && !store.busy["offline"]
            QQC2.ToolTip.visible: hovered; QQC2.ToolTip.delay: 500
            QQC2.ToolTip.text: "Scarica ora i pacchetti di sistema e li installa al prossimo riavvio, a sistema fermo: il modo più sicuro per gli aggiornamenti grossi."
            onClicked: store.updateOnReboot()
        }
        GlassButton { text: "Aggiorna tutto"; primary: true; iconName: "update-none"; enabled: store.updates.length > 0 && !store.busy["updates"]; onClicked: store.updateAll() }
    }
    GlassCard {
        visible: store.offlinePending > 0
        Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
        Layout.preferredHeight: 58
        hoverable: false
        color: Qt.alpha(store.accent, 0.10); border.color: Qt.alpha(store.accent, 0.35)
        RowLayout {
            anchors.fill: parent; anchors.margins: 12
            Kirigami.Icon { implicitWidth: 20; implicitHeight: 20; source: "system-reboot"; color: store.accent }
            QQC2.Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text; font.pointSize: 9.5
                text: (store.offlinePending === 1 ? "1 aggiornamento di sistema pronto: si installa" : store.offlinePending + " aggiornamenti di sistema pronti: si installano") + " al prossimo riavvio."
            }
            GlassButton { text: "Annulla"; iconName: "dialog-cancel"; onClicked: store.cancelOffline() }
            GlassButton { text: "Riavvia ora"; primary: true; iconName: "system-reboot"; onClicked: store.rebootNow() }
        }
    }
    QQC2.Label {
        Layout.leftMargin: 28; Layout.rightMargin: 28; Layout.fillWidth: true
        wrapMode: Text.Wrap; font.pointSize: 9
        color: store.snapshotsReady ? Theme.green : Theme.subtext
        text: store.snapshotsReady
              ? "✓ Prima di aggiornare salvo una copia del sistema: se qualcosa va storto, torni indietro da «Ripristina»."
              : "Prima di aggiornare non posso salvare una copia del sistema: su questo PC non è attiva, o la gestisce chi lo amministra."
    }
    GlassCard {
        Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
        Layout.preferredHeight: 54
        hoverable: false
        color: Qt.alpha(Theme.yellow, 0.08); border.color: Qt.alpha(Theme.yellow, 0.3)
        RowLayout {
            anchors.fill: parent; anchors.margins: 14
            Kirigami.Icon { implicitWidth: 18; implicitHeight: 18; source: "network-wireless"; color: Theme.yellow }
            QQC2.Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text; font.pointSize: 9
                text: "Aggiorna con una connessione stabile. Se cade a metà te lo dico e puoi riprovare."
            }
        }
    }
    QQC2.BusyIndicator { Layout.alignment: Qt.AlignHCenter; running: store.updatesLoading; visible: running }
    QQC2.ScrollView {
        Layout.fillWidth: true; Layout.fillHeight: true
        Layout.leftMargin: 28; Layout.rightMargin: 28
        contentWidth: availableWidth
        ColumnLayout {
            width: parent.width
            spacing: 16
            Repeater {
                model: [ { title: "App Flatpak", items: page.flat, pill: "flathub" },
                         { title: "Pacchetti di sistema", items: page.rpms, pill: "fedora" } ]
                delegate: GlassCard {
                    required property var modelData
                    visible: modelData.items.length > 0
                    Layout.fillWidth: true
                    Layout.preferredHeight: col.implicitHeight + 28
                    hoverable: false
                    ColumnLayout {
                        id: col
                        anchors.fill: parent; anchors.margins: 14
                        spacing: 4
                        RowLayout {
                            SourcePill { source: modelData.pill }
                            QQC2.Label { text: modelData.title + " (" + modelData.items.length + ")"; color: Theme.text; font.weight: Font.DemiBold }
                        }
                        Repeater {
                            model: modelData.items.slice(0, 300)
                            RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                QQC2.Label { text: modelData.name; color: Theme.text; Layout.fillWidth: true; elide: Text.ElideRight }
                                QQC2.Label { text: modelData.to_v; color: Theme.subtext }
                                QQC2.Label { text: modelData.source; color: Theme.overlay; Layout.preferredWidth: 150; elide: Text.ElideRight; horizontalAlignment: Text.AlignRight }
                            }
                        }
                    }
                }
            }
        }
    }
}
