.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Finestre di nuovo al loro posto\":\"Windows back in place\",\"Non più fissata: \":\"No longer pinned: \",\"Sempre in primo piano: \":\"Always on top: \",\"Solo questa finestra · scuoti di nuovo per riavere le altre\":\"Only this window · shake again to bring the others back\"}",
    es: "{\"Finestre di nuovo al loro posto\":\"Ventanas de vuelta en su sitio\",\"Non più fissata: \":\"Ya no está fijada: \",\"Sempre in primo piano: \":\"Siempre encima: \",\"Solo questa finestra · scuoti di nuovo per riavere le altre\":\"Solo esta ventana · agítala otra vez para recuperar las demás\"}",
    de: "{\"Finestre di nuovo al loro posto\":\"Fenster sind wieder da\",\"Non più fissata: \":\"Nicht mehr angeheftet: \",\"Sempre in primo piano: \":\"Immer im Vordergrund: \",\"Solo questa finestra · scuoti di nuovo per riavere le altre\":\"Nur dieses Fenster · nochmal schütteln holt die anderen zurück\"}",
    fr: "{\"Finestre di nuovo al loro posto\":\"Fenêtres remises en place\",\"Non più fissata: \":\"N’est plus épinglée : \",\"Sempre in primo piano: \":\"Toujours au premier plan : \",\"Solo questa finestra · scuoti di nuovo per riavere le altre\":\"Seulement cette fenêtre · secouez encore pour retrouver les autres\"}",
    pt_BR: "{\"Finestre di nuovo al loro posto\":\"Janelas de volta ao lugar\",\"Non più fissata: \":\"Não está mais fixada: \",\"Sempre in primo piano: \":\"Sempre no topo: \",\"Solo questa finestra · scuoti di nuovo per riavere le altre\":\"Só esta janela · sacuda de novo para trazer as outras\"}"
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
