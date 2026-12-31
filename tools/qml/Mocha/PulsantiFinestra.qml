import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import "Lingua.js" as Lingua

// Riduci, ingrandisci, chiudi: gli stessi in tutte le finestre col layout unico. Li mette la Testata.
RowLayout {
    id: p
    signal chiudi()
    readonly property bool piena: Window.visibility === Window.Maximized || Window.visibility === Window.FullScreen
    spacing: 8
    component Tondo: Rectangle {
        id: t
        property string nome
        property bool quadro: false
        signal premuto()
        implicitWidth: 36; implicitHeight: 36; radius: 18
        color: tm.acceso ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Rectangle { anchors.centerIn: parent; width: t.quadro ? 12 : 13; height: t.quadro ? 12 : 2; radius: t.quadro ? 3 : 1; color: t.quadro ? "transparent" : Theme.text; border.width: t.quadro ? 2 : 0; border.color: Theme.text }
        Tocca { id: tm; nome: t.nome; anchors.fill: parent; onClicked: t.premuto() }
    }
    Tondo { nome: Lingua.t("Riduci"); onPremuto: p.Window.window.showMinimized() }
    Tondo { nome: p.piena ? Lingua.t("Rimpicciolisci") : Lingua.t("Ingrandisci"); quadro: true; onPremuto: p.piena ? p.Window.window.showNormal() : p.Window.window.showMaximized() }
    Chiudi { onClicked: p.chiudi() }
}
