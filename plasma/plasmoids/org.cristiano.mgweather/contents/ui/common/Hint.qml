import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support

// Suggerimento intelligente del widget: una capsula di vetro che sale dal fondo della scheda quando c'e'
// qualcosa di utile da dire (code/consigli.py), con un'azione a un clic. Resta 20 secondi, poi si ritira;
// torna solo se il suggerimento cambia (o dopo mezz'ora, se vale ancora). Si spegne in Mocha Studio.
// Uso, dentro una Card:  Hint { card: card; chiave: "system" }
// Un widget puo' anche dare il suo suggerimento da se': Hint { manuale: ({ testo: "…", icona: "…" }) }
Item {
    id: h
    property Item card
    property string chiave: ""
    property var manuale: null                 // suggerimento calcolato dal widget (es. calendario)
    property int intervallo: 120               // secondi tra un controllo e l'altro
    signal azione(string tipo, string arg)
    property var gestisci: null                // function(tipo, arg) -> true se l'azione l'ha fatta il widget
    readonly property real s: card ? card.scale : 1
    readonly property var opt: card && card.opt ? card.opt : ({})
    readonly property bool acceso: opt.consigli !== false
    property var dato: ({})
    readonly property var attuale: manuale && manuale.testo ? manuale : dato
    property bool aperto: false
    property var visti: ({})                   // testo -> quando e' stato mostrato

    anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
    anchors.margins: 10 * s
    height: pill.height
    z: 50
    visible: pill.opacity > 0

    readonly property string script: Qt.resolvedUrl("../../code/consigli.py").toString().replace("file://", "")
    P5Support.DataSource {
        id: ds; engine: "executable"
        onNewData: (src, d) => {
            disconnectSource(src)
            if (src.indexOf(" fai ") >= 0) return
            try { h.dato = JSON.parse(d.stdout || "{}") } catch (e) { h.dato = {} }
        }
    }
    function q(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'" }
    function controlla() {
        if (!acceso || chiave === "") { dato = {}; return }
        ds.connectSource("python3 " + q(script) + " " + chiave + " " + q(JSON.stringify(opt)) + " #lettura")      // nome fisso: Plasma non dimentica i nomi già usati
    }
    Timer { interval: h.intervallo * 1000; running: h.acceso && h.chiave !== ""; repeat: true; onTriggered: h.controlla() }
    Timer { interval: 4000 + Math.random() * 4000; running: true; onTriggered: { h.avviato = true; h.controlla() } }
    property bool avviato: false
    readonly property string lingua: Qt.uiLanguage         // cambiata: il suggerimento si riscrive subito
    onLinguaChanged: if (avviato) controlla()
    onOptChanged: controlla()

    onAttualeChanged: {
        // stesso suggerimento (anche se il testo cambia, es. «tra 12 min» -> «tra 11 min»): non si ripresenta
        const t = attuale && attuale.testo ? (attuale.id || attuale.testo) : ""
        if (!t || !acceso) { aperto = false; return }
        const quando = visti[t] || 0
        if (Date.now() - quando < 30 * 60 * 1000) return
        const v = Object.assign({}, visti); v[t] = Date.now(); visti = v
        aperto = true
        ritiro.restart()
    }
    Timer { id: ritiro; interval: 20000; onTriggered: h.aperto = false }

    function esegui() {
        const a = attuale.azione
        if (!a) return
        aperto = false
        h.azione(a.tipo, a.arg || "")
        if (gestisci && gestisci(a.tipo, a.arg || "")) return
        ds.connectSource("python3 " + q(script) + " fai " + q(a.tipo) + " " + q(a.arg || "") + " #" + Date.now())
        rilegge.restart()
    }
    Timer { id: rilegge; interval: 2500; onTriggered: h.controlla() }

    Rectangle {
        id: pill
        width: parent.width
        height: Math.max(38 * h.s, riga.implicitHeight + 14 * h.s)
        radius: Math.min(height / 2, 19 * h.s)
        color: Qt.rgba(0.05, 0.05, 0.08, 0.86)
        border.width: 1; border.color: Qt.alpha(Kirigami.Theme.highlightColor, 0.45)
        opacity: h.aperto ? 1 : 0
        transform: Translate { y: h.aperto ? 0 : 14 * h.s; Behavior on y { NumberAnimation { duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } } }
        Behavior on opacity { NumberAnimation { duration: 240 * Kirigami.Units.longDuration / 250 } }

        Row {
            id: riga
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left; anchors.leftMargin: 12 * h.s
            anchors.right: parent.right; anchors.rightMargin: 6 * h.s
            spacing: 8 * h.s
            Kirigami.Icon {
                anchors.verticalCenter: parent.verticalCenter
                width: 18 * h.s; height: width
                // sempre la versione a contorno (si colora con l'accento)
                source: { const i = h.attuale.icona || "dialog-information"; return i.endsWith("-symbolic") ? i : i + "-symbolic" }
                color: Kirigami.Theme.highlightColor; isMask: true
            }
            Txt {
                anchors.verticalCenter: parent.verticalCenter
                width: riga.width - 18 * h.s - btn.width - chiudi.width - 3 * riga.spacing
                text: h.attuale.testo || ""; size: 12 * h.s; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
            }
            Rectangle {
                id: btn
                visible: !!h.attuale.azione
                anchors.verticalCenter: parent.verticalCenter
                width: visible ? bt.implicitWidth + 20 * h.s : 0; height: 26 * h.s; radius: height / 2
                color: ba.containsMouse ? Qt.lighter(Kirigami.Theme.highlightColor, 1.15) : Kirigami.Theme.highlightColor
                Txt { id: bt; anchors.centerIn: parent; text: h.attuale.azione ? h.attuale.azione.etichetta : ""; size: 12 * h.s
                      color: "#11111b"; font.weight: Font.DemiBold }
                MouseArea { id: ba; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: h.esegui() }
            }
            Item {
                id: chiudi
                anchors.verticalCenter: parent.verticalCenter
                width: 22 * h.s; height: width
                Txt { anchors.centerIn: parent; text: "✕"; size: 12 * h.s; alpha: ca.containsMouse ? 0.9 : 0.5 }
                MouseArea { id: ca; anchors.fill: parent; hoverEnabled: true; onClicked: {
                                 h.aperto = false
                                 // una nota rifiutata non viene piu' proposta
                                 const a = h.attuale.azione
                                 if (a && a.tipo === "nota-promemoria")
                                     ds.connectSource("python3 " + h.q(h.script) + " fai salta-nota " + h.q(a.arg) + " #" + Date.now())
                             } }
            }
        }
    }
}
