import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

// Forma delle icone: alcune app vere e lo Store cambiano insieme, come farà il dock.
ColumnLayout {
    id: pv
    property var v: ({})
    property string parte: ""          // «vetrina»: solo l'anteprima; «scelte»: solo le forme
    property color acc: "#b4befe"
    spacing: 12
    readonly property string forma: v["icone.forma"] === "originale" ? "squircle" : v["icone.forma"]
    readonly property real raggio: Number(v["icone.raggio"])
    onVisibleChanged: if (visible) temi.prepara()
    Component.onCompleted: if (visible) temi.prepara()
    function scegli(f) { studio.set("icone.forma", f); studio.set("icone.adatta", "tutte"); studio.release() }

    Rectangle {
        visible: pv.parte !== "scelte"
        Layout.fillWidth: true
        Layout.preferredHeight: width * 0.42
        radius: 16; color: Theme.crust; clip: true
        Foto { anchors.fill: parent; raggio: 16; source: win.lockWall }
        Rectangle {                         // come nel dock
            anchors.centerIn: parent
            width: fila.width + 28; height: fila.height + 24; radius: 24
            color: Qt.rgba(0.067, 0.067, 0.106, 0.62)
            Row {
                id: fila
                anchors.centerIn: parent
                spacing: 12
                Repeater {
                    model: temi.appProva
                    IconaForma {
                        id: ic
                        required property string modelData
                        width: Math.min(64, (pv.width - 130) / 6); height: width
                        app: modelData
                        Component.onCompleted: { forma = pv.forma; raggio = pv.raggio }
                        Connections {
                            target: pv
                            function onFormaChanged() { ic.passa(pv.forma, pv.raggio) }
                            function onRaggioChanged() { ic.passa(pv.forma, pv.raggio) }
                        }
                    }
                }
            }
        }
    }

    Txt {
        visible: pv.parte !== "vetrina" && pv.v["icone.adatta"] !== "tutte"
        Layout.fillWidth: true; wrapMode: Text.WordWrap; size: 13; alpha: 0.75
        text: Lingua.t("Ora la forma vale solo per le app senza un'icona fatta apposta. Scegline una qui sotto per averla su tutte, come nell'anteprima.")
    }

    GridLayout {
        visible: pv.parte !== "vetrina"
        Layout.fillWidth: true
        columns: Math.max(5, Math.floor(width / 110)); rowSpacing: 8; columnSpacing: 8
        Repeater {
            model: temi.forme
            Rectangle {
                id: carta
                required property var modelData
                readonly property bool scelta: pv.v["icone.adatta"] === "tutte" && pv.v["icone.forma"] === modelData.id
                readonly property var r: temi.raggi(modelData.id, modelData.id === "quadrato" ? pv.raggio : 24)
                Layout.fillWidth: true
                Layout.preferredWidth: 80
                Layout.preferredHeight: 100
                radius: 16
                color: Qt.rgba(1, 1, 1, ma.containsMouse || activeFocus ? 0.09 : 0.05)
                Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                border.width: scelta || activeFocus ? 2 : 0
                border.color: scelta ? pv.acc : Qt.rgba(1, 1, 1, 0.4)
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.nome
                Accessible.checked: scelta
                Accessible.onPressAction: pv.scegli(modelData.id)
                Keys.onReturnPressed: pv.scegli(modelData.id)
                Keys.onSpacePressed: pv.scegli(modelData.id)
                Shape {
                    width: 44; height: 44
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 12 }
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeWidth: -1; fillColor: carta.scelta ? pv.acc : Theme.subtext
                        PathPolyline { path: carta.r.concat([carta.r[0]]).map((r, i) => { const t = 2 * Math.PI * i / carta.r.length
                                           return Qt.point(22 + 22 * r * Math.cos(t), 22 + 22 * r * Math.sin(t)) }) }
                    }
                }
                Txt {
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 4; bottomMargin: 6 }
                    height: 32; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.WordWrap; lineHeight: 0.9
                    text: carta.modelData.nome; size: 12; font.weight: carta.scelta ? Font.DemiBold : Font.Normal
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pv.scegli(carta.modelData.id) }
            }
        }
    }
}
