import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha
import "../../mochaglass-widgets/org.cristiano.mgclock/contents/ui" as Orologio
import "../../mochaglass-widgets/org.cristiano.mgclock/contents/ui/modelli.js" as Modelli
import "Lingua.js" as Lingua

// Orologio della scrivania: l'anteprima sopra il tuo sfondo e la scelta del modello.
// Il disegno è quello vero del widget (Quadrante.qml), non una copia.
ColumnLayout {
    id: pv
    property var v: ({})
    property string parte: ""          // «vetrina»: solo l'anteprima; «scelte»: solo i modelli
    property color acc: "#b4befe"
    spacing: 12
    readonly property real ritmo: Kirigami.Units.longDuration < 10 ? 0 : Kirigami.Units.longDuration / 250
    // le scelte «clock.*» con i nomi che usa il widget
    readonly property var scelte: {
        const r = {}
        for (const k in pv.v) if (k.startsWith("clock.")) r[k.slice(6)] = pv.v[k]
        return r
    }
    readonly property string tipo: scelte.tipo === "analogico" ? "analogico" : "digitale"
    readonly property string modello: Modelli.valido(tipo, scelte[tipo])
    function scegli(id, valore) { studio.set(id, valore); studio.release() }

    property int avanti: 0              // minuti in più, per provare il cambio dell'ora
    property date now: new Date()
    function segna() { pv.now = new Date(Date.now() + pv.avanti * 60000) }
    onAvantiChanged: segna()
    signal provato()
    function prova() { avanti += 1; torna.restart(); provato() }
    Timer { interval: 1000; running: pv.visible; repeat: true; triggeredOnStart: true; onTriggered: pv.segna() }
    Timer { id: torna; interval: 5000; onTriggered: pv.avanti = 0 }

    Rectangle {
        visible: pv.parte !== "scelte"
        Layout.fillWidth: true
        Layout.preferredHeight: width * 0.5
        radius: 16; clip: true; color: Theme.crust
        Image { anchors.fill: parent; source: win.lockWall; fillMode: Image.PreserveAspectCrop; asynchronous: true
                sourceSize.width: 900 }
        Orologio.Quadrante {            // il widget sul desktop, in scala
            width: 640; height: 320
            scale: parent.width * 0.72 / width
            transformOrigin: Item.TopLeft
            x: parent.width * 0.14; y: (parent.height - altezza * scale) / 2
            s: pv.scelte; now: pv.now; acc: pv.acc; ritmo: pv.ritmo
        }
    }

    RowLayout {
        visible: pv.parte !== "vetrina"
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: [["digitale", Lingua.t("Digitale")], ["analogico", Lingua.t("Analogico")]]
            Btn {
                required property var modelData
                text: modelData[1]
                selected: pv.tipo === modelData[0]
                // l'accento della bozza, come le anteprime
                color: selected ? Qt.alpha(pv.acc, 0.24) : Qt.rgba(1, 1, 1, sopra.hovered || activeFocus ? 0.12 : 0.06)
                HoverHandler { id: sopra }
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData[1]
                Accessible.checked: selected
                onClicked: pv.scegli("clock.tipo", modelData[0])
            }
        }
        Item { Layout.fillWidth: true }
        Btn {                           // manda avanti l'anteprima di un minuto; dopo cinque secondi torna l'ora giusta
            icon: "media-playback-start"; text: pv.width < 420 ? Lingua.t("Prova") : Lingua.t("Prova il cambio")
            enabled: pv.scelte.anima !== false
            opacity: enabled ? 1 : 0.45
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: Lingua.t("Prova il cambio")
            onClicked: pv.prova()
        }
    }

    GridLayout {
        visible: pv.parte !== "vetrina"
        Layout.fillWidth: true
        columns: Math.max(3, Math.floor(width / 190)); rowSpacing: 8; columnSpacing: 8
        Repeater {
            model: Modelli.elenco(pv.tipo)
            Rectangle {
                id: carta
                required property var modelData
                readonly property bool scelta: modelData.id === pv.modello
                Layout.fillWidth: true
                Layout.preferredWidth: 100
                Layout.preferredHeight: width * 0.56 + 30
                radius: 16
                color: Qt.rgba(1, 1, 1, ma.containsMouse || activeFocus ? 0.09 : 0.05)
                Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                border.width: scelta || activeFocus ? 2 : 0
                border.color: scelta ? pv.acc : Qt.rgba(1, 1, 1, 0.4)
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.nome
                Accessible.checked: scelta
                Accessible.onPressAction: prendi()
                Keys.onReturnPressed: prendi()
                Keys.onSpacePressed: prendi()
                function prendi() { pv.scegli("clock." + pv.tipo, modelData.id) }
                Item {
                    anchors { left: parent.left; right: parent.right; top: parent.top; bottom: nome.top; margins: 8; bottomMargin: 4 }
                    Orologio.Quadrante {
                        width: 640; height: 320
                        scale: Math.min(parent.width / width, parent.height / height)
                        transformOrigin: Item.TopLeft
                        x: (parent.width - width * scale) / 2
                        y: (parent.height - altezza * scale) / 2
                        ombra: false; ritmo: 0
                        now: new Date(2026, 0, 1, 10, 9)
                        acc: pv.acc
                        // carattere e colori scelti; il resto uguale per tutti, così si confrontano i modelli
                        s: Object.assign({}, pv.scelte, { tipo: pv.tipo, digitale: carta.modelData.id, analogico: carta.modelData.id,
                                                          size: 1, opacity: 1, align: "center", pill: false, stacked: false, seconds: false,
                                                          format: "24", "date.visible": carta.modelData.id === "riga" || carta.modelData.id === "torre" })
                    }
                }
                RowLayout {
                    id: nome
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 8 }
                    spacing: 4
                    Kirigami.Icon { visible: carta.scelta; implicitWidth: 14; implicitHeight: 14; source: "checkmark-symbolic"; isMask: true; color: pv.acc }
                    Txt { text: carta.modelData.nome; size: 12; font.weight: carta.scelta ? Font.DemiBold : Font.Normal }
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: carta.prendi() }
            }
        }
    }
}
