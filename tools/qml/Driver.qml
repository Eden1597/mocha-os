import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import Mocha
import "Lingua.js" as Lingua

// Driver: i dispositivi collegati e cosa serve loro; oppure descrivi un dispositivo e cerco nelle fonti.
Strumento {
    id: win
    title: Lingua.t("Driver")
    occupato: inCorso !== ""
    property var dispositivi: null
    property var ricerca: null          // {gruppi, dispositivi}
    property string domanda: ""
    readonly property Item cercato: campo
    property bool cercando: false
    property string inCorso: ""         // id della voce che si sta installando
    property var righe: []
    property string esito: ""
    property bool esitoOk: true
    property var confermare: ({})       // voci della comunità: secondo clic per confermare
    readonly property var iconeCat: ({ [Lingua.t("Scheda video")]: "video-display", "Wi-Fi": "network-wireless", [Lingua.t("Rete")]: "network-wired",
        "Bluetooth": "preferences-system-bluetooth", [Lingua.t("Audio")]: "audio-card", [Lingua.t("Controller")]: "input-gaming", [Lingua.t("Tastiere e mouse")]: "input-keyboard",
        "Webcam": "camera-web", [Lingua.t("Fotocamera")]: "camera-photo", [Lingua.t("Stampante")]: "printer", [Lingua.t("Scanner")]: "scanner", [Lingua.t("Archiviazione")]: "drive-harddisk",
        [Lingua.t("Wireless")]: "network-wireless", [Lingua.t("Sensori")]: "preferences-other", [Lingua.t("Altro")]: "preferences-other" })
    readonly property var nomiFonte: ({ ufficiale: "Fedora", rpmfusion: "RPM Fusion", comunita: Lingua.t("Comunità"), firmware: Lingua.t("Produttore"), app: Lingua.t("App"), funziona: "" })
    Component.onCompleted: {
        Theme.accent = api.accento(); api.carica()
        // «mt.py driver 8BitDo Ultimate»: si apre già con la ricerca
        if (typeof cercaIniziale !== "undefined" && cercaIniziale !== "") { campo.text = cercaIniziale; win.cerca() }
    }
    Connections { target: api
        function onPronto(d) { win.dispositivi = d }
        function onRisultati(t, r) { if (t === win.domanda) { win.ricerca = r; win.cercando = false } }
        function onRiga(l) { const r = win.righe.slice(-5); r.push(l); win.righe = r }
        function onFinito(ok, msg) { win.inCorso = ""; win.esito = msg; win.esitoOk = ok; win.dispositivi = null; api.carica()
                                     if (win.domanda !== "") api.cerca(win.domanda) } }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: campo.text !== "" ? win.pulisci() : Qt.quit() }
    function cerca() { const t = campo.text.trim(); if (!t) { pulisci(); return }
                       domanda = t; cercando = true; ricerca = null; api.cerca(t) }
    function pulisci() { campo.text = ""; domanda = ""; ricerca = null; cercando = false }
    function installa(v) {
        if (inCorso !== "") return
        if (v.link && !v.copr) { api.apri(v.link); return }
        if ((v.tipo === "comunita" || v.attivaFonte) && !confermare[v.id]) { const c = Object.assign({}, confermare); c[v.id] = true; confermare = c; return }
        inCorso = v.id; righe = []; esito = ""
        api.installa(v)
    }

    // una proposta installabile
    component Proposta: Rectangle {
        id: pr
        property var v
        Layout.fillWidth: true
        implicitHeight: Math.max(40, col.implicitHeight) + 24
        radius: 16
        color: Qt.rgba(1, 1, 1, ph.hovered ? 0.06 : 0.035)
        border.width: 1; border.color: v.tipo === "comunita" ? Theme.alpha(Theme.peach, 0.25) : Qt.rgba(1, 1, 1, 0.06)
        HoverHandler { id: ph }
        RowLayout {
            anchors.fill: parent; anchors.margins: 12; spacing: 12
            ColumnLayout { id: col; Layout.fillWidth: true; Layout.maximumWidth: 9999; spacing: 3
                RowLayout { spacing: 8
                    Txt { text: pr.v.titolo; size: 14; font.weight: Font.DemiBold; Layout.maximumWidth: 460; elide: Text.ElideRight }
                    Rectangle { visible: (win.nomiFonte[pr.v.tipo] || "") !== ""; radius: height / 2; height: 20; width: ft.implicitWidth + 14
                        color: pr.v.tipo === "comunita" ? Theme.alpha(Theme.peach, 0.18) : pr.v.tipo === "rpmfusion" ? Theme.alpha(Theme.blue, 0.18)
                             : Theme.alpha(Theme.accent, 0.16)
                        Txt { id: ft; anchors.centerIn: parent; size: 12; font.weight: Font.DemiBold
                              text: pr.v.copr ? "Copr" : pr.v.repo === "terra" || pr.v.attivaFonte === "terra" ? "Terra" : win.nomiFonte[pr.v.tipo] || "" } } }
                Txt { Layout.fillWidth: true; visible: !!pr.v.spiega; text: pr.v.spiega || ""; size: 12; alpha: 0.65; wrapMode: Text.WordWrap }
                Txt { Layout.fillWidth: true; visible: !!pr.v.attivaFonte && !pr.v.installato; size: 12; color: Theme.yellow; wrapMode: Text.WordWrap
                      text: Lingua.t("Prima attiva la fonte «%1» (lo faccio io, insieme all'installazione).", pr.v.nomeFonte || "") }
                Txt { Layout.fillWidth: true; visible: !!win.confermare[pr.v.id] && win.inCorso !== pr.v.id; size: 12; color: Theme.peach; wrapMode: Text.WordWrap
                      text: pr.v.tipo === "comunita" ? Lingua.t("Fonte della comunità: nessuno la controlla per te. %1 Premi di nuovo per installare.", pr.v.nota || "")
                                                      : Lingua.t("Premi di nuovo per attivare la fonte e installare.") }
                Txt { Layout.fillWidth: true; visible: !!pr.v.pacchetti && pr.v.pacchetti.length > 0; size: 12; alpha: 0.6
                      text: (pr.v.pacchetti || []).join(" · ") }
            }
            Txt { visible: !!pr.v.installato; text: Lingua.t("✓ Installato"); size: 13; color: Theme.green; font.weight: Font.DemiBold }
            Txt { visible: !!pr.v.link && !pr.v.installato; text: Lingua.t("Pagina"); size: 12; color: Theme.accent
                  Tocca { nome: Lingua.t("Pagina di %1", pr.v.titolo || Lingua.t("questo driver")); anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: api.apri(pr.v.link) } }
            Btn { visible: !pr.v.installato && pr.v.disponibile !== false && pr.v.tipo !== "funziona"
                  text: win.inCorso === pr.v.id ? Lingua.t("Installo…") : win.confermare[pr.v.id] ? Lingua.t("Conferma") : pr.v.fw ? Lingua.t("Aggiorna") : Lingua.t("Installa")
                  primary: !!win.confermare[pr.v.id] || (win.domanda !== "" && pr.v.tipo !== "comunita"); icon: pr.v.fw ? "update-none" : "download"
                  opacity: win.inCorso === "" || win.inCorso === pr.v.id ? 1 : 0.4
                  onClicked: win.installa(pr.v) }
        }
    }

    Foglio {
        anchors.fill: parent
        Altezza { id: misura; massima: 780; serve: 9999 }
        ColumnLayout {
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-driver"; titolo: Lingua.t("Driver")
                sotto: win.domanda !== "" ? Lingua.t("Risultati per «%1»", win.domanda)
                    : win.dispositivi ? Lingua.t("%1 dispositivi collegati", win.dispositivi.length)
                    : Lingua.t("Guardo cosa c'è collegato…")
                onChiudi: Qt.quit()
            }
            Protagonista {
                readonly property var senza: (win.dispositivi || []).filter(d => !d.funziona)
                visible: win.domanda === "" && !!win.dispositivi && win.inCorso === ""
                titolo: senza.length === 0 ? Lingua.t("Funziona tutto") : senza.length === 1 ? Lingua.t("A un dispositivo manca il driver") : Lingua.t("A %1 dispositivi manca il driver", senza.length)
                sotto: senza.length ? senza.map(d => d.nome).join(", ") : Lingua.t("Se ne colleghi uno nuovo, lo trovi qui.")
                Btn { visible: parent.parent.parent.senza.length > 0; inverso: true; primary: true; text: Lingua.t("Mostra"); onClicked: lista.positionViewAtIndex(win.dispositivi.findIndex(d => !d.funziona), ListView.Beginning) }
            }
            // campo di ricerca
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 50; radius: 16
                color: Qt.rgba(0, 0, 0, 0.25); border.width: campo.activeFocus ? 2 : 0; border.color: Theme.accent
                RowLayout { anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 8; spacing: 10
                    Ico { name: "search"; px: 20; opacity: 0.6 }
                    QQC2.TextField {
                        id: campo
                        Layout.fillWidth: true
                        background: null; color: Theme.text; selectionColor: Theme.alpha(Theme.accent, 0.5); font.pixelSize: Math.round(14 * Theme.testo)
                        placeholderText: Lingua.t("Descrivi un dispositivo: «8BitDo Ultimate», «stampante Epson», «volante Logitech G29»…")
                        placeholderTextColor: Theme.alpha(Theme.text, 0.6)
                        onAccepted: win.cerca(); QQC2.ContextMenu.menu: MenuTesto { campo: win.cercato }
                        Component.onCompleted: forceActiveFocus()
                    }
                    Btn { visible: win.domanda !== ""; text: Lingua.t("I miei dispositivi"); icon: "go-previous"; onClicked: win.pulisci() }
                    Btn { text: Lingua.t("Cerca"); primary: true; visible: campo.text.trim() !== "" && campo.text.trim() !== win.domanda; onClicked: win.cerca() }
                }
            }
            // contenuto
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                Column { id: attesa; anchors.centerIn: parent; spacing: 12; visible: win.domanda === "" ? !win.dispositivi : (win.cercando && !win.ricerca)
                    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 40; height: 40; radius: 20; color: "transparent"
                        border.width: 4; border.color: Theme.alpha(Theme.accent, 0.8)
                        RotationAnimator on rotation { from: 0; to: 360; duration: 1100; loops: Animation.Infinite; running: attesa.visible }
                        Rectangle { width: 12; height: 12; color: Theme.crust; x: 26; y: -2 } }
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; size: 14; alpha: 0.6
                          text: win.domanda === "" ? Lingua.t("Guardo cosa c'è collegato…") : Lingua.t("Cerco in Fedora, RPM Fusion e nelle fonti della comunità…") } }

                // ---- i miei dispositivi
                ListView {
                    id: lista
                    anchors.fill: parent; clip: true; spacing: 8
                    visible: win.domanda === "" && !!win.dispositivi
                    model: win.dispositivi || []
                    section.property: "categoria"
                    section.delegate: Txt { required property string section
                        topPadding: 10; bottomPadding: 2; size: 12; alpha: 0.6; font.capitalization: Font.AllUppercase; font.letterSpacing: 1; text: section }
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar { policy: QQC2.ScrollBar.AsNeeded }
                    delegate: Rectangle {
                        required property var modelData
                        width: lista.width - 10; radius: 16
                        implicitHeight: dcol.implicitHeight + 24; height: implicitHeight
                        color: Qt.rgba(1, 1, 1, 0.03)
                        ColumnLayout { id: dcol; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 8
                            RowLayout { Layout.fillWidth: true; spacing: 12
                                Ico { name: win.iconeCat[modelData.categoria] || "preferences-other"; px: 28 }
                                ColumnLayout { Layout.fillWidth: true; spacing: 0
                                    Txt { Layout.fillWidth: true; text: modelData.nome; size: 14; font.weight: Font.DemiBold; elide: Text.ElideRight }
                                    Txt { Layout.fillWidth: true; size: 12; alpha: 0.6; elide: Text.ElideRight
                                          text: (modelData.bus === "usb" ? "USB " : "PCI ") + modelData.id + (modelData.driver.length ? Lingua.t(" · driver %1", modelData.driver.join(", ")) : "") } }
                                Rectangle { radius: height / 2; height: 24; width: st.implicitWidth + 18
                                    color: modelData.funziona ? Theme.alpha(Theme.green, 0.16) : Theme.alpha(Theme.red, 0.16)
                                    Txt { id: st; anchors.centerIn: parent; size: 12; font.weight: Font.DemiBold
                                          color: modelData.funziona ? Theme.green : Theme.red
                                          text: modelData.funziona ? Lingua.t("Funziona") : Lingua.t("Senza driver") } } }
                            Repeater { model: modelData.consigli
                                delegate: Proposta { required property var modelData; v: modelData } }
                        }
                    }
                }

                // ---- risultati della ricerca
                Flickable {
                    anchors.fill: parent; clip: true
                    visible: win.domanda !== "" && !!win.ricerca
                    contentHeight: rcol.implicitHeight
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar { policy: QQC2.ScrollBar.AsNeeded }
                    ColumnLayout {
                        id: rcol; width: parent.width - 10; spacing: 8
                        Repeater { model: win.ricerca ? win.ricerca.gruppi : []
                            delegate: ColumnLayout { required property var modelData; Layout.fillWidth: true; spacing: 8
                                Txt { topPadding: 8; size: 12; alpha: 0.6; font.capitalization: Font.AllUppercase; font.letterSpacing: 1; text: modelData.titolo }
                                Repeater { model: modelData.voci
                                    delegate: Proposta { required property var modelData; v: modelData } } } }
                        Txt { visible: !!win.ricerca && win.ricerca.gruppi.length === 0; Layout.fillWidth: true; Layout.topMargin: 40
                              horizontalAlignment: Text.AlignHCenter; size: 14; alpha: 0.6; wrapMode: Text.WordWrap
                              text: Lingua.t("Niente di specifico per «%1».\nSpesso vuol dire che funziona già: collegalo e guarda se compare tra i tuoi dispositivi.", win.domanda) }
                        Txt { visible: win.cercando && !!win.ricerca; size: 12; alpha: 0.6; text: Lingua.t("Cerco ancora nei progetti Copr…") }
                    }
                }
            }
            // avanzamento dell'installazione
            Rectangle {
                Layout.fillWidth: true; visible: win.inCorso !== "" || win.esito !== ""
                implicitHeight: lcol.implicitHeight + 20; radius: 16
                color: win.inCorso === "" ? Theme.alpha(win.esitoOk ? Theme.green : Theme.red, 0.12) : Qt.rgba(0, 0, 0, 0.25)
                ColumnLayout { id: lcol; anchors.fill: parent; anchors.margins: 10; spacing: 2
                    Repeater { model: win.inCorso !== "" ? win.righe : []
                        delegate: Txt { required property string modelData; Layout.fillWidth: true; text: modelData; size: 12; alpha: 0.6; elide: Text.ElideRight
                                        font.family: "monospace" } }
                    Txt { visible: win.inCorso === "" && win.esito !== ""; Layout.fillWidth: true; text: win.esito; size: 13; wrapMode: Text.WordWrap
                          color: win.esitoOk ? Theme.green : Theme.red } }
            }
        }
    }
}
