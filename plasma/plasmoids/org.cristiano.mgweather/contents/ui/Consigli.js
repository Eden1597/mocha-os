.pragma library
// Mocha OS — un consiglio su cosa fare col tempo che fa (o che sta per fare).
// Si sceglie la situazione più importante, poi una frase a caso del suo gruppo (diversa dall'ultima),
// con frasi in più per la stagione.

var FRASI = {
    temporale: ["Temporale in arrivo: meglio un film sul divano.", "Lampi in vista: stacca le spine delicate e resta al riparo.",
                "Cielo nervoso oggi. Se devi uscire, fallo prima che arrivi.", "Tuoni in programma: è la giornata giusta per un libro.",
                "Temporale: niente bici e niente ombrelli leggeri, oggi vince il tetto."],
    neve: ["Nevica! Sciarpa, guanti e scarpe che non scivolano.", "Neve fuori: una cioccolata calda ci sta tutta.",
           "Strade bianche: parti con calma e tieni le distanze.", "Fiocchi in arrivo. Se puoi, goditela dalla finestra."],
    pioggia: ["Piove: porta l'ombrello, e magari scarpe impermeabili.", "Giornata da ombrello. Il caffè sotto un portico vale doppio.",
              "Pioggia in corso: è il momento perfetto per quella playlist tranquilla.", "Fuori piove: tieni la giacca col cappuccio a portata di mano.",
              "Piove e non smette: oggi si fanno le cose rimandate al chiuso."],
    pioggiaPresto: ["Tra poco pioverà: se esci, porta l'ombrello.", "Pioggia nelle prossime ore: stendi i panni un'altra volta.",
                    "Esci adesso se devi: più tardi arriva la pioggia.", "Cielo che si carica: meglio un ombrello pieghevole in borsa."],
    nebbia: ["Nebbia fitta: fari accesi e velocità bassa.", "Mondo ovattato stamattina: guida con prudenza.",
             "C'è nebbia: dai tempo alla giornata di schiarirsi."],
    vento: ["Vento forte: occhio agli ombrelli e ai vasi sul balcone.", "Raffiche in giro: giacca chiusa e capelli legati.",
            "Ventoso oggi: non è la giornata per la bici leggera."],
    caldoForte: ["Caldo intenso: bevi spesso ed evita il sole tra le 12 e le 17.", "Si scoppia: tende abbassate e acqua sempre vicina.",
                 "Giornata rovente: esci la sera, quando l'aria si calma.", "Caldo forte: crema solare e cappello se esci."],
    caldo: ["Fa caldo: vestiti leggero e porta una bottiglia d'acqua.", "Bella calda: perfetta per un gelato.",
            "Giornata estiva: la sera all'aperto sarà piacevole.", "Caldo piacevole: maniche corte e via."],
    gelo: ["Si gela: giacca pesante e attenzione al ghiaccio.", "Sotto zero: copri bene mani e orecchie.",
           "Freddo pungente: una tazza di tè prima di uscire aiuta.", "Gelo fuori: controlla il parabrezza prima di partire."],
    freddo: ["Fa freddo: strati e una sciarpa.", "Aria fresca e frizzante: giacca vera, non quella leggera.",
             "Freddino oggi: perfetto per una zuppa calda.", "Fresco fuori: una passeggiata veloce sveglia più del caffè."],
    bello: ["Ottimo per una passeggiata!", "Giornata splendida: pranzo all'aperto?", "Cielo limpido: è il giorno giusto per uscire un po'.",
            "Tempo perfetto per una corsa o un giro in bici.", "Sole e temperatura giusta: approfittane per staccare dallo schermo.",
            "Bella giornata: apri le finestre e cambia aria."],
    notteSerena: ["Cielo sereno: stanotte si vedono le stelle.", "Notte limpida: domattina sarà fresca.",
                  "Notte calma e serena: buon momento per staccare e riposare.", "Fuori è tutto tranquillo: buonanotte!"],
    nuvoloso: ["Cielo grigio ma asciutto: uscire si può.", "Nuvole senza pioggia: giornata buona per sbrigare commissioni.",
               "Tempo coperto: una giacca leggera basta.", "Grigio fuori: accendi una luce calda e tieni il ritmo."],
    umido: ["Aria molto umida: vestiti traspiranti.", "Umidità alta: il caldo si sente più del termometro."]
}

