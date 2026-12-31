import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Pillola della dettatura: in basso al centro, non prende mai la tastiera, così il testo finisce dove stavi scrivendo.
Window {
    id: win
    width: 520; height: 96
    color: "transparent"
    title: Lingua.t("Detta ovunque")
    LayerShell.Window.scope: "mochaglass-detta"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.margins.bottom: 84
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    Component.onCompleted: { visible = true; api.parti() }

    property string st: "avvio"
    property string dett: ""
    property bool abbassato: false         // il microfono era così alto da schiacciare la voce: l'ho sistemato
    readonly property bool sordo: st === "vuoto" || st === "muto"
    property var onde: Array(9).fill(0)
    readonly property bool finale: ["scritto", "copiato", "vuoto", "muto", "manca", "errore"].indexOf(st) >= 0
    Connections { target: api
        function onStato(s, d) { if (s === "abbassato") { win.abbassato = true; return } win.st = s; win.dett = d }
        function onLivello(v) { win.onde = win.onde.slice(1).concat(Math.min(1, v * 1.6)) } }
    // il risultato resta il tempo di leggerlo; un errore un po' di più
    Timer { running: win.finale; interval: win.st === "scritto" ? 1100 : win.st === "manca" || win.sordo ? 8000 : 3600; onTriggered: lastra.opacity = 0 }
    Timer { running: win.finale && lastra.opacity === 0; interval: 260; onTriggered: Qt.quit() }

    Glass {
        id: lastra
        anchors.centerIn: parent
        width: Math.min(win.width - 24, riga.implicitWidth + 40); height: 60; radius: 30; padding: 0
        opacityLevel: 0.92; ariaOmbra: 10
        opacity: 0; Component.onCompleted: opacity = 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Behavior on width { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        RowLayout {
            id: riga
            anchors.centerIn: parent; spacing: 12
            Item {                                  // onde della voce, poi puntini, poi l'esito
                implicitWidth: win.finale ? 24 : 60; implicitHeight: 36
                Row { anchors.centerIn: parent; spacing: 4; visible: !win.finale
                    Repeater { model: 9
                        Rectangle { required property int index
                            readonly property real v: win.st === "ascolto" ? win.onde[index] : 0
                            width: 3; radius: 1.5; height: 5 + 27 * v; anchors.verticalCenter: parent.verticalCenter
                            color: Theme.accent
                            opacity: win.st === "trascrivo" ? 0.35 : 1
                            Behavior on height { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
                            SequentialAnimation on opacity { running: win.st === "trascrivo" && Theme.ms(100) > 0; loops: Animation.Infinite
                                PauseAnimation { duration: Theme.ms(index * 70) }
                                NumberAnimation { to: 1; duration: Theme.ms(240) } NumberAnimation { to: 0.35; duration: Theme.ms(240) }
                                PauseAnimation { duration: Theme.ms((8 - index) * 70) } } } } }
                Ico { anchors.centerIn: parent; visible: win.finale; px: 22; tinta: win.st === "errore" ? Theme.red : Theme.accent
                      name: win.st === "scritto" ? "checkmark-symbolic" : win.st === "copiato" ? "edit-paste-symbolic" : "audio-input-microphone-symbolic" }
            }
            ColumnLayout { spacing: 0; Layout.maximumWidth: 330
                Txt { size: 14; font.weight: Font.DemiBold; Layout.maximumWidth: 330; elide: Text.ElideRight
                      text: win.st === "ascolto" ? Lingua.t("Parla pure") : win.st === "trascrivo" ? Lingua.t("Scrivo…") : win.st === "scritto" ? Lingua.t("Scritto")
                          : win.st === "copiato" ? Lingua.t("Copiato: incollalo con Ctrl+V") : win.st === "vuoto" ? Lingua.t("Non ho sentito niente") : win.st === "muto" ? Lingua.t("Il microfono non dà segnale")
                          : win.st === "manca" ? Lingua.t("La dettatura non è ancora attiva") : win.st === "errore" ? Lingua.t("Non riesco ad ascoltare") : Lingua.t("Un attimo…") }
                Txt { visible: text !== ""; size: 12; alpha: 0.65; Layout.maximumWidth: 330; elide: Text.ElideRight; textFormat: Text.PlainText
                      text: win.st === "ascolto" ? (win.abbassato ? Lingua.t("Il microfono era troppo alto: l'ho sistemato") : Lingua.t("Mi fermo da solo quando fai silenzio")) : win.st === "vuoto" ? Lingua.t("Avvicinati, o scegli un altro microfono") : win.st === "muto" ? Lingua.t("È spento o scollegato: scegline un altro")
                          : win.st === "manca" ? Lingua.t("Si scarica una volta sola, poi funziona senza internet") : win.st === "errore" ? (win.dett || Lingua.t("Riprova fra poco")) : win.st === "trascrivo" || win.st === "avvio" ? "" : win.dett.replace(/\n+/g, " ") }
            }
            Btn { visible: win.st === "ascolto"; text: Lingua.t("Fine"); size: 13; onClicked: api.finito() }
            Btn { visible: win.st === "manca"; text: Lingua.t("Attiva"); size: 13; primary: true; onClicked: { api.attiva(); lastra.opacity = 0; esci.start() } }
            Btn { visible: win.sordo; text: Lingua.t("Microfoni"); size: 13; onClicked: { api.microfoni(); lastra.opacity = 0; esci.start() } }
            Chiudi { visible: !win.finale || win.st === "manca" || win.sordo; scale: 0.85; onClicked: { api.annulla(); lastra.opacity = 0; esci.start() } }
        }
    }
    Timer { id: esci; interval: 220; onTriggered: Qt.quit() }
}
