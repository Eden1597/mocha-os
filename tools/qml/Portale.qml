import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Quello che un'app chiede a te: con che app aprire un file, un permesso, nome e foto, cosa mostrare dello schermo.
// Come la password di sistema: schermo velato e scheda al centro. Esc è sempre «no».
Window {
    id: win
    visible: true
    color: "transparent"
    title: Lingua.t("Richiesta di un'app")
    LayerShell.Window.scope: "mochaos-portale"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                              | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive

    readonly property var d: api.dati
    readonly property string tipo: d.tipo
    readonly property string chi: d.chi || Lingua.t("Un'app")
    property bool aperta: false

    Component.onCompleted: { Theme.accent = api.accento(); api.avvia(); aperta = true; corpo.forceActiveFocus() }
    function no() { aperta = false; api.no() }

    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: win.aperta ? 0.5 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent }
    }

    Item {
        id: scheda
        width: win.tipo === "app" ? 620 : win.tipo === "schermo" ? 720 : 440
        height: Math.min(corpo.implicitHeight + 52, win.height - 60)
        anchors.centerIn: parent
        opacity: win.aperta ? 1 : 0
        scale: win.aperta ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        Glass { anchors.fill: parent; radius: 32; opacityLevel: 0.95; velo: 0.86 }

        Loader {
            id: corpo
            anchors { fill: parent; margins: 26 }
            focus: true
            Keys.onEscapePressed: win.no()
            sourceComponent: win.tipo === "app" ? scegliApp : win.tipo === "schermo" ? schermo : win.tipo === "wifi" ? wifi : win.tipo === "codice" ? codice : permesso
        }
    }

    component Testa: RowLayout {
        property string icona
        property string titolo
        property string sotto
        Layout.fillWidth: true; spacing: 16
        Ico { visible: icona !== ""; name: icona; px: 48; Layout.alignment: Qt.AlignTop }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Txt { Layout.fillWidth: true; text: titolo; size: 28; display: true; font.weight: Font.Bold; wrapMode: Text.Wrap; maximumLineCount: 2; textFormat: Text.PlainText }
            Txt { Layout.fillWidth: true; visible: text !== ""; text: sotto; size: 13; alpha: 0.72; wrapMode: Text.Wrap; textFormat: Text.PlainText }
        }
    }

    // ------------------------------------------------------------ permessi; nome e foto
    Component {
        id: permesso
        ColumnLayout {
            id: p
            spacing: 16
            readonly property bool utente: win.tipo === "utente"
            property var valori: ({})
            Component.onCompleted: { const v = {}; for (const s of win.d.scelte || []) v[s.id] = s.valore; valori = v; nega.forceActiveFocus() }
            function metti(id, v) { const n = Object.assign({}, valori); n[id] = v; valori = n }

            Item {
                Layout.alignment: Qt.AlignHCenter
                implicitWidth: 72; implicitHeight: 72
                Utente { anchors.fill: parent; visible: p.utente; nome: win.d.nome || ""; foto: win.d.foto || ""; accento: Theme.accent; forma: Theme.icone[0]; raggio: Theme.icone[1] }
                Ico { anchors.centerIn: parent; visible: !p.utente; px: 64
                      name: win.d.icona_app || win.d.icona || "dialog-question" }
            }
            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 20; display: true; font.weight: Font.Bold; maximumLineCount: 4; elide: Text.ElideRight; textFormat: Text.PlainText
                  text: p.utente ? Lingua.t("%1 può vedere chi sei?", win.chi) : win.d.titolo }
            Txt { Layout.fillWidth: true; maximumLineCount: 5; elide: Text.ElideRight; visible: text !== ""; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 14; alpha: 0.75; textFormat: Text.PlainText
                  text: p.utente ? (win.d.foto ? Lingua.t("Riceverà il tuo nome, «%1», il nome utente «%2» e la tua foto.", win.d.nome, win.d.utente) : Lingua.t("Riceverà il tuo nome, «%1», il nome utente «%2».", win.d.nome, win.d.utente)) : win.d.sotto }
            Txt { Layout.fillWidth: true; maximumLineCount: 5; elide: Text.ElideRight; visible: text !== ""; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 13; alpha: 0.72; textFormat: Text.PlainText
                  text: p.utente ? (win.d.motivo ? Lingua.t("Motivo: %1", win.d.motivo) : "") : win.d.corpo }

            Repeater {
                model: win.d.scelte || []
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true; spacing: 12
                    Txt { Layout.fillWidth: true; text: modelData.nome; size: 14; wrapMode: Text.Wrap; textFormat: Text.PlainText }
                    Interruttore { visible: modelData.opzioni.length === 0; on: p.valori[modelData.id] === "true"; nome: modelData.nome
                                   onToggled: v => p.metti(modelData.id, v ? "true" : "false") }
                    Scelta { visible: modelData.opzioni.length > 0; nome: modelData.nome; valore: p.valori[modelData.id] || ""
                             opzioni: modelData.opzioni.map(o => ({ v: o[0], t: o[1] })); onScelto: v => p.metti(modelData.id, v) }
                }
            }
            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: 4; spacing: 12
                Btn { id: nega; Layout.fillWidth: true; Layout.preferredWidth: 1; activeFocusOnTab: true; text: win.d.no || Lingua.t("Non ora"); onClicked: win.no() }
                Btn { Layout.fillWidth: true; Layout.preferredWidth: 1; activeFocusOnTab: true; primary: true; text: win.d.si || Lingua.t("Consenti")
                      onClicked: { win.aperta = false; api.concedi(Object.keys(p.valori).map(k => [k, p.valori[k]])) } }
            }
        }
    }

    // ------------------------------------------------------------ password del Wi-Fi
    Component {
        id: wifi
        ColumnLayout {
            id: w
            spacing: 16
            readonly property bool giusta: win.d.libera ? campo.text !== "" : /^[ -~]{8,63}$|^[0-9a-fA-F]{64}$/.test(campo.text)
            readonly property string perche: campo.text.length < 8 ? Lingua.t("Almeno 8 caratteri") : campo.text.length > 63 ? Lingua.t("Al massimo 63 caratteri") : Lingua.t("Senza accenti né simboli speciali")
            function vai() { if (!giusta) return; win.aperta = false; api.password(campo.text); campo.text = "" }
            Ico { Layout.alignment: Qt.AlignHCenter; name: "network-wireless-symbolic"; px: 48; tinta: Theme.accent }
            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 20; display: true; font.weight: Font.Bold; textFormat: Text.PlainText
                  text: Lingua.t("Password di «%1»", win.d.rete) }
            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 14; alpha: 0.75
                  text: win.d.sbagliata ? Lingua.t("La password non è stata accettata. Riscrivila: di solito è sull'etichetta del router.") : Lingua.t("Serve per collegarti. Di solito è sull'etichetta del router.") }
            Campo { id: campo; Layout.fillWidth: true; segreto: true; esempio: Lingua.t("Password"); nome: Lingua.t("Password del Wi-Fi"); onAccettato: w.vai(); Component.onCompleted: prendiFuoco() }
            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; size: 12; alpha: 0.72; text: w.perche; opacity: campo.text !== "" && !w.giusta ? 1 : 0 }
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Btn { Layout.fillWidth: true; Layout.preferredWidth: 1; activeFocusOnTab: true; text: Lingua.t("Annulla"); onClicked: win.no() }
                Btn { Layout.fillWidth: true; Layout.preferredWidth: 1; activeFocusOnTab: true; primary: true; text: Lingua.t("Collega"); enabled: w.giusta; opacity: w.giusta ? 1 : 0.45; onClicked: w.vai() }
            }
        }
    }

    // ------------------------------------------------------------ codice di abbinamento Bluetooth
    Component {
        id: codice
        ColumnLayout {
            id: k
            spacing: 16
            readonly property string modo: win.d.modo
            readonly property bool giusto: modo !== "scrivi" || (win.d.numeri ? /^\d{1,6}$/ : /^[ -~]{1,16}$/).test(pin.text)
            function vai() { if (!giusto) return; win.aperta = false; if (modo === "scrivi") api.password(pin.text); else api.concedi([]) }
            Component.onCompleted: modo === "scrivi" ? pin.prendiFuoco() : nega.forceActiveFocus()
            Ico { Layout.alignment: Qt.AlignHCenter; name: "network-bluetooth-symbolic"; px: 48; tinta: Theme.accent }
            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 20; display: true; font.weight: Font.Bold; textFormat: Text.PlainText
                  text: Lingua.t("Abbina «%1»", win.d.nome) }
            Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 14; alpha: 0.75
                  text: k.modo === "conferma" ? Lingua.t("Sull'altro dispositivo c'è lo stesso codice?") : k.modo === "mostra" ? Lingua.t("Scrivi questo codice sull'altro dispositivo e premi Invio.")
                      : Lingua.t("Scrivi il codice del dispositivo. Se non ce l'hai, prova 0000 o 1234.") }
            Txt { visible: k.modo !== "scrivi"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: win.d.codice || ""; size: 48; display: true; font.weight: Font.Bold
                  font.letterSpacing: 4; font.features: ({ "tnum": 1 }); Accessible.role: Accessible.StaticText; Accessible.name: text.split("").join(" ") }
            Campo { id: pin; visible: k.modo === "scrivi"; Layout.fillWidth: true; esempio: Lingua.t("Codice"); nome: Lingua.t("Codice di abbinamento"); onAccettato: k.vai() }
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Btn { id: nega; Layout.fillWidth: true; Layout.preferredWidth: 1; activeFocusOnTab: true; text: k.modo === "conferma" ? Lingua.t("No, è diverso") : Lingua.t("Annulla"); onClicked: win.no() }
                Btn { visible: k.modo !== "mostra"; Layout.fillWidth: true; Layout.preferredWidth: 1; activeFocusOnTab: true; primary: true; text: k.modo === "conferma" ? Lingua.t("Sì, è uguale") : Lingua.t("Abbina")
                      enabled: k.giusto; opacity: k.giusto ? 1 : 0.45; onClicked: k.vai() }
            }
        }
    }

    // ------------------------------------------------------------ con che app
    Component {
        id: scegliApp
        ColumnLayout {
            id: a
            spacing: 16
            property bool tutte: (win.d.consigliate || []).length === 0
            property bool sempre: false
            property string filtro: ""
            readonly property var voci: {
                const f = filtro.trim().toLowerCase()
                const v = tutte || f !== "" ? (win.d.consigliate || []).concat(win.d.altre || []) : win.d.consigliate || []
                return f === "" ? v : v.filter(x => x.nome.toLowerCase().includes(f))
            }
            onVociChanged: griglia.currentIndex = 0
            function apri(i) { const v = voci[i]; if (!v) return; win.aperta = false; api.apri(v.id, sempre) }

            Testa { titolo: Lingua.t("Apri con"); sotto: win.d.file ? "«" + win.d.file + "»" : "" }
            Campo { id: cerca; Layout.fillWidth: true; esempio: Lingua.t("Cerca un'app"); onTextChanged: a.filtro = text
                    Component.onCompleted: prendiFuoco()
                    onAccettato: a.apri(griglia.currentIndex)
                    Keys.onEscapePressed: if (text !== "") text = ""; else win.no()
                    Keys.onDownPressed: griglia.forceActiveFocus() }
            GridView {
                id: griglia
                Layout.fillWidth: true; Layout.fillHeight: true
                implicitHeight: Math.min(3, Math.max(1, Math.ceil(a.voci.length / 5))) * cellHeight
                cellWidth: Math.floor(width / 5); cellHeight: 112; clip: true; boundsBehavior: Flickable.StopAtBounds
                model: a.voci
                keyNavigationEnabled: true; activeFocusOnTab: true
                Keys.onReturnPressed: a.apri(currentIndex)
                Keys.onEnterPressed: a.apri(currentIndex)
                Keys.onSpacePressed: a.apri(currentIndex)
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool predefinita: modelData.id === win.d.predefinita
                    width: griglia.cellWidth - 8; height: griglia.cellHeight - 8; radius: 16
                    color: ma.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : GridView.isCurrentItem ? Qt.rgba(1, 1, 1, 0.05) : "transparent"
                    border.width: GridView.isCurrentItem && griglia.activeFocus ? 2 : 0; border.color: Theme.accent
                    Accessible.role: Accessible.Button; Accessible.name: modelData.nome; Accessible.onPressAction: a.apri(index)
                    Column {
                        anchors.centerIn: parent; width: parent.width - 12; spacing: 6
                        Ico { anchors.horizontalCenter: parent.horizontalCenter; name: modelData.icona; px: 48 }
                        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: modelData.nome; size: 13; elide: Text.ElideRight; textFormat: Text.PlainText }
                        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; opacity: predefinita ? 1 : 0; text: Lingua.t("di solito"); size: 12; color: Theme.accent }
                    }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: a.apri(index) }
                }
                Txt { anchors.centerIn: parent; visible: a.voci.length === 0; text: Lingua.t("Nessuna app con questo nome."); size: 14; alpha: 0.75 }
            }
            RowLayout {
                Layout.fillWidth: true; visible: !!win.d.mime; spacing: 12
                Txt { Layout.fillWidth: true; text: Lingua.t("Usa sempre l'app che scelgo"); size: 14 }
                Interruttore { on: a.sempre; nome: Lingua.t("Usa sempre l'app che scelgo"); onToggled: v => a.sempre = v }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Btn { visible: !a.tutte && a.filtro === ""; activeFocusOnTab: true; text: Lingua.t("Mostra tutte le app"); onClicked: a.tutte = true }
                Item { Layout.fillWidth: true }
                Btn { activeFocusOnTab: true; text: Lingua.t("Annulla"); onClicked: win.no() }
            }
        }
    }

    // ------------------------------------------------------------ cosa mostrare dello schermo
    Component {
        id: schermo
        ColumnLayout {
            id: s
            spacing: 16
            property var schermi: []        // identificativi
            property var finestre: []       // posizioni nell'elenco
            property bool ricorda: false
            readonly property bool pronto: schermi.length + finestre.length > 0
            function tocca(quale, v) {
                const altro = quale === "schermi" ? "finestre" : "schermi"
                const c = s[quale]
                if (win.d.molti) { s[quale] = c.includes(v) ? c.filter(x => x !== v) : c.concat([v]) }
                else { s[altro] = []; s[quale] = [v] }
            }
            function vai() {
                if (!pronto) return
                win.aperta = false
                api.condividi(schermi, finestre.map(i => [win.d.finestre[i].app, win.d.finestre[i].titolo]), ricorda)
            }

            Testa { icona: win.d.icona_app || ""; titolo: Lingua.t("Cosa vuoi mostrare?")
                    sotto: win.chi + (win.d.molti ? Lingua.t(" vedrà solo quello che scegli. Puoi sceglierne più di uno.") : Lingua.t(" vedrà solo quello che scegli.")) }

            RowLayout {
                id: monitor
                Layout.fillWidth: true; spacing: 12
                visible: (win.d.tipi & 1) !== 0
                Repeater {
                    model: win.d.schermi || []
                    Rectangle {
                        required property var modelData
                        required property int index
                        readonly property bool scelto: s.schermi.includes(modelData.id)
                        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 132; radius: 20
                        color: scelto ? Theme.alpha(Theme.accent, 0.18) : ms.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                        border.width: scelto || activeFocus ? 2 : 0; border.color: Theme.accent
                        activeFocusOnTab: true
                        Accessible.role: win.d.molti ? Accessible.CheckBox : Accessible.RadioButton; Accessible.name: Lingua.t("Schermo %1, %2", index + 1, modelData.nome); Accessible.checked: scelto
                        Keys.onSpacePressed: s.tocca("schermi", modelData.id)
                        Keys.onReturnPressed: { if (scelto) s.vai(); else s.tocca("schermi", modelData.id) }
                        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                        Column {
                            anchors.centerIn: parent; width: parent.width - 24; spacing: 4
                            Rectangle {     // lo schermo, con le sue proporzioni
                                anchors.horizontalCenter: parent.horizontalCenter
                                height: 52; width: Math.min(parent.width, height * modelData.w / modelData.h); radius: 6
                                color: scelto ? Theme.accent : Qt.rgba(1, 1, 1, 0.12)
                                Txt { anchors.centerIn: parent; text: index + 1; size: 20; font.weight: Font.Bold; color: scelto ? Theme.crust : Theme.text }
                            }
                            Item { width: 1; height: 2 }
                            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: (win.d.schermi || []).length > 1 ? Lingua.t("Schermo %1", index + 1) : Lingua.t("Tutto lo schermo"); size: 14; font.weight: Font.DemiBold }
                            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: modelData.nome + " · " + modelData.misure; size: 12; alpha: 0.72; elide: Text.ElideRight; textFormat: Text.PlainText }
                        }
                        MouseArea { id: ms; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.tocca("schermi", modelData.id); onDoubleClicked: s.vai() }
                    }
                }
            }
            Txt { visible: elenco.visible; text: Lingua.t("Oppure una finestra sola"); size: 16; font.weight: Font.Bold }
            ListView {
                id: elenco
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: (win.d.tipi & 2) !== 0
                implicitHeight: Math.min(4.5, Math.max(1, count)) * 60
                clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds
                model: win.d.finestre || []
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool scelto: s.finestre.includes(index)
                    width: elenco.width; height: 56; radius: 16
                    color: scelto ? Theme.alpha(Theme.accent, 0.18) : mf.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
                    border.width: scelto || activeFocus ? 2 : 0; border.color: Theme.accent
                    activeFocusOnTab: true
                    Accessible.role: win.d.molti ? Accessible.CheckBox : Accessible.RadioButton; Accessible.name: modelData.nome + ", " + modelData.titolo; Accessible.checked: scelto
                    Keys.onSpacePressed: s.tocca("finestre", index)
                    Keys.onReturnPressed: { if (scelto) s.vai(); else s.tocca("finestre", index) }
                    onActiveFocusChanged: if (activeFocus) elenco.positionViewAtIndex(index, ListView.Contain)
                    RowLayout {
                        anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
                        spacing: 12
                        Ico { name: modelData.icona; px: 26 }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 0
                            Txt { Layout.fillWidth: true; text: modelData.titolo; size: 14; font.weight: Font.DemiBold; elide: Text.ElideRight; textFormat: Text.PlainText }
                            Txt { Layout.fillWidth: true; text: modelData.nome; size: 12; alpha: 0.72; elide: Text.ElideRight; textFormat: Text.PlainText }
                        }
                        Txt { visible: scelto; text: "✓"; size: 16; font.weight: Font.Bold; color: Theme.accent }
                    }
                    MouseArea { id: mf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.tocca("finestre", index); onDoubleClicked: s.vai() }
                }
                Txt { anchors.centerIn: parent; visible: elenco.count === 0; text: Lingua.t("Nessuna finestra aperta."); size: 14; alpha: 0.75 }
            }
            RowLayout {
                Layout.fillWidth: true; visible: !!win.d.ricordabile; spacing: 12
                Txt { Layout.fillWidth: true; text: Lingua.t("Ricorda la scelta per %1", win.chi); size: 14; elide: Text.ElideRight; textFormat: Text.PlainText }
                Interruttore { on: s.ricorda; nome: Lingua.t("Ricorda la scelta"); onToggled: v => s.ricorda = v }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Btn { activeFocusOnTab: true; text: Lingua.t("Solo una parte…"); onClicked: { win.aperta = false; api.altro() } }
                Item { Layout.fillWidth: true }
                Btn { activeFocusOnTab: true; text: Lingua.t("Annulla"); onClicked: win.no() }
                Btn { activeFocusOnTab: true; primary: true; text: Lingua.t("Condividi"); opacity: s.pronto ? 1 : 0.45; enabled: s.pronto; onClicked: s.vai() }
            }
        }
    }
}
