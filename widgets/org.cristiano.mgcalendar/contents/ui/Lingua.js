.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Apri\":\"Open\",\"Domani\":\"Tomorrow\",\"Domani si parte alle %1: %2\":\"Tomorrow starts at %1: %2\",\"Nessun impegno in arrivo\":\"No upcoming events\",\"Nessun impegno nel prossimo mese\":\"No events in the next month\",\"Niente in programma\":\"Nothing planned\",\"Oggi\":\"Today\",\"Personalizza…\":\"Customize…\",\"Prossimi impegni\":\"Upcoming events\",\"Tra %1 min: %2\":\"In %1 min: %2\",\"Tutto il giorno\":\"All day\",\"ddd d MMM\":\"ddd, MMM d\",\"dddd d MMMM\":\"dddd, MMMM d\"}",
    es: "{\"Apri\":\"Abrir\",\"Domani\":\"Mañana\",\"Domani si parte alle %1: %2\":\"Mañana empiezas a las %1: %2\",\"MMMM yyyy\":\"MMMM 'de' yyyy\",\"Nessun impegno in arrivo\":\"Ninguna cita próxima\",\"Nessun impegno nel prossimo mese\":\"Ninguna cita en el próximo mes\",\"Niente in programma\":\"Nada previsto\",\"Oggi\":\"Hoy\",\"Personalizza…\":\"Personalizar…\",\"Prossimi impegni\":\"Próximas citas\",\"Tra %1 min: %2\":\"En %1 min: %2\",\"Tutto il giorno\":\"Todo el día\",\"dddd d MMMM\":\"dddd d 'de' MMMM\"}",
    de: "{\"Apri\":\"Öffnen\",\"Domani\":\"Morgen\",\"Domani si parte alle %1: %2\":\"Morgen geht es um %1 los: %2\",\"Nessun impegno in arrivo\":\"Keine anstehenden Termine\",\"Nessun impegno nel prossimo mese\":\"Keine Termine im nächsten Monat\",\"Niente in programma\":\"Nichts geplant\",\"Oggi\":\"Heute\",\"Personalizza…\":\"Anpassen…\",\"Prossimi impegni\":\"Nächste Termine\",\"Tra %1 min: %2\":\"In %1 Min.: %2\",\"Tutto il giorno\":\"Ganztägig\",\"ddd d MMM\":\"ddd, d. MMM\",\"dddd d MMMM\":\"dddd, d. MMMM\"}",
    fr: "{\"Apri\":\"Ouvrir\",\"Domani\":\"Demain\",\"Domani si parte alle %1: %2\":\"Demain commence à %1 : %2\",\"Nessun impegno in arrivo\":\"Aucun rendez-vous à venir\",\"Nessun impegno nel prossimo mese\":\"Aucun rendez-vous dans le mois à venir\",\"Niente in programma\":\"Rien de prévu\",\"Oggi\":\"Aujourd’hui\",\"Personalizza…\":\"Personnaliser…\",\"Prossimi impegni\":\"Prochains rendez-vous\",\"Tra %1 min: %2\":\"Dans %1 min : %2\",\"Tutto il giorno\":\"Toute la journée\"}",
    pt_BR: "{\"Apri\":\"Abrir\",\"Domani\":\"Amanhã\",\"Domani si parte alle %1: %2\":\"Amanhã começa às %1: %2\",\"MMMM yyyy\":\"MMMM 'de' yyyy\",\"Nessun impegno in arrivo\":\"Nenhum compromisso próximo\",\"Nessun impegno nel prossimo mese\":\"Nenhum compromisso no próximo mês\",\"Niente in programma\":\"Nada marcado\",\"Oggi\":\"Hoje\",\"Personalizza…\":\"Personalizar…\",\"Prossimi impegni\":\"Próximos compromissos\",\"Tra %1 min: %2\":\"Em %1 min: %2\",\"Tutto il giorno\":\"O dia todo\",\"ddd d MMM\":\"ddd, d MMM\",\"dddd d MMMM\":\"dddd, d 'de' MMMM\"}"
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
