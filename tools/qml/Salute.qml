import QtQuick
import QtQuick.Layouts
import Mocha

// «Salute»: una frase su come sta il PC, il rimedio, e sotto i riquadri che aprono Pulizia, Perché è lento?, Custodia, Driver e Ripristina.
Window {
    id: win
    width: 820; height: misura.alta
    visible: true
    color: "transparent"
    title: "Salute"
    flags: Qt.Window | Qt.FramelessWindowHint
    property var v: ({})
    property var g: ({ titolo: "Controllo il PC…", sotto: "Ci vuole qualche secondo.", passi: [], auto: 0, primo: null, bene: false })
    property string ora: ""                // quando ha finito di controllare
    property bool lavoro: false
    property bool passi: false
    property string avviso: ""
    property bool bene: true
    readonly property bool pronto: ora !== ""
    readonly property var cambi: api.cambiato()
    // gli altri controlli: una riga sola se vanno bene, una riga per ognuno che no
    readonly property var altri: ["disk", "services", "mocha", "firewall", "scrub"].map(k => v[k]).filter(x => !!x)
    readonly property var guasti: altri.filter(x => x.stato === "bad" || x.stato === "warn")
    function apri(cosa) { if (!cosa) return; api.apri(cosa); if (cosa !== "store") Qt.quit() }
    function ricontrolla() { ora = ""; avviso = ""; passi = false; api.carica() }
    Component.onCompleted: api.carica()
    Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
    Timer { id: pulito; interval: 5000; onTriggered: win.avviso = "" }
    Connections { target: api
        function onVoci(v, g) { win.v = v; win.g = g; if (g.titolo !== "Controllo il PC…" && !win.pronto) win.ora = new Date().toLocaleTimeString(Qt.locale("it_IT"), "HH:mm") }
        function onFatto(frase, ok) { win.lavoro = false; win.passi = false; win.avviso = frase; win.bene = ok; if (ok) pulito.restart() }
    }

    component Riquadro: Rectangle {
        id: rq
        property string chi
        property string nome
        readonly property var d: win.v[chi] || null
        readonly property bool caldo: !!d && (d.stato === "warn" || d.stato === "bad")
        function vai() { if (d) win.apri(d.apre) }
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 112; radius: 20
        color: caldo ? Theme.alpha(Theme.accent, rm.containsMouse ? 0.26 : 0.18) : rm.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.05)
        border.width: caldo || activeFocus ? 2 : 0; border.color: Theme.accent
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        activeFocusOnTab: true
        Accessible.role: Accessible.Button; Accessible.name: nome + (d ? ": " + d.valore + ", " + d.sotto : ""); Accessible.onPressAction: vai()
        Keys.onReturnPressed: vai(); Keys.onSpacePressed: vai()
        ColumnLayout { anchors.fill: parent; anchors.margins: 16; spacing: 2
            Txt { Layout.fillWidth: true; text: rq.nome; size: 13; alpha: 0.75 }
            Item { Layout.fillHeight: true }
            Txt { Layout.fillWidth: true; text: rq.d ? rq.d.valore : "…"; size: 20; display: true; font.weight: Font.Bold; alpha: rq.d ? 1 : 0.5 }
            Txt { Layout.fillWidth: true; text: rq.d ? rq.d.sotto : "controllo"; size: 13; alpha: 0.75; textFormat: Text.PlainText } }
        MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: rq.vai() }
    }
    component Riga: Rectangle {
        id: rg
        property string titolo; property string sotto: ""
        default property alias fine: coda.data
        Layout.fillWidth: true; implicitHeight: 56; radius: 16; color: Qt.rgba(1, 1, 1, 0.05)
        RowLayout { id: coda; anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 12; spacing: 12
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Txt { Layout.fillWidth: true; text: rg.titolo; size: 14; font.weight: Font.DemiBold; textFormat: Text.PlainText }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: rg.sotto; size: 12; alpha: 0.75; textFormat: Text.PlainText } } }
    }

    Glass {
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Altezza { id: misura; massima: 780; serve: colonna.implicitHeight; vistaScelta: "" + win.passi + win.lavoro }
        ColumnLayout {
            id: colonna
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: 16
            Testata {
                id: testa
                icona: "mochaglass-salute"; titolo: "Salute"
                sotto: win.lavoro ? "Sistemo…" : win.pronto ? "Controllato alle " + win.ora : "Controllo in corso"
                onChiudi: Qt.quit()
                Btn { text: "Ricontrolla"; enabled: win.pronto && !win.lavoro; opacity: enabled ? 1 : 0.5; onClicked: win.ricontrolla() }
            }
            Flickable {
                Layout.fillWidth: true; clip: true; boundsBehavior: Flickable.StopAtBounds
                Layout.preferredHeight: Math.min(corpo.implicitHeight, misura.tetto - 76 - testa.implicitHeight - 16)
                contentHeight: corpo.implicitHeight; interactive: contentHeight > height + 1
                ColumnLayout {
                    id: corpo
                    width: parent.width; spacing: 12
                    Protagonista {
                        titolo: win.lavoro ? "Sistemo…" : win.pronto ? win.g.titolo : "Controllo il PC…"
                        sotto: win.lavoro ? "Puoi continuare a usare il PC." : win.avviso !== "" ? win.avviso : win.pronto ? win.g.sotto : "Ci vuole qualche secondo."
                        Btn { visible: win.pronto && !win.lavoro && win.g.auto > 0; inverso: true; primary: true
                              text: win.g.auto === win.g.passi.length ? "Sistema tutto" : "Sistema quello che posso"; onClicked: { win.lavoro = true; win.avviso = ""; api.sistema() } }
                        Btn { visible: win.pronto && !win.lavoro && win.g.auto === 0 && !!win.g.primo; inverso: true; primary: true
                              text: win.g.primo ? "Apri " + (({ pulizia: "Pulizia", driver: "Driver", custodia: "Custodia", ripristina: "Ripristina", lento: "Perché è lento?" })[win.g.primo.apre] || "") : ""
                              onClicked: win.apri(win.g.primo.apre) }
                        Btn { visible: win.pronto && !win.lavoro && (win.g.passi.length > 1 || win.g.auto > 0); inverso: true
                              text: win.passi ? "Nascondi i passi" : "Vedi cosa farò"; onClicked: win.passi = !win.passi }
                    }
                    Repeater {
                        model: win.passi && !win.lavoro ? win.g.passi : []
                        Riga { required property var modelData
                            titolo: modelData.perche; sotto: modelData.testo
                            Txt { visible: modelData.auto; text: "Lo faccio io"; size: 13; color: Theme.green }
                            Txt { visible: !modelData.auto && !modelData.apre; text: "Tocca a te"; size: 13; alpha: 0.75 }
                            Btn { visible: !modelData.auto && !!modelData.apre; text: "Apri"; size: 13; onClicked: win.apri(modelData.apre) } }
                    }
                    GridLayout {
                        Layout.fillWidth: true; columns: 3; columnSpacing: 12; rowSpacing: 12; uniformCellWidths: true
                        Riquadro { chi: "spazio"; nome: "Spazio" }
                        Riquadro { chi: "velocita"; nome: "Velocità" }
                        Riquadro { chi: "copia"; nome: "Copia dei file" }
                        Riquadro { chi: "driver"; nome: "Driver" }
                        Riquadro { chi: "aggiornamenti"; nome: "Aggiornamenti" }
                        Riquadro { chi: "ripristino"; nome: "Ripristino" }
                    }
                    Repeater {
                        model: win.passi ? [] : win.guasti
                        Riga { required property var modelData; titolo: modelData.problema; sotto: modelData.sotto }
                    }
                    Riga {
                        visible: win.pronto && win.guasti.length === 0
                        titolo: "Disco, servizi e protezione a posto"
                        sotto: win.v.disk && win.v.disk.stato === "ok" ? win.v.disk.sotto : ""
                    }
                    Riga {
                        visible: win.cambi.righe.length > 0 && !win.passi
                        titolo: "Cosa è cambiato" + (win.cambi.quando ? " il " + win.cambi.quando : ""); sotto: win.cambi.righe.join(", ")
                        Btn { text: "Torna a prima…"; size: 13; onClicked: win.apri("ripristina") }
                    }
                }
            }
        }
    }
}
