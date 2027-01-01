.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Niente da ricordare\":\"Nothing to remember\",\"Non ripetere\":\"Don't repeat\",\"Personalizza…\":\"Customize…\",\"Promemoria\":\"Reminders\",\"Ricordami… domani alle 9 chiama il medico\":\"Remind me… tomorrow at 9 call the doctor\",\"Scrivi qui sopra, oppure in Hover\":\"Write above, or in Hover\",\"Sicuro?\":\"Are you sure?\",\"d MMM\":\"MMM d\",\"domani %1\":\"tomorrow %1\",\"ieri %1\":\"yesterday %1\",\"in ritardo · %1\":\"overdue · %1\",\"oggi %1\":\"today %1\"}",
    es: "{\"Niente da ricordare\":\"Nada que recordar\",\"Non ripetere\":\"No repetir\",\"Personalizza…\":\"Personalizar…\",\"Promemoria\":\"Recordatorios\",\"Ricordami… domani alle 9 chiama il medico\":\"Recuérdame… mañana a las 9 llamar al médico\",\"Scrivi qui sopra, oppure in Hover\":\"Escribe aquí arriba, o en Hover\",\"Sicuro?\":\"¿Seguro?\",\"domani %1\":\"mañana %1\",\"ieri %1\":\"ayer %1\",\"in ritardo · %1\":\"atrasado · %1\",\"oggi %1\":\"hoy %1\"}",
    de: "{\"Niente da ricordare\":\"Nichts zu erinnern\",\"Non ripetere\":\"Nicht wiederholen\",\"Personalizza…\":\"Anpassen…\",\"Promemoria\":\"Erinnerungen\",\"Ricordami… domani alle 9 chiama il medico\":\"Erinnere mich… morgen um 9 den Arzt anrufen\",\"Scrivi qui sopra, oppure in Hover\":\"Schreib oben oder in Hover\",\"Sicuro?\":\"Sicher?\",\"d MMM\":\"d. MMM\",\"domani %1\":\"morgen %1\",\"ieri %1\":\"gestern %1\",\"in ritardo · %1\":\"überfällig · %1\",\"oggi %1\":\"heute %1\"}",
    fr: "{\"Niente da ricordare\":\"Rien à rappeler\",\"Non ripetere\":\"Ne pas répéter\",\"Personalizza…\":\"Personnaliser…\",\"Promemoria\":\"Rappels\",\"Ricordami… domani alle 9 chiama il medico\":\"Rappelle-moi… demain à 9 h appeler le médecin\",\"Scrivi qui sopra, oppure in Hover\":\"Écrivez ci-dessus, ou dans Hover\",\"Sicuro?\":\"Vous êtes sûr ?\",\"domani %1\":\"demain %1\",\"ieri %1\":\"hier %1\",\"in ritardo · %1\":\"en retard · %1\",\"oggi %1\":\"aujourd’hui %1\"}",
    pt_BR: "{\"Niente da ricordare\":\"Nada para lembrar\",\"Non ripetere\":\"Não repetir\",\"Personalizza…\":\"Personalizar…\",\"Promemoria\":\"Lembretes\",\"Ricordami… domani alle 9 chiama il medico\":\"Me lembre… amanhã às 9 ligar para o médico\",\"Scrivi qui sopra, oppure in Hover\":\"Escreva acima, ou no Hover\",\"Sicuro?\":\"Tem certeza?\",\"domani %1\":\"amanhã %1\",\"ieri %1\":\"ontem %1\",\"in ritardo · %1\":\"atrasado · %1\",\"oggi %1\":\"hoje %1\"}"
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
