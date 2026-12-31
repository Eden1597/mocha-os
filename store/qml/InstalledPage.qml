import QtQuick
import QtQuick.Layouts
import "."
import "Lingua.js" as Lingua

ColumnLayout {
    spacing: 14
    AppGrid {
        Layout.fillWidth: true; Layout.fillHeight: true
        Layout.leftMargin: 21; Layout.rightMargin: 21
        model: store.loading ? [] : store.installed
        emptyText: store.loading ? Lingua.t("Sto leggendo i cataloghi…") : Lingua.t("Nessuna app installata trovata.")
    }
}
