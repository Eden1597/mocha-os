.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Accesso non riuscito. Riprova.\":\"Sign-in failed. Try again.\",\"Aggiungi widget…\":\"Add widgets…\",\"Annulla\":\"Cancel\",\"Chiudi\":\"Close\",\"Fine\":\"Done\",\"Pannello\":\"Panel\",\"Password sbagliata\":\"Wrong password\",\"Prova senza chiudere\":\"Try without closing\",\"Salva\":\"Save\",\"Scarica altri widget…\":\"Get more widgets…\",\"Scarica altri…\":\"Get more…\",\"Tutti\":\"All\",\"Widget\":\"Widgets\",\"d MMM\":\"MMM d\",\"d MMMM\":\"MMMM d\",\"ddd d MMM\":\"ddd, MMM d\",\"dddd d MMMM\":\"dddd, MMMM d\",\"dddd d MMMM yyyy\":\"dddd, MMMM d, yyyy\"}",
    es: "{\"Accesso non riuscito. Riprova.\":\"No se ha podido iniciar sesión. Inténtalo otra vez.\",\"Aggiungi widget…\":\"Añadir widgets…\",\"Annulla\":\"Cancelar\",\"Chiudi\":\"Cerrar\",\"Fine\":\"Listo\",\"Pannello\":\"Panel\",\"Password sbagliata\":\"Contraseña incorrecta\",\"Prova senza chiudere\":\"Probar sin cerrar\",\"Salva\":\"Guardar\",\"Scarica altri widget…\":\"Descargar más widgets…\",\"Scarica altri…\":\"Descargar más…\",\"Tutti\":\"Todos\",\"Widget\":\"Widgets\",\"d MMMM\":\"d 'de' MMMM\",\"dddd d MMMM\":\"dddd d 'de' MMMM\",\"dddd d MMMM yyyy\":\"dddd d 'de' MMMM 'de' yyyy\"}",
    de: "{\"Accesso non riuscito. Riprova.\":\"Anmeldung fehlgeschlagen. Versuche es erneut.\",\"Aggiungi widget…\":\"Widgets hinzufügen…\",\"Annulla\":\"Abbrechen\",\"Chiudi\":\"Schließen\",\"Fine\":\"Fertig\",\"Pannello\":\"Leiste\",\"Password sbagliata\":\"Falsches Passwort\",\"Prova senza chiudere\":\"Ausprobieren ohne zu schließen\",\"Salva\":\"Speichern\",\"Scarica altri widget…\":\"Weitere Widgets laden…\",\"Scarica altri…\":\"Weitere laden…\",\"Tutti\":\"Alle\",\"Widget\":\"Widgets\",\"d MMM\":\"d. MMM\",\"d MMMM\":\"d. MMMM\",\"ddd d\":\"ddd d.\",\"ddd d MMM\":\"ddd, d. MMM\",\"dddd d MMMM\":\"dddd, d. MMMM\",\"dddd d MMMM yyyy\":\"dddd, d. MMMM yyyy\"}",
    fr: "{\"Accesso non riuscito. Riprova.\":\"Échec de la connexion. Réessayez.\",\"Aggiungi widget…\":\"Ajouter des widgets…\",\"Annulla\":\"Annuler\",\"Chiudi\":\"Fermer\",\"Fine\":\"Terminé\",\"Pannello\":\"Panneau\",\"Password sbagliata\":\"Mot de passe incorrect\",\"Prova senza chiudere\":\"Essayer sans fermer\",\"Salva\":\"Enregistrer\",\"Scarica altri widget…\":\"Télécharger d'autres widgets…\",\"Scarica altri…\":\"En télécharger d'autres…\",\"Tutti\":\"Tous\",\"Widget\":\"Widgets\"}",
    pt_BR: "{\"Accesso non riuscito. Riprova.\":\"Não foi possível entrar. Tente de novo.\",\"Aggiungi widget…\":\"Adicionar widgets…\",\"Annulla\":\"Cancelar\",\"Chiudi\":\"Fechar\",\"Fine\":\"Pronto\",\"Pannello\":\"Painel\",\"Password sbagliata\":\"Senha incorreta\",\"Prova senza chiudere\":\"Testar sem fechar\",\"Salva\":\"Salvar\",\"Scarica altri widget…\":\"Baixar mais widgets…\",\"Scarica altri…\":\"Baixar mais…\",\"Tutti\":\"Todos\",\"Widget\":\"Widgets\",\"d MMMM\":\"d 'de' MMMM\",\"ddd d MMM\":\"ddd, d MMM\",\"dddd d MMMM\":\"dddd, d 'de' MMMM\",\"dddd d MMMM yyyy\":\"dddd, d 'de' MMMM 'de' yyyy\"}"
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
