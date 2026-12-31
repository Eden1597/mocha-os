.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Metti qualche foto in Immagini: compariranno qui.\":\"Put some photos in Pictures: they'll show up here.\",\"Personalizza…\":\"Customize…\",\"Ricordi di questo giorno\":\"Memories of this day\",\"d MMMM yyyy\":\"MMMM d, yyyy\"}",
    es: "{\"Metti qualche foto in Immagini: compariranno qui.\":\"Pon algunas fotos en Imágenes: aparecerán aquí.\",\"Personalizza…\":\"Personalizar…\",\"Ricordi di questo giorno\":\"Recuerdos de este día\",\"d MMMM yyyy\":\"d 'de' MMMM 'de' yyyy\"}",
    de: "{\"Metti qualche foto in Immagini: compariranno qui.\":\"Leg ein paar Fotos in „Bilder“: Sie erscheinen hier.\",\"Personalizza…\":\"Anpassen…\",\"Ricordi di questo giorno\":\"Erinnerungen an diesen Tag\",\"d MMMM yyyy\":\"d. MMMM yyyy\"}",
    fr: "{\"Metti qualche foto in Immagini: compariranno qui.\":\"Mettez des photos dans Images : elles apparaîtront ici.\",\"Personalizza…\":\"Personnaliser…\",\"Ricordi di questo giorno\":\"Souvenirs de ce jour\"}",
    pt_BR: "{\"Metti qualche foto in Immagini: compariranno qui.\":\"Coloque algumas fotos em Imagens: elas vão aparecer aqui.\",\"Personalizza…\":\"Personalizar…\",\"Ricordi di questo giorno\":\"Lembranças deste dia\",\"d MMMM yyyy\":\"d 'de' MMMM 'de' yyyy\"}"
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
