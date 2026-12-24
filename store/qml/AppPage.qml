import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

// Scheda dettagliata di un'app.
Rectangle {
    id: page
    property string appKey: ""
    property var info: ({})
    property string chosen: ""
    color: win.sfocata ? "transparent" : Theme.base

    function reload() {
        info = appKey ? store.app(appKey) : ({})
        const inst = (info.offers || []).find(o => o.installed)
        chosen = inst ? inst.source : (info.recommended || "")
    }
    onAppKeyChanged: reload()
    Connections { target: store; function onCatalogChanged() { page.reload() } }

    readonly property var offer: (info.offers || []).find(o => o.source === chosen) || ({})
    readonly property var job: store.busy[appKey]
    readonly property bool esiste: !!info.name          // finché il catalogo carica, o se l'app non c'è, niente scheda vuota con «Installa»

    QQC2.ScrollView {
        id: sv
        anchors.fill: parent
        contentWidth: availableWidth
        ColumnLayout {
            width: sv.availableWidth
            spacing: 20

            GlassButton {
                Layout.topMargin: 18; Layout.leftMargin: 24
                text: "Indietro"; iconName: "go-previous"
                onClicked: win.openApp = ""
            }

            QQC2.Label {
                id: manca
                visible: !page.esiste
                property bool cercata: false
                Timer { interval: 5000; running: manca.visible; onTriggered: manca.cercata = true }
                Layout.fillWidth: true; Layout.topMargin: 60; horizontalAlignment: Text.AlignHCenter
                text: cercata ? "Non trovo questa app nelle sorgenti attive." : "Cerco l'app…"
                color: Theme.subtext
            }

            // ------------- intestazione
            GlassCard {
                visible: page.esiste
                Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
                Layout.preferredHeight: 190
                hoverable: false
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Qt.alpha(win.accent, 0.16) }
                    GradientStop { position: 1; color: Qt.alpha(Theme.lilac, 0.06) }
                }
                RowLayout {
                    anchors.fill: parent; anchors.margins: 24
                    spacing: 24
                    Kirigami.Icon { Layout.preferredWidth: 112; Layout.preferredHeight: 112; source: page.info.icon || "application-x-executable"; fallback: "application-x-executable" }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        QQC2.Label { text: page.info.name || ""; color: Theme.text; font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; elide: Text.ElideRight; Layout.fillWidth: true }
                        QQC2.Label { text: page.info.summary || ""; color: Theme.subtext; font.pointSize: 11; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        QQC2.Label { visible: !!page.info.developer; text: page.info.developer || ""; color: Theme.overlay }
                        RowLayout {
                            Layout.topMargin: 6
                            spacing: 6
                            QQC2.Label { text: "Installa da:"; color: Theme.subtext }
                            Repeater {
                                model: page.info.offers || []
                                SourcePill {
                                    required property var modelData
                                    big: true
                                    source: modelData.source
                                    selected: page.chosen === modelData.source
                                    onClicked: page.chosen = modelData.source
                                }
                            }
                        }
                    }
                    // azioni
                    ColumnLayout {
                        Layout.preferredWidth: 230
                        spacing: 8
                        GlassButton {
                            Layout.fillWidth: true
                            visible: !page.offer.installed && !page.job
                            primary: true; iconName: "download"
                            text: "Installa"
                            onClicked: store.install(page.appKey, page.chosen)
                        }
                        GlassButton {
                            Layout.fillWidth: true
                            visible: !!page.offer.installed && !page.job
                            primary: true; iconName: "media-playback-start"
                            text: "Apri"
                            onClicked: store.launch(page.appKey)
                        }
                        GlassButton {
                            Layout.fillWidth: true
                            visible: !!page.offer.installed && !page.job
                            danger: true; iconName: "edit-delete"
                            text: "Rimuovi"
                            onClicked: confirmRemove.open()
                        }
                        ColumnLayout {
                            visible: !!page.job
                            Layout.fillWidth: true
                            QQC2.Label { text: page.job ? (page.job.state === "queued" ? "In coda…" : "In corso… " + page.job.progress + "%") : ""; color: Theme.text }
                            QQC2.ProgressBar { Layout.fillWidth: true; from: 0; to: 100; value: page.job ? page.job.progress : 0; indeterminate: !!page.job && page.job.progress === 0 }
                        }
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: page.chosen === page.info.recommended && !page.offer.installed ? "Sorgente consigliata" : (page.offer.version ? "Versione " + page.offer.version : "")
                            color: Theme.overlay; font.pointSize: 9; horizontalAlignment: Text.AlignHCenter
                        }
                    }
                }
            }

            // ------------- screenshot
            ListView {
                Layout.fillWidth: true
                id: galleria
                property var rotte: ({})                    // immagini che non si riescono a scaricare: niente riquadri vuoti
                onModelChanged: rotte = ({})
                Layout.preferredHeight: visible ? 344 : 0
                visible: count > Object.keys(rotte).length
                leftMargin: 28; rightMargin: 28
                orientation: ListView.Horizontal
                spacing: 14
                clip: true
                model: page.info.screenshots || []
                delegate: Rectangle {
                    required property string modelData
                    height: 330
                    visible: shot.status !== Image.Error
                    width: !visible ? 0 : shot.status === Image.Ready ? Math.min(600, shot.implicitWidth * (height - 16) / Math.max(1, shot.implicitHeight)) + 16 : 480
                    radius: 16; color: Theme.glass; border.width: 1; border.color: Theme.line
                    Image {
                        id: shot
                        anchors.fill: parent; anchors.margins: 8
                        source: modelData
                        fillMode: Image.PreserveAspectFit
                        asynchronous: true; cache: true
                        sourceSize.height: 640
                        onStatusChanged: if (status === Image.Error && !galleria.rotte[modelData]) galleria.rotte = Object.assign({ [modelData]: true }, galleria.rotte)
                    }
                    QQC2.BusyIndicator { anchors.centerIn: parent; running: shot.status === Image.Loading; visible: running }
                }
                QQC2.ScrollBar.horizontal: QQC2.ScrollBar { leftPadding: 28; rightPadding: 28 }
            }

            // ------------- descrizione e dettagli
            RowLayout {
                visible: page.esiste
                Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
                spacing: 20
                GlassCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: desc.implicitHeight + 40
                    Layout.alignment: Qt.AlignTop
                    hoverable: false
                    QQC2.Label {
                        id: desc
                        anchors.fill: parent; anchors.margins: 20
                        text: page.info.description || page.info.summary || ""
                        textFormat: Text.RichText
                        wrapMode: Text.Wrap
                        color: Theme.text
                        lineHeight: 1.15
                        onLinkActivated: link => Qt.openUrlExternally(link)
                    }
                }
                GlassCard {
                    Layout.preferredWidth: 300
                    Layout.preferredHeight: det.implicitHeight + 36
                    Layout.alignment: Qt.AlignTop
                    hoverable: false
                    ColumnLayout {
                        id: det
                        anchors.fill: parent; anchors.margins: 18
                        spacing: 10
                        QQC2.Label { text: "Dettagli"; color: Theme.text; font.weight: Font.DemiBold }
                        Repeater {
                            model: page.info.offers || []
                            RowLayout {
                                required property var modelData
                                SourcePill { source: modelData.source }
                                QQC2.Label { text: modelData.version || "—"; color: Theme.subtext; Layout.fillWidth: true; elide: Text.ElideRight }
                                QQC2.Label { visible: modelData.installed; text: "installata"; color: Theme.green; font.pointSize: 9 }
                            }
                        }
                        QQC2.Label { visible: !!page.info.license; text: "Licenza: " + (page.info.license || ""); color: Theme.subtext; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        QQC2.Label {
                            Layout.fillWidth: true; wrapMode: Text.Wrap; font.pointSize: 9; color: Theme.overlay
                            text: page.chosen === "flathub" ? "Flathub: app in sandbox, aggiornata dallo sviluppatore."
                                : page.chosen === "appimage" ? "AppImage: un solo file in ~/Applications, senza sandbox."
                                : page.chosen === "terra" || page.chosen === "copr" ? "Sorgente non ufficiale: installa solo se ti fidi."
                                : "Pacchetto di sistema: integrato con Fedora e aggiornato con il sistema."
                        }
                    }
                }
            }
            Item { Layout.preferredHeight: 24 }
        }
    }

    Conferma {
        id: confirmRemove
        title: "Rimuovere " + (page.info.name || "") + "?"
        testo: "L'app installata da " + (Theme.sourceNames[page.chosen] || page.chosen) + " verrà rimossa. I tuoi dati personali restano."
        onAccepted: store.remove(page.appKey, page.chosen)
    }
}
