import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

ColumnLayout {
    id: page
    spacing: 10
    readonly property var results: store.loading ? [] : store.search(win.query)
    onVisibleChanged: if (visible) { store.searchCopr(win.query); store.searchGithub(win.query) }
    Component.onCompleted: if (visible) { store.searchCopr(win.query); store.searchGithub(win.query) }
    Connections { target: win; function onQueryChanged() { if (page.visible) { store.searchCopr(win.query); store.searchGithub(win.query) } } }
    Connections { target: store; function onSourcesChanged() { if (page.visible) store.searchCopr(win.query) } }

    SectionTitle {
        Layout.topMargin: 24; Layout.leftMargin: 28; Layout.rightMargin: 28
        title: "Risultati per «" + win.query + "»"
        subtitle: page.results.length >= 200 ? "Mostro i primi 200: affina la ricerca." : page.results.length + " app"
    }
    AppGrid {
        id: grid
        Layout.fillWidth: true
        // poche app: la griglia e' alta quanto serve e sotto salgono COPR e GitHub
        readonly property int rows: Math.ceil(Math.max(1, page.results.length) / cols)
        Layout.fillHeight: rows * cellHeight > 420
        Layout.preferredHeight: Math.min(rows * cellHeight + 4, 420)
        Layout.leftMargin: 21; Layout.rightMargin: 21
        model: page.results
        emptyText: store.loading ? "Sto leggendo i cataloghi…" : "Nessuna app trovata nelle sorgenti attive."
    }
    // pacchetti dai COPR (senza scheda AppStream)
    GlassCard {
        Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28; Layout.bottomMargin: 16
        Layout.preferredHeight: Math.min(220, coprCol.implicitHeight + 28)
        visible: store.coprResults.length > 0
        hoverable: false
        ColumnLayout {
            id: coprCol
            anchors.fill: parent; anchors.margins: 14
            spacing: 6
            RowLayout {
                SourcePill { source: "copr" }
                QQC2.Label { text: "Pacchetti trovati nei tuoi COPR"; color: Theme.text; font.weight: Font.DemiBold }
            }
            ListView {
                Layout.fillWidth: true; Layout.fillHeight: true
                implicitHeight: contentHeight
                clip: true
                model: store.coprResults
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width; height: 40
                    QQC2.Label { text: modelData.name + "  " + modelData.version; color: Theme.text; font.weight: Font.DemiBold }
                    QQC2.Label { text: modelData.summary + "  ·  " + modelData.repo; color: Theme.subtext; elide: Text.ElideRight; Layout.fillWidth: true }
                    QQC2.Label { visible: modelData.installed; text: "Installato"; color: Theme.green }
                    GlassButton {
                        visible: !modelData.installed
                        text: store.busy["copr:" + modelData.name] ? "In corso…" : "Installa"
                        enabled: !store.busy["copr:" + modelData.name]
                        implicitHeight: 30
                        onClicked: store.installPackage(modelData.name)
                    }
                }
            }
        }
    }
    // progetti su GitHub: per ciò che non è nei cataloghi
    GlassCard {
        Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28; Layout.bottomMargin: 16
        Layout.preferredHeight: Math.min(330, ghCol.implicitHeight + 28)
        visible: store.githubOn && win.query.length >= 2
        hoverable: false
        ColumnLayout {
            id: ghCol
            anchors.fill: parent; anchors.margins: 14
            spacing: 6
            RowLayout {
                SourcePill { source: "github" }
                QQC2.Label { text: "Su GitHub"; color: Theme.text; font.weight: Font.DemiBold }
                QQC2.CheckBox { id: onlyInst; text: "Solo installabili"; checked: true; padding: 0
                    QQC2.ToolTip.visible: hovered; QQC2.ToolTip.text: "Nasconde i progetti che non pubblicano un file da installare su questo PC" }
                QQC2.Label { Layout.fillWidth: true; elide: Text.ElideRight; color: Theme.subtext
                    text: store.githubLoading ? "Cerco…" : store.githubError || (store.githubResults.length ? "Mocha Store sceglie il file giusto per Fedora. Progetti non verificati: guarda autore e stelle." : "Nessun progetto trovato.") }
            }
            ListView {
                Layout.fillWidth: true; Layout.fillHeight: true
                implicitHeight: contentHeight
                clip: true; spacing: 2
                model: store.githubResults.filter(r => !onlyInst.checked || r.checking || r.unknown || r.installed || !!r.kind)
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width; height: 54; spacing: 10
                    Rectangle { Layout.preferredWidth: 32; Layout.preferredHeight: 32; radius: 8; clip: true; color: Theme.glass
                        Image { anchors.fill: parent; source: modelData.avatar; asynchronous: true; fillMode: Image.PreserveAspectCrop } }
                    ColumnLayout { Layout.fillWidth: true; spacing: 0
                        RowLayout { spacing: 8
                            QQC2.Label { text: modelData.repo; color: Theme.text; font.weight: Font.DemiBold }
                            QQC2.Label { text: "★ " + (modelData.stars >= 1000 ? (modelData.stars / 1000).toFixed(1).replace(".", ",") + "k" : modelData.stars); color: Theme.subtext }
                            // per quali sistemi pubblica file
                            Repeater {
                                model: modelData.platforms || []
                                Rectangle {
                                    required property string modelData
                                    implicitWidth: osl.implicitWidth + 14; implicitHeight: 18; radius: 9
                                    color: modelData === "Linux" ? Qt.rgba(0.65, 0.89, 0.63, 0.18) : Qt.rgba(1, 1, 1, 0.08)
                                    QQC2.Label { id: osl; anchors.centerIn: parent; text: modelData; font.pointSize: 8
                                        color: modelData === "Linux" ? Theme.green : Theme.subtext }
                                }
                            }
                            QQC2.Label { visible: !!modelData.checking; text: "verifico…"; color: Theme.subtext; font.pointSize: 8 } }
                        QQC2.Label { Layout.fillWidth: true; text: modelData.summary || modelData.language; color: Theme.subtext; elide: Text.ElideRight } }
                    QQC2.Label {    // niente da installare: si dice perché, al posto del pulsante
                        visible: !modelData.installed && !modelData.checking && !modelData.kind && !modelData.unknown
                        color: Theme.subtext; font.pointSize: 8.5
                        text: !modelData.hasRelease ? "Nessuna versione da scaricare"
                            : (modelData.platforms || []).indexOf("Windows") >= 0 && (modelData.platforms || []).indexOf("Linux") < 0
                              ? "Solo Windows: attiva Mocha Windows" : "Niente per questo PC"
                    }
                    GlassButton {
                        danger: !!modelData.installed
                        visible: modelData.installed || !!modelData.kind || !!modelData.unknown
                        text: store.busy["github:" + modelData.repo] ? "In corso…" : modelData.installed ? "Rimuovi"
                              : modelData.kind === "windows" ? "Installa (Windows)" : "Installa"
                        QQC2.ToolTip.visible: hovered && !!modelData.file
                        QQC2.ToolTip.text: (modelData.file || "") + (modelData.version ? " · " + modelData.version : "")
                        enabled: !store.busy["github:" + modelData.repo]
                        implicitHeight: 30
                        onClicked: { if (modelData.installed) { togliGithub.repo = modelData.repo; togliGithub.open() } else store.installGithub(modelData.repo) }
                    }
                    GlassButton { text: "Pagina"; implicitHeight: 30; onClicked: Qt.openUrlExternally(modelData.url) }
                }
            }
        }
    }
    Item { Layout.fillHeight: !grid.Layout.fillHeight; Layout.fillWidth: true }
    Conferma {
        id: togliGithub
        property string repo: ""
        title: "Rimuovere " + repo.split("/").pop() + "?"
        testo: "L'app viene tolta da questo PC, insieme ai dati salvati nella sua cartella."
        onAccepted: store.removeGithub(repo)
    }
}
