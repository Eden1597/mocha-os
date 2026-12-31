.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Cambia utente\":\"Switch user\",\"Password sbagliata\":\"Wrong password\",\"Riavvia\":\"Restart\",\"Spegni\":\"Turn off\",\"d MMM\":\"MMM d\",\"d MMMM\":\"MMMM d\",\"ddd d MMM\":\"ddd, MMM d\",\"dddd d MMMM\":\"dddd, MMMM d\",\"dddd d MMMM yyyy\":\"dddd, MMMM d, yyyy\"}",
    es: "{\"Cambia utente\":\"Cambiar de usuario\",\"Password sbagliata\":\"Contraseña incorrecta\",\"Riavvia\":\"Reiniciar\",\"Spegni\":\"Apagar\",\"d MMMM\":\"d 'de' MMMM\",\"dddd d MMMM\":\"dddd d 'de' MMMM\",\"dddd d MMMM yyyy\":\"dddd d 'de' MMMM 'de' yyyy\"}",
    de: "{\"Cambia utente\":\"Benutzer wechseln\",\"Password sbagliata\":\"Falsches Passwort\",\"Riavvia\":\"Neu starten\",\"Spegni\":\"Ausschalten\",\"d MMM\":\"d. MMM\",\"d MMMM\":\"d. MMMM\",\"ddd d\":\"ddd d.\",\"ddd d MMM\":\"ddd, d. MMM\",\"dddd d MMMM\":\"dddd, d. MMMM\",\"dddd d MMMM yyyy\":\"dddd, d. MMMM yyyy\"}",
    fr: "{\"Cambia utente\":\"Changer d’utilisateur\",\"Password sbagliata\":\"Mot de passe incorrect\",\"Riavvia\":\"Redémarrer\",\"Spegni\":\"Éteindre\"}",
    pt_BR: "{\"Cambia utente\":\"Trocar de usuário\",\"Password sbagliata\":\"Senha incorreta\",\"Riavvia\":\"Reiniciar\",\"Spegni\":\"Desligar\",\"d MMMM\":\"d 'de' MMMM\",\"ddd d MMM\":\"ddd, d MMM\",\"dddd d MMMM\":\"dddd, d 'de' MMMM\",\"dddd d MMMM yyyy\":\"dddd, d 'de' MMMM 'de' yyyy\"}"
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
