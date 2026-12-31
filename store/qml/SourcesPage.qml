import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."
import "Lingua.js" as Lingua

QQC2.ScrollView {
    id: page
    contentWidth: availableWidth; rightPadding: 0
    property var pending: null

    ColumnLayout {
        width: page.availableWidth
        spacing: 14
        QQC2.Label { Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28; wrapMode: Text.Wrap; color: Theme.subtext
                     text: Lingua.t("Quando attivi un repository, il sistema ti chiede la password.") }
        Repeater {
            model: store.sources
            delegate: GlassCard {
                required property var modelData
                Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
                Layout.preferredHeight: 84
                hoverable: false
                readonly property var job: store.busy["source:" + modelData.key]
                RowLayout {
                    anchors.fill: parent; anchors.margins: 16
                    spacing: 16
                    Rectangle {
                        width: 44; height: 44; radius: 22
                        color: Qt.alpha(modelData.color, 0.16); border.width: 1; border.color: Qt.alpha(modelData.color, 0.5)
                        Kirigami.Icon {
                            anchors.centerIn: parent; width: 22; height: 22; color: modelData.color; isMask: true
                            source: modelData.kind === "flatpak" ? "folder-cloud" : modelData.kind === "file" ? "application-x-executable-symbolic"
                                  : modelData.kind === "theme" ? "draw-brush" : "package-x-generic-symbolic"
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        RowLayout {
                            QQC2.Label { text: modelData.name; color: Theme.text; font.weight: Font.DemiBold; font.pointSize: 11 }
                            Rectangle {
                                visible: !modelData.official
                                height: 18; width: nt.implicitWidth + 12; radius: 9
                                color: Qt.alpha(Theme.yellow, 0.14); border.width: 1; border.color: Qt.alpha(Theme.yellow, 0.4)
                                QQC2.Label { id: nt; anchors.centerIn: parent; text: Lingua.t("non ufficiale"); color: Theme.yellow; font.pointSize: 9 }
                            }
                            Rectangle {
                                visible: modelData.official
                                height: 18; width: of.implicitWidth + 12; radius: 9
                                color: Qt.alpha(Theme.green, 0.12); border.width: 1; border.color: Qt.alpha(Theme.green, 0.4)
                                QQC2.Label { id: of; anchors.centerIn: parent; text: Lingua.t("ufficiale"); color: Theme.green; font.pointSize: 9 }
                            }
                        }
                        QQC2.Label { text: modelData.description; color: Theme.subtext; wrapMode: Text.Wrap; Layout.fillWidth: true; font.pointSize: 9 }
                    }
                    QQC2.BusyIndicator { visible: !!parent.parent.job; running: visible; implicitWidth: 28; implicitHeight: 28 }
                    QQC2.Label { visible: !modelData.toggle; text: modelData.enabled ? Lingua.t("Attiva") : Lingua.t("Non attiva"); color: modelData.enabled ? Theme.green : Theme.overlay }
                    QQC2.Switch {
                        visible: modelData.toggle
                        enabled: !parent.parent.job
                        checked: modelData.enabled
                        onToggled: {
                            const want = checked
                            checked = Qt.binding(() => modelData.enabled)
                            page.pending = { key: modelData.key, name: modelData.name, on: want, official: modelData.official, description: modelData.description }
                            confirm.open()
                        }
                    }
                }
            }
        }

        // ------------- COPR
        GlassCard {
            Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28; Layout.bottomMargin: 24
            Layout.preferredHeight: copr.implicitHeight + 32
            hoverable: false
            ColumnLayout {
                id: copr
                anchors.fill: parent; anchors.margins: 16
                spacing: 8
                RowLayout {
                    SourcePill { source: "copr" }
                    QQC2.Label { text: Lingua.t("Repository COPR attivi"); color: Theme.text; font.weight: Font.DemiBold }
                }
                Repeater {
                    model: store.coprRepos
                    RowLayout {
                        required property string modelData
                        Layout.fillWidth: true
                        Kirigami.Icon { implicitWidth: 16; implicitHeight: 16; source: "package-x-generic-symbolic"; color: Theme.yellow; isMask: true }
                        QQC2.Label { text: modelData; color: Theme.text; Layout.fillWidth: true }
                        GlassButton { text: Lingua.t("Disattiva"); danger: true; implicitHeight: 28; onClicked: { page.pending = { key: "copr-remove", name: modelData, on: false, official: false, description: "" }; confirm.open() } }
                    }
                }
                RowLayout {
                    Layout.topMargin: 6
                    QQC2.TextField {
                        id: coprName
                        Layout.fillWidth: true
                        placeholderText: Lingua.t("Aggiungi un COPR: proprietario/progetto")
                        color: Theme.text
                    }
                    GlassButton {
                        text: Lingua.t("Aggiungi"); iconName: "list-add"
                        enabled: /^[A-Za-z0-9_][\w.-]*\/[\w.+-]+$/.test(coprName.text.trim())
                        onClicked: { page.pending = { key: "copr-add", name: coprName.text.trim(), on: true, official: false, description: Lingua.t("Pacchetti preparati da un singolo sviluppatore: aggiungi solo COPR di cui ti fidi.") }; confirm.open() }
                    }
                }
            }
        }
    }

    QQC2.Dialog {
        id: confirm
        anchors.centerIn: QQC2.Overlay.overlay
        modal: true
        width: 460
        title: page.pending ? (page.pending.on ? Lingua.t("Attivare ") : Lingua.t("Disattivare ")) + page.pending.name + "?" : ""
        standardButtons: QQC2.Dialog.Cancel | QQC2.Dialog.Ok
        onAboutToShow: standardButton(QQC2.Dialog.Ok).text = page.pending && page.pending.on ? Lingua.t("Attiva") : Lingua.t("Disattiva")
        ColumnLayout {
            width: parent.width
            QQC2.Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap
                text: !page.pending ? "" : page.pending.on
                      ? (page.pending.description + (page.pending.official ? "" : Lingua.t("\n\nÈ una sorgente non ufficiale: Fedora non controlla questi pacchetti."))
                         + (page.pending.key === "appimage" ? Lingua.t("\n\nVerrà scaricato il catalogo di AppImageHub.") : Lingua.t("\n\nVerranno scaricati i dati del repository; ti verrà chiesta la password nel dialogo di sistema.")))
                      : Lingua.t("La sorgente verrà disattivata. Le app già installate restano.")
            }
        }
        onAccepted: {
            const p = page.pending
            if (p.key === "copr-add") { store.addCopr(p.name); coprName.text = "" }
            else if (p.key === "copr-remove") store.removeCopr(p.name)
            else store.toggleSource(p.key, p.on)
        }
    }
}
