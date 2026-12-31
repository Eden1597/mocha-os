.pragma library
.import "Lingua.js" as Lingua
// Mocha OS — un consiglio su cosa fare col tempo che fa (o che sta per fare).
// Si sceglie la situazione più importante, poi una frase a caso del suo gruppo (diversa dall'ultima),
// con frasi in più per la stagione.

var FRASI = {
    temporale: [Lingua.t("Temporale in arrivo: meglio un film sul divano."), Lingua.t("Lampi in vista: stacca le spine delicate e resta al riparo."),
                Lingua.t("Cielo nervoso oggi. Se devi uscire, fallo prima che arrivi."), Lingua.t("Tuoni in programma: è la giornata giusta per un libro."),
                Lingua.t("Temporale: niente bici e niente ombrelli leggeri, oggi vince il tetto.")],
    neve: [Lingua.t("Nevica! Sciarpa, guanti e scarpe che non scivolano."), Lingua.t("Neve fuori: una cioccolata calda ci sta tutta."),
           Lingua.t("Strade bianche: parti con calma e tieni le distanze."), Lingua.t("Fiocchi in arrivo. Se puoi, goditela dalla finestra.")],
    pioggia: [Lingua.t("Piove: porta l'ombrello, e magari scarpe impermeabili."), Lingua.t("Giornata da ombrello. Il caffè sotto un portico vale doppio."),
              Lingua.t("Pioggia in corso: è il momento perfetto per quella playlist tranquilla."), Lingua.t("Fuori piove: tieni la giacca col cappuccio a portata di mano."),
              Lingua.t("Piove e non smette: oggi si fanno le cose rimandate al chiuso.")],
    pioggiaPresto: [Lingua.t("Tra poco pioverà: se esci, porta l'ombrello."), Lingua.t("Pioggia nelle prossime ore: stendi i panni un'altra volta."),
                    Lingua.t("Esci adesso se devi: più tardi arriva la pioggia."), Lingua.t("Cielo che si carica: meglio un ombrello pieghevole in borsa.")],
    nebbia: [Lingua.t("Nebbia fitta: fari accesi e velocità bassa."), Lingua.t("Mondo ovattato stamattina: guida con prudenza."),
             Lingua.t("C'è nebbia: dai tempo alla giornata di schiarirsi.")],
    vento: [Lingua.t("Vento forte: occhio agli ombrelli e ai vasi sul balcone."), Lingua.t("Raffiche in giro: giacca chiusa e capelli legati."),
            Lingua.t("Ventoso oggi: non è la giornata per la bici leggera.")],
    caldoForte: [Lingua.t("Caldo intenso: bevi spesso ed evita il sole tra le 12 e le 17."), Lingua.t("Si scoppia: tende abbassate e acqua sempre vicina."),
                 Lingua.t("Giornata rovente: esci la sera, quando l'aria si calma."), Lingua.t("Caldo forte: crema solare e cappello se esci.")],
    caldo: [Lingua.t("Fa caldo: vestiti leggero e porta una bottiglia d'acqua."), Lingua.t("Bella calda: perfetta per un gelato."),
            Lingua.t("Giornata estiva: la sera all'aperto sarà piacevole."), Lingua.t("Caldo piacevole: maniche corte e via.")],
    gelo: [Lingua.t("Si gela: giacca pesante e attenzione al ghiaccio."), Lingua.t("Sotto zero: copri bene mani e orecchie."),
           Lingua.t("Freddo pungente: una tazza di tè prima di uscire aiuta."), Lingua.t("Gelo fuori: controlla il parabrezza prima di partire.")],
    freddo: [Lingua.t("Fa freddo: strati e una sciarpa."), Lingua.t("Aria fresca e frizzante: giacca vera, non quella leggera."),
             Lingua.t("Freddino oggi: perfetto per una zuppa calda."), Lingua.t("Fresco fuori: una passeggiata veloce sveglia più del caffè.")],
    bello: [Lingua.t("Ottimo per una passeggiata!"), Lingua.t("Giornata splendida: pranzo all'aperto?"), Lingua.t("Cielo limpido: è il giorno giusto per uscire un po'."),
            Lingua.t("Tempo perfetto per una corsa o un giro in bici."), Lingua.t("Sole e temperatura giusta: approfittane per staccare dallo schermo."),
            Lingua.t("Bella giornata: apri le finestre e cambia aria.")],
    notteSerena: [Lingua.t("Cielo sereno: stanotte si vedono le stelle."), Lingua.t("Notte limpida: domattina sarà fresca."),
                  Lingua.t("Notte calma e serena: buon momento per staccare e riposare."), Lingua.t("Fuori è tutto tranquillo: buonanotte!")],
    nuvoloso: [Lingua.t("Cielo grigio ma asciutto: uscire si può."), Lingua.t("Nuvole senza pioggia: giornata buona per sbrigare commissioni."),
               Lingua.t("Tempo coperto: una giacca leggera basta."), Lingua.t("Grigio fuori: accendi una luce calda e tieni il ritmo.")],
    umido: [Lingua.t("Aria molto umida: vestiti traspiranti."), Lingua.t("Umidità alta: il caldo si sente più del termometro.")]
}

var STAGIONE = {
    inverno: { bello: ["Sole d'inverno: vale la pena prenderne un po' a pranzo."], freddo: ["Freddo di stagione: è tempo di tè e coperte."],
               notteSerena: ["Notte d'inverno serena: farà freddo all'alba, copriti bene."] },
    primavera: { bello: ["Primavera piena: un giro al parco tra i fiori?", Lingua.t("Aria di primavera: finestre aperte e via.")],
                 pioggia: ["Pioggia di primavera: domani tutto sarà più verde."] },
    estate: { bello: ["Giornata estiva perfetta: un tuffo o un gelato?"], caldo: ["Serata estiva in arrivo: cena all'aperto?"],
              notteSerena: ["Notte d'estate: finestre aperte e stelle cadenti, forse."] },
    autunno: { bello: ["Sole d'autunno: passeggiata tra le foglie?", Lingua.t("Bella giornata d'autunno: ottima per un giro nei boschi.")],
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
