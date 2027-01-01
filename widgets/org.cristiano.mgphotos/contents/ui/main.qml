import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Lingua.js" as Lingua

// Foto: le immagini di ~/Immagini (senza schermate; gli sfondi solo se non ci sono foto),
// una ogni 20 secondi con dissolvenza e un lento zoom. Clic: apre la foto. Rotella: la prossima.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgphotos #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string hub: "python3 '" + Qt.resolvedUrl("../code/hub.py").toString().replace("file://", "") + "' "
    property var photos: []
    property int index: 0
    readonly property var now: photos.length ? photos[index % photos.length] : null

    P5Support.DataSource {
        id: src; engine: "executable"; interval: 1800000
        connectedSources: [root.hub + "foto" + (root.opt.cartella ? " " + root.q(root.opt.cartella) : "")]
        onNewData: (s, d) => { if (root.ricordi) return; try { root.photos = JSON.parse(d["stdout"] || "[]"); root.index = 0 } catch (e) { } }
    }
    P5Support.DataSource { id: sh; engine: "executable"; onNewData: (s, d) => disconnectSource(s) }
    function q(t) { return "'" + t.replace(/'/g, "'\\''") + "'" }
    function next(step) { if (photos.length) index = (index + (step || 1) + photos.length) % photos.length }
    Timer { interval: (root.opt.intervallo || 20) * 1000; repeat: true; running: root.photos.length > 1
            onTriggered: { if (root.ricordi && root.index === root.photos.length - 1) { root.ricordi = false; src.interval = 0; src.interval = 1800000; src.connectedSources = []; src.connectedSources = [root.hub + "foto" + (root.opt.cartella ? " " + root.q(root.opt.cartella) : "")] } else root.next() } }

    property var opt: ({})                  // opzioni scelte in Mocha Studio (le legge la Card)
    property bool ricordi: false              // si stanno guardando i ricordi di questo giorno
    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        // suggerimento intelligente (Mocha Studio › Widget del desktop › photos)
        Hint { card: card; chiave: "photos"
               gestisci: (tipo, arg) => { if (tipo !== "ricordi") return false
                   const list = JSON.parse(arg).map(f => ({ path: f.path, folder: Lingua.t("Ricordi di questo giorno"), date: f.date }))
                   root.ricordi = true; root.photos = list; root.index = 0; return true } }
        Binding { target: root; property: "opt"; value: card.opt }
        Layout.minimumWidth: 200; Layout.minimumHeight: 160
        Layout.preferredWidth: 384; Layout.preferredHeight: 256
        tint: acc.color
        scale: Math.max(0.9, Math.min(1.4, Math.min(width, height) / 300))
        readonly property real s: scale

        // due immagini che si danno il cambio: quella nuova appare sopra la vecchia
        backdrop: [
            Rectangle { anchors.fill: parent; color: "#181825" },
            Item {
                id: stage; anchors.fill: parent
                property bool flip: false
                property string a: ""
                property string b: ""
                Connections {
                    target: root
                    function onNowChanged() {
                        if (!root.now) return
                        const u = "file://" + root.now.path.split("/").map(encodeURIComponent).join("/")
                        if (stage.flip) stage.a = u; else stage.b = u
                        stage.flip = !stage.flip
                    }
                }
                Repeater {
                    model: 2
                    Image {
                        required property int index
                        readonly property bool front: (index === 1) === stage.flip
                        anchors.fill: parent; source: index === 0 ? stage.a : stage.b
                        fillMode: Image.PreserveAspectCrop; asynchronous: true
                        sourceSize.width: Math.max(800, stage.width * 1.3)
                        opacity: front && status === Image.Ready ? 1 : 0
                        z: front ? 1 : 0
                        Behavior on opacity { NumberAnimation { duration: 1200 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutQuad } }
                        // zoom lentissimo mentre e' visibile: 20 passi al secondo bastano (a piena frequenza
                        // faceva ridisegnare tutto il desktop di continuo)
                        scale: 1 + 0.08 * passo
                        property real passo: 0
                        onFrontChanged: if (front) passo = 0
                        Timer { interval: 50; repeat: true; running: parent.front && parent.passo < 1 && parent.status === Image.Ready
                                onTriggered: parent.passo = Math.min(1, parent.passo + 0.05 / 22) }
                    }
                }
            },
            Rectangle {
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: parent.height * 0.4
                gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: "#cc11111b" } }
            }
        ]

        Item {
            anchors.fill: parent
            ColumnLayout {
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; spacing: 0
                visible: root.now !== null
                Txt { Layout.fillWidth: true; text: root.now ? root.now.folder : ""; size: 14 * card.s; font.weight: Font.DemiBold }
                Txt { Layout.fillWidth: true; text: root.now ? new Date(root.now.date * 1000).toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMMM yyyy")) : ""; size: 12 * card.s; alpha: 0.7 }
            }
            ColumnLayout {
                anchors.centerIn: parent; width: parent.width; spacing: 6 * card.s; visible: root.photos.length === 0
                Glyph { Layout.alignment: Qt.AlignHCenter; name: "image-x-generic"; tint: acc.color; implicitWidth: 30 * card.s; implicitHeight: implicitWidth }
                Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; size: 12.5 * card.s; alpha: 0.6
                      text: Lingua.t("Metti qualche foto in Immagini: compariranno qui.") }
            }
        }
        MouseArea {
            anchors.fill: parent; cursorShape: root.now ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: if (root.now) sh.connectSource("xdg-open " + root.q(root.now.path))
            onWheel: w => root.next(w.angleDelta.y > 0 ? -1 : 1)
        }
    }
}
