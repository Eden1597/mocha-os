import QtQuick
import QtQuick.Layouts
import "."

ColumnLayout {
    spacing: 14
    AppGrid {
        Layout.fillWidth: true; Layout.fillHeight: true
        Layout.leftMargin: 21; Layout.rightMargin: 21
        model: store.loading ? [] : store.installed
        emptyText: store.loading ? "Sto leggendo i cataloghi…" : "Nessuna app installata trovata."
    }
}
