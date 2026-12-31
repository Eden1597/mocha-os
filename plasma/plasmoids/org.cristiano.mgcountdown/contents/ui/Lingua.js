.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"12/03 Compleanno di Anna\":\"12/03 Anna's birthday\",\"Domani: %1\":\"Tomorrow: %1\",\"Invio per salvare. Senza anno si ripete ogni anno.\":\"Enter to save. Without a year it repeats every year.\",\"Mancano\":\"Countdown\",\"Oggi\":\"Today\",\"Oggi: %1\":\"Today: %1\",\"Personalizza…\":\"Customize…\",\"giorni\":\"days\",\"giorno\":\"day\"}",
    es: "{\"12/03 Compleanno di Anna\":\"12/03 Cumpleaños de Ana\",\"Domani: %1\":\"Mañana: %1\",\"Invio per salvare. Senza anno si ripete ogni anno.\":\"Intro para guardar. Sin el año se repite cada año.\",\"Mancano\":\"Faltan\",\"Oggi\":\"Hoy\",\"Oggi: %1\":\"Hoy: %1\",\"Personalizza…\":\"Personalizar…\",\"giorni\":\"días\",\"giorno\":\"día\"}",
    de: "{\"12/03 Compleanno di Anna\":\"12/03 Annas Geburtstag\",\"Domani: %1\":\"Morgen: %1\",\"Invio per salvare. Senza anno si ripete ogni anno.\":\"Enter zum Speichern. Ohne Jahr wiederholt es sich jährlich.\",\"Mancano\":\"Countdown\",\"Oggi\":\"Heute\",\"Oggi: %1\":\"Heute: %1\",\"Personalizza…\":\"Anpassen…\",\"giorni\":\"Tage\",\"giorno\":\"Tag\"}",
    fr: "{\"12/03 Compleanno di Anna\":\"12/03 Anniversaire d’Anna\",\"Domani: %1\":\"Demain : %1\",\"Invio per salvare. Senza anno si ripete ogni anno.\":\"Entrée pour enregistrer. Sans l’année, il revient chaque année.\",\"Mancano\":\"Compte à rebours\",\"Oggi\":\"Aujourd’hui\",\"Oggi: %1\":\"Aujourd’hui : %1\",\"Personalizza…\":\"Personnaliser…\",\"giorni\":\"jours\",\"giorno\":\"jour\"}",
    pt_BR: "{\"12/03 Compleanno di Anna\":\"12/03 Aniversário da Ana\",\"Domani: %1\":\"Amanhã: %1\",\"Invio per salvare. Senza anno si ripete ogni anno.\":\"Enter para salvar. Sem o ano, repete todo ano.\",\"Mancano\":\"Faltam\",\"Oggi\":\"Hoje\",\"Oggi: %1\":\"Hoje: %1\",\"Personalizza…\":\"Personalizar…\",\"giorni\":\"dias\",\"giorno\":\"dia\"}"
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
