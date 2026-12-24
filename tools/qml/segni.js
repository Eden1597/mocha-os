.pragma library
// Segni animati degli avvisi: quale disegno mostrare e come si muove. Li disegna Segno.qml, una volta sola all'arrivo.
//
// PER UN AVVISO NUOVO basta una di queste due cose:
//   1. chi lo manda dice il segno:   notify-send -a "Mocha OS" -i ICONA -h string:x-mocha-segno:acqua "Titolo" "Testo"
//   2. oppure si aggiunge il nome della sua icona a ICONE, qui sotto.
// L'icona (-i) serve comunque: è quella ferma che resta nella cronologia.
// Un disegno nuovo è una riga in SEGNI, su una griglia di 24×24:
//   a = primo tratto, b = secondo tratto (parte poco dopo), moto = che cosa fa (vedi Segno.qml), su = "a", "b" o "tutto"
//   colore = nome in Theme; senza, l'accento.

var SEGNI = {
    successo:      { a: "M6 12.6 L10.4 17 L18.4 8", colore: "green" },
    attenzione:    { a: "M12 5 L20 18.6 H4 Z", b: "M12 10.2 V13.6 M12 16 V16.1", colore: "peach", moto: "cade", su: "b" },
    errore:        { a: "M7.2 7.2 L16.8 16.8", b: "M16.8 7.2 L7.2 16.8", colore: "red" },
    info:          { a: "M12 11.2 V17.6", b: "M12 6.8 V6.9", moto: "cade", su: "b" },
    domanda:       { a: "M8.8 9.3 A3.2 3.2 0 1 1 13.4 12.2 C12.4 12.7 12 13.3 12 14.4", b: "M12 17.6 V17.7", moto: "cade", su: "b" },
    promemoria:    { a: "M5.8 16.6 H18.2 L16.8 14.4 V10.6 A4.8 4.8 0 0 0 7.2 10.6 V14.4 Z", b: "M10.3 19.4 A1.9 1.9 0 0 0 13.7 19.4", moto: "dondola", su: "tutto" },
    timer:         { a: "M12 4.6 A7.4 7.4 0 1 1 11.99 4.6", b: "M12 8 V12 L14.6 13.6", moto: "gira", su: "b" },
    batteria:      { a: "M6.2 8 H15.8 A1.8 1.8 0 0 1 17.6 9.8 V14.2 A1.8 1.8 0 0 1 15.8 16 H6.2 A1.8 1.8 0 0 1 4.4 14.2 V9.8 A1.8 1.8 0 0 1 6.2 8 Z", b: "M20 11 V13", moto: "livello" },
    download:      { a: "M5.2 15.4 V18.6 H18.8 V15.4", b: "M12 4.8 V14 M8.2 10.4 L12 14.2 L15.8 10.4", moto: "cade", su: "b" },
    espulso:       { a: "M6.4 17.8 H17.6", b: "M6.4 13.6 L12 6.6 L17.6 13.6 Z", moto: "sale", su: "b" },
    aggiornamento: { a: "M18.6 10 A6.9 6.9 0 0 0 6 8.6 M5.7 5 V8.9 H9.6", b: "M5.4 14 A6.9 6.9 0 0 0 18 15.4 M18.3 19 V15.1 H14.4", moto: "gira", su: "tutto" },
    spegnimento:   { a: "M8 7.4 A7 7 0 1 0 16 7.4", b: "M12 4.4 V11.4", moto: "cade", su: "b", colore: "red" },
    sicurezza:     { a: "M12 4.2 L18.4 6.6 V11.4 C18.4 15.6 15.8 18.4 12 19.8 C8.2 18.4 5.6 15.6 5.6 11.4 V6.6 Z", b: "M9 12 L11.2 14.2 L15.2 9.8" },
    copia:         { a: "M9.4 8.8 H17.2 A1.4 1.4 0 0 1 18.6 10.2 V18 A1.4 1.4 0 0 1 17.2 19.4 H9.4 A1.4 1.4 0 0 1 8 18 V10.2 A1.4 1.4 0 0 1 9.4 8.8 Z", b: "M5.4 15 V6 A1.4 1.4 0 0 1 6.8 4.6 H14.6" },
    acqua:         { a: "M12 4.4 C12 4.4 6.4 10.6 6.4 14.2 A5.6 5.6 0 0 0 17.6 14.2 C17.6 10.6 12 4.4 12 4.4 Z", b: "M9.3 14.6 A2.7 2.7 0 0 0 11.8 17", moto: "cade", su: "tutto" },
    pausa:         { a: "M5.4 10.6 H15.8 V14.6 A4 4 0 0 1 11.8 18.6 H9.4 A4 4 0 0 1 5.4 14.6 Z M15.8 11.8 H16.9 A2.1 2.1 0 0 1 16.9 16 H15.6", b: "M8.8 7.8 V5.2 M12.4 7.8 V5.2", moto: "sale", su: "b" }
}

