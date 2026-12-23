.pragma library
// Modelli dell'orologio della scrivania. Chi indica un modello (Mocha Studio, un tema) usa l'id:
//   tipo: "digitale" | "analogico"      digitale: uno degli id qui sotto      analogico: idem
// In ~/.config/mochaglass/orologio.json le chiavi sono tipo, digitale, analogico (nello Studio: clock.tipo, …).
// Un id sconosciuto vale come il primo dell'elenco.
var DIGITALI = [
    { id: "classico", nome: "Classico" },
    { id: "torre", nome: "Torre" },
    { id: "schede", nome: "Schede" },
    { id: "capsule", nome: "Capsule" },
    { id: "riga", nome: "Riga" },
    { id: "parole", nome: "Parole" }
]
var ANALOGICI = [
    { id: "vetro", nome: "Vetro" },
    { id: "numeri", nome: "Numeri" },
    { id: "anello", nome: "Anello" },
    { id: "petalo", nome: "Petalo" },
    { id: "punti", nome: "Punti" },
    { id: "quadrato", nome: "Quadrato" }
]

function elenco(tipo) { return tipo === "analogico" ? ANALOGICI : DIGITALI }
function valido(tipo, id) {
    const l = elenco(tipo)
    return l.some(m => m.id === id) ? id : l[0].id
}

// l'ora in parole, su tre righe: «Sono le», «nove», «e quarantuno»
var UNITA = ["", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici",
             "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove"]
var DECINE = ["", "", "venti", "trenta", "quaranta", "cinquanta"]
function numero(n) {
    if (n < 20) return UNITA[n]
    const u = n % 10, d = DECINE[Math.floor(n / 10)]
    return (u === 1 || u === 8 ? d.slice(0, -1) : d) + (u === 3 ? "tré" : UNITA[u])
}
function parole(h, m) {
    const ora = h === 0 ? "mezzanotte" : h === 12 ? "mezzogiorno" : h % 12 === 1 ? "l'una" : numero(h % 12)
    const min = m === 0 ? "in punto" : m === 15 ? "e un quarto" : m === 30 ? "e mezza" : "e " + numero(m)
    return [h % 12 < 2 ? "È" : "Sono le", ora, min]
}
