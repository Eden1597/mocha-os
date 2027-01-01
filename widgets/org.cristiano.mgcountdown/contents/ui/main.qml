import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Conto alla rovescia: quanti giorni mancano alla prossima data che conta (feste italiane e le tue date:
// compleanni, vacanze, scadenze). Piccolo: la prossima, grande. Alto: anche le successive.
// «+» aggiunge una data scrivendola come si parla: «12/03 Compleanno di Anna», «3 agosto Partenza».
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgcountdown #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    function q(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'" }
    property var voci: []
    property string errore: ""
    property bool scrivo: false
    property var opt: ({})
    readonly property var prima: voci.length ? voci[0] : null

    P5Support.DataSource {
        id: src; engine: "executable"
        onNewData: (s, d) => {
            disconnectSource(s)
            let v = null
            try { v = JSON.parse(d["stdout"] || "null") } catch (e) { return }
            if (Array.isArray(v)) { root.voci = v; return }
            if (v && v.errore) { root.errore = v.errore; return }
            root.errore = ""; root.scrivo = false; campo.text = ""; root.carica()
        }
    }
    function carica() { src.connectSource(hub + "date" + (opt.feste === false ? " solo-mie" : "") + " #lettura") }
    function aggiungi(t) { if (t.trim()) src.connectSource(hub + "date aggiungi " + q(t.trim()) + " #" + Date.now()) }
    function togli(id) { src.connectSource(hub + "date togli " + id + " #" + Date.now()) }
    onOptChanged: carica()
    Component.onCompleted: carica()
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: carica()
    // a mezzanotte (e ogni ora) i giorni scendono
    Timer { interval: 3600000; running: true; repeat: true; onTriggered: root.carica() }

    // suggerimento: il giorno stesso, e il giorno prima di una tua data
    readonly property var suggerimento: !prima ? null
        : prima.giorni === 0 ? { testo: Lingua.t("Oggi: %1", prima.nome), icona: prima.mia ? "view-calendar-birthday" : "view-calendar-holiday" }
        : (prima.giorni === 1 && prima.mia) ? { testo: Lingua.t("Domani: %1", prima.nome), icona: "view-calendar-birthday" } : null

    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        Hint { card: card; manuale: root.suggerimento }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 220; Layout.minimumHeight: 150
        Layout.preferredWidth: 384; Layout.preferredHeight: 192
        tint: acc.color
        readonly property bool big: height >= 300
        scale: Math.max(0.85, Math.min(1.4, Math.min(width / 384, height / (big ? 384 : 192))))
        readonly property real s: scale

        ColumnLayout {
            anchors.fill: parent; spacing: 8 * card.s
            RowLayout {
                Layout.fillWidth: true; spacing: 8 * card.s
                Glyph { name: "chronometer"; tint: acc.color; implicitWidth: 18 * card.s; implicitHeight: implicitWidth }
                Txt { Layout.fillWidth: true; text: Lingua.t("Mancano"); size: 13 * card.s; alpha: 0.7; font.weight: Font.Medium }
                Rectangle {
                    implicitWidth: 26 * card.s; implicitHeight: implicitWidth; radius: width / 2
                    color: piu.containsMouse || root.scrivo ? Qt.alpha(acc.color, 0.35) : Qt.rgba(1, 1, 1, 0.08)
                    Txt { anchors.centerIn: parent; text: root.scrivo ? "×" : "+"; size: 16 * card.s; font.weight: Font.DemiBold }
                    MouseArea { id: piu; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { root.scrivo = !root.scrivo; root.errore = ""; if (root.scrivo) campo.forceActiveFocus() } }
                }
            }

            // aggiungi una data
            ColumnLayout {
                visible: root.scrivo; Layout.fillWidth: true; spacing: 4 * card.s
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 34 * card.s; radius: height / 2
                    color: Qt.rgba(1, 1, 1, 0.08); border.width: 1; border.color: Qt.alpha(acc.color, 0.6)
                    QQC2.TextField {
                        id: campo
                        anchors.fill: parent; anchors.leftMargin: 12 * card.s; anchors.rightMargin: 12 * card.s
                        background: null; color: "white"; font.pixelSize: 13 * card.s * card.testo; font.family: "Inter"
                        placeholderText: Lingua.t("12/03 Compleanno di Anna"); placeholderTextColor: Qt.rgba(1, 1, 1, 0.35)
                        onAccepted: root.aggiungi(text)
                        Keys.onEscapePressed: root.scrivo = false
                    }
                }
                Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 12 * card.s
                      color: root.errore ? "#f38ba8" : Qt.rgba(1, 1, 1, 0.72)
                      text: root.errore || Lingua.t("Invio per salvare. Senza anno si ripete ogni anno.") }
            }

            // la prossima data, in grande
            RowLayout {
                visible: !root.scrivo && !!root.prima; Layout.fillWidth: true; spacing: 14 * card.s
                ColumnLayout { spacing: -4 * card.s
                    Txt { text: root.prima ? (root.prima.giorni === 0 ? Lingua.t("Oggi") : root.prima.giorni) : ""
                          size: (root.prima && root.prima.giorni === 0 ? 40 : 54) * card.s; display: true; font.weight: Font.Bold; color: acc.color }
                    Txt { visible: !!root.prima && root.prima.giorni > 0; text: root.prima && root.prima.giorni === 1 ? Lingua.t("giorno") : Lingua.t("giorni")
                          size: 12 * card.s; alpha: 0.6 } }
                ColumnLayout { Layout.fillWidth: true; spacing: 2 * card.s
                    Txt { Layout.fillWidth: true; text: root.prima ? root.prima.nome : ""; size: 18 * card.s; font.weight: Font.DemiBold }
                    Txt { Layout.fillWidth: true; text: root.prima ? root.prima.settimana + " " + root.prima.data : ""; size: 12 * card.s; alpha: 0.6 }
                    // quanto manca, rispetto a un mese: si riempie avvicinandosi
                    Rectangle { Layout.fillWidth: true; Layout.topMargin: 6 * card.s; implicitHeight: 6 * card.s; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.1)
                        Rectangle { height: parent.height; radius: height / 2; color: acc.color
                                    width: parent.width * (root.prima ? Math.max(0.04, 1 - Math.min(30, root.prima.giorni) / 30) : 0) } }
                }
            }

            // le successive (widget alto)
            Repeater {
                model: card.big && !root.scrivo ? root.voci.slice(1, Math.max(1, Math.floor((card.height / card.s - 170) / 44))) : []
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true; spacing: 10 * card.s
                    Rectangle { implicitWidth: 40 * card.s; implicitHeight: 32 * card.s; radius: 10 * card.s
                        color: modelData.mia ? Qt.alpha(acc.color, 0.22) : Qt.rgba(1, 1, 1, 0.06)
                        Txt { anchors.centerIn: parent; text: modelData.giorni; size: 14 * card.s; font.weight: Font.DemiBold } }
                    ColumnLayout { Layout.fillWidth: true; spacing: 0
                        Txt { Layout.fillWidth: true; text: modelData.nome; size: 13 * card.s; font.weight: Font.Medium }
                        Txt { text: modelData.settimana + " " + modelData.data; size: 12 * card.s; alpha: 0.6 } }
                    Txt { visible: modelData.mia; text: "×"; size: 15 * card.s; alpha: tma.containsMouse ? 1 : 0.72
                          MouseArea { id: tma; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                      onClicked: root.togli(modelData.id) } }
                }
            }
            Item { Layout.fillHeight: true }
        }
    }
}
