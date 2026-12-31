import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha as Comune
import "."
import "Lingua.js" as Lingua

ColumnLayout {
    id: page
    spacing: 14
    function ensure() { if (visible && !store.updatesChecked && !store.updatesLoading) store.refreshUpdates() }
    onVisibleChanged: ensure()
    Component.onCompleted: ensure()
    readonly property var flat: store.updates.filter(u => u.kind === "flatpak")
    readonly property var rpms: store.updates.filter(u => u.kind === "rpm")

    Comune.Protagonista {
        Layout.leftMargin: 28; Layout.rightMargin: 28
        readonly property int n: store.updates.length
        titolo: store.updatesLoading ? Lingua.t("Controllo gli aggiornamenti…") : store.updatesError !== "" ? Lingua.t("Non sono riuscito a controllare")
              : !store.updatesChecked ? Lingua.t("Vediamo se c'è qualcosa di nuovo") : n === 0 ? Lingua.t("Tutto aggiornato") : n === 1 ? Lingua.t("1 aggiornamento pronto") : Lingua.t("%1 aggiornamenti pronti", n)
        sotto: store.updatesLoading ? "" : store.updatesError !== "" ? store.updatesError : n > 0 ? Lingua.t("Usa una connessione stabile. Se cade a metà te lo dico e puoi riprovare.") : ""
        Comune.Btn { visible: store.updates.length > 0; inverso: true; primary: true; text: Lingua.t("Aggiorna tutto"); enabled: !store.busy["updates"]; opacity: enabled ? 1 : 0.45; onClicked: store.updateAll() }
        Comune.Btn { id: alRiavvio; visible: page.rpms.length > 0; inverso: true; text: Lingua.t("Al riavvio"); enabled: !store.busy["updates"] && !store.busy["download"] && !store.busy["offline"]; opacity: enabled ? 1 : 0.45
                     onClicked: store.updateOnReboot()
                     HoverHandler { id: su }
                     QQC2.ToolTip.visible: su.hovered; QQC2.ToolTip.delay: 500
                     QQC2.ToolTip.text: Lingua.t("Scarica ora i pacchetti di sistema e li installa al prossimo riavvio, a sistema fermo: il modo più sicuro per gli aggiornamenti grossi.") }
        Comune.Btn { inverso: true; primary: store.updates.length === 0; text: Lingua.t("Controlla"); enabled: !store.updatesLoading; opacity: enabled ? 1 : 0.45; onClicked: store.refreshUpdates() }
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
                text: (store.offlinePending === 1 ? Lingua.t("1 aggiornamento di sistema pronto: si installa al prossimo riavvio.") : Lingua.t("%1 aggiornamenti di sistema pronti: si installano al prossimo riavvio.", store.offlinePending))
            }
            GlassButton { text: Lingua.t("Annulla"); iconName: "dialog-cancel"; onClicked: store.cancelOffline() }
            GlassButton { text: Lingua.t("Riavvia ora"); iconName: "system-reboot"; onClicked: store.rebootNow() }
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
                model: [ { title: Lingua.t("App Flatpak"), items: page.flat, pill: "flathub" },
                         { title: Lingua.t("Pacchetti di sistema"), items: page.rpms, pill: "fedora" } ]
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
