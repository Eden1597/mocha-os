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
