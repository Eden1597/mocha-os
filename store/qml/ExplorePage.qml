import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "."

ColumnLayout {
    spacing: 14
    SectionTitle {
        Layout.topMargin: 24; Layout.leftMargin: 28; Layout.rightMargin: 28
        title: "Esplora"; subtitle: "Le app di tutte le sorgenti attive, per categoria."
    }
    Flow {
        Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
        spacing: 8
        Repeater {
            model: store.categories
            delegate: Rectangle {
                required property var modelData
                readonly property bool cur: win.exploreCat === modelData.key
                height: 34; width: chip.implicitWidth + 30; radius: 17
                color: cur ? Qt.alpha(win.accent, 0.22) : chipMa.containsMouse ? Theme.glassHover : Theme.glass
                border.width: 1; border.color: cur ? Qt.alpha(win.accent, 0.7) : Theme.line
                Row {
                    id: chip
                    anchors.centerIn: parent; spacing: 7
                    Kirigami.Icon { width: 16; height: 16; source: modelData.icon; color: cur ? win.accent : Theme.text; isMask: true; anchors.verticalCenter: parent.verticalCenter }
                    QQC2.Label { text: modelData.label; color: cur ? win.accent : Theme.text; anchors.verticalCenter: parent.verticalCenter }
                }
                MouseArea { id: chipMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.exploreCat = modelData.key }
            }
        }
    }
    AppGrid {
        Layout.fillWidth: true; Layout.fillHeight: true
        Layout.leftMargin: 21; Layout.rightMargin: 21
        model: store.loading ? [] : store.byCategory(win.exploreCat)
        emptyText: store.loading ? "Sto leggendo i cataloghi…" : "Nessuna app in questa categoria."
    }
}