// nome dell'icona (inizio del nome, senza «-symbolic») → segno. Vale la voce più lunga che combacia.
var ICONE = {
    "dialog-ok": "successo", "emblem-ok": "successo", "emblem-success": "successo", "emblem-default": "successo", "dialog-positive": "successo",
    "task-complete": "successo", "data-success": "successo", "checkmark": "successo",
    "dialog-warning": "attenzione", "emblem-warning": "attenzione", "data-warning": "attenzione", "emblem-important": "attenzione", "printer-warning": "attenzione",
    "network-limited": "attenzione", "preferences-smart-status": "attenzione", "security-medium": "attenzione",
    "dialog-error": "errore", "emblem-error": "errore", "data-error": "errore", "printer-error": "errore", "network-error": "errore", "security-low": "errore",
    "dialog-information": "info", "emblem-information": "info", "help-about": "info", "help-hint": "info",
    "dialog-question": "domanda", "dialog-password": "sicurezza",
    "appointment": "promemoria", "preferences-desktop-notification": "promemoria", "notifications": "promemoria", "notification": "promemoria",
    "alarm": "timer", "chronometer": "timer", "clock": "timer",
    "battery": "batteria",
    "folder-download": "download", "download": "download", "system-software-install": "download", "emblem-downloads": "download",
    "media-eject": "espulso",
    "system-software-update": "aggiornamento", "update": "aggiornamento", "view-refresh": "aggiornamento", "system-reboot": "aggiornamento",
    "system-shutdown": "spegnimento", "system-suspend": "spegnimento",
    "security-high": "sicurezza", "system-lock-screen": "sicurezza", "object-locked": "sicurezza",
    "edit-copy": "copia", "edit-paste": "copia"
}

function perIcona(nome) {
    nome = String(nome || "").replace(/-symbolic$/, "")
    var meglio = ""
    for (var k in ICONE)
        if (k.length > meglio.length && (nome === k || nome.indexOf(k + "-") === 0)) meglio = k
    return meglio ? ICONE[meglio] : ""
}

// il segno di un avviso, "" se deve restare la sua icona (app, foto di chi scrive)
function scegli(chiesto, icona, immagine) {
    if (chiesto && SEGNI.hasOwnProperty(chiesto)) return chiesto
    return immagine ? "" : perIcona(icona)
}

// quanto è carica la batteria (0-1): dal testo dell'avviso, altrimenti dal nome dell'icona; -1 se non si sa
function livello(testo, icona) {
    var m = /(\d{1,3})\s*%/.exec(String(testo || "")) || /^battery-(\d{3})/.exec(String(icona || ""))
    if (m) return Math.min(100, +m[1]) / 100
    if (/^battery-(caution|empty)/.test(icona || "")) return 0.12
    if (/^battery-(full|charged)/.test(icona || "")) return 1
    return -1
}
