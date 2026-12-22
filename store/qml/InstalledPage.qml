import QtQuick
import QtQuick.Layouts
import "."

ColumnLayout {
    spacing: 14
    SectionTitle {
        Layout.topMargin: 24; Layout.leftMargin: 28; Layout.rightMargin: 28
        title: "Installate"
        subtitle: store.installed.length + " app installate da Fedora, Flathub e dalle altre sorgenti."
    }
    AppGrid {
        Layout.fillWidth: true; Layout.fillHeight: true
        Layout.leftMargin: 21; Layout.rightMargin: 21
        model: store.loading ? [] : store.installed
        emptyText: store.loading ? "Sto leggendo i cataloghi…" : "Nessuna app installata trovata."
    }
}
