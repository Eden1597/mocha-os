"""Simboli degli strumenti di Mocha OS, nello stile delle icone «✦» Mocha AI e «M» Impostazioni:
tessera scura, bordo e simbolo nel colore d'accento (icons.py li rigenera a ogni cambio d'accento).
Disegni originali su una griglia 64×64, area utile ~14–50. Ogni voce: nome icona -> SVG del simbolo,
con «A» al posto del colore d'accento."""

# tratto: linee arrotondate dello stesso spessore per tutti i simboli
L = 'fill="none" stroke="A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"'
T = 'fill="none" stroke="A" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
F = 'fill="A"'
SOFT = 'fill="A" fill-opacity="0.35"'

GLIFI = {
    # Appunti: cartellina con la molla e tre righe
    "mochaglass-appunti":
        f'<path d="M25 17 H21 a4 4 0 0 0 -4 4 V46 a4 4 0 0 0 4 4 H43 a4 4 0 0 0 4 -4 V21 a4 4 0 0 0 -4 -4 H39" {L}/>'
        f'<rect x="25" y="12" width="14" height="9" rx="3.5" {F}/><path d="M25 30 H39 M25 36.5 H39 M25 43 H33" {T}/>',
    # Cattura: gli angoli di un'inquadratura con l'obiettivo in mezzo
    "mochaglass-cattura":
        f'<path d="M15 24 V20 a5 5 0 0 1 5 -5 H24 M40 15 H44 a5 5 0 0 1 5 5 V24 M49 40 V44 a5 5 0 0 1 -5 5 H40 M24 49 H20 a5 5 0 0 1 -5 -5 V40" {L}/>'
        f'<circle cx="32" cy="32" r="7.5" {F}/>',
    # Mocha Store: un'app che scende nella tazza
    "mochaglass-store":
        f'<path d="M17 31 H42 V38 a10 10 0 0 1 -10 10 H27 a10 10 0 0 1 -10 -10Z" {L}/>'
        f'<path d="M42 34 h2.5 a4.7 4.7 0 0 1 0 9.4 H41" {T}/>'
        f'<path d="M29.5 12 V23 M24.5 18.5 l5 5 l5 -5" {L}/>',
    # Mocha Studio: pennello che dipinge una scia
    "mochaglass-studio":
        f'<path d="M47 15 L31 31" {L}/>'
        f'<path d="M30.5 30 c-6 -0.5 -11 3.5 -11.5 9 c-0.3 3.5 -2 5.5 -4.5 7 c8 2 17.5 -0.5 19 -8.5 c0.5 -3 -0.6 -6 -3 -7.5z" {F}/>'
        f'<circle cx="46" cy="44" r="3" {SOFT}/><circle cx="40" cy="50" r="2" {SOFT}/>',
    # Contagocce: pipetta con la goccia
    "mochaglass-colore":
        f'<path d="M24 40 L36 28" stroke="A" stroke-width="6" stroke-linecap="round"/>'
        f'<rect x="37" y="11" width="13" height="19" rx="6.5" transform="rotate(45 43.5 20.5)" {F}/>'
        f'<path d="M32 23 L41 32" {L}/>'
        f'<path d="M18.5 41 c0 0 -4.5 5.2 -4.5 8 a4.5 4.5 0 0 0 9 0 c0 -2.8 -4.5 -8 -4.5 -8z" {SOFT}/>',
    # Accento dalla musica: disco con una goccia di colore
    "mochaglass-accento-musica":
        f'<circle cx="29" cy="35" r="14" {L}/><circle cx="29" cy="35" r="4" {F}/>'
        f'<path d="M29 25.5 a9.5 9.5 0 0 1 9.5 9.5" {T} stroke-opacity="0.5"/>'
        f'<path d="M45 12 c0 0 -5 5.8 -5 9 a5 5 0 0 0 10 0 c0 -3.2 -5 -9 -5 -9z" {F}/>',
    # Attivita': schede impilate
    "mochaglass-attivita":
        f'<rect x="17" y="27" width="30" height="21" rx="5" {L}/>'
        f'<path d="M21 21 H43" {L} stroke-opacity="0.7"/><path d="M26 15.5 H38" {L} stroke-opacity="0.45"/>',
    # Uscita audio successiva: altoparlante e freccia
    "mochaglass-audio-prossima":
        f'<path d="M14 27 h6 l9 -8 v26 l-9 -8 h-6z" {F}/>'
        f'<path d="M36 32 H50 M44 26 l6 6 l-6 6" {L}/>',
    # Benvenuto: sole che sorge
    "mochaglass-benvenuto":
        f'<path d="M20 42 a12 12 0 0 1 24 0z" {F}/><path d="M13 47 H51" {L}/>'
        f'<path d="M32 15 v5 M18 22 l3.5 3.5 M46 22 l-3.5 3.5 M12.5 35 h4.5 M47 35 h4.5" {L}/>',
    # Dove eravamo: orologio con freccia indietro
    "mochaglass-dove":
        f'<path d="M17.5 26 A16 16 0 1 1 16 32" {L}/><path d="M12 22 l5.5 4.5 l4.5 -5.5" {L}/>'
        f'<path d="M32 23 V32 L38 36" {L}/>',
    # Mocha Giochi: controller
    "mochaglass-giochi":
        f'<path d="M21 22 h22 c6 0 9 4 10 10 l1.5 9 c0.8 4.5 -4.2 7.2 -7.4 4 L42 40 H22 l-5.1 5 c-3.2 3.2 -8.2 0.5 -7.4 -4 L11 32 c1 -6 4 -10 10 -10z" {L}/>'
        f'<path d="M22 28 v8 M18 32 h8" {T}/><circle cx="40" cy="29.5" r="2.3" {F}/><circle cx="45" cy="34.5" r="2.3" {F}/>',
    # Il tuo Mocha (l'anno in breve): coppa
    "mochaglass-iltuomocha":
        f'<path d="M22 14 H42 V26 a10 10 0 0 1 -20 0z" {F}/>'
        f'<path d="M22 18 h-5 a5 6 0 0 0 6 10 M42 18 h5 a5 6 0 0 1 -6 10" {T}/>'
        f'<path d="M32 36 V44 M23 49 H41" {L}/>',
    # Controllo iPhone: telefono
    "mochaglass-iphonepad":
        f'<rect x="21" y="12" width="22" height="40" rx="6" {L}/><path d="M28 45 H36" {L}/>',
    # Mocha Lens: lente con scintilla
    "mochaglass-lens":
        f'<circle cx="28" cy="28" r="12" {L}/><path d="M37 37 L48 48" stroke="A" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M28 20.5 c0.6 4.4 2.1 5.9 6.5 6.5 c-4.4 0.6 -5.9 2.1 -6.5 6.5 c-0.6 -4.4 -2.1 -5.9 -6.5 -6.5 c4.4 -0.6 5.9 -2.1 6.5 -6.5z" {F}/>',
    # Salute: cuore attraversato dal battito
    "mochaglass-salute":
        f'<path d="M32 48 C20 40 13.5 33.5 13.5 26 a9 9 0 0 1 18.5 -3 a9 9 0 0 1 18.5 3 C50.5 33.5 44 40 32 48z" {L}/>'
        f'<path d="M22 31 h5 l3.5 -6 l4 11 l2.5 -5 h5" {T}/>',
    # Perche' e' lento?: tachimetro
    "mochaglass-lento":
        f'<path d="M15 41 A17 17 0 1 1 49 41" {L}/><path d="M32 41 L24 30" {L}/><circle cx="32" cy="41" r="3.5" {F}/>'
        f'<path d="M20 21 l2 2 M44 21 l-2 2 M32 16 v3" {T}/>',
    # Mixer audio: tre cursori
    "mochaglass-mixer":
        f'<path d="M20 15 V49 M32 15 V49 M44 15 V49" {T} stroke-opacity="0.45"/>'
        f'<rect x="15" y="34" width="10" height="7" rx="3.5" {F}/><rect x="27" y="20" width="10" height="7" rx="3.5" {F}/>'
        f'<rect x="39" y="28" width="10" height="7" rx="3.5" {F}/>',
    # Note veloci: foglietto con l'angolo piegato
    "mochaglass-note":
        f'<path d="M18 14 H39 L46 21 V48 a2 2 0 0 1 -2 2 H18 a2 2 0 0 1 -2 -2 V16 a2 2 0 0 1 2 -2z" {L}/>'
        f'<path d="M23 27 H39 M23 34 H39 M23 41 H32" {T}/>',
    # Oggi: pagina del calendario con il giorno evidenziato
    "mochaglass-oggi":
        f'<rect x="14" y="17" width="36" height="32" rx="6" {L}/><path d="M14 26 H50" {L}/><path d="M23 13 v7 M41 13 v7" {L}/>'
        f'<rect x="33" y="33" width="10" height="9" rx="2.5" {F}/>'
        f'<circle cx="22" cy="37.5" r="1.8" {SOFT}/><circle cx="27.5" cy="37.5" r="1.8" {SOFT}/>',
    # Pulizia: scopa e scintilla
    "mochaglass-pulizia":
        f'<path d="M45 13 L33 31" {L}/>'
        f'<path d="M28 28 l10 6.5 l-3.5 5.5 c-2.5 4 -8 8 -14 9.5 l-6 -4 c3 -5.5 5 -11 8.5 -15z" {F}/>'
        f'<path d="M45.5 37 c0.5 3.5 1.7 4.7 5.2 5.2 c-3.5 0.5 -4.7 1.7 -5.2 5.2 c-0.5 -3.5 -1.7 -4.7 -5.2 -5.2 c3.5 -0.5 4.7 -1.7 5.2 -5.2z" {SOFT}/>',
    # Riepilogo della settimana: barre
    "mochaglass-riepilogo":
        f'<rect x="16" y="33" width="8" height="15" rx="3" {SOFT}/><rect x="28" y="24" width="8" height="24" rx="3" {F}/>'
        f'<rect x="40" y="15" width="8" height="33" rx="3" {F}/>',
    # Schermi: due monitor
    "mochaglass-schermi":
        f'<rect x="12" y="18" width="24" height="17" rx="3.5" {T} stroke-opacity="0.55"/>'
        f'<rect x="24" y="24" width="28" height="19" rx="3.5" {L}/><path d="M38 43 V49 M32 49 H44" {L}/>',
    # Tempo d'uso: clessidra
    "mochaglass-tempo":
        f'<path d="M20 14 H44 M20 50 H44" {L}/>'
        f'<path d="M23 14 c0 10 9 12 9 18 c0 6 -9 8 -9 18 M41 14 c0 10 -9 12 -9 18 c0 6 9 8 9 18" {T}/>'
        f'<path d="M26.5 46 c1.5 -4 5.5 -6 5.5 -8 c0 2 4 4 5.5 8z" {F}/>',
    # Testo rapido: righe di testo con il cursore
    "mochaglass-testo":
        f'<path d="M15 21 H39 M15 30 H33 M15 39 H27" {L}/><path d="M44 17 V47 M40 17 H48 M40 47 H48" {T}/>',
    # Incolla come: foglio degli appunti con la freccia
    "mochaglass-incolla":
        f'<rect x="15" y="17" width="26" height="32" rx="5" {L}/><path d="M23 17 V13 H33 V17" {L}/>'
        f'<path d="M30 33 H50 M43 26 L50 33 L43 40" {T}/>',
    # Ponte rapido: telefono e schermo uniti da un arco
    "mochaglass-ponte":
        f'<rect x="12" y="27" width="13" height="23" rx="4" {L}/><rect x="34" y="31" width="19" height="14" rx="3.5" {L}/><path d="M39 50 H48" {L}/>'
        f'<path d="M18.5 21 C22 11 38 11 43 23 M37 19.5 L43.4 24 L46.5 17" {T}/>',
    # Sottotitoli: riquadro con due righe di testo
    "mochaglass-sottotitoli":
        f'<rect x="12" y="17" width="40" height="30" rx="8" {L}/><path d="M20 33 H33 M38 33 H44 M20 40 H27 M32 40 H44" {T}/>',
    # Detta ovunque: microfono e cursore del testo
    "mochaglass-detta":
        f'<rect x="19" y="12" width="13" height="23" rx="6.5" {F}/><path d="M14 30 a11.5 11.5 0 0 0 23 0 M25.5 42 V50 M19 50 H32" {L}/>'
        f'<path d="M42 17 h3 m3 0 h-3 V47 m-3 0 h3 m3 0 h-3" {T}/>',
    # Cattura lunga: pagina che continua, con la freccia
    "mochaglass-cattura-lunga":
        f'<rect x="19" y="11" width="26" height="42" rx="6" {L}/><path d="M26 20 H38 M26 26 H38 M32 32 V45 M27 40 L32 45 L37 40" {T}/>',
    # Trasmetti: schermo con le onde
    "mochaglass-trasmetti":
        f'<rect x="12" y="15" width="40" height="28" rx="7" {L}/><path d="M24 50 H40 M20 32 A9 9 0 0 1 27 37 M20 25 A16 16 0 0 1 34 37" {T}/><circle cx="20" cy="37" r="2.4" {F}/>',
    # Foto dell'iPhone: telefono con un paesaggio
    "mochaglass-foto-iphone":
        f'<rect x="20" y="12" width="24" height="40" rx="6" {L}/><path d="M21 42 L29 33 L34 38 L38 34 L43 39" {T}/><circle cx="36" cy="24" r="3" {F}/>',
    # Custodia: scudo con la freccia che torna indietro
    "mochaglass-custodia":
        f'<path d="M32 13 L49 19 V31 C49 41 42 48 32 52 C22 48 15 41 15 31 V19 Z" {L}/>'
        f'<path d="M25 33 a7.5 7.5 0 1 0 3 -6 M28 21.5 V27.5 H34" {T}/>',
    # Ripristina: freccia che torna indietro attorno a un punto
    "mochaglass-ripristina":
        f'<path d="M17 24 a17 17 0 1 1 -1.5 13 M16 13 V25 H28" {L}/><circle cx="32" cy="32" r="4" {F}/>',
    # Mocha OS Tools: chiave inglese
    "mochaglass-tools":
        f'<path d="M41.5 13.5 a10 10 0 0 0 -12 13 L14.5 41.5 a4.2 4.2 0 0 0 6 6 L35.5 32.5 a10 10 0 0 0 13 -12 l-6.5 6.5 l-5 -1.5 l-1.5 -5z" {F}/>',
    # Mocha TV: televisore con antenne
    "mochaglass-tv":
        f'<rect x="13" y="22" width="38" height="25" rx="5" {L}/><path d="M25 13 L32 21 L39 13" {T}/>'
        f'<path d="M26 51 H38" {L}/>',
    # Mocha Windows: finestra a quattro riquadri
    "mochaglass-windows":
        f'<rect x="15" y="15" width="15" height="15" rx="3" {F}/><rect x="34" y="15" width="15" height="15" rx="3" {SOFT}/>'
        f'<rect x="15" y="34" width="15" height="15" rx="3" {SOFT}/><rect x="34" y="34" width="15" height="15" rx="3" {F}/>',
    # Driver: chip con i piedini e un segno di spunta
    "mochaglass-driver":
        f'<rect x="19" y="19" width="26" height="26" rx="5" {L}/>'
        f'<path d="M25 14 V19 M32 14 V19 M39 14 V19 M25 45 V50 M32 45 V50 M39 45 V50 '
        f'M14 25 H19 M14 32 H19 M14 39 H19 M45 25 H50 M45 32 H50 M45 39 H50" {T}/>'
        f'<path d="M26 32.5 L30.5 37 L38.5 28" {L}/>',
    # Acqua e pause: bicchiere d'acqua con la goccia
    "mochaglass-benessere":
        f'<path d="M18 23 L21.5 48 a4 4 0 0 0 4 3.5 H38.5 a4 4 0 0 0 4 -3.5 L46 23 Z" {L}/>'
        f'<path d="M21.5 35 c3.5 -2.6 7 -2.6 10.5 0 c3.5 2.6 7 2.6 10.5 0 L41 47.5 a2.5 2.5 0 0 1 -2.5 2 H25.5 a2.5 2.5 0 0 1 -2.5 -2 Z" {SOFT}/>'
        f'<path d="M32 8 c0 0 -4 4.6 -4 7.2 a4 4 0 0 0 8 0 c0 -2.6 -4 -7.2 -4 -7.2z" {F}/>',
}
