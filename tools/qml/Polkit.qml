import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Password di sistema: schermo velato e scheda di vetro al centro. Invio conferma, Esc annulla.
Window {
    id: win
    visible: false
    color: "transparent"
    title: Lingua.t("Password di sistema")
    LayerShell.Window.scope: "mochaos-polkit"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                              | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive

    property bool aperta: false
    property string err: ""
    property bool dettagli: false
    property int mandate: 0                // lettere della password in attesa di risposta: il filo dell'icona resta dov'è

    Shortcut { sequence: "Escape"; enabled: win.aperta && !campo.activeFocus; onActivated: win.annulla() }      // fuoco su un pulsante (Tab)
    Component.onCompleted: api.avvia()

    Connections {
        target: api
        function onDomanda() {
            Theme.accent = api.accento(); Theme.icone = api.forma()
            win.mandate = 0; ritratto.dentro = false
            win.err = ""; win.dettagli = false; campo.text = ""
            win.visible = true; win.aperta = true
            campo.forceActiveFocus()
        }
        function onChiudi() { ritratto.dentro = win.mandate > 0; win.aperta = false; chiusura.restart() }
        function onErrore(t) { win.err = t; ritratto.sbagliato(); win.mandate = 0; campo.text = ""; scuoti.restart(); campo.forceActiveFocus() }
    }
    Timer { id: chiusura; interval: Theme.ms(260) + 1; onTriggered: if (!win.aperta) win.visible = false }

    function conferma() { if (campo.text.length && api.pronto) { win.err = ""; win.mandate = campo.text.length; api.rispondi(campo.text); campo.text = "" } }
    function annulla() { mandate = 0; api.annulla() }

    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: win.aperta ? 0.5 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent }     // i clic fuori non passano sotto
    }

    Item {
        id: scheda
        width: 440; height: col.implicitHeight + 56
        anchors.centerIn: parent
        opacity: win.aperta ? 1 : 0
        scale: win.aperta ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutQuint } }
        transform: Translate { id: tr; x: 0 }
        SequentialAnimation {
            id: scuoti
            NumberAnimation { target: tr; property: "x"; to: -12; duration: Theme.ms(50) }
            NumberAnimation { target: tr; property: "x"; to: 10; duration: Theme.ms(70) }
            NumberAnimation { target: tr; property: "x"; to: -6; duration: Theme.ms(60) }
            NumberAnimation { target: tr; property: "x"; to: 0; duration: Theme.ms(60) }
        }

        Glass {
            anchors.fill: parent
            radius: 32; opacityLevel: 0.95
        }
        Rectangle { anchors.fill: parent; radius: 32; color: Theme.alpha(Theme.crust, 0.35) }
        Rectangle { anchors.fill: parent; radius: 32; color: "transparent"; border.width: 1
                    border.color: Theme.alpha(Theme.accent, 0.35) }

        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 28 }
            spacing: 14

            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                width: 64; height: 64; radius: 20
                color: Theme.alpha(Theme.accent, 0.18)
                border.width: 1.5; border.color: Theme.alpha(Theme.accent, 0.7)
                Ico { anchors.centerIn: parent; name: "system-lock-screen-symbolic"; px: 30 }
            }
            Txt {
                Layout.alignment: Qt.AlignHCenter
                text: api.altri ? Lingua.t("Serve la password di %1", api.nome.split(" ")[0]) : Lingua.t("Serve la tua password"); size: 20; font.weight: Font.Bold
            }
            Txt {
                Layout.fillWidth: true
                text: api.messaggio; size: 13; alpha: 0.72
                wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter
            }

            // utente
            RowLayout {
                Layout.alignment: Qt.AlignHCenter; spacing: 10
                Utente {
                    id: ritratto
                    implicitWidth: 44; implicitHeight: 44
                    nome: api.nome; foto: api.foto; accento: Theme.accent; rosso: Theme.red
                    forma: Theme.icone[0]; raggio: Theme.icone[1]; passo: Theme.passo
                    vivo: true; lettere: win.mandate || campo.text.length
                }
                Txt { text: api.nome; size: 14; font.weight: Font.DemiBold }
            }

            // campo password
            Rectangle {
                Layout.fillWidth: true; Layout.topMargin: 4
                height: 46; radius: 16
                color: Qt.rgba(0, 0, 0, 0.25)
                border.width: campo.activeFocus ? 2 : 1
                border.color: win.err !== "" ? Theme.red : (campo.activeFocus ? Theme.accent : Qt.rgba(1, 1, 1, 0.12))
                Behavior on border.color { ColorAnimation { duration: Theme.ms(120) } }
                TextInput {
                    Destro {}
                    id: campo
                    anchors { fill: parent; leftMargin: 20; rightMargin: 48 }
                    verticalAlignment: TextInput.AlignVCenter
                    echoMode: TextInput.Password; passwordCharacter: "●"
                    color: Theme.text; font.pixelSize: Math.round(14 * Theme.testo); selectionColor: Theme.accent
                    enabled: api.pronto || text.length > 0
                    Keys.onReturnPressed: win.conferma()
                    Keys.onEnterPressed: win.conferma()
                    Keys.onEscapePressed: win.annulla()
                    Txt { anchors.verticalCenter: parent.verticalCenter; visible: campo.text === ""
                          text: api.pronto ? api.prompt : Lingua.t("Un attimo…"); alpha: 0.6; size: 14 }
                }
                Rectangle {
                    anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                    width: 34; height: 34; radius: 17
                    color: campo.text.length ? Theme.accent : Qt.rgba(1, 1, 1, 0.08)
                    Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                    Txt { anchors.centerIn: parent; text: "→"; size: 17; font.weight: Font.Bold
                          color: campo.text.length ? Theme.crust : Theme.text }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.conferma() }
                }
            }
            Txt {
                Layout.fillWidth: true
                visible: win.err !== "" || api.info !== ""
                text: win.err !== "" ? win.err : api.info
                color: win.err !== "" ? Theme.red : Theme.subtext
                size: 12; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
            }

            // dettagli (facoltativi)
            Txt {
                Layout.alignment: Qt.AlignHCenter
                text: win.dettagli ? Lingua.t("Nascondi dettagli") : Lingua.t("Dettagli")
                size: 12; alpha: dm.containsMouse ? 0.9 : 0.6
                Tocca { id: dm; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor; onClicked: win.dettagli = !win.dettagli }
            }
            Rectangle {
                Layout.fillWidth: true
                visible: win.dettagli
                implicitHeight: det.implicitHeight + 20; radius: 16
                color: Qt.rgba(1, 1, 1, 0.05)
                ColumnLayout {
                    id: det
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                    spacing: 4
                    Txt { visible: api.prog !== ""; Layout.fillWidth: true; text: Lingua.t("Programma: %1", api.prog)
                          size: 12; alpha: 0.7; elide: Text.ElideMiddle }
                    Txt { Layout.fillWidth: true; text: Lingua.t("Permesso: %1", api.azione); size: 12; alpha: 0.7
                          elide: Text.ElideMiddle }
                }
            }

            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: 4; spacing: 10
                Btn { Layout.fillWidth: true; text: Lingua.t("Annulla"); onClicked: win.annulla() }
                Btn { Layout.fillWidth: true; text: Lingua.t("Autorizza"); primary: true; onClicked: win.conferma() }
            }
        }
    }
}
