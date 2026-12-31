import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// «Perché non si apre»: cosa è successo in parole semplici e il rimedio. Quello che ha scritto l'app sta chiuso sotto «Dettagli tecnici».
Window {
    id: win
    width: 680; height: misura.alta
    visible: true
    color: "transparent"
    title: Lingua.t("Perché non si apre")
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property var d: api.dati()
    property string stato: ""
    property bool lavoro: false
    property bool andata: false            // riparata: la finestra si chiude da sola
    property bool guasta: false            // la riparazione non è riuscita
    property bool dettagli: false
    property bool copiato: false
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    Connections { target: api
        function onEsito(ok, frase) { win.lavoro = false; win.stato = frase; win.andata = ok; win.guasta = !ok; if (ok) saluta.start() } }
    Timer { id: saluta; interval: 2600; onTriggered: if (!win.dettagli) Qt.quit() }
    Timer { id: scordati; interval: 2500; onTriggered: win.copiato = false }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 700; minima: 260; serve: colonna.implicitHeight; vistaScelta: "" + win.dettagli + win.lavoro + win.andata }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                icona: win.d.icona; titolo: win.d.nome
                sotto: Lingua.t("Non si è aperto, %1", win.d.quandoTesto)
                onChiudi: Qt.quit()
            }
            Protagonista {
                titolo: win.lavoro ? Lingua.t("Riparo…") : win.andata ? Lingua.t("Fatto") : win.guasta ? Lingua.t("Non ci sono riuscito") : win.d.motivo
                sotto: win.lavoro ? Lingua.t("Può volerci qualche minuto. Se compare la finestra della password, rispondi lì.") : win.stato || win.d.aiuto
                Btn { visible: !!win.d.pulsante && !win.lavoro && !win.andata; inverso: true; primary: true; text: win.guasta ? Lingua.t("Riprova a riparare") : win.d.pulsante
                      onClicked: { win.lavoro = true; win.stato = ""; win.guasta = false; api.ripara() } }
                Btn { visible: !win.lavoro && !win.andata && (!win.d.pulsante || win.guasta); inverso: true; primary: !win.d.pulsante; text: Lingua.t("Riprova ad aprire"); onClicked: { api.riprova(); Qt.quit() } }
                Btn { visible: !win.lavoro && !win.andata && (!win.d.pulsante || win.guasta); inverso: true; text: Lingua.t("Chiedi a Mocha AI"); onClicked: api.chiedi() }
                Btn { visible: !win.lavoro && !win.andata && !!win.d.pulsante && !win.guasta; inverso: true; text: Lingua.t("Non adesso"); onClicked: Qt.quit() }
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: dett.implicitHeight; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
                ColumnLayout {
                    id: dett
                    anchors { left: parent.left; right: parent.right; top: parent.top }
                    spacing: 0
                    Rectangle {
                        id: apri
                        function vai() { win.dettagli = !win.dettagli; saluta.stop() }
                        Layout.fillWidth: true; implicitHeight: 56; radius: 16
                        color: dm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.05) : "transparent"
                        border.width: activeFocus ? 2 : 0; border.color: Theme.accent
                        activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: Lingua.t("Dettagli tecnici"); Accessible.onPressAction: vai()
                        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
                        RowLayout { anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
                            Txt { Layout.fillWidth: true; text: Lingua.t("Dettagli tecnici"); size: 14; font.weight: Font.DemiBold }
                            Ico { name: "go-down-symbolic"; px: 16; tinta: Theme.text; rotation: win.dettagli ? 180 : 0
                                  Behavior on rotation { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } } } }
                        MouseArea { id: dm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: apri.vai() }
                    }
                    ColumnLayout {
                        visible: win.dettagli
                        Layout.fillWidth: true; Layout.leftMargin: 16; Layout.rightMargin: 16; Layout.topMargin: 6; Layout.bottomMargin: 16; spacing: 12
                        Txt { Layout.fillWidth: true; visible: text !== ""; text: win.d.tecnico || ""; size: 13; alpha: 0.75; wrapMode: Text.WordWrap }
                        Rectangle {
                            Layout.fillWidth: true; implicitHeight: 180; radius: 16; color: Qt.rgba(0, 0, 0, 0.28); clip: true
                            Flickable {
                                anchors.fill: parent; anchors.margins: 14; contentHeight: reg.implicitHeight; contentY: Math.max(0, contentHeight - height)
                                boundsBehavior: Flickable.StopAtBounds
                                TextEdit { Destro {} id: reg; selectionColor: Theme.alpha(Theme.accent, 0.5); width: parent.width; readOnly: true; selectByMouse: true; wrapMode: TextEdit.WrapAnywhere; textFormat: TextEdit.PlainText
                                    font.family: "JetBrains Mono"; font.pixelSize: Math.round(12 * Theme.testo); color: Theme.text; opacity: 0.8
                                    text: win.d.registro.length ? win.d.registro.join("\n") : Lingua.t("Non ha scritto niente prima di chiudersi.") }
                            }
                        }
                        Txt { Layout.fillWidth: true; visible: !!win.d.comando; text: Lingua.t("Per riparare eseguo: %1", win.d.comando); size: 12; alpha: 0.7; wrapMode: Text.WrapAnywhere; maximumLineCount: 2 }
                        Btn { text: win.copiato ? Lingua.t("Copiato") : Lingua.t("Copia"); icon: "edit-copy"; onClicked: { api.copia(); win.copiato = true; scordati.restart() } }
                    }
                }
            }
        }
    }
}
