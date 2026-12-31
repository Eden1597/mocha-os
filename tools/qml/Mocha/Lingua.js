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
