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
