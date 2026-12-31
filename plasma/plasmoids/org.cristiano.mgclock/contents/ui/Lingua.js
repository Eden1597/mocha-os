.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\" e \":\" and \",\"Anello\":\"Ring\",\"Capsule\":\"Capsules\",\"Classico\":\"Classic\",\"Numeri\":\"Numbers\",\"Parole\":\"Words\",\"Personalizza…\":\"Customize…\",\"Petalo\":\"Petal\",\"Punti\":\"Dots\",\"Quadrato\":\"Square\",\"Riga\":\"Line\",\"Schede\":\"Cards\",\"Torre\":\"Tower\",\"Vetro\":\"Glass\",\"dddd d MMMM\":\"dddd, MMMM d\"}",
    es: "{\" e \":\" y \",\"Anello\":\"Anillo\",\"Capsule\":\"Cápsulas\",\"Classico\":\"Clásico\",\"Numeri\":\"Números\",\"Parole\":\"Palabras\",\"Personalizza…\":\"Personalizar…\",\"Petalo\":\"Pétalo\",\"Punti\":\"Puntos\",\"Quadrato\":\"Cuadrado\",\"Riga\":\"Línea\",\"Schede\":\"Tarjetas\",\"Vetro\":\"Vidrio\",\"dddd d MMMM\":\"dddd d 'de' MMMM\"}",
    de: "{\" e \":\" und \",\"Anello\":\"Ring\",\"Capsule\":\"Kapseln\",\"Classico\":\"Klassisch\",\"Numeri\":\"Zahlen\",\"Parole\":\"Wörter\",\"Personalizza…\":\"Anpassen…\",\"Petalo\":\"Blütenblatt\",\"Punti\":\"Punkte\",\"Quadrato\":\"Quadrat\",\"Riga\":\"Zeile\",\"Schede\":\"Karten\",\"Torre\":\"Turm\",\"Vetro\":\"Glas\",\"dddd d MMMM\":\"dddd, d. MMMM\"}",
    fr: "{\" e \":\" et \",\"Anello\":\"Anneau\",\"Capsule\":\"Capsules\",\"Classico\":\"Classique\",\"Numeri\":\"Nombres\",\"Parole\":\"Mots\",\"Personalizza…\":\"Personnaliser…\",\"Petalo\":\"Pétale\",\"Punti\":\"Points\",\"Quadrato\":\"Carré\",\"Riga\":\"Ligne\",\"Schede\":\"Cartes\",\"Torre\":\"Tour\",\"Vetro\":\"Verre\"}",
    pt_BR: "{\"Anello\":\"Anel\",\"Capsule\":\"Cápsulas\",\"Classico\":\"Clássico\",\"Numeri\":\"Números\",\"Parole\":\"Palavras\",\"Personalizza…\":\"Personalizar…\",\"Petalo\":\"Pétala\",\"Punti\":\"Pontos\",\"Quadrato\":\"Quadrado\",\"Riga\":\"Linha\",\"Schede\":\"Placas\",\"Vetro\":\"Vidro\",\"dddd d MMMM\":\"dddd, d 'de' MMMM\"}"
}
var _sistema = Qt.locale()
var _scelta = _scegli()
var lingua = _scelta[0]
// la lingua per date e numeri: quella del sistema se coincide, così restano i formati del Paese
var regione = _scelta[1]
var testi = lingua === "it" ? {} : JSON.parse(cataloghi[lingua])

function _scegli() {
    const viste = _sistema.uiLanguages || []
    for (let i = 0; i < viste.length; i++) {
        const base = String(viste[i]).split(/[-_]/)[0]
        const l = base === "pt" ? "pt_BR" : base
        if (nomi[l]) return [l, _sistema.name.split("_")[0] === base ? _sistema.name : nomi[l]]
    }
    return ["en", "en_US"]
}

// un numero scritto col punto, con o senza unità («1.5 MB»), come si scrive in quella lingua
function misura(s) {
    s = String(s).replace(/(\d)\.(?=\d)/g, "$1" + Qt.locale(regione).decimalPoint)
    return lingua === "fr" ? s.replace(/\b([kKMGT]?)B\b/g, "$1o") : s
}

// la frase nella lingua dell'utente; %1, %2… sono i valori
function t(frase) {
    const s = testi[frase] || frase
    if (arguments.length < 2) return s
    const v = arguments
    return s.replace(/%(\d+)/g, function (tutto, n) { return n > 0 && n < v.length ? v[n] : tutto })
}