var STAGIONE = {
    inverno: { bello: ["Sole d'inverno: vale la pena prenderne un po' a pranzo."], freddo: ["Freddo di stagione: è tempo di tè e coperte."],
               notteSerena: ["Notte d'inverno serena: farà freddo all'alba, copriti bene."] },
    primavera: { bello: ["Primavera piena: un giro al parco tra i fiori?", "Aria di primavera: finestre aperte e via."],
                 pioggia: ["Pioggia di primavera: domani tutto sarà più verde."] },
    estate: { bello: ["Giornata estiva perfetta: un tuffo o un gelato?"], caldo: ["Serata estiva in arrivo: cena all'aperto?"],
              notteSerena: ["Notte d'estate: finestre aperte e stelle cadenti, forse."] },
    autunno: { bello: ["Sole d'autunno: passeggiata tra le foglie?", "Bella giornata d'autunno: ottima per un giro nei boschi."],
               pioggia: ["Pioggia d'autunno: castagne e una coperta."], nuvoloso: ["Grigio autunnale: una zuppa calda stasera?"] }
}

function stagione(d) {
    const m = d.getMonth() + 1, g = d.getDate()
    if ((m === 12 && g >= 21) || m <= 2 || (m === 3 && g < 21)) return "inverno"
    if (m <= 5 || (m === 6 && g < 21)) return "primavera"
    if (m <= 8 || (m === 9 && g < 23)) return "estate"
    return "autunno"
}

// la situazione: { chiave, effetto } — effetto guida l'animazione (pioggia, neve, sole, nuvole, lampi, vento, stelle, nebbia)
function situazione(w) {
    const ic = (w.icon || "") + " " + (w.mood || "")
    const ore = (w.hours || []).slice(0, 6)
    const t = w.temp, day = w.day !== false
    if (/storm/.test(ic) || ore.some(h => /storm/.test(h.icon || ""))) return { chiave: "temporale", effetto: "lampi" }
    if (/snow/.test(ic)) return { chiave: "neve", effetto: "neve" }
    if (/shower|rain/.test(ic)) return { chiave: "pioggia", effetto: "pioggia" }
    if (ore.some(h => (h.rain || 0) >= 50 || /shower|rain/.test(h.icon || ""))) return { chiave: "pioggiaPresto", effetto: "pioggia" }
    if (/fog|mist/.test(ic)) return { chiave: "nebbia", effetto: "nebbia" }
    if ((w.wind || 0) >= 35) return { chiave: "vento", effetto: "vento" }
    if (t >= 32) return { chiave: "caldoForte", effetto: "sole" }
    if (t <= 0) return { chiave: "gelo", effetto: "neve" }
    if (t <= 7) return { chiave: "freddo", effetto: day ? "nuvole" : "stelle" }
    if (t >= 27) return { chiave: (w.humidity || 0) >= 75 ? "umido" : "caldo", effetto: "sole" }
    if (/clear|few-clouds/.test(ic)) return day ? { chiave: "bello", effetto: "sole" } : { chiave: "notteSerena", effetto: "stelle" }
    return { chiave: "nuvoloso", effetto: "nuvole" }
}

var ultima = ""
function consiglio(w, adesso) {
    const s = situazione(w)
    const extra = (STAGIONE[stagione(adesso || new Date())] || {})[s.chiave] || []
    const pool = FRASI[s.chiave].concat(extra)
    let f = pool[Math.floor(Math.random() * pool.length)]
    if (pool.length > 1 && f === ultima) f = pool[(pool.indexOf(f) + 1) % pool.length]
    ultima = f
    return { testo: f, effetto: s.effetto, chiave: s.chiave }
}
