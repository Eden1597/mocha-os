<div align="center">

<br>

<img src="docs/immagini/logo.svg" width="88" alt="">

<h1>Mocha OS</h1>

Il sistema operativo di tutti i giorni, come il caffè.

<sub>Versione 1.3 · Basato su Fedora 45 e KDE Plasma 6.8 · GPL-3.0-or-later</sub>
<br>
<sub>Un progetto di <b>Cristiano Fareri</b></sub>

<br>

<img src="docs/immagini/isola.webp" width="100%" alt="Mocha Island si apre e passa da calendario a meteo, musica e comandi">

<br>
<br>

[L'obiettivo](#lobiettivo) &nbsp;·&nbsp; [Novità](#novità-della-13) &nbsp;·&nbsp; [Il desktop](#il-desktop) &nbsp;·&nbsp; [Aspetto](#aspetto-e-impostazioni) &nbsp;·&nbsp; [Strumenti](#gli-strumenti) &nbsp;·&nbsp; [Mocha AI](#mocha-ai) &nbsp;·&nbsp; [Mocha TV](#mocha-tv) &nbsp;·&nbsp; [Stato](#a-che-punto-è) &nbsp;·&nbsp; [Installazione](#installazione)

</div>

<br>

## L'obiettivo

Mocha OS vuole essere un sistema operativo alla portata di tutti: semplice, omogeneo, fatto per l'uso quotidiano. Il nome viene da qui. Il caffè è una cosa di tutti i giorni, e un sistema operativo dovrebbe esserlo allo stesso modo.

Per chi arriva su Linux per la prima volta, certe operazioni possono sembrare complicate. Mocha OS prova a renderle semplici:

- **Installare un'app:** si cerca nel Mocha Store, senza sapere da quale fonte arriva.
- **Far funzionare un dispositivo:** Driver mostra cosa è collegato e cosa manca, e installa con un clic.
- **Usare un programma per Windows:** doppio clic sul file. Una finestra lo installa, lo apre, lo toglie, e fa scegliere quali cartelle può vedere.
- **Capire un problema:** Salute dice come sta il PC e cosa sistemare. «Perché è lento?» e «Perché non si apre» rispondono con una frase.
- **Tornare indietro:** «Ripristina Mocha OS» rimette a posto Mocha OS o annulla gli ultimi aggiornamenti.

Sotto c'è Fedora, con i suoi pacchetti e i suoi aggiornamenti. Sopra, un desktop in cui ogni parte segue lo stesso stile.

È un progetto personale, in italiano, ancora in lavorazione.

<br>

## Novità della 1.3

- **Un solo layout.** Impostazioni, Store, Studio, menu, Hover e strumenti hanno la stessa disposizione: imparata una finestra, si sanno usare le altre.
- **Accesso e blocco uguali.** Stessa schermata all'accensione e quando si blocca il PC, con la foto o le iniziali dentro un anello che si muove mentre si scrive la password.
- **Sblocco continuo.** Dopo la password l'orologio vola in alto e diventa quello dell'isola.
- **Luce vera.** Ombre e bordi delle finestre seguono la luce dello sfondo: con la luna a destra, l'ombra cade a sinistra.
- **Hover più pulito.** Ha la stessa forma del menu, e si apre e si chiude senza scatti.
- **Dock e barre che scorrono.** Davanti a un'app ingrandita si ritirano verso il bordo, e tornano portandoci il mouse.
- **Mocha AI ridisegnata**, con le azioni pronte divise per argomento.
- **Mocha TV** apre direttamente il film scelto e riprende le serie da dove erano rimaste.

L'elenco completo, con rimozioni e correzioni, è nella [pagina della versione 1.3](https://github.com/Eden1597/mocha-os/releases/tag/v1.3).

<br>

## Il desktop

**Mocha Island** è la pillola nera al centro della barra. Di solito mostra l'ora. Quando parte un brano, un timer, un download o una registrazione cambia forma e lo fa vedere, e da lì si può anche rispondere a una notifica. Ogni avviso ha la sua icona animata: la batteria si svuota, la campanella dondola, la spunta si disegna. Un clic la apre su calendario, meteo, musica e comandi.

**Hover** si apre con <kbd>Alt</kbd> <kbd>Spazio</kbd>. Cerca app e file, anche dentro i documenti, fa i conti e capisce frasi come «ricordami domani alle 9 di…» o «spegni tra 30 min».

<img src="docs/immagini/hover.webp" width="100%" alt="Hover trova i documenti di un viaggio, poi prepara un timer di cinque minuti">

**Il menu** cambia durante la giornata: propone il documento lasciato a metà, il gioco o la musica di prima e le app che di solito si aprono a quell'ora.

**L'orologio** sulla scrivania ha dodici modelli, sei digitali e sei analogici. Quando scatta il minuto si muovono solo le cifre che cambiano.

**I widget** vanno dal meteo alla musica, dalle note al conto alla rovescia. Si adattano allo spazio che hanno e ognuno ha il suo stile, dal vetro al colore pieno.

<br>

## Accesso e blocco

<img src="docs/immagini/accesso.webp" width="100%" alt="La schermata di blocco: l'anello intorno alle iniziali cresce con la password, diventa rosso se è sbagliata, poi l'orologio sale verso l'isola">

A riposo restano l'ora e il meteo. Al primo movimento del mouse compare la password, e l'anello intorno alla foto o alle iniziali cresce a ogni lettera. Se è sbagliata torna indietro in rosso. Se è giusta, l'orologio sale e prende il suo posto nell'isola.

<br>

## Aspetto e impostazioni

<img src="docs/immagini/studio.webp" width="100%" alt="Mocha Studio, pagina Temi">

Il colore d'accento si prende dallo sfondo e arriva ovunque: icone, pulsanti, terminale, Firefox, Telegram, VS Code, Steam. Può anche seguire l'ora del giorno o la copertina del brano che sta suonando.

**I temi pronti** sono sette: Mocha, Caffè, Lago, Bosco, Oceano, Ciliegia e Mosaico. Ognuno mette insieme sfondo, colore, forma delle icone e suoni. Di giorno e di notte l'immagine resta la stessa, cambiano i colori. Se non piace, «Torna a com'era» rimette tutto a posto. Con «Crea un tema» se ne fa uno proprio, anche da una foto.

<img src="docs/immagini/impostazioni.webp" width="100%" alt="Impostazioni di Mocha OS, pagina Aspetto">

**Mocha Studio** raccoglie tutto quello che riguarda l'aspetto, con l'anteprima accanto. **Impostazioni** fa lo stesso per rete, Bluetooth, suono, schermi, energia, tastiera e stampanti. Le poche pagine che restano a KDE si aprono da lì.

Quando cambia lo sfondo o il tema, una lama di luce attraversa lo schermo e scopre quello nuovo.

Gli sfondi inclusi sono dodici, ognuno in sei colorazioni. Quelli vivi seguono il meteo: nuvole, pioggia, neve, stelle.

<br>

## Gli strumenti

<img src="docs/immagini/strumenti.webp" width="100%" alt="La finestra degli strumenti: da Salute a Pulizia, con la mappa del disco, poi Note e Acqua e pause">

I principali stanno in una finestra sola, con l'elenco a sinistra. Gli altri si trovano con Hover, scrivendo il nome.

**Salute** controlla spazio, velocità, copie dei file, driver e aggiornamenti, e sistema quello che può.

**Pulizia** elenca cosa si può togliere e disegna una mappa del disco: più grande il riquadro, più spazio occupa. Non cancella nulla da sola.

**Perché è lento?** risponde con una frase, poi mostra chi sta usando processore, memoria, disco e rete. Un programma si può mettere in pausa senza chiuderlo.

Tra gli altri:

| Strumento | A cosa serve |
|:--|:--|
| **Giornata** | Impegni, note e il lavoro lasciato a metà, in una pagina |
| **Dove eravamo** | Riapre finestre e file di un momento passato |
| **Incolla come…** | Incolla senza formattazione, su una riga, come tabella |
| **Perché non si apre** | Spiega il motivo quando un'app si chiude appena aperta |
| **Detta ovunque** | Si parla e il testo compare dove si sta scrivendo |
| **Sottotitoli dal vivo** | Scrive quello che si sente dal PC, senza salvarlo |
| **Cattura** | Foto, video, testo o colore dallo schermo, e una pagina intera in una sola immagine |
| **Custodia** | Copie cifrate dei file su un disco esterno |
| **Telefono** | Mostra lo schermo dell'iPhone e lo comanda con mouse e tastiera. Scambia foto, file e testo, senza app, e fa da webcam |
| **Il tuo Mocha in un file** | Salva aspetto e scrivania in un file, da riprendere su un altro PC |
| **Acqua e pause** | Ricorda di bere e di alzarsi, solo se lo si accende |
| **Mocha Store** | App di Fedora, Flathub e GitHub in un posto solo |

L'elenco completo, con ricerca e filtri, è in [docs/index.html](docs/index.html): va scaricato e aperto nel browser.

<br>

## Mocha AI

<img src="docs/immagini/ai.webp" width="100%" alt="Mocha AI accende Non disturbare e abbassa la luminosità">

Un assistente che risponde e agisce sul PC. I comandi semplici, come aprire un'app o accendere la luce notturna, funzionano anche senza connessione e senza un'IA collegata: sono nella colonna a sinistra, divisi per argomento.

Per il resto si sceglie il servizio da usare: Claude, ChatGPT, Gemini, Mistral, un modello sul proprio PC e altri. Serve il proprio account o la propria chiave. Chi non lo vuole può lasciarlo spento.

<br>

## Mocha TV

<img src="docs/immagini/tv.webp" width="100%" alt="Mocha TV con la fila dei giochi e quella dei servizi di streaming">

Giochi, streaming e video a tutto schermo, da usare con il controller dal divano. C'è una tastiera a schermo, e la ricerca dice su quale servizio si trova un film o una serie. Il film scelto parte da solo, le serie riprendono da dove erano rimaste. Acquisti e noleggi restano sempre da confermare a mano. Quando parte un gioco Steam il PC passa in modalità Gioco, poi torna com'era.

<br>

## Scorciatoie

<kbd>Meta</kbd> è il tasto Windows.

| Tasti | Cosa fa |
|:--|:--|
| <kbd>Alt</kbd> <kbd>Spazio</kbd> | Hover |
| <kbd>Meta</kbd> <kbd>I</kbd> | Impostazioni |
| <kbd>Meta</kbd> <kbd>X</kbd> | Mocha AI |
| <kbd>Meta</kbd> <kbd>Z</kbd> | Dove eravamo |
| <kbd>Meta</kbd> <kbd>Esc</kbd> | Perché è lento? |
| <kbd>Meta</kbd> <kbd>Shift</kbd> <kbd>V</kbd> | Incolla come… |
| <kbd>Meta</kbd> <kbd>Shift</kbd> <kbd>C</kbd> | Contagocce |

<br>

## A che punto è

Alcune parti sono state provate solo con dispositivi simulati e vanno considerate sperimentali:

- **Custodia**, non ancora provata con un disco esterno vero
- **Schermo e controllo dell'iPhone**: usati con un iPhone vero, ma su un solo PC con scheda video AMD. Senza un Bluetooth adatto si vede lo schermo e basta
- **Telefono**, per file, telecomando e webcam, e **Foto dell'iPhone**, non ancora provati con un telefono vero
- **Trasmetti alla TV**, non ancora provato con una TV
- **Film e serie** in Mocha TV: l'avvio diretto è stato provato, ma non su tutti i servizi
- **Programmi Windows**: mancano prove con molti installatori diversi. Lo spazio separato limita le cartelle, non è una protezione completa
- **Luce vera, Sblocco continuo e il nuovo accesso**: sono appena arrivati e hanno alle spalle quasi solo prove, non l'uso di tutti i giorni
- **Aggiornamento alla 1.3**: le prove si fanno in macchina virtuale. Mancano altri PC, più schermi e un PC che ha anche Windows

Non c'è ancora una ISO da scaricare. Le novità, giorno per giorno, sono nel [registro delle modifiche](CHANGELOG.md).

<br>

## Installazione

**Chi ha già Mocha OS** aggiorna con un file e un comando, senza reinstallare: sono nella [pagina della versione 1.3](https://github.com/Eden1597/mocha-os/releases/tag/v1.3). Vale dalla 1.0, dalla 1.1 e dalla 1.2.

**Per partire da zero** servono **Fedora 45** e **KDE Plasma 6.8**. I pacchetti si costruiscono dal repository:

```bash
sudo dnf install rpm-build systemd-rpm-macros
bash setup/pacchetto/costruisci-rpm.sh "$PWD"
sudo dnf install ./build/RPMS/noarch/mocha-os-1.3-1.fc45.noarch.rpm
```

Poi si esce e si rientra: al primo accesso Mocha OS si copia nella home. Aggiornamenti, disinstallazione e schermata di accesso sono spiegati in [INSTALL.md](INSTALL.md).

<details>
<summary><b>Com'è organizzato il codice</b></summary>

<br>

Quasi tutto è Python e QML.

| Cartella | Contenuto |
|:--|:--|
| `plasma/` | Barra, menu, widget, temi |
| `widgets/` | Parti comuni dei widget |
| `tools/` | Isola, Impostazioni, Mocha TV e gli altri strumenti |
| `studio/`, `accent/` | Mocha Studio e colore d'accento |
| `ai/` | Mocha AI |
| `store/` | Mocha Store |
| `auto/`, `modes/`, `guard/` | Automatismi e modalità |
| `kwin/` | Effetti e script delle finestre |
| `lockscreen/`, `login/` | Schermata di blocco e di accesso |
| `testata-finestre/` | Barra delle finestre e Luce vera |
| `setup/` | Pacchetti, ISO e script di sistema |

</details>

<br>

## Crediti e licenza

**Mocha OS è un progetto creato da Cristiano Fareri.** Copyright © 2026 Cristiano Fareri.

Si appoggia al lavoro di altri: KDE Plasma, Fedora, i colori e i cursori Catppuccin, le icone Colloid, FancyTasksNG, Panel Colorizer. Autori e licenze sono in [CREDITI.md](CREDITI.md).

Mocha OS non è fornito né assistito dal Progetto Fedora. La versione originale di Fedora® si scarica da [fedoraproject.org](https://fedoraproject.org/). Fedora è un marchio registrato di Red Hat, Inc.

Il codice è distribuito con licenza [GPL-3.0-or-later](LICENSE). Le parti prese da altri progetti restano dei loro autori, con la loro licenza.

<sub>Immagini e animazioni mostrano le finestre vere, riprese in una sessione di prova con dati di esempio.</sub>
