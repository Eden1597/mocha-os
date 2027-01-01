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
