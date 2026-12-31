import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Shapes
import QtCore
import "ColorPresets.js" as CP
import Mocha
import "Lingua.js" as Lingua

// Un tema tuo: a sinistra com'è di giorno e di notte, a destra le scelte. Logica in temi_qt.py e temi_miei.py.
Item {
    id: ed
    readonly property var b: temi.bozza
    readonly property bool mio: !!b.id
    readonly property bool inUso: mio && temi.attivo === b.id
    readonly property bool conFoto: !!b.foto
    readonly property bool fermo: temi.salvo || temi.busy
    readonly property var accenti: temi.prova.accento ?? [Theme.accent, Theme.accent]
    // nome -> colore: gli stessi preset delle altre pagine
    readonly property var tinte: ["rosso", "pesca", "giallo", "verde", "azzurro", "blu", "lilla", "rosa"].map(n => [CP.TINTS[n], CP.LABELS[n]])
    readonly property bool altroColore: !!b.fisso && !tinte.some(t => t[0] === b.fisso)
    onVisibleChanged: if (visible) scelte.contentItem.contentY = 0
    property string mandato: ""                             // l'ultimo nome passato fra campo e bozza: chi cambia avvisa l'altro
    onBChanged: if ((b.nome ?? "") !== mandato) { mandato = b.nome ?? ""; nome.text = mandato }

    Shortcut { sequence: "Escape"; enabled: ed.visible && !ed.fermo; onActivated: lascia.premi() }      // con delle modifiche la prima volta chiede
    // Tab può arrivare a una scelta fuori vista: la porta dentro
    readonly property Item conFuoco: Window.activeFocusItem
    onConFuocoChanged: {
        const f = scelte.contentItem
        let o = conFuoco
        while (o && o !== f.contentItem) o = o.parent
        if (!visible || !o) return
        const y = conFuoco.mapToItem(f.contentItem, 0, 0).y, fondo = Math.max(0, f.contentHeight - f.height)
        if (y < f.contentY + 12) f.contentY = Math.max(0, y - 12)
        else if (y + conFuoco.height > f.contentY + f.height - 12) f.contentY = Math.min(fondo, y + conFuoco.height - f.height + 12)
    }
    FileDialog {
        id: scegliFoto
        property string quale: "foto"
        title: Lingua.t("Scegli una foto")
        currentFolder: StandardPaths.standardLocations(StandardPaths.PicturesLocation)[0]
        nameFilters: [Lingua.t("Foto (*.jpg *.jpeg *.png *.webp *.avif *.jxl *.tif *.tiff *.bmp)")]
        onAccepted: temi.usaFoto(selectedFile, quale)
        function apri(q) { quale = q; open() }
    }
    ColorDialog {
        id: scegliColore
        title: Lingua.t("Scegli l'accento")
        onAccepted: temi.imposta("fisso", String(selectedColor).slice(0, 7))
    }

    component Titolo: Txt { size: 16; font.weight: Font.Bold; Layout.topMargin: 8 }
    component Nota: Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75; Layout.topMargin: -8 }
    // un colore da scegliere: pallino con anello, il nome compare col mouse
    component Pallino: Rectangle {
        id: pal
        property color colore
        property string nomeColore
        property bool scelto: false
        default property alias dentro: cerchio.data
        signal preso()
        implicitWidth: 40; implicitHeight: 40; radius: 20
        color: tocco.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : "transparent"
        border.width: scelto || activeFocus ? 2 : 0; border.color: activeFocus ? Theme.text : Theme.accent
        activeFocusOnTab: true
        Accessible.role: Accessible.RadioButton; Accessible.name: nomeColore; Accessible.checked: scelto; Accessible.onPressAction: preso()
        Keys.onReturnPressed: preso()
        Keys.onEnterPressed: preso()
        Keys.onSpacePressed: preso()
        Rectangle { id: cerchio; anchors.centerIn: parent; width: 26; height: 26; radius: 13; color: pal.colore }
        MouseArea { id: tocco; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pal.preso() }
        QQC2.ToolTip.text: nomeColore; QQC2.ToolTip.visible: tocco.containsMouse
    }
    component Scelta1: Btn { Accessible.role: Accessible.RadioButton; Accessible.checked: selected }

    // giorno o notte, con le icone e l'accento che avrà il desktop
    component Momento: ColumnLayout {
        id: mo
        property bool notte: false
        readonly property string quale: notte ? "notte" : "giorno"
        readonly property bool sua: ed.conFoto && ed.b.momento === quale      // qui c'è la foto scelta, nell'altro quella ricavata
        readonly property string file: temi.prova[quale] ?? ""
        spacing: 8
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: width * 9 / 16
            Rectangle { anchors.fill: parent; radius: 20; color: Theme.crust }
            Txt { anchors { fill: parent; margins: 16 } visible: mo.file === ""; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                  wrapMode: Text.WordWrap; size: 13; text: temi.guasto ? Lingua.t("Anteprima non riuscita") : Lingua.t("Preparo l'anteprima…") }
            Foto { anchors.fill: parent; raggio: 20; source: mo.file; opacity: temi.provaInCorso ? 0.45 : 1 }
            Txt { anchors.centerIn: parent; visible: temi.provaInCorso && mo.file !== ""; size: 13; font.weight: Font.DemiBold; text: Lingua.t("Aggiorno…") }
            Row {
                anchors { left: parent.left; bottom: parent.bottom; margins: 12 }
                spacing: 6
                Repeater {
                    model: temi.appProva.slice(0, 4)
                    IconaForma {
                        id: ico
                        required property string modelData
                        width: 34; height: 34; app: modelData; forma: "squircle"
                        Component.onCompleted: forma = ed.b.forma ?? "squircle"
                        Connections { target: temi; function onBozzaCambiata() { if (ed.b.forma) ico.passa(ed.b.forma, 24) } }
                    }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.leftMargin: 8; Layout.rightMargin: 4
            spacing: 8
            Rectangle { width: 12; height: 12; radius: 6; color: ed.accenti[mo.notte ? 1 : 0]; Behavior on color { ColorAnimation { duration: Theme.ms(180) } } }
            Txt { text: mo.notte ? Lingua.t("Notte") : Lingua.t("Giorno"); size: 14; font.weight: Font.DemiBold }
            Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; text: !ed.conFoto ? "" : mo.sua ? Lingua.t("la tua foto") : ed.b.altra ? Lingua.t("un'altra foto") : Lingua.t("ricavata dalla foto") }
        }
    }

    ColumnLayout {
        anchors { fill: parent; leftMargin: 22; rightMargin: 22; topMargin: 22; bottomMargin: 80 }
        spacing: 16
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            QQC2.Label { Layout.fillWidth: true; elide: Text.ElideRight; text: ed.mio ? Lingua.t("Modifica il tema") : Lingua.t("Crea un tema")
                         font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; color: Theme.text }
            Txt { Layout.fillWidth: true; size: 13; alpha: 0.75; text: Lingua.t("Il desktop cambia solo quando lo applichi. I temi pronti restano come sono.") }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 26
            ColumnLayout {
                id: sinistra
                Layout.alignment: Qt.AlignTop
                Layout.fillWidth: false
                Layout.preferredWidth: Math.max(210, Math.min(ed.width * 0.36, 480, (ed.height - 270) / 2 * 16 / 9))
                spacing: 12
                Momento {}
                Momento { notte: true }
            }
            QQC2.ScrollView {
                id: scelte
                Layout.fillWidth: true; Layout.fillHeight: true
                contentWidth: availableWidth
                enabled: !ed.fermo
                QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
                ColumnLayout {
                    width: scelte.availableWidth - 12
                    spacing: 12

                    Titolo { text: Lingua.t("Nome"); Layout.topMargin: 0 }
                    Campo {
                        id: nome
                        Layout.fillWidth: true; Layout.maximumWidth: 420
                        nome: Lingua.t("Nome del tema"); esempio: Lingua.t("Come si chiama?")
                        onTextChanged: { if (text.length > 28) text = text.slice(0, 28); else if (text !== ed.mandato) { ed.mandato = text; temi.imposta("nome", text) } }
                    }

                    Titolo { text: Lingua.t("Sfondo") }
                    Nota { text: Lingua.t("Di notte resta la stessa immagine, con altra luce e altri colori. Con una foto tua puoi anche sceglierne due.") }
                    Flow {                                  // con una foto: da dove viene l'altro momento
                        readonly property string altro: ed.b.momento === "notte" ? Lingua.t("il giorno") : Lingua.t("la notte")
                        visible: ed.conFoto
                        Layout.fillWidth: true
                        spacing: 8
                        Btn { enabled: !temi.provaInCorso; opacity: enabled ? 1 : 0.45; text: Lingua.t("Un'altra foto per %1…", parent.altro); onClicked: scegliFoto.apri("altra") }
                        Btn { visible: !!ed.b.altra; enabled: !temi.provaInCorso; opacity: enabled ? 1 : 0.45; text: Lingua.t("Ricava %1 dalla prima", parent.altro); onClicked: temi.ricava() }
                        Btn { enabled: !temi.provaInCorso; opacity: enabled ? 1 : 0.45; text: Lingua.t("Scambia giorno e notte"); onClicked: temi.scambia() }
                    }
                    GridLayout {
                        id: griglia
                        Layout.fillWidth: true
                        columns: Math.max(3, Math.floor((width + 8) / 148)); rowSpacing: 8; columnSpacing: 8
                        Rectangle {
                            id: tua
                            Layout.fillWidth: true; Layout.preferredWidth: 100
                            Layout.preferredHeight: width * 9 / 16
                            radius: 14
                            color: Qt.rgba(1, 1, 1, tm.containsMouse ? 0.12 : 0.06)
                            border.width: ed.conFoto || activeFocus ? 2 : 0; border.color: activeFocus ? Theme.text : Theme.accent
                            activeFocusOnTab: true
                            Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Usa una tua foto"); Accessible.onPressAction: scegliFoto.apri("foto")
                            Keys.onReturnPressed: scegliFoto.apri("foto")
                            Keys.onEnterPressed: scegliFoto.apri("foto")
                            Keys.onSpacePressed: scegliFoto.apri("foto")
                            Column {
                                anchors.centerIn: parent; spacing: 4
                                Ico { anchors.horizontalCenter: parent.horizontalCenter; name: "insert-image-symbolic"; px: 22; tinta: Theme.text }
                                Txt { text: ed.conFoto ? Lingua.t("Cambia foto…") : Lingua.t("Una tua foto…"); size: 12; font.weight: Font.DemiBold }
                            }
                            MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: scegliFoto.apri("foto") }
                        }
                        Repeater {
                            model: temi.nostri
                            Rectangle {
                                id: casella
                                required property var modelData
                                readonly property bool scelta: ed.b.sfondo === modelData.id
                                Layout.fillWidth: true; Layout.preferredWidth: 100
                                Layout.preferredHeight: width * 9 / 16
                                radius: 14; color: Theme.crust
                                activeFocusOnTab: true
                                Accessible.role: Accessible.RadioButton; Accessible.name: modelData.nome; Accessible.checked: scelta
                                Accessible.onPressAction: temi.usaSfondo(modelData.id)
                                Keys.onReturnPressed: temi.usaSfondo(modelData.id)
                                Keys.onEnterPressed: temi.usaSfondo(modelData.id)
                                Keys.onSpacePressed: temi.usaSfondo(modelData.id)
                                Foto { anchors.fill: parent; source: casella.modelData.foto }
                                Rectangle { anchors.fill: parent; radius: 14; color: "transparent"
                                            border.width: casella.scelta || casella.activeFocus ? 3 : 1
                                            border.color: casella.activeFocus ? Theme.text : casella.scelta ? Theme.accent : Qt.rgba(1, 1, 1, sm.containsMouse ? 0.4 : 0.08) }
                                MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: temi.usaSfondo(casella.modelData.id) }
                                QQC2.ToolTip.text: modelData.nome; QQC2.ToolTip.visible: sm.containsMouse
                            }
                        }
                    }

                    Titolo { text: Lingua.t("Colori dello sfondo") }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 4
                        Repeater {
                            model: temi.colori
                            Pallino {
                                id: tin
                                required property var modelData
                                colore: modelData.tinta || Theme.surface0; nomeColore: modelData.nome
                                scelto: ed.b.colore === modelData.id
                                onPreso: temi.imposta("colore", modelData.id)
                                Ico { anchors.centerIn: parent; visible: !tin.modelData.tinta; name: "image-x-generic-symbolic"; px: 14; tinta: Theme.text }
                            }
                        }
                        Txt { height: 40; leftPadding: 8; verticalAlignment: Text.AlignVCenter; size: 13; alpha: 0.75
                              text: (temi.colori.find(c => c.id === ed.b.colore) ?? {}).nome ?? "" }
                    }

                    Titolo { text: Lingua.t("Accento") }
                    Nota { text: Lingua.t("Il colore di pulsanti, cartelle e cursore. Dallo sfondo cambia da solo fra giorno e notte.") }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 4
                        Scelta1 { text: Lingua.t("Dallo sfondo"); selected: !ed.b.fisso; onClicked: temi.imposta("fisso", "") }
                        Item { width: 4; height: 40 }
                        Repeater {
                            model: ed.tinte
                            Pallino {
                                required property var modelData
                                colore: modelData[0]; nomeColore: modelData[1]
                                scelto: ed.b.fisso === modelData[0]
                                onPreso: temi.imposta("fisso", modelData[0])
                            }
                        }
                        Pallino { visible: ed.altroColore; colore: ed.b.fisso || "transparent"; nomeColore: Lingua.t("Il tuo colore"); scelto: visible
                                  onPreso: { scegliColore.selectedColor = ed.b.fisso; scegliColore.open() } }
                        Item { width: 4; height: 40 }
                        Btn { text: Lingua.t("Un altro colore…"); onClicked: { scegliColore.selectedColor = ed.b.fisso || ed.accenti[0]; scegliColore.open() } }
                    }

                    Titolo { text: Lingua.t("Forma delle icone") }
                    GridLayout {
                        Layout.fillWidth: true
                        columns: Math.max(5, Math.min(10, Math.floor((width + 8) / 88))); rowSpacing: 8; columnSpacing: 8
                        Repeater {
                            model: temi.forme
                            Rectangle {
                                id: carta
                                required property var modelData
                                readonly property bool scelta: ed.b.forma === modelData.id
                                readonly property var r: temi.raggi(modelData.id, 24)
                                Layout.fillWidth: true; Layout.preferredWidth: 64; Layout.preferredHeight: 92
                                radius: 16
                                color: Qt.rgba(1, 1, 1, fm.containsMouse || activeFocus ? 0.09 : 0.05)
                                Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                                border.width: scelta || activeFocus ? 2 : 0; border.color: activeFocus ? Theme.text : Theme.accent
                                activeFocusOnTab: true
                                Accessible.role: Accessible.RadioButton; Accessible.name: modelData.nome; Accessible.checked: scelta
                                Accessible.onPressAction: temi.imposta("forma", modelData.id)
                                Keys.onReturnPressed: temi.imposta("forma", modelData.id)
                                Keys.onEnterPressed: temi.imposta("forma", modelData.id)
                                Keys.onSpacePressed: temi.imposta("forma", modelData.id)
                                Shape {
                                    width: 40; height: 40
                                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 12 }
                                    preferredRendererType: Shape.CurveRenderer
                                    ShapePath {
                                        strokeWidth: -1; fillColor: carta.scelta ? Theme.accent : Theme.subtext
                                        PathPolyline { path: carta.r.concat([carta.r[0]]).map((r, i) => { const t = 2 * Math.PI * i / carta.r.length
                                                           return Qt.point(20 + 20 * r * Math.cos(t), 20 + 20 * r * Math.sin(t)) }) }
                                    }
                                }
                                Txt { anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 4; bottomMargin: 10 }
                                      horizontalAlignment: Text.AlignHCenter; text: carta.modelData.nome; size: 12; font.weight: carta.scelta ? Font.DemiBold : Font.Normal }
                                MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: temi.imposta("forma", carta.modelData.id) }
                            }
                        }
                    }

                    Titolo { text: Lingua.t("Suoni") }
                    Nota { text: Lingua.t("Scegliendoli li ascolti.") }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: temi.suoni
                            Scelta1 {
                                required property var modelData
                                text: modelData.nome; selected: ed.b.suoni === modelData.id
                                onClicked: { temi.imposta("suoni", modelData.id); temi.suona(modelData.id) }
                            }
                        }
                    }
                    Item { implicitHeight: 12 }
                }
            }
        }
    }

    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 12 }
        height: 56; radius: 20
        color: Theme.mantle
        border.width: 1; border.color: win.line
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 8
            spacing: 8
            Txt {
                Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.WordWrap; maximumLineCount: 2; size: 14
                color: temi.guasto ? Theme.peach : Theme.text
                text: temi.salvo ? Lingua.t("Salvo…") : temi.avviso !== "" ? temi.avviso : (ed.b.nome ?? "").trim() === "" ? Lingua.t("Dai un nome al tema per salvarlo.")
                    : ed.inUso ? Lingua.t("Lo stai usando. Per eliminarlo applica prima un altro tema.") : ""
            }
            Btn { visible: ed.mio && !ed.inUso; enabled: !ed.fermo; opacity: enabled ? 1 : 0.45; text: Lingua.t("Elimina"); icon: "edit-delete-symbolic"; danger: true; conferma: true
                  Accessible.name: sicuro ? Lingua.t("Sicuro?") : Lingua.t("Elimina il tema %1", ed.b.nome ?? ""); onClicked: temi.elimina() }
            Btn { id: lascia; enabled: !temi.salvo; opacity: enabled ? 1 : 0.45; text: temi.modificata ? Lingua.t("Lascia perdere") : Lingua.t("Indietro"); conferma: temi.modificata; onClicked: temi.chiudi() }
            Btn { visible: !ed.inUso; enabled: pronto; opacity: enabled ? 1 : 0.45; text: Lingua.t("Salva"); onClicked: temi.salva(false)
                  readonly property bool pronto: !ed.fermo && !temi.provaInCorso && (ed.b.nome ?? "").trim() !== "" && (temi.modificata || !ed.mio) }
            Btn { readonly property bool pronto: !ed.fermo && !temi.provaInCorso && (ed.b.nome ?? "").trim() !== ""
                  enabled: pronto; opacity: enabled ? 1 : 0.45; primary: true; text: Lingua.t("Salva e applica"); onClicked: temi.salva(true) }
        }
    }
}
