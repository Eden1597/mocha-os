import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// «Acqua e pause»: due promemoria, ognuno col suo interruttore. I tempi compaiono solo quando è acceso.
Strumento {
    id: win
    title: Lingua.t("Acqua e pause")
    property var c: api.conf()
    property var st: ({})
    property bool attesa: false        // appena acceso: il servizio sta partendo
    property bool fonti: false
    property string esito: ""
    readonly property int accesi: (c.acqua.attivo ? 1 : 0) + (c.pausa.attivo ? 1 : 0)
    function metti(tipo, chiave, v) { esito = ""; api.metti(tipo, chiave, v); c = api.conf(); if (chiave === "attivo" && v) attesa = true; api.leggi() }
    Component.onCompleted: api.leggi()
    Connections { target: api
        function onStato(s) { if (s.attesa) { win.attesa = true; return } win.attesa = false; win.st = s }
        function onEsito(t) { win.esito = t } }
    Timer { interval: win.attesa ? 700 : 5000; repeat: true; running: win.visible; onTriggered: api.leggi() }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: win.fonti ? win.fonti = false : Qt.quit() }

    component Tondo: Rectangle {
        id: t
        property string segno
        property string nome
        signal clicked()
        implicitWidth: 32; implicitHeight: 32; radius: 16
        opacity: enabled ? 1 : 0.45
        color: enabled && (tm.containsMouse || activeFocus) ? Qt.rgba(1, 1, 1, 0.14) : Qt.rgba(1, 1, 1, 0.06)
        border.width: activeFocus ? 2 : 0; border.color: Theme.accent
        scale: tm.pressed ? 0.96 : 1
        activeFocusOnTab: true
        Accessible.role: Accessible.Button; Accessible.name: nome
        Keys.onSpacePressed: t.clicked()
        Keys.onReturnPressed: t.clicked()
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(120); easing.type: Easing.OutCubic } }
        Rectangle { anchors.centerIn: parent; width: 12; height: 2; radius: 1; color: Theme.text }
        Rectangle { anchors.centerIn: parent; width: 2; height: 12; radius: 1; color: Theme.text; visible: t.segno === "+" }
        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: t.clicked() }
    }
    // una misura con meno e più: «Ogni  −  90 min  +»
    component Passi: RowLayout {
        id: p
        property string tipo
        property string chiave
        property string nome
        property int passo: 5
        property int minimo: 5
        property int massimo: 60
        property bool ore: false
        readonly property int v: win.c[tipo][chiave]
        function vai(d) { let n = v + d * passo; if (ore) n = (n + 24) % 24; win.metti(tipo, chiave, Math.max(minimo, Math.min(massimo, n))) }
        spacing: 8
        Txt { text: p.nome; size: 14; alpha: 0.75; Layout.fillWidth: true }
        Tondo { segno: "-"; nome: Lingua.t("%1: meno", p.nome); enabled: p.ore || p.v > p.minimo; onClicked: p.vai(-1) }
        Txt { text: p.ore ? (win.c[p.tipo].dalle === win.c[p.tipo].alle ? Lingua.t("sempre") : p.v + ":00") : Lingua.t("%1 min", p.v); size: 14; font.weight: Font.DemiBold; font.features: { "tnum": 1 }
              horizontalAlignment: Text.AlignHCenter; Layout.preferredWidth: 64 }
        Tondo { segno: "+"; nome: Lingua.t("%1: più", p.nome); enabled: p.ore || p.v < p.massimo; onClicked: p.vai(1) }
    }
    component Scheda: Rectangle {
        id: s
        property string tipo
        property string icona
        property string titolo
        property string spiega              // da spento: che cosa farebbe
        property int conto: 0
        property string contoNome
        property string fatto
        default property alias misure: griglia.data
        readonly property bool acceso: win.c[tipo].attivo
        Layout.fillWidth: true
        implicitHeight: col.implicitHeight + 28
        radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
            spacing: 16
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Rectangle { implicitWidth: 40; implicitHeight: 40; radius: 12; color: Theme.alpha(Theme.accent, s.acceso ? 0.2 : 0.1)
                    Ico { anchors.centerIn: parent; name: s.icona; px: 24; tinta: s.acceso ? Theme.accent : Theme.text } }
                ColumnLayout { Layout.fillWidth: true; spacing: 2
                    Txt { Layout.fillWidth: true; text: s.titolo; size: 16; font.weight: Font.Bold }
                    Txt { Layout.fillWidth: true; size: 13; alpha: 0.6; wrapMode: Text.WordWrap; maximumLineCount: 2
                          text: !s.acceso ? s.spiega : win.attesa || !win.st[s.tipo] ? Lingua.t("Preparo…") : win.st[s.tipo] } }
                Interruttore { on: s.acceso; nome: s.titolo; onToggled: v => win.metti(s.tipo, "attivo", v) }
            }
            GridLayout { id: griglia; visible: s.acceso; Layout.fillWidth: true; columns: 2; columnSpacing: 26; rowSpacing: 12; uniformCellWidths: true }
            RowLayout {
                visible: s.acceso; Layout.fillWidth: true; spacing: 8
                Txt { text: s.conto; size: 28; display: true; font.weight: Font.Bold; font.features: { "tnum": 1 } }
                Txt { Layout.fillWidth: true; text: s.contoNome; size: 13; alpha: 0.6 }
                Btn { text: Lingua.t("Prova l'avviso"); size: 13; activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: text; onClicked: { win.esito = ""; api.prova(s.tipo) } }
                Btn { text: s.fatto; size: 13; activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: text; onClicked: { win.esito = ""; api.fatto(s.tipo) } }
            }
        }
    }

    Foglio {
        anchors.fill: parent
        Altezza { id: misura; massima: 880; minima: 320; serve: colonna.implicitHeight
                  vistaScelta: [win.fonti, win.c.acqua.attivo, win.c.pausa.attivo].join() }
        Flickable {
            id: scorri
            // sugli schermi bassi le fonti finirebbero sotto: si scorre fin lì
            onContentHeightChanged: if (win.fonti) contentY = Math.max(0, contentHeight - height)
            onHeightChanged: contentY = win.fonti ? Math.max(0, contentHeight - height) : Math.min(contentY, Math.max(0, contentHeight - height))
            anchors.fill: parent; clip: contentHeight > height; interactive: contentHeight > height
            contentHeight: colonna.height; boundsBehavior: Flickable.StopAtBounds
            ColumnLayout {
                id: colonna
                width: parent.width; height: Math.max(implicitHeight, scorri.height); spacing: 16
                Testata {
                    icona: "mochaglass-benessere"; titolo: Lingua.t("Acqua e pause")
                    sotto: win.accesi === 0 ? Lingua.t("Spenti. Accendi quello che ti serve.") : win.accesi === 1 ? Lingua.t("Un promemoria acceso") : Lingua.t("Due promemoria accesi")
                    onChiudi: Qt.quit()
                }
                Protagonista {
                    readonly property string chi: win.c.acqua.attivo ? "acqua" : "pausa"
                    sopra: win.accesi === 0 ? "" : chi === "acqua" ? Lingua.t("Un bicchiere d'acqua") : Lingua.t("Una pausa in piedi")
                    titolo: win.accesi === 0 ? Lingua.t("Bevi e alzati ogni tanto") : win.attesa || !win.st[chi] ? Lingua.t("Parto…") : win.st[chi]
                    sotto: win.accesi === 0 ? Lingua.t("Due promemoria gentili, che aspettano se stai guardando un film o presentando.") : ""
                    Btn { visible: win.accesi > 0; inverso: true; primary: true; text: parent.parent.parent.chi === "acqua" ? Lingua.t("Ho bevuto") : Lingua.t("L'ho fatta"); onClicked: { win.esito = ""; api.fatto(parent.parent.parent.chi) } }
                }
                Scheda {
                    tipo: "acqua"; icona: "mochaglass-acqua-symbolic"; titolo: Lingua.t("Un bicchiere d'acqua")
                    spiega: (win.c.acqua.dalle === win.c.acqua.alle ? Lingua.t("Un avviso ogni %1 minuti", win.c.acqua.ogni) : Lingua.t("Un avviso ogni %1 minuti, dalle %2 alle %3", win.c.acqua.ogni, win.c.acqua.dalle, win.c.acqua.alle))
                    conto: win.st.bicchieri || 0; contoNome: conto === 1 ? Lingua.t("bicchiere oggi") : Lingua.t("bicchieri oggi"); fatto: Lingua.t("Ho bevuto")
                    Passi { Layout.fillWidth: true; tipo: "acqua"; chiave: "ogni"; nome: Lingua.t("Ogni"); passo: 15; minimo: 15; massimo: 240 }
                    Passi { Layout.fillWidth: true; tipo: "acqua"; chiave: "rimanda"; nome: Lingua.t("Rimanda di") }
                    Passi { Layout.fillWidth: true; tipo: "acqua"; chiave: "dalle"; nome: Lingua.t("Dalle"); ore: true; passo: 1; minimo: 0; massimo: 23 }
                    Passi { Layout.fillWidth: true; tipo: "acqua"; chiave: "alle"; nome: Lingua.t("Alle"); ore: true; passo: 1; minimo: 0; massimo: 23 }
                }
                Scheda {
                    tipo: "pausa"; icona: "mochaglass-pausa-symbolic"; titolo: Lingua.t("Una pausa in piedi")
                    spiega: Lingua.t("Un invito ad alzarti dopo %1 minuti davvero al PC", win.c.pausa.ogni)
                    conto: win.st.pause || 0; contoNome: conto === 1 ? Lingua.t("pausa oggi") : Lingua.t("pause oggi"); fatto: Lingua.t("L'ho fatta")
                    Passi { Layout.fillWidth: true; tipo: "pausa"; chiave: "ogni"; nome: Lingua.t("Ogni"); passo: 15; minimo: 15; massimo: 240 }
                    Passi { Layout.fillWidth: true; tipo: "pausa"; chiave: "rimanda"; nome: Lingua.t("Rimanda di") }
                    Passi { Layout.fillWidth: true; tipo: "pausa"; chiave: "dalle"; nome: Lingua.t("Dalle"); ore: true; passo: 1; minimo: 0; massimo: 23 }
                    Passi { Layout.fillWidth: true; tipo: "pausa"; chiave: "alle"; nome: Lingua.t("Alle"); ore: true; passo: 1; minimo: 0; massimo: 23 }
                    Passi { Layout.fillWidth: true; tipo: "pausa"; chiave: "durata"; nome: Lingua.t("Dura almeno"); passo: 1; minimo: 3; massimo: 30 }
                }
                Txt { Layout.fillWidth: true; visible: win.accesi > 0 && !win.fonti; size: 13; alpha: 0.6; wrapMode: Text.WordWrap; maximumLineCount: 3
                      text: Lingua.t("Con film, giochi, schermo intero, presentazioni e «Non disturbare» aspetto. Se «Dalle» e «Alle» coincidono, vale sempre. I conteggi restano su questo PC.") }
                Txt { Layout.fillWidth: true; visible: win.fonti; size: 13; alpha: 0.75; wrapMode: Text.WordWrap; elide: Text.ElideNone
                      textFormat: Text.StyledText; linkColor: Theme.accent; onLinkActivated: l => Qt.openUrlExternally(l)
                      text: Lingua.t("<b>Acqua.</b> Il <a href='https://www.nhs.uk/live-well/eat-well/food-guidelines-and-food-labels/water-drinks-nutrition/'>servizio sanitario inglese</a> consiglia 6-8 bicchieri di liquidi al giorno, tè e caffè compresi. L'intervallo l'ho ricavato io: 12 ore diviso 8 fa 90 minuti.<br><br><b>Pausa.</b> L'<a href='https://www.hse.gov.uk/msd/dse/work-routine.htm'>ente inglese per la sicurezza sul lavoro</a> dice che 5-10 minuti ogni ora sono meglio di 20 ogni due.<br><br>Sono indicazioni generali, non un consiglio medico: cambia i tempi come ti trovi meglio.") }
                Item { Layout.fillHeight: true }
                RowLayout {
                    Layout.fillWidth: true; Layout.preferredHeight: 40; spacing: 8
                    Interruttore { visible: win.accesi > 0; on: win.c.suono; nome: Lingua.t("Suono"); onToggled: v => win.metti("", "suono", v) }
                    Txt { visible: win.accesi > 0 && win.esito === ""; text: Lingua.t("Suono"); size: 14; alpha: 0.75 }
                    Txt { Layout.fillWidth: true; text: win.esito; size: 13; color: Theme.peach; wrapMode: Text.WordWrap; maximumLineCount: 2 }
                    Btn { text: win.fonti ? Lingua.t("Nascondi le fonti") : Lingua.t("Perché questi tempi"); size: 13; activeFocusOnTab: true
                          Accessible.role: Accessible.Button; Accessible.name: text; onClicked: win.fonti = !win.fonti }
                }
            }
        }
    }
}
