.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"%1, inizio\":\"%1, home\",\"Cerca\":\"Search\",\"Chiudi\":\"Close\",\"Copia\":\"Copy\",\"Incolla\":\"Paste\",\"Ingrandisci\":\"Maximize\",\"Mostra\":\"Show\",\"Nascondi\":\"Hide\",\"Nessun risultato\":\"No results\",\"Riduci\":\"Minimize\",\"Rimpicciolisci\":\"Restore size\",\"Seleziona tutto\":\"Select all\",\"Sicuro?\":\"Are you sure?\",\"Taglia\":\"Cut\",\"Torna a %1\":\"Back to %1\"}",
    es: "{\"%1, inizio\":\"%1, inicio\",\"Cerca\":\"Buscar\",\"Chiudi\":\"Cerrar\",\"Copia\":\"Copiar\",\"Incolla\":\"Pegar\",\"Ingrandisci\":\"Maximizar\",\"Mostra\":\"Mostrar\",\"Nascondi\":\"Ocultar\",\"Nessun risultato\":\"Sin resultados\",\"Riduci\":\"Minimizar\",\"Rimpicciolisci\":\"Restaurar tamaño\",\"Seleziona tutto\":\"Seleccionar todo\",\"Sicuro?\":\"¿Seguro?\",\"Taglia\":\"Cortar\",\"Torna a %1\":\"Volver a %1\"}",
    de: "{\"%1, inizio\":\"%1, Start\",\"Cerca\":\"Suchen\",\"Chiudi\":\"Schließen\",\"Copia\":\"Kopieren\",\"Incolla\":\"Einfügen\",\"Ingrandisci\":\"Maximieren\",\"Mostra\":\"Zeigen\",\"Nascondi\":\"Verbergen\",\"Nessun risultato\":\"Keine Ergebnisse\",\"Riduci\":\"Minimieren\",\"Rimpicciolisci\":\"Verkleinern\",\"Seleziona tutto\":\"Alles auswählen\",\"Sicuro?\":\"Sicher?\",\"Taglia\":\"Ausschneiden\",\"Torna a %1\":\"Zurück zu %1\"}",
    fr: "{\"%1, inizio\":\"%1, accueil\",\"Cerca\":\"Chercher\",\"Chiudi\":\"Fermer\",\"Copia\":\"Copier\",\"Incolla\":\"Coller\",\"Ingrandisci\":\"Agrandir\",\"Mostra\":\"Afficher\",\"Nascondi\":\"Masquer\",\"Nessun risultato\":\"Aucun résultat\",\"Riduci\":\"Réduire\",\"Rimpicciolisci\":\"Rétablir la taille\",\"Seleziona tutto\":\"Tout sélectionner\",\"Sicuro?\":\"Vous êtes sûr ?\",\"Taglia\":\"Couper\",\"Torna a %1\":\"Retour à %1\"}",
    pt_BR: "{\"%1, inizio\":\"%1, início\",\"Cerca\":\"Buscar\",\"Chiudi\":\"Fechar\",\"Copia\":\"Copiar\",\"Incolla\":\"Colar\",\"Ingrandisci\":\"Maximizar\",\"Mostra\":\"Mostrar\",\"Nascondi\":\"Ocultar\",\"Nessun risultato\":\"Nenhum resultado\",\"Riduci\":\"Minimizar\",\"Rimpicciolisci\":\"Restaurar tamanho\",\"Seleziona tutto\":\"Selecionar tudo\",\"Sicuro?\":\"Tem certeza?\",\"Taglia\":\"Recortar\",\"Torna a %1\":\"Voltar a %1\"}"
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
