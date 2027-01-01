.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Giochi\":\"Games\",\"Nessun gioco Steam ancora: apri Steam e installane uno.\":\"No Steam games yet: open Steam and install one.\",\"Personalizza…\":\"Customize…\",\"giocato %1 giorni fa\":\"played %1 days ago\",\"giocato a %1\":\"played in %1\",\"giocato ieri\":\"played yesterday\",\"giocato oggi\":\"played today\",\"mai giocato\":\"never played\",\"▶  Gioca\":\"▶  Play\"}",
    es: "{\"Giochi\":\"Juegos\",\"Nessun gioco Steam ancora: apri Steam e installane uno.\":\"Todavía no hay juegos de Steam: abre Steam e instala uno.\",\"Personalizza…\":\"Personalizar…\",\"giocato %1 giorni fa\":\"jugado hace %1 días\",\"giocato a %1\":\"jugado en %1\",\"giocato ieri\":\"jugado ayer\",\"giocato oggi\":\"jugado hoy\",\"mai giocato\":\"nunca jugado\",\"▶  Gioca\":\"▶  Jugar\"}",
    de: "{\"Giochi\":\"Spiele\",\"Nessun gioco Steam ancora: apri Steam e installane uno.\":\"Noch keine Steam-Spiele: Öffne Steam und installiere eines.\",\"Personalizza…\":\"Anpassen…\",\"giocato %1 giorni fa\":\"vor %1 Tagen gespielt\",\"giocato a %1\":\"gespielt im %1\",\"giocato ieri\":\"gestern gespielt\",\"giocato oggi\":\"heute gespielt\",\"mai giocato\":\"nie gespielt\",\"▶  Gioca\":\"▶  Spielen\"}",
    fr: "{\"Giochi\":\"Jeux\",\"Nessun gioco Steam ancora: apri Steam e installane uno.\":\"Pas encore de jeux Steam : ouvrez Steam et installez-en un.\",\"Personalizza…\":\"Personnaliser…\",\"giocato %1 giorni fa\":\"joué il y a %1 jours\",\"giocato a %1\":\"joué en %1\",\"giocato ieri\":\"joué hier\",\"giocato oggi\":\"joué aujourd’hui\",\"mai giocato\":\"jamais joué\",\"▶  Gioca\":\"▶  Jouer\"}",
    pt_BR: "{\"Giochi\":\"Jogos\",\"Nessun gioco Steam ancora: apri Steam e installane uno.\":\"Ainda sem jogos do Steam: abra o Steam e instale um.\",\"Personalizza…\":\"Personalizar…\",\"giocato %1 giorni fa\":\"jogado há %1 dias\",\"giocato a %1\":\"jogado em %1\",\"giocato ieri\":\"jogado ontem\",\"giocato oggi\":\"jogado hoje\",\"mai giocato\":\"nunca jogado\",\"▶  Gioca\":\"▶  Jogar\"}"
}
var _scelta = null, _viva = null, _testi = {}

// [lingua, paese per date e numeri]: il paese è quello del sistema se coincide, così restano i suoi formati
function _scegli(viva) {
    const s = Qt.locale()
    const viste = viva ? [viva] : s.uiLanguages || []
    for (let i = 0; i < viste.length; i++) {
        const base = String(viste[i]).split(/[-_]/)[0]
        const l = base === "pt" ? "pt_BR" : base
        if (nomi[l]) return [l, viva || (s.name.split("_")[0] === base ? s.name : nomi[l])]
    }
    return ["en", "en_US"]
}

// Si rilegge a ogni testo: quando la lingua cambia, cambia Qt.uiLanguage e i testi aperti si riscrivono da soli.
// Mocha OS ci scrive «de_DE»; senza un cambio c'è il valore di Qt («de-DE») e vale la lingua del sistema.
function _guarda() {
    const q = String(Qt.uiLanguage || "")
    if (q === _viva) return
    _viva = q
    _scelta = _scegli(/^[a-z]{2,3}_[A-Z]{2}$/.test(q) ? q : "")
    _testi = _scelta[0] === "it" ? {} : JSON.parse(cataloghi[_scelta[0]])
}

// Per la scrivania: la lingua scelta dopo l'accesso sta nel file che scrive lingua.annota() («de de_DE.UTF-8 it_IT.UTF-8»).
function segui(cartella) {
    try {
        const x = new XMLHttpRequest()
        x.open("GET", cartella + "/mocha-lingua/scelta", false); x.send()
        const a = (x.responseText || "").trim().split(/\s+/).map(c => c.split(/[.@]/)[0])
        if (a.length !== 3 || a.indexOf(Qt.locale().name) < 1 || !/^[a-z]{2,3}_[A-Z]{2}$/.test(a[1])) return
        if (Qt.uiLanguage !== a[1]) Qt.uiLanguage = a[1]
    } catch (e) { }
}

function lingua() { _guarda(); return _scelta[0] }
function regione() { _guarda(); return _scelta[1] }

// un numero scritto col punto, con o senza unità («1.5 MB»), come si scrive in quella lingua
function misura(s) {
    s = String(s).replace(/(\d)\.(?=\d)/g, "$1" + Qt.locale(regione()).decimalPoint)
    return lingua() === "fr" ? s.replace(/\b([kKMGT]?)B\b/g, "$1o") : s
}

// la frase nella lingua dell'utente; %1, %2… sono i valori
function t(frase) {
    _guarda()
    const s = _testi[frase] || frase
    if (arguments.length < 2) return s
    const v = arguments
    return s.replace(/%(\d+)/g, function (tutto, n) { return n > 0 && n < v.length ? v[n] : tutto })
}
