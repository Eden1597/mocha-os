import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import Mocha

// Pagina Temi: sfondo, colore, forma delle icone e suoni in un colpo solo. Logica in temi_qt.py.
Item {
    id: page
    property bool notte: temi.momento === "notte"
    // Tab può arrivare a una scheda fuori vista: la porta dentro
    function mostra(o) {
        const f = scorri.contentItem, y = o.mapToItem(f.contentItem, 0, 0).y
        if (y < f.contentY + 20) f.contentY = Math.max(0, y - 20)
        else if (y + o.height > f.contentY + f.height - 80) f.contentY = Math.min(f.contentHeight - f.height, y + o.height - f.height + 80)
    }
    readonly property int colonne: Math.max(2, Math.floor((width - 44 + 16) / 296))
    onVisibleChanged: if (visible) temi.prepara()
    Component.onCompleted: if (visible) temi.prepara()

    readonly property bool scrivo: temi.bozza.nome !== undefined      // si sta facendo un tema: al posto dell'elenco c'è l'editor
    TemaEditor { anchors.fill: parent; visible: page.scrivo }

    QQC2.ScrollView {
        id: scorri
        visible: !page.scrivo
        anchors.fill: parent
        contentWidth: availableWidth
        QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
        ColumnLayout {
            width: scorri.availableWidth
            spacing: 16

            RowLayout {
                Layout.fillWidth: true
                Layout.margins: 22; Layout.bottomMargin: 0
                spacing: 8
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    QQC2.Label { text: "Temi"; font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; color: Theme.text }
                    Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75
                          text: "Sfondo, colore, forma delle icone e suoni, tutti insieme. Di notte lo sfondo è lo stesso, con altri colori." }
                }
                Btn {
                    text: "Crea un tema"; icon: "list-add-symbolic"
                    enabled: !temi.busy; opacity: enabled ? 1 : 0.45
                    onClicked: temi.nuovo()
                }
                Item { implicitWidth: 8 }
                Repeater {
                    model: [[false, "Giorno"], [true, "Notte"]]
                    Btn {
                        required property var modelData
                        text: modelData[1]; selected: page.notte === modelData[0]
                        activeFocusOnTab: true
                        Accessible.role: Accessible.RadioButton; Accessible.name: "Anteprima: " + modelData[1]; Accessible.checked: selected
                        onClicked: page.notte = modelData[0]
                    }
                }
            }

            GridLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 22; Layout.rightMargin: 22
                columns: page.colonne; rowSpacing: 16; columnSpacing: 16
                Repeater {
                    model: temi.elenco.map(t => t.id)      // solo gli id: le schede non si rifanno mentre arrivano le miniature
                    Rectangle {
                        id: carta
                        required property int index
                        readonly property var t: temi.elenco[index] ?? ({ id: "", nome: "", accenti: [Theme.accent, Theme.accent], giorno: "", notte: "", forma: "squircle", mio: false, rotto: false })
                        readonly property bool inUso: temi.attivo === t.id
                        readonly property color acc: t.accenti[page.notte ? 1 : 0]
                        Layout.fillWidth: true
                        Layout.preferredWidth: 280
                        implicitHeight: dentro.implicitHeight + 12
                        radius: 20
                        color: Qt.rgba(1, 1, 1, sopra.hovered ? 0.09 : 0.05)
                        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                        border.width: inUso ? 2 : 0; border.color: carta.acc
                        HoverHandler { id: sopra }
                        ColumnLayout {
                            id: dentro
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 6 }
                            spacing: 8
                            Item {                          // la stessa immagine di giorno e di notte, una sopra l'altra
                                Layout.fillWidth: true
                                Layout.preferredHeight: width * 9 / 16
                                Rectangle { anchors.fill: parent; radius: 14; color: Theme.crust }
                                Txt {
                                    anchors { fill: parent; margins: 16 }
                                    visible: (page.notte ? carta.t.notte : carta.t.giorno) === ""
                                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; wrapMode: Text.WordWrap
                                    text: carta.t.rotto ? "La foto non si apre più. Premi «Modifica» e scegline un'altra." : temi.attesa; size: 13; color: temi.fallite || carta.t.rotto ? Theme.peach : Theme.text
                                }
                                Foto { anchors.fill: parent; source: carta.t.giorno }
                                Foto { anchors.fill: parent; source: carta.t.notte; mostra: page.notte }
                                Row {
                                    anchors { left: parent.left; bottom: parent.bottom; margins: 12 }
                                    spacing: 6
                                    Repeater {
                                        model: temi.appProva.slice(0, 3)
                                        IconaForma { required property string modelData; width: 34; height: 34; app: modelData; forma: carta.t.forma }
                                    }
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                Layout.leftMargin: 8; Layout.rightMargin: 8
                                spacing: 2
                                RowLayout {
                                    spacing: 8
                                    Rectangle { width: 12; height: 12; radius: 6; color: carta.acc
                                                Behavior on color { ColorAnimation { duration: Theme.ms(180) } } }
                                    Txt { text: carta.t.nome; size: 16; font.weight: Font.Bold }
                                }
                                Txt { Layout.fillWidth: true; elide: Text.ElideRight; text: carta.t.frase; size: 13; alpha: 0.75 }
                                Txt { Layout.fillWidth: true; elide: Text.ElideRight; size: 12; alpha: 0.72
                                      text: "Icone «" + carta.t.formaNome + "» · suoni «" + carta.t.suoniNome + "»" }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                Layout.margins: 2; Layout.topMargin: 0
                                spacing: 8
                                Btn {
                                    Layout.fillWidth: true
                                    text: temi.inCorso === carta.t.id ? "Applico…" : carta.inUso ? "In uso" : "Applica"
                                    icon: carta.inUso && !temi.busy ? "checkmark-symbolic" : ""
                                    enabled: !temi.busy && !carta.inUso; opacity: temi.busy ? 0.45 : 1
                                    activeFocusOnTab: enabled
                                    Accessible.role: Accessible.Button; Accessible.name: "Applica il tema " + carta.t.nome
                                    onClicked: temi.applica(carta.t.id)
                                    onActiveFocusChanged: if (activeFocus) page.mostra(this)
                                }
                                Btn {
                                    visible: !carta.t.mio
                                    text: "Ascolta"; icon: "audio-volume-high-symbolic"
                                    activeFocusOnTab: true
                                    Accessible.role: Accessible.Button; Accessible.name: "Ascolta i suoni del tema " + carta.t.nome
                                    onClicked: temi.suona(carta.t.suoni)
                                    onActiveFocusChanged: if (activeFocus) page.mostra(this)
                                }
                                Btn {
                                    visible: carta.t.mio
                                    text: "Modifica"; icon: "document-edit-symbolic"
                                    enabled: !temi.busy; opacity: enabled ? 1 : 0.45
                                    Accessible.name: "Modifica il tema " + carta.t.nome
                                    onClicked: temi.modifica(carta.t.id)
                                    onActiveFocusChanged: if (activeFocus) page.mostra(this)
                                }
                            }
                        }
                    }
                }
            }
            Item { implicitHeight: 72 }
        }
    }

    // in basso: com'è andata, e il ritorno a com'era
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 12 }
        visible: !page.scrivo && (esito.text !== "" || temi.tornabile || temi.fallite)
        height: 56; radius: 20
        color: Theme.mantle
        border.width: 1; border.color: win.line
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 8
            spacing: 12
            Txt { id: esito; Layout.fillWidth: true; elide: Text.ElideRight; size: 14
                  color: temi.errore || temi.fallite && temi.messaggio === "" ? Theme.peach : Theme.text
                  text: temi.messaggio !== "" ? temi.messaggio : temi.fallite ? "Alcune miniature non sono riuscite. I temi si possono applicare lo stesso." : temi.tornabile ? "Il desktop di prima è salvato: puoi tornarci quando vuoi." : "" }
            Btn {
                visible: temi.fallite
                text: "Riprova"; icon: "view-refresh-symbolic"
                activeFocusOnTab: true
                Accessible.role: Accessible.Button; Accessible.name: "Riprova a preparare le miniature"
                onClicked: temi.prepara()
            }
            Btn {
                visible: temi.tornabile
                text: "Torna a com'era"; icon: "edit-undo-symbolic"
                enabled: !temi.busy; opacity: enabled ? 1 : 0.45
                activeFocusOnTab: true
                Accessible.role: Accessible.Button; Accessible.name: "Torna a com'era il desktop prima dei temi"
                onClicked: temi.togli()
            }
        }
    }
}
