.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\" sessione completa oggi\":\" session completed today\",\" sessioni complete oggi\":\" sessions completed today\",\"Concentrazione\":\"Focus\",\"Interrompi\":\"Stop\",\"Le notifiche si zittiscono per tutta la sessione.\":\"Notifications are silenced for the whole session.\",\"Notifiche in silenzio fino alla fine.\":\"Notifications silenced until the end.\",\"Oggi %1 min\":\"Today %1 min\",\"Per quanto tempo?\":\"For how long?\",\"Personalizza…\":\"Customize…\",\"Pronto a concentrarti?\":\"Ready to focus?\",\"Sei concentrato\":\"You're focused\",\"minuti\":\"minutes\",\"rimasti\":\"left\",\"▶  Inizia\":\"▶  Start\"}",
    es: "{\" sessione completa oggi\":\" sesión completa hoy\",\" sessioni complete oggi\":\" sesiones completas hoy\",\"Concentrazione\":\"Concentración\",\"Interrompi\":\"Interrumpir\",\"Le notifiche si zittiscono per tutta la sessione.\":\"Las notificaciones se silencian durante toda la sesión.\",\"Notifiche in silenzio fino alla fine.\":\"Notificaciones silenciadas hasta el final.\",\"Oggi %1 min\":\"Hoy %1 min\",\"Per quanto tempo?\":\"¿Durante cuánto tiempo?\",\"Personalizza…\":\"Personalizar…\",\"Pronto a concentrarti?\":\"¿Listo para concentrarte?\",\"Sei concentrato\":\"Estás en concentración\",\"minuti\":\"minutos\",\"rimasti\":\"restantes\",\"▶  Inizia\":\"▶  Empezar\"}",
    de: "{\" sessione completa oggi\":\" Sitzung heute abgeschlossen\",\" sessioni complete oggi\":\" Sitzungen heute abgeschlossen\",\"%1 min\":\"%1 Min.\",\"Concentrazione\":\"Konzentration\",\"Interrompi\":\"Beenden\",\"Le notifiche si zittiscono per tutta la sessione.\":\"Benachrichtigungen sind während der ganzen Sitzung stumm.\",\"Notifiche in silenzio fino alla fine.\":\"Benachrichtigungen bis zum Ende stumm.\",\"Oggi %1 min\":\"Heute %1 Min.\",\"Per quanto tempo?\":\"Wie lange?\",\"Personalizza…\":\"Anpassen…\",\"Pronto a concentrarti?\":\"Bereit, dich zu konzentrieren?\",\"Sei concentrato\":\"Du bist konzentriert\",\"minuti\":\"Minuten\",\"rimasti\":\"übrig\",\"▶  Inizia\":\"▶  Starten\"}",
    fr: "{\" sessione completa oggi\":\" session terminée aujourd’hui\",\" sessioni complete oggi\":\" sessions terminées aujourd’hui\",\"Concentrazione\":\"Concentration\",\"Interrompi\":\"Arrêter\",\"Le notifiche si zittiscono per tutta la sessione.\":\"Les notifications sont en silence pendant toute la session.\",\"Notifiche in silenzio fino alla fine.\":\"Notifications en silence jusqu’à la fin.\",\"Oggi %1 min\":\"Aujourd’hui %1 min\",\"Per quanto tempo?\":\"Pendant combien de temps ?\",\"Personalizza…\":\"Personnaliser…\",\"Pronto a concentrarti?\":\"Prêt à vous concentrer ?\",\"Sei concentrato\":\"Vous êtes concentré\",\"minuti\":\"minutes\",\"rimasti\":\"restantes\",\"▶  Inizia\":\"▶  Commencer\"}",
    pt_BR: "{\" sessione completa oggi\":\" sessão completa hoje\",\" sessioni complete oggi\":\" sessões completas hoje\",\"Concentrazione\":\"Foco\",\"Interrompi\":\"Interromper\",\"Le notifiche si zittiscono per tutta la sessione.\":\"As notificações ficam silenciadas durante toda a sessão.\",\"Notifiche in silenzio fino alla fine.\":\"Notificações silenciadas até o fim.\",\"Oggi %1 min\":\"Hoje %1 min\",\"Per quanto tempo?\":\"Por quanto tempo?\",\"Personalizza…\":\"Personalizar…\",\"Pronto a concentrarti?\":\"Pronto para focar?\",\"Sei concentrato\":\"Você está em foco\",\"minuti\":\"minutos\",\"rimasti\":\"restantes\",\"▶  Inizia\":\"▶  Iniciar\"}"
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
