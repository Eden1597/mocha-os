.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Accesso non riuscito. Riprova.\":\"Sign-in failed. Try again.\",\"Password sbagliata\":\"Wrong password\",\"d MMM\":\"MMM d\",\"d MMMM\":\"MMMM d\",\"ddd d MMM\":\"ddd, MMM d\",\"dddd d MMMM\":\"dddd, MMMM d\",\"dddd d MMMM yyyy\":\"dddd, MMMM d, yyyy\"}",
    es: "{\"Accesso non riuscito. Riprova.\":\"No se ha podido iniciar sesión. Inténtalo otra vez.\",\"Password sbagliata\":\"Contraseña incorrecta\",\"d MMMM\":\"d 'de' MMMM\",\"dddd d MMMM\":\"dddd d 'de' MMMM\",\"dddd d MMMM yyyy\":\"dddd d 'de' MMMM 'de' yyyy\"}",
    de: "{\"Accesso non riuscito. Riprova.\":\"Anmeldung fehlgeschlagen. Versuche es erneut.\",\"Password sbagliata\":\"Falsches Passwort\",\"d MMM\":\"d. MMM\",\"d MMMM\":\"d. MMMM\",\"ddd d\":\"ddd d.\",\"ddd d MMM\":\"ddd, d. MMM\",\"dddd d MMMM\":\"dddd, d. MMMM\",\"dddd d MMMM yyyy\":\"dddd, d. MMMM yyyy\"}",
    fr: "{\"Accesso non riuscito. Riprova.\":\"Échec de la connexion. Réessayez.\",\"Password sbagliata\":\"Mot de passe incorrect\"}",
    pt_BR: "{\"Accesso non riuscito. Riprova.\":\"Não foi possível entrar. Tente de novo.\",\"Password sbagliata\":\"Senha incorreta\",\"d MMMM\":\"d 'de' MMMM\",\"ddd d MMM\":\"ddd, d MMM\",\"dddd d MMMM\":\"dddd, d 'de' MMMM\",\"dddd d MMMM yyyy\":\"dddd, d 'de' MMMM 'de' yyyy\"}"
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

// la frase nella lingua dell'utente; %1, %2… sono i valori
function t(frase) {
    const s = testi[frase] || frase
    if (arguments.length < 2) return s
    const v = arguments
    return s.replace(/%(\d+)/g, function (tutto, n) { return n > 0 && n < v.length ? v[n] : tutto })
}
