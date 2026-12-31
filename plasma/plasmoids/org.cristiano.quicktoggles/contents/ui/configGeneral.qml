import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import QtQuick.Dialogs
import "Lingua.js" as Lingua

KCM.SimpleKCM {
    property alias cfg_showWifi: wifi.checked
    property alias cfg_showBluetooth: bt.checked
    property alias cfg_showDnd: dnd.checked
    property alias cfg_showNight: night.checked
    property alias cfg_showVpn: vpn.checked
    property alias cfg_showProfile: profile.checked
    property alias cfg_showCaffeine: caf.checked
    property alias cfg_showMic: mic.checked
    property alias cfg_showPause: pause.checked
    property alias cfg_showVolume: vol.checked
    property alias cfg_showBrightness: bri.checked
    property alias cfg_showActions: act.checked
    property alias cfg_showPhone: phone.checked
    property string cfg_accentColor
    property alias cfg_useSystemAccent: sysacc.checked
    property alias cfg_wallRotate: wrot.checked
    property alias cfg_wallMinutes: wmin.value
    property alias cfg_wallFolder: wdir.text

    Kirigami.FormLayout {
        QQC2.CheckBox { id: wifi; Kirigami.FormData.label: Lingua.t("Toggle:"); text: "Wi‑Fi" }
        QQC2.CheckBox { id: bt; text: "Bluetooth" }
        QQC2.CheckBox { id: dnd; text: Lingua.t("Non disturbare") }
        QQC2.CheckBox { id: night; text: Lingua.t("Luce notturna") }
        QQC2.CheckBox { id: vpn; text: "VPN" }
        QQC2.CheckBox { id: profile; text: Lingua.t("Profilo energetico") }
        QQC2.CheckBox { id: caf; text: Lingua.t("Caffeina (niente sospensione)") }
        QQC2.CheckBox { id: mic; text: Lingua.t("Microfono") }
        QQC2.CheckBox { id: pause; text: Lingua.t("Acqua e pause") }
        Item { Kirigami.FormData.isSection: true }
        QQC2.CheckBox { id: vol; Kirigami.FormData.label: Lingua.t("Cursori:"); text: Lingua.t("Volume") }
        QQC2.CheckBox { id: bri; text: Lingua.t("Luminosità monitor") }
        Item { Kirigami.FormData.isSection: true }
        QQC2.CheckBox { id: phone; Kirigami.FormData.label: Lingua.t("Telefono:"); text: Lingua.t("Scheda del telefono (batteria, messaggi, schermo, file)") }
        QQC2.CheckBox { id: act; Kirigami.FormData.label: Lingua.t("In basso:"); text: Lingua.t("Pulsanti azione (screenshot, impostazioni, blocca, spegni)") }
        Item { Kirigami.FormData.isSection: true }
        QQC2.CheckBox { id: wrot; Kirigami.FormData.label: Lingua.t("Sfondi:"); text: Lingua.t("Cambia sfondo automaticamente (accento, icone e cursore seguono)") }
        RowLayout {
            enabled: wrot.checked
            QQC2.Label { text: Lingua.t("Ogni") }
            QQC2.SpinBox { id: wmin; from: 1; to: 1440; stepSize: 5; editable: true }
            QQC2.Label { text: Lingua.t("minuti") }
        }
        RowLayout {
            Layout.fillWidth: true
            QQC2.TextField { id: wdir; Layout.fillWidth: true; placeholderText: "~/…" }
            QQC2.Button { icon.name: "folder-open"; text: Lingua.t("Scegli…"); onClicked: folderDlg.open() }
        }
        QQC2.Label {
            text: Lingua.t("Metti le immagini nella cartella: ognuna esce una volta prima di ripetersi, diversa per ogni monitor.")
            opacity: 0.7; wrapMode: Text.WordWrap; Layout.maximumWidth: Kirigami.Units.gridUnit * 22
        }
        Item { Kirigami.FormData.isSection: true }
        QQC2.CheckBox { id: sysacc; Kirigami.FormData.label: Lingua.t("Colore attivo:"); text: Lingua.t("Segui l'accento di sistema (dagli sfondi)") }
        RowLayout {
            enabled: !sysacc.checked
            Repeater {
                model: ["#b4befe", "#cba6f7", "#89b4fa", "#94e2d5", "#a6e3a1", "#f9e2af", "#fab387", "#f38ba8"]
                delegate: Rectangle {
                    width: 26; height: 26; radius: 13; color: modelData
                    border.width: cfg_accentColor === modelData ? 3 : 0
                    border.color: Kirigami.Theme.textColor
                    MouseArea { anchors.fill: parent; onClicked: cfg_accentColor = modelData }
                }
            }
        }
    }
    FolderDialog {
        id: folderDlg
        title: Lingua.t("Cartella degli sfondi")
        onAccepted: wdir.text = decodeURIComponent(selectedFolder.toString().replace("file://", ""))
    }
}
