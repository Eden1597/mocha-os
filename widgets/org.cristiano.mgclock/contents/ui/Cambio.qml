import QtQuick

// Un testo che, quando cambia, muove solo i caratteri cambiati: i vecchi salgono e svaniscono, i nuovi arrivano da sotto.
// Da fermo è un Text solo. Durante il cambio ce ne sono tre con lo stesso testo e gli altri caratteri trasparenti:
// così ogni cifra resta esattamente al suo posto, spaziatura compresa.
Item {
    id: c
    property string testo: ""
    property color colore: "white"
    property color colore2: colore
    property int da2: -1                // i caratteri da2…a2 (escluso) usano colore2
    property int a2: -1
    property bool intero: false         // cambia tutta la riga insieme (parole)
    property int fermi: 0               // gli ultimi caratteri cambiano senza animazione (secondi)
    property real ritmo: 1              // 0 = nessuna animazione
    property real passo: font.pixelSize * 0.28
    property int horizontalAlignment: Text.AlignLeft
    property real lineHeight: 1
    property font font
    implicitWidth: fermo.implicitWidth
    implicitHeight: fermo.implicitHeight

    property string _prec: ""           // il testo mostrato
    property string _vecchio: ""
    property var _mossi: []
    property bool _tutto: false
    property bool _attivo: false

    // ore e minuti arrivano uno dopo l'altro: si aspetta la fine del giro, così il cambio è uno solo
    onTestoChanged: if (_prec === "") cambia(); else Qt.callLater(cambia)
    function cambia() {
        const v = _prec, n = testo
        _prec = n
        if (v === "" || v === n || ritmo <= 0 || !visible) { giro.stop(); _attivo = false; return }
        const tutto = intero || v.length !== n.length
        const m = []
        let qualcuno = false
        for (let i = 0; i < n.length; i++) {
            const s = tutto || (v[i] !== n[i] && i < n.length - fermi)
            m.push(s)
            qualcuno = qualcuno || s
        }
        if (!qualcuno) return           // solo i secondi: un cambio in corso prosegue
        _vecchio = v; _mossi = m; _tutto = tutto; _attivo = true
        giro.restart()
    }

    function esc(x) { return x === "\n" ? "<br>" : x === "&" ? "&amp;" : x === "<" ? "&lt;" : x }
    function scrivi(t, mossi) {         // mossi: null = tutto; true = solo i cambiati; false = solo gli altri
        let r = "", prima = ""
        for (let i = 0; i < t.length; i++) {
            const si = mossi === null || (c._tutto || !!c._mossi[i]) === mossi
            const col = !si ? "#00000000" : (i >= da2 && i < a2 ? colore2 : colore).toString()
            if (col !== prima) { r += (prima ? "</font>" : "") + "<font color='" + col + "'>"; prima = col }
            r += esc(t[i])
        }
        return r + (prima ? "</font>" : "")
    }

    component Strato: Text {
        width: c.width
        horizontalAlignment: c.horizontalAlignment
        textFormat: Text.StyledText
        color: c.colore
        lineHeight: c.lineHeight
        font: c.font
    }
    Strato { id: fermo; text: c.scrivi(c._prec, c._attivo ? false : null) }
    Strato { id: esce; visible: c._attivo; text: c._attivo ? c.scrivi(c._vecchio, true) : "" }
    Strato { id: entra; visible: c._attivo; text: c._attivo ? c.scrivi(c._prec, true) : "" }

    ParallelAnimation {
        id: giro
        NumberAnimation { target: esce; property: "y"; from: 0; to: -c.passo; duration: 180 * c.ritmo; easing.type: Easing.OutCubic }
        NumberAnimation { target: esce; property: "opacity"; from: 1; to: 0; duration: 180 * c.ritmo; easing.type: Easing.OutCubic }
        NumberAnimation { target: entra; property: "y"; from: c.passo; to: 0; duration: 240 * c.ritmo; easing.type: Easing.OutCubic }
        NumberAnimation { target: entra; property: "opacity"; from: 0; to: 1; duration: 240 * c.ritmo; easing.type: Easing.OutCubic }
        onFinished: c._attivo = false
    }
}
