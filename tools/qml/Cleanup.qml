import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Pulizia intelligente: cosa occupa spazio, quanto si recupera. Niente e' selezionato in partenza: scegli tu.
Strumento {
    id: win
    title: Lingua.t("Pulizia")
    occupato: working
    property var info: null
    property string scheda: api.scheda()
    property string casa: ""
    property string qui: ""
    property var v: ({ c: false, voci: [] })
    property bool legge: false
    property real quando: 0
    property int contati: 0
    onSchedaChanged: if (scheda === "mappa" && !qui) api.leggiMappa("", false)
    function rifai() { if (qui && mappa.width > 0) v = api.vista(qui, mappa.width, mappa.height) }
    property bool tastiera: false      // entrato da tastiera: il primo riquadro prende il posto di quello premuto
    function vai(p) { qui = p; rifai(); entrata.restart() }
    function su() { tastiera = false; if (qui !== casa) vai(qui.substring(0, qui.lastIndexOf("/")) || "/") }
    property var picked: ({})
    property string result: ""
    property bool working: false
    readonly property var selected: (info && info.items) ? info.items.filter(i => picked[i.id]) : []
    readonly property real selSize: (selected || []).reduce((a, i) => a + i.size, 0)
    function human(n) { return n >= 1e9 ? Lingua.t("%1 GB", (n / 1e9).toFixed(1).replace(".", ",")) : n >= 1e6 ? Lingua.t("%1 MB", Math.round(n / 1e6)) : Lingua.t("%1 KB", Math.round(n / 1e3)) }
    Component.onCompleted: { api.load(); if (scheda === "mappa") api.leggiMappa("", false) }
    Connections { target: api
        function onConto(n) { win.contati = n }
        function onMappa(m) {
            win.legge = m.legge; win.quando = m.quando
            if (win.casa !== m.radice) { win.casa = m.radice; win.qui = m.radice }
            win.rifai()
            if (m.pronta && !win.v.c) win.vai(m.radice)          // la cartella aperta non c'è più
        }
        function onReady(d) { win.info = d; win.picked = ({}) }
        function onCleaned(n) { win.working = false; win.result = Lingua.t("Recuperati %1", n); win.info = null; api.load() } }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: win.scheda === "mappa" && win.qui !== win.casa ? win.su() : Qt.quit() }

    Foglio {
        anchors.fill: parent
        // la mappa usa tutto lo spazio che c'è
        Altezza { id: misura; massima: 720; minima: 360; vistaScelta: win.scheda; serve: win.scheda === "mappa" ? 9999 : colonna.implicitHeight; pronta: win.scheda === "mappa" || !!win.info }
        ColumnLayout {
            id: colonna
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-pulizia"; titolo: Lingua.t("Pulizia")
                sotto: !win.info ? Lingua.t("Guardo cosa occupa spazio…") : win.result ? win.result : win.scheda === "mappa" ? Lingua.t("Liberi %1 su %2", win.info.free, win.info.total) : Lingua.t("Cosa si può togliere")
                onChiudi: Qt.quit()
                Btn { text: Lingua.t("Elenco"); size: 13; selected: win.scheda === "pulizia"; onClicked: win.scheda = "pulizia" }
                Btn { text: Lingua.t("Mappa"); size: 13; selected: win.scheda === "mappa"; onClicked: win.scheda = "mappa" }
            }
            Rectangle {   // barra del disco
                Layout.fillWidth: true; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, 0.08); visible: !!win.info && win.scheda === "mappa"
                Rectangle { height: parent.height; radius: 4; width: parent.width * (win.info ? win.info.usedPct / 100 : 0)
                            color: win.info && win.info.usedPct > 90 ? Theme.red : Theme.accent }
            }
            Protagonista {
                visible: win.scheda === "pulizia" && !!win.info
                titolo: win.selected.length ? Lingua.t("Recuperi circa %1", win.human(win.selSize)) : win.info ? Lingua.t("Liberi %1", win.info.free) : ""
                readonly property bool pieno: !!win.info && win.info.usedPct > 90
                allarme: pieno
                sopra: pieno ? Lingua.t("Disco quasi pieno") : ""
                sotto: win.selected.length ? (win.selected.length === 1 ? Lingua.t("Una voce scelta.") : Lingua.t("%1 voci scelte.", win.selected.length)) : win.info ? Lingua.t("Su %1. Scegli cosa togliere: niente parte da solo.", win.info.total) : ""
                quota: win.info ? win.info.usedPct / 100 : -1
                Btn { visible: win.selected.length > 0; inverso: true; primary: true; conferma: win.selected.some(i => i.danger); danger: conferma; text: Lingua.t("Pulisci")
                      onClicked: if (win.selected.length && !win.working) { win.working = true; api.clean(win.selected.map(i => i.id)); win.info = null } }
            }
            // ---- la mappa: più grande è il riquadro, più spazio occupa
            ColumnLayout {
                visible: win.scheda === "mappa"
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                RowLayout { Layout.fillWidth: true; spacing: 10
                    Btn { visible: win.qui !== win.casa; text: Lingua.t("Indietro"); size: 13; onClicked: win.su() }
                    Txt { Layout.fillWidth: true; elide: Text.ElideMiddle; size: 14; font.weight: Font.DemiBold
                          text: (win.qui === win.casa ? (win.casa === "/" ? Lingua.t("Tutto il PC") : Lingua.t("La tua cartella")) : win.qui.split("/").pop()) + (win.v.c ? "  ·  " + win.v.peso : "") }
                    Btn { text: win.casa === "/" ? Lingua.t("Solo i miei file") : Lingua.t("Tutto il PC"); size: 13; onClicked: { win.v = { c: false, voci: [] }; api.leggiMappa(win.casa === "/" ? "" : "/", true) } }
                    Btn { icon: "view-refresh"; text: Lingua.t("Rileggi"); size: 13; opacity: win.legge ? 0.5 : 1; onClicked: if (!win.legge) { win.legge = true; api.leggiMappa(win.casa, false) } } }
                Item {
                    id: mappa
                    Layout.fillWidth: true; Layout.fillHeight: true
                    onWidthChanged: win.rifai(); onHeightChanged: win.rifai()
                    NumberAnimation { id: entrata; target: strato; property: "opacity"; from: 0; to: 1; duration: Theme.ms(220); easing.type: Easing.OutCubic }
                    Txt { anchors.centerIn: parent; visible: !win.v.c; size: 14; alpha: 0.6; text: (win.contati ? Lingua.t("Leggo le cartelle… %1 file", win.contati.toLocaleString(Qt.locale(Lingua.regione), "f", 0)) : Lingua.t("Leggo le cartelle… ")) }
                    Item { id: strato; anchors.fill: parent
                        Repeater { model: win.v.voci
                            delegate: Rectangle {
                                id: q
                                required property var modelData; required property int index
                                x: modelData.x + 2; y: modelData.y + 2; width: Math.max(0, modelData.w - 4); height: Math.max(0, modelData.h - 4)
                                radius: Math.min(14, width / 4, height / 4)
                                color: modelData.altro ? Qt.rgba(1, 1, 1, 0.04) : Theme.alpha(modelData.cartella ? Theme.accent : Theme.blue, (mq.acceso ? 0.5 : 0.34) - Math.min(0.2, index * 0.018))
                                Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
                                Column { visible: q.width > 66 && q.height > 40; anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 10; width: parent.width - 20; spacing: 1
                                    Txt { width: parent.width; elide: Text.ElideMiddle; size: 13; font.weight: Font.DemiBold; text: q.modelData.nome }
                                    Txt { width: parent.width; elide: Text.ElideRight; size: 12; alpha: 0.7; text: q.modelData.testo } }
                                Tocca { id: mq; nome: q.modelData.nome + ", " + q.modelData.testo; activeFocusOnTab: !q.modelData.altro; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                                    cursorShape: q.modelData.altro ? Qt.ArrowCursor : Qt.PointingHandCursor
                                    onAccesoChanged: if (acceso) sotto.voce = q.modelData; else if (sotto.voce && sotto.voce.percorso === q.modelData.percorso) sotto.voce = null
                                    Component.onCompleted: if (win.tastiera && q.index === 0) { win.tastiera = false; Qt.callLater(() => mq.forceActiveFocus()) }
                                    onClicked: m => { if (q.modelData.altro) return
                                        if (m && m.button === Qt.RightButton || !q.modelData.cartella) api.apriCartella(q.modelData.percorso, q.modelData.cartella)
                                        else { win.tastiera = !m; win.vai(q.modelData.percorso) } } }
                            } } }
                }
                Txt { id: sotto; property var voce: null; Layout.fillWidth: true; elide: Text.ElideMiddle; size: 12; alpha: 0.6
                      text: voce ? (voce.altro ? ("" + voce.nome + " · " + voce.testo) : (voce.cartella ? Lingua.t("%1 · %2 · clic per entrare, destro per aprirla", voce.nome, voce.testo) : Lingua.t("%1 · %2 · clic per vederlo nella cartella", voce.nome, voce.testo)))
                          : win.legge && win.v.c ? Lingua.t("Aggiorno… intanto vedi l'ultima lettura.")
                          : (win.v.negate ? Lingua.t("%1 cartelle di sistema non si possono leggere. Con istantanee e compressione i conti non tornano al byte.", win.v.negate) : Lingua.t("Con istantanee e compressione i conti non tornano al byte.")) }
            }
            Item {
                visible: win.scheda === "pulizia"
                implicitHeight: Math.max(120, list.contentHeight)
                Layout.fillWidth: true; Layout.fillHeight: true
                Column { anchors.centerIn: parent; spacing: 12; visible: !win.info
                    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 40; height: 40; radius: 20; color: "transparent"
                        border.width: 4; border.color: Theme.alpha(Theme.accent, 0.8)
                        RotationAnimator on rotation { from: 0; to: 360; duration: 1100; loops: Animation.Infinite; running: !win.info }
                        Rectangle { width: 12; height: 12; color: Theme.crust; x: 26; y: -2 } }
                    Txt { text: win.working ? Lingua.t("Pulisco…") : Lingua.t("Cerco cache, doppioni e file grandi…"); size: 14; alpha: 0.6 } }
                ListView {
                    id: list
                    anchors.fill: parent; clip: true; spacing: 6; visible: !!win.info
                    model: win.info ? win.info.items : []
                    section.property: "kind"
                    section.delegate: Txt {
                        required property string section
                        topPadding: 10; bottomPadding: 4; size: 12; alpha: 0.6; font.capitalization: Font.AllUppercase; font.letterSpacing: 1
                        text: ({ cache: Lingua.t("Cache (si ricreano da sole)"), trash: Lingua.t("Cestino"), flatpak: Lingua.t("App"), dup: Lingua.t("File doppi (vanno nel Cestino)"),
                                 big: Lingua.t("I file più grandi (vanno nel Cestino)") })[section] || section }
                    delegate: Rectangle {
                        required property var modelData
                        width: list.width; height: 58; radius: 16
                        color: win.picked[modelData.id] ? Theme.alpha(modelData.danger ? Theme.red : Theme.accent, 0.16) : (rh.hovered ? Qt.rgba(1, 1, 1, 0.06) : Qt.rgba(1, 1, 1, 0.03))
                        HoverHandler { id: rh }
                        Tocca { id: scegli; nome: (win.picked[modelData.id] ? Lingua.t("Scelto: ") : "") + modelData.title + ", " + modelData.sizeText; anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: { const p = Object.assign({}, win.picked); p[modelData.id] = !p[modelData.id]; win.picked = p } }
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 12
                            Rectangle { width: 22; height: 22; radius: 8
                                color: win.picked[modelData.id] ? (modelData.danger ? Theme.red : Theme.accent) : "transparent"
                                border.width: 2; border.color: win.picked[modelData.id] ? "transparent" : Qt.rgba(1, 1, 1, 0.3)
                                Txt { anchors.centerIn: parent; visible: !!win.picked[modelData.id]; text: "✓"; color: Theme.crust; size: 13; font.weight: Font.Bold } }
                            Ico { name: modelData.icon; px: 24 }
                            ColumnLayout { Layout.fillWidth: true; spacing: 0
                                Txt { Layout.fillWidth: true; text: modelData.title; size: 14; font.weight: Font.DemiBold }
                                Txt { Layout.fillWidth: true; text: modelData.detail; size: 12; alpha: 0.6; color: modelData.danger ? Theme.red : Theme.text } }
                            Txt { visible: !!modelData.path; opacity: rh.hovered || scegli.activeFocus || mostra.activeFocus ? 1 : 0; text: Lingua.t("Mostra"); size: 12; color: Theme.accent
                                  Tocca { id: mostra; nome: Lingua.t("Mostra %1", modelData.title); anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: api.show(modelData.path) } }
                            Txt { text: modelData.sizeText; size: 14; font.weight: Font.DemiBold; font.features: { "tnum": 1 } }
                        }
                    }
                    Txt { anchors.centerIn: parent; visible: win.info && win.info.items.length === 0; text: Lingua.t("Tutto in ordine: niente da pulire"); size: 14; alpha: 0.6 }
                }
            }
        }
    }
}
