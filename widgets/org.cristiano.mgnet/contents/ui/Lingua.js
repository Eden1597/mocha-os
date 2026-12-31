.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Non connesso\":\"Not connected\",\"Personalizza…\":\"Customize…\",\"Questo PC in casa: %1\":\"This PC at home: %1\",\"Rete\":\"Network\",\"cavo\":\"cable\"}",
    es: "{\"Download\":\"Descarga\",\"Non connesso\":\"Sin conexión\",\"Personalizza…\":\"Personalizar…\",\"Questo PC in casa: %1\":\"Este PC en casa: %1\",\"Rete\":\"Red\",\"Upload\":\"Subida\",\"cavo\":\"cable\"}",
    de: "{\"Non connesso\":\"Nicht verbunden\",\"Personalizza…\":\"Anpassen…\",\"Questo PC in casa: %1\":\"Dieser PC zu Hause: %1\",\"Rete\":\"Netzwerk\",\"cavo\":\"Kabel\"}",
    fr: "{\"Download\":\"Réception\",\"Non connesso\":\"Non connecté\",\"Personalizza…\":\"Personnaliser…\",\"Questo PC in casa: %1\":\"Ce PC à la maison : %1\",\"Rete\":\"Réseau\",\"Upload\":\"Envoi\",\"cavo\":\"câble\"}",
    pt_BR: "{\"Non connesso\":\"Não conectado\",\"Personalizza…\":\"Personalizar…\",\"Questo PC in casa: %1\":\"Este PC em casa: %1\",\"Rete\":\"Rede\",\"cavo\":\"cabo\"}"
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
