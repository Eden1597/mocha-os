.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Combinazioni usate due volte: vince una sola azione\":\"Combinations used twice: only one action wins\",\"Mocha OS: scorciatoie\":\"Mocha OS: shortcuts\",\"Premi un tasto qualsiasi per chiudere\":\"Press any key to close\",\"Scorciatoie\":\"Shortcuts\",\"Scorciatoie da tastiera\":\"Keyboard shortcuts\"}",
    es: "{\"Combinazioni usate due volte: vince una sola azione\":\"Combinaciones usadas dos veces: solo gana una acción\",\"Mocha OS: scorciatoie\":\"Mocha OS: atajos\",\"Premi un tasto qualsiasi per chiudere\":\"Pulsa cualquier tecla para cerrar\",\"Scorciatoie\":\"Atajos\",\"Scorciatoie da tastiera\":\"Atajos de teclado\"}",
    de: "{\"Combinazioni usate due volte: vince una sola azione\":\"Doppelt belegte Kombinationen: Nur eine Aktion gewinnt\",\"Mocha OS: scorciatoie\":\"Mocha OS: Tastenkürzel\",\"Premi un tasto qualsiasi per chiudere\":\"Zum Schließen eine beliebige Taste drücken\",\"Scorciatoie\":\"Tastenkürzel\",\"Scorciatoie da tastiera\":\"Tastenkürzel\"}",
    fr: "{\"Combinazioni usate due volte: vince una sola azione\":\"Combinaisons utilisées deux fois : une seule action l’emporte\",\"Mocha OS: scorciatoie\":\"Mocha OS : raccourcis\",\"Premi un tasto qualsiasi per chiudere\":\"Appuyez sur une touche pour fermer\",\"Scorciatoie\":\"Raccourcis\",\"Scorciatoie da tastiera\":\"Raccourcis clavier\"}",
    pt_BR: "{\"Combinazioni usate due volte: vince una sola azione\":\"Combinações usadas duas vezes: só uma ação vence\",\"Mocha OS: scorciatoie\":\"Mocha OS: atalhos\",\"Premi un tasto qualsiasi per chiudere\":\"Pressione qualquer tecla para fechar\",\"Scorciatoie\":\"Atalhos\",\"Scorciatoie da tastiera\":\"Atalhos de teclado\"}"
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
