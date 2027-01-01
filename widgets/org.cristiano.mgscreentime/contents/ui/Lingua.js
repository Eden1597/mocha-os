.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\" app usata\":\" app used\",\" app usate\":\" apps used\",\"Clic per la settimana\":\"Click for the week\",\"Durante la giornata\":\"During the day\",\"La più usata: %1\":\"Most used: %1\",\"Le app che usi oggi compariranno qui.\":\"The apps you use today will show up here.\",\"Nessuna app ancora\":\"No apps yet\",\"Personalizza…\":\"Customize…\",\"Primo uso alle %1\":\"First use at %1\",\"TEMPO D'USO\":\"SCREEN TIME\",\"Tempo d'uso\":\"Screen time\",\"oggi\":\"today\"}",
    es: "{\" app usata\":\" app usada\",\" app usate\":\" apps usadas\",\"Clic per la settimana\":\"Clic para la semana\",\"Durante la giornata\":\"Durante el día\",\"La più usata: %1\":\"La más usada: %1\",\"Le app che usi oggi compariranno qui.\":\"Las apps que uses hoy aparecerán aquí.\",\"Nessuna app ancora\":\"Todavía ninguna app\",\"Personalizza…\":\"Personalizar…\",\"Primo uso alle %1\":\"Primer uso a las %1\",\"TEMPO D'USO\":\"TIEMPO DE USO\",\"Tempo d'uso\":\"Tiempo de uso\",\"oggi\":\"hoy\"}",
    de: "{\" app usata\":\" App genutzt\",\" app usate\":\" Apps genutzt\",\"%1 h %2 min\":\"%1 Std. %2 Min.\",\"%1 h 0%2 min\":\"%1 Std. 0%2 Min.\",\"%1 min\":\"%1 Min.\",\"Clic per la settimana\":\"Klicken für die Woche\",\"Durante la giornata\":\"Im Lauf des Tages\",\"La più usata: %1\":\"Am meisten genutzt: %1\",\"Le app che usi oggi compariranno qui.\":\"Die Apps, die du heute nutzt, erscheinen hier.\",\"Nessuna app ancora\":\"Noch keine Apps\",\"Personalizza…\":\"Anpassen…\",\"Primo uso alle %1\":\"Erste Nutzung um %1\",\"TEMPO D'USO\":\"BILDSCHIRMZEIT\",\"Tempo d'uso\":\"Bildschirmzeit\",\"oggi\":\"heute\"}",
    fr: "{\" app usata\":\" app utilisée\",\" app usate\":\" apps utilisées\",\"Clic per la settimana\":\"Clic pour la semaine\",\"Durante la giornata\":\"Dans la journée\",\"La più usata: %1\":\"La plus utilisée : %1\",\"Le app che usi oggi compariranno qui.\":\"Les apps utilisées aujourd’hui apparaîtront ici.\",\"Nessuna app ancora\":\"Aucune app pour l’instant\",\"Personalizza…\":\"Personnaliser…\",\"Primo uso alle %1\":\"Première utilisation à %1\",\"TEMPO D'USO\":\"TEMPS D’ÉCRAN\",\"Tempo d'uso\":\"Temps d'écran\",\"oggi\":\"aujourd'hui\"}",
    pt_BR: "{\" app usata\":\" app usado\",\" app usate\":\" apps usados\",\"Clic per la settimana\":\"Clique para a semana\",\"Durante la giornata\":\"Durante o dia\",\"La più usata: %1\":\"O mais usado: %1\",\"Le app che usi oggi compariranno qui.\":\"Os apps que você usar hoje aparecem aqui.\",\"Nessuna app ancora\":\"Ainda nenhum app\",\"Personalizza…\":\"Personalizar…\",\"Primo uso alle %1\":\"Primeiro uso às %1\",\"TEMPO D'USO\":\"TEMPO DE USO\",\"Tempo d'uso\":\"Tempo de uso\",\"oggi\":\"hoje\"}"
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
