import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3

// Mocha OS: la colonna delle finestre piccole (menu, impostazioni rapide, Hover). Solo icone, il nome compare passandoci sopra.
// voci: [{ id, nome, icona, conto?, giu? }] — con «giu» stanno in fondo. Le voci con «azione: true» non restano scelte.
// Copia condivisa da Mocha Studio (fx/Colonnina.qml): non modificare le copie nei widget.
Item {
    id: c
    property var voci: []
    property string scelta: ""
    property color accent: Kirigami.Theme.highlightColor
    property color fg: Kirigami.Theme.textColor
    property int passo: 48
    signal premuta(string id)
    implicitWidth: 64

    component Voce: Item {
        id: v
        required property var modelData
        readonly property bool on: c.scelta === modelData.id && !modelData.azione
        width: c.width; height: c.passo
        Rectangle {
            id: fondo
            anchors.centerIn: parent; width: 40; height: 40; radius: 12
            color: v.on ? Qt.alpha(c.accent, 0.22) : ma.containsMouse ? Qt.rgba(1, 1, 1, ma.pressed ? 0.14 : 0.09) : "transparent"
            Behavior on color { ColorAnimation { duration: 120 * Kirigami.Units.longDuration / 250 } }
            Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: v.modelData.icona; isMask: true; color: v.on ? c.accent : c.fg; opacity: v.on ? 1 : 0.8 }
            Premi { nome: v.modelData.nome; tinta: c.accent; onPremuto: c.premuta(v.modelData.id) }
        }
        Rectangle {                    // quanti ce ne sono di nuovi
            visible: (v.modelData.conto || 0) > 0
            anchors { right: fondo.right; top: fondo.top; margins: -3 }
            width: Math.max(18, n.implicitWidth + 9); height: 18; radius: 9; color: c.accent
            PC3.Label { id: n; anchors.centerIn: parent; text: v.modelData.conto > 99 ? "99+" : v.modelData.conto || ""; color: "#11111b"; font.pixelSize: 12; font.weight: Font.Bold }
        }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: c.premuta(v.modelData.id) }
        PC3.ToolTip { text: v.modelData.nome; visible: ma.containsMouse; delay: 400 }
    }
    Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        width: 1; color: Qt.rgba(1, 1, 1, 0.07) }
    Column { anchors { top: parent.top; topMargin: 12 }
        Repeater { model: c.voci.filter(x => !x.giu); Voce {} } }
    Column { anchors { bottom: parent.bottom; bottomMargin: 12 }
        Repeater { model: c.voci.filter(x => x.giu); Voce {} } }
}
