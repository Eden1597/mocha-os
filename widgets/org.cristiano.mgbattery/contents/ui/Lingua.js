.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"Batterie\":\"Batteries\",\"Collega cuffie o mouse Bluetooth, o il telefono dall'app «Telefono».\":\"Connect Bluetooth headphones or a mouse, or the phone from the “Phone” app.\",\"Nessun dispositivo a batteria\":\"No battery-powered devices\",\"Personalizza…\":\"Customize…\"}",
    es: "{\"Batterie\":\"Baterías\",\"Collega cuffie o mouse Bluetooth, o il telefono dall'app «Telefono».\":\"Conecta unos auriculares Bluetooth o un ratón, o el teléfono desde la app «Teléfono».\",\"Nessun dispositivo a batteria\":\"Ningún dispositivo con batería\",\"Personalizza…\":\"Personalizar…\"}",
    de: "{\"Batterie\":\"Akkus\",\"Collega cuffie o mouse Bluetooth, o il telefono dall'app «Telefono».\":\"Verbinde Bluetooth-Kopfhörer oder eine Maus oder das Telefon über die App „Telefon“.\",\"Nessun dispositivo a batteria\":\"Keine Geräte mit Akku\",\"Personalizza…\":\"Anpassen…\"}",
    fr: "{\"Batterie\":\"Batteries\",\"Collega cuffie o mouse Bluetooth, o il telefono dall'app «Telefono».\":\"Connectez un casque Bluetooth ou une souris, ou le téléphone depuis l’app « Téléphone ».\",\"Nessun dispositivo a batteria\":\"Aucun appareil à batterie\",\"Personalizza…\":\"Personnaliser…\"}",
    pt_BR: "{\"Batterie\":\"Baterias\",\"Collega cuffie o mouse Bluetooth, o il telefono dall'app «Telefono».\":\"Conecte fones Bluetooth ou um mouse, ou o telefone pelo app “Telefone”.\",\"Nessun dispositivo a batteria\":\"Nenhum dispositivo com bateria\",\"Personalizza…\":\"Personalizar…\"}"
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
