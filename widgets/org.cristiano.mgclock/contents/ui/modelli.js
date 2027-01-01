.pragma library
.import "Lingua.js" as Lingua
// Modelli dell'orologio della scrivania. Chi indica un modello (Mocha Studio, un tema) usa l'id:
//   tipo: "digitale" | "analogico"      digitale: uno degli id qui sotto      analogico: idem
// In ~/.config/mochaglass/orologio.json le chiavi sono tipo, digitale, analogico (nello Studio: clock.tipo, …).
// Un id sconosciuto vale come il primo dell'elenco.
var DIGITALI = [
    { id: "classico", nome: Lingua.t("Classico") },
    { id: "torre", nome: Lingua.t("Torre") },
    { id: "schede", nome: Lingua.t("Schede") },
    { id: "capsule", nome: Lingua.t("Capsule") },
    { id: "riga", nome: Lingua.t("Riga") },
    { id: "parole", nome: Lingua.t("Parole") }
]
var ANALOGICI = [
    { id: "vetro", nome: Lingua.t("Vetro") },
    { id: "numeri", nome: Lingua.t("Numeri") },
    { id: "anello", nome: Lingua.t("Anello") },
    { id: "petalo", nome: Lingua.t("Petalo") },
    { id: "punti", nome: Lingua.t("Punti") },
    { id: "quadrato", nome: Lingua.t("Quadrato") }
]

function elenco(tipo) { return tipo === "analogico" ? ANALOGICI : DIGITALI }
function valido(tipo, id) {
    const l = elenco(tipo)
    return l.some(m => m.id === id) ? id : l[0].id
}

// l'ora in parole, su tre righe: «Sono le», «nove», «e quarantuno». Ogni lingua ha il suo modo di dirla.
function unita(testo) { return testo.split(" ") }
var UNITA = {
    it: unita("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove"),
    en: unita("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen"),
    es: unita("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte " +
              "veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve"),
    de: unita("null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn"),
    fr: unita("zéro une deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf"),
    pt_BR: unita("zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove")
}
var DECINE = {
    it: ["", "", "venti", "trenta", "quaranta", "cinquanta"], en: ["", "", "twenty", "thirty", "forty", "fifty"],
    es: ["", "", "veinte", "treinta", "cuarenta", "cincuenta"], de: ["", "", "zwanzig", "dreißig", "vierzig", "fünfzig"],
    fr: ["", "", "vingt", "trente", "quarante", "cinquante"], pt_BR: ["", "", "vinte", "trinta", "quarenta", "cinquenta"]
}
function numero(n, lingua) {
    const l = lingua || "it"
    if (n < UNITA[l].length) return UNITA[l][n]
    const u = n % 10, d = DECINE[l][Math.floor(n / 10)], nome = UNITA[l][u]
    if (l === "it") return (u === 1 || u === 8 ? d.slice(0, -1) : d) + (u === 3 ? "tré" : u ? nome : "")
    if (!u) return d
    if (l === "en") return d + "-" + nome
    if (l === "de") return (u === 1 ? "ein" : nome) + "und" + d
    if (l === "fr") return u === 1 ? d + " et une" : d + "-" + nome
    return d + (l === "es" ? " y " : Lingua.t(" e ")) + nome
}
var DETTA = {
    it: function (h, m, n) {
        const ora = h === 0 ? "mezzanotte" : h === 12 ? "mezzogiorno" : h % 12 === 1 ? "l'una" : n(h % 12)
        return [h % 12 < 2 ? "È" : "Sono le", ora, m === 0 ? "in punto" : m === 15 ? "e un quarto" : m === 30 ? "e mezza" : "e " + n(m)]
    },
    en: function (h, m, n) {
        if (m === 0 && h % 12 === 0) return ["It's", h ? "noon" : "midnight", "exactly"]
        return ["It's", n(h % 12 || 12), m === 0 ? "o'clock" : m < 10 ? "oh " + n(m) : n(m)]
    },
    es: function (h, m, n) {
        if (m === 0 && h % 12 === 0) return ["Es", h ? "mediodía" : "medianoche", "en punto"]
        const una = h % 12 === 1
        return [una ? "Es la" : "Son las", una ? "una" : n(h % 12 || 12), m === 0 ? "en punto" : m === 15 ? "y cuarto" : m === 30 ? "y media" : "y " + n(m)]
    },
    de: function (h, m, n) {
        if (m === 0 && h % 12 === 0) return ["Es ist", h ? "Mittag" : "Mitternacht", "genau"]
        return ["Es ist", (h % 12 === 1 ? "ein" : n(h % 12 || 12)) + " Uhr", m === 0 ? "genau" : n(m)]
    },
    fr: function (h, m, n) {
        const ora = h === 0 ? "minuit" : h === 12 ? "midi" : n(h % 12) + (h % 12 === 1 ? " heure" : " heures")
        return ["Il est", ora, m === 0 ? "pile" : m === 15 ? "et quart" : m === 30 ? (h % 12 ? "et demie" : "et demi") : n(m)]
    },
    pt_BR: function (h, m, n) {
        const k = h % 12, ora = h === 0 ? "meia-noite" : h === 12 ? "meio-dia" : k === 1 ? "uma hora" : (k === 2 ? "duas" : n(k)) + " horas"
        return [k < 2 ? "É" : "São", ora, m === 0 ? "em ponto" : m === 30 ? "e meia" : "e " + n(m)]
    }
}
function parole(h, m, lingua) {
    const l = DETTA[lingua || Lingua.lingua()] ? lingua || Lingua.lingua() : "it"
    return DETTA[l](h, m, function (n) { return numero(n, l) })
}
