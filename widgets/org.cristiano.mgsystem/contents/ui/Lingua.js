.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
    en: "{\"%1 GB liberi\":\"%1 GB free\",\"%1 di %2 GB\":\"%1 of %2 GB\",\"App Electron\":\"Electron app\",\"App X11\":\"X11 apps\",\"Calore\":\"Warmth\",\"Disco\":\"Disk\",\"Finestre (KWin)\":\"Windows (KWin)\",\"Grafica %1°\":\"Graphics %1°\",\"Indicizzazione file\":\"File indexing\",\"Memoria\":\"Memory\",\"Personalizza…\":\"Customize…\",\"Più attivi adesso\":\"Most active now\",\"Processore\":\"Processor\",\"Processore e memoria\":\"Processor and memory\",\"Rete\":\"Network\",\"Servizi KDE\":\"KDE services\",\"Temperatura\":\"Temperature\"}",
    es: "{\"%1 GB liberi\":\"%1 GB libres\",\"%1 di %2 GB\":\"%1 de %2 GB\",\"App X11\":\"Apps X11\",\"Calore\":\"Calidez\",\"Finestre (KWin)\":\"Ventanas (KWin)\",\"Grafica %1°\":\"Gráficos %1°\",\"Indicizzazione file\":\"Indexación de archivos\",\"Personalizza…\":\"Personalizar…\",\"Più attivi adesso\":\"Más activos ahora\",\"Processore\":\"Procesador\",\"Processore e memoria\":\"Procesador y memoria\",\"Rete\":\"Red\",\"Servizi KDE\":\"Servicios de KDE\"}",
    de: "{\"%1 GB liberi\":\"%1 GB frei\",\"%1 di %2 GB\":\"%1 von %2 GB\",\"App Electron\":\"Electron-App\",\"App X11\":\"X11-Apps\",\"Calore\":\"Wärme\",\"Disco\":\"Festplatte\",\"Finestre (KWin)\":\"Fenster (KWin)\",\"Grafica %1°\":\"Grafik %1°\",\"Indicizzazione file\":\"Dateiindizierung\",\"Memoria\":\"Arbeitsspeicher\",\"Personalizza…\":\"Anpassen…\",\"Più attivi adesso\":\"Gerade am aktivsten\",\"Processore\":\"Prozessor\",\"Processore e memoria\":\"Prozessor und Speicher\",\"Rete\":\"Netzwerk\",\"Servizi KDE\":\"KDE-Dienste\",\"Temperatura\":\"Temperatur\"}",
    fr: "{\"%1 GB\":\"%1 Go\",\"%1 GB liberi\":\"%1 Go libres\",\"%1 di %2 GB\":\"%1 sur %2 Go\",\"App X11\":\"Apps X11\",\"Calore\":\"Chaleur\",\"Disco\":\"Disque\",\"Finestre (KWin)\":\"Fenêtres (KWin)\",\"Grafica %1°\":\"Graphismes %1°\",\"Indicizzazione file\":\"Indexation des fichiers\",\"Memoria\":\"Mémoire\",\"Personalizza…\":\"Personnaliser…\",\"Più attivi adesso\":\"Les plus actifs\",\"Processore\":\"Processeur\",\"Processore e memoria\":\"Processeur et mémoire\",\"Rete\":\"Réseau\",\"Servizi KDE\":\"Services KDE\",\"Temperatura\":\"Température\"}",
    pt_BR: "{\"%1 GB liberi\":\"%1 GB livres\",\"%1 di %2 GB\":\"%1 de %2 GB\",\"App X11\":\"Apps X11\",\"Audio\":\"Áudio\",\"Calore\":\"Calor\",\"Finestre (KWin)\":\"Janelas (KWin)\",\"Grafica %1°\":\"Vídeo %1°\",\"Indicizzazione file\":\"Indexação de arquivos\",\"Memoria\":\"Memória\",\"Personalizza…\":\"Personalizar…\",\"Più attivi adesso\":\"Mais ativos agora\",\"Processore\":\"Processador\",\"Processore e memoria\":\"Processador e memória\",\"Rete\":\"Rede\",\"Servizi KDE\":\"Serviços do KDE\"}"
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
