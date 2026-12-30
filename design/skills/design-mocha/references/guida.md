# Guida di stile di Mocha OS

Versione per chi scrive il codice. Quella per Cristiano: https://claude.ai/artifact/SadAvbHTbwJpYo91SyacfW
Stato: approvata da Cristiano il 22/12/2026. Sue scelte: titoli delle finestre 28, testo dei widget bianco puro, nessun tema chiaro per ora.

## Gusto di Cristiano

Gli piacciono (22/12/2026): Material Design, macOS, Dux Shell (duxlabs-dev), e i siti Autopilot, Baseline Studio, Dwell. Principio comune, da applicare senza copiarne l'aspetto:

- **Un protagonista per vista.** Il resto è più piccolo o più tenue.
- **Una griglia sola** per finestra o widget; il vuoto è voluto e sta tra i gruppi, non dentro.
- **Numero grande, etichetta piccola** quando c'è un dato da mostrare.
- **Vetro fuori, riquadri tonali dentro:** mai una seconda sfocatura dentro una finestra.
- **Icone di azione a linea, di un colore solo;** a colori solo le app e i file. In Impostazioni si usano i nomi `…-symbolic`: `Chip` e `Btn` le tingono da soli (accento, o `Theme.crust` se il fondo è d'accento).
- **Foto e copertine** a piena larghezza, con cornice di 1 pixel.
- **Titoli sottili (Light, da 48 in su)** solo a tutto schermo: Benvenuto, Mocha TV, Il tuo Mocha. Nelle finestre 28 Bold.
- Niente caratteri con le grazie nell'interfaccia.

## Colori (`Mocha/Theme.qml`)

È l'unico elenco dei colori: lo usano strumenti, Mocha Store e Mocha Studio (importano `Mocha` dalla cartella `mochaglass-tools/qml`). Un colore nuovo si aggiunge lì, mai scritto a mano nelle finestre. Widget e schermata di blocco non lo usano ancora.

| Ruolo | Valore |
| --- | --- |
| Accento | `Theme.accent` (widget: `Accent { id: acc }`, poi `acc.color`); mai un numero fisso |
| Testo | `Txt` (finestre #cdd6f4, widget bianco puro); su accento `Theme.crust` |
| Finestra | `Glass` (#181825 + 10% accento) |
| Riga, scheda interna | `Qt.rgba(1,1,1,0.05)`, col mouse `0.09` |
| Campo di testo, riquadro incassato | `Qt.rgba(0,0,0,0.25)`; campo attivo: bordo 2 `Theme.accent` |
| Binario di una barra | `Qt.rgba(1,1,1,0.08)`, barra `Theme.accent` |
| Riuscito / attenzione / errore | `Theme.green` / `Theme.peach` / `Theme.red` |

- Un solo pulsante `primary` per vista: l'azione che Cristiano farà più spesso. Se l'azione principale si ripete su ogni riga, nessuno è `primary`.
- `Theme.peach`: qualcosa non è riuscito ma si può rimediare (e la frase dice come). `Theme.red`: si perdono dati, o non c'è rimedio.
- Barra oltre il 90%: `Theme.red`, più le parole «quasi pieno». Valore sconosciuto: niente barra.
- Pulsante spento: opacità 0.45.
- Il colore non è mai l'unico segnale: sempre anche una parola o un'icona.
- Azione che cancella dati: testo `Theme.red` a riposo; pieno rosso solo nella conferma. `Btn { danger: true }` dà la scritta rossa; con `primary: true` il rosso pieno. Se non si annulla e non ha una domanda sua: `conferma: true`, e il primo clic chiede «Sicuro?» per 3 secondi.
- Non esiste un tema chiaro. «Vetro chiaro» cambia solo l'opacità di barra, dock e popup (0,42 notte, 0,32 alba e tramonto, 0,22 giorno).

## Superfici

| Elemento | Angolo | Opacità | Margini |
| --- | --- | --- | --- |
| Finestra di uno strumento | 32 | 0.76 con sfocatura (0.95 se manca) | `anchors.margins: 12`, `padding: 26` |
| Scheda che compare da sola | 24 (`Theme.radius`) | 0.76 con sfocatura (0.94 se manca) | `anchors.margins: 8`, `padding: 20` |
| Finestra con barra del titolo (Impostazioni, Store, Studio) | di KWin | 0.76 con sfocatura (piena se manca); barre interne nero 0.16 | |
| Widget | 26 (`Card`) | la decide `Card` | la decide `Card` |
| Riquadro grande interno | 20 | bianco 0.05 | 14 |
| Riga di elenco, campo | 16 | come sopra | 14 a sinistra, 10 a destra |
| Voce piccola selezionabile | 12 | trasparente; scelta = accento | 10 |
| Riga di elenco: alta 56, con una barra 84 | 16 | | |
| Pulsante, pillola | `height / 2` | | 16 ai lati |
| Barra di avanzamento | alta 5 o 6, angolo 3 | | |

**Sfondo sfocato** (Cristiano, 22/12/2026: «non semitrasparente, ma sfocato come kitty»). Dietro ogni finestra c'è la sfocatura vera di KWin, chiesta da `mochaglass-tools/sfocato.py`. `Glass` la attiva da solo e ne segue angoli e movimento; una superficie fatta a mano usa `vetri.aggiungi(rettangolo)`, una finestra intera `vetri.intera(finestra)`. `opacityLevel` vale solo quando la sfocatura manca: per cambiare quanto si vede lo sfondo si usa `velo`. Restano piene le viste a tutto schermo e l'isola (la sua opacità si sceglie nello Studio). I testi secondari non scendono sotto 0.72: ci pensa `Txt`. Nelle animazioni di apertura di KWin (`mochaglass-finestre`) dissolvenza, scala e spostamento finiscono insieme: se una finisce prima, la sfocatura si spegne a metà. Si controlla con `RALLENTA=6 foto.sh …`. Le foto della skill mostrano la sfocatura, ma con il desktop finto: l'ultima parola è del PC vero.

Ombra solo sulla superficie esterna (la mette `Glass` o `Card`). Bordo di 1 pixel bianco 0.08.

## Testi: misure

| Uso | `size` | Peso | `alpha` minimo |
| --- | --- | --- | --- |
| Titolo della finestra | 28 `display: true` | Bold | 1 |
| Titolo di una scheda che compare da sola (password, permessi, codici) | 20, centrato | Bold | 1 |
| Titolo di uno stato vuoto | 20 `display: true` | Bold | 1 |
| Titolo di sezione | 16 | Bold | 1 |
| Testo; nome di una riga | 14 | normale; DemiBold | 0.75 |
| Dettaglio | 13 o 12 | normale | 0.6 |
| Etichetta minuscola | 12 | normale | 0.6 |

Niente testi sotto 12 (Cristiano, 23/12/2026). Inter; titoli Inter Display; codici e chiavi JetBrains Mono. Numeri che cambiano: `font.features: { "tnum": 1 }`.
Distanze: 2, 4, 8, 12, 16, 20, 26. Elementi di una riga 12, blocchi di una finestra 16, titolo e sottotitolo 2.
App di altri (KDE e GNOME): pulsanti e campi con angoli da 10, come li disegna Darkly. Le misure di questa guida valgono per le finestre nostre.

Icona nell'intestazione 48, in una riga 26, in un pulsante 18. Interruttore sempre 48×28: `Interruttore` in `Mocha/`, non rifatto a mano.

Elenco da cui scegliere, cursore e campo di testo: `Scelta`, `Cursore` e `Campo` in `Mocha/`. Una pagina di Impostazioni non si disegna: si scrive in `tools/pagine/` e la disegna `Pagina.qml`.

## Layout unico (approvato da Cristiano il 30/12/2026)

Ogni schermata ha gli stessi cinque posti, sempre nello stesso ordine:

1. **Colonna** a sinistra: 236 px con le voci; 72 px nelle finestre strette; 64 px di sole icone nelle finestre piccole (menu, Hover, impostazioni rapide; 56 nell'isola). Voce scelta: fondo accento al 22%, scritta e icona d'accento. Mai piena.
2. **Testata:** titolo 28 Bold (20-22 nelle piccole) e una riga sotto; a destra i pulsanti della finestra.
3. **Protagonista:** un solo riquadro pieno d'accento per vista, con la cosa che serve adesso e i suoi pulsanti.
4. **Riquadri** tonali per tutto il resto.
5. **Piede:** azioni della pagina o suggerimenti.

Componenti: `Mocha/Cornice` (colonna, testata, piede), `Mocha/Protagonista`, `Mocha/Strumento` (radice di uno strumento dentro la finestra «Strumenti», vedi `ospite.py`), `MochaStile/Velo`. Nei widget: `fx/Colonnina` e `fx/Protagonista` di Studio, copiati; si cambia l'originale e si ricopia. Il blocco a riposo resta solo orologio.

## Struttura di una finestra

Altezza: quella del contenuto, con il componente `Altezza` (esempio in `Cleanup.qml`); mai più dello schermo meno 60. Gli elenchi che non ci stanno scorrono.

Intestazione (icona 48, titolo, sottotitolo che dice lo stato, `Chiudi` in alto a destra), contenuto, riga in basso alta 40 con l'esito a sinistra e le azioni secondarie a destra. Si sposta trascinando il fondo (`win.startSystemMove()`). Esc torna indietro di un passo, poi chiude. Se è in corso qualcosa che non va interrotto, la prima volta avvisa e la seconda chiude.

Esito riuscito: resta 5 secondi. Esito negativo: resta fino all'azione successiva.

Campi di testo: dentro ogni `TextInput` o `TextEdit` metti `Destro {}` (tasto destro: Taglia, Copia, Incolla, Seleziona tutto); nei campi di QtQuick.Controls `ContextMenu.menu: MenuTesto { campo: … }`. Non nell'isola: il menu uscirebbe dalla parte cliccabile. Una domanda breve si fa con `mt.py domanda`, non con kdialog.

Finestre con i controlli di Qt (Studio, Store): stile `MochaStile`, scelto con `QQuickStyle.setStyle`, mai con la variabile d'ambiente, che passerebbe ai programmi aperti da lì.

Tastiera: `Btn` e `Chiudi` prendono il fuoco con Tab, rispondono a Invio e Spazio e mostrano un bordo di 2 px. Esc deve chiudere anche col fuoco su un pulsante: usa `Shortcut { sequence: "Escape" }`, oppure i tasti su un elemento che contiene i pulsanti, mai su un elemento a parte.

## Animazioni

Sempre `Theme.ms(n)`; nei widget `n * Kirigami.Units.longDuration / 250`. Curva `Easing.OutCubic`.

| Momento | ms |
| --- | --- |
| Mouse sopra, pressione (scala 0.96) | 120 |
| Dissolvenza, cambio di stato | 180 |
| Spostamento | 240 |
| Apertura del contenuto | la fa `Glass` (240 e 340): non aggiungerne un'altra |
| Isola, menu, Impostazioni rapide | 460 larghezza, 420 altezza, `OutBack` overshoot 1.2 |

**Avvisi:** l'icona si anima una volta sola all'arrivo (`Segno.qml`). Per un avviso nuovo: `notify-send … -h string:x-mocha-segno:NOME`, con i nomi in `qml/segni.js` (successo, attenzione, errore, batteria, download, promemoria, timer, acqua, pausa…). Le icone delle altre app entrano intere, mai ridisegnate.

`OutBack` solo per isola e pannelli che nascono da una capsula. Cicli infiniti: `running` legato a «si vede».

## Testi: tono

Tu, prima persona quando Mocha lavora, sempre il passo dopo.

| Situazione | Sì | No |
| --- | --- | --- |
| Attesa | «Cerco nelle copie…» | «Caricamento in corso...» |
| Vuoto | «Ancora nessuna copia. Premi «Copia adesso».» | «Nessun elemento» |
| Errore | «Il PC non è in rete. Collegalo al Wi-Fi di casa e riprova.» | «Errore: connessione non disponibile!» |
| Pulsante | un verbo: «Apri la porta» | «OK» |
| Conferma leggera (si rimedia) | il pulsante diventa «Sicuro?» per 3 secondi | una finestra in più |
| Conferma che cancella dati | nome della cosa e conseguenza, fuoco su «Annulla» | «Sei sicuro?» |

«Virgolette», «…», virgola nei decimali (3,1 GB), niente esclamativi né emoji, maiuscola solo alla prima parola.
