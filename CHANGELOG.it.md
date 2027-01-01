# Changelog

Tutte le modifiche di Mocha OS, dalla più recente. Ogni giorno di lavoro è una versione. English: [CHANGELOG.md](CHANGELOG.md).

## 1.4.1 — 2 gennaio 2027

### Finestre

- **Il desktop non si chiude più** quando si apre o si sposta una finestra con gli sfondi che hanno un sole o una luna, come Colline al tramonto. Il difetto era nella cornice delle finestre della 1.3 e della 1.4.
- **Aggiornamenti:** chi passa dalla 1.4 tiene barra e dock come li ha messi.

## 1.4 — 1 gennaio 2027

### Mocha OS in sei lingue

- **Italiano, inglese, spagnolo, tedesco, francese e portoghese brasiliano.** Mocha OS parte nella lingua del sistema, o in inglese se non è una di queste sei.
- **La lingua si sceglie** nel Benvenuto o in Impostazioni, Sistema. Finestre, isola, menu e widget cambiano subito, senza chiudersi; schermata di blocco, accesso, avvio e programmi di KDE dal prossimo accesso.
- **Tutto segue la lingua scelta:** finestre, isola, widget, Hover, menu, avvisi, schermata di blocco, schermata di accesso, menu di avvio, accensione e spegnimento.
- **Hover e Mocha AI** capiscono i comandi scritti in ognuna delle sei lingue. Anche «Detta ovunque» e l'orologio «in parole» le usano.
- **Date, ore, decimali e misure** sono scritti come si usa nel Paese scelto.
- **La barra delle finestre** parla la stessa lingua, compresi gli avvisi di «mocha-barra».

### Driver

- **Tre viste:** quelli per il tuo PC, l'elenco di tutti i driver con i filtri, e le alternative della comunità, con che cosa sono, perché esistono e a che cosa stare attenti.

### Installazione

- **Un solo comando:** chi ha già Fedora KDE scarica e installa Mocha OS dal terminale, in sei lingue. L'aspetto di prima viene messo da parte. Lo stesso comando aggiorna chi ha già Mocha OS.
- **Requisiti nella guida:** minimi e consigliati, con la memoria misurata.
- **Il Benvenuto** compare già al primo accesso, non dal secondo.

### Pacchetto

- **Le licenze complete** di KDE e Catppuccin sono dentro il pacchetto.
- **Guida, crediti e diario** ci sono in inglese e in italiano.

### Correzioni

- **Isola:** quando un file ha tante conversioni, i pulsanti vanno su una riga loro e non tagliano più il testo.
- **Custodia:** il pulsante per riavere un file ora si chiama «Ripristina».
- **Strumenti:** il pulsante in alto a sinistra apre la Giornata anche nelle altre lingue.
- **Meteo:** testo e giorni seguono subito la lingua scelta. Prima potevano restare nell'altra fino a mezz'ora.
- **Check-up:** sui PC con processore AMD non segnala più «mcelog», che serve solo agli Intel.

## 1.3 — 30 dicembre 2026

### Dock e barre

- **La dock e le barre in alto scorrono** verso il bordo quando un'app è ingrandita, e tornano allo stesso modo. Prima sparivano di netto.
- **La dock si ritira anche se un'app chiede la tua attenzione.** Prima restava sopra l'app ingrandita.

### Accesso e utenti

- **La schermata di accesso è uguale a quella di blocco.** Dopo la password l'orologio va verso l'isola, senza più la scritta «Mocha OS».
- **Anello vivo:** le icone degli utenti hanno la forma scelta per le icone delle app e un filo di luce che si allunga a ogni lettera della password. Se è sbagliata il filo diventa rosso, torna all'inizio e riprende il suo colore.
- **Senza foto ci sono le iniziali,** al posto dell'omino grigio.
- **Dopo una password sbagliata** il primo Invio con quella giusta funziona sempre, anche su un PC lento.
- **Se la schermata di accesso ha un guasto** si apre da sola quella normale di KDE. Prima poteva restare solo lo sfondo.
- **In Impostazioni, Sistema** c'è scritto chi ha creato Mocha OS: Cristiano Fareri.

### Una sola forma per tutto

- **Gli strumenti si aprono in una finestra sola,** con la stessa disposizione delle Impostazioni. Se chiudi mentre uno sta lavorando, finisce e ti avvisa.
- **Menu, Hover, Impostazioni rapide, isola, Store, Studio e Benvenuto** seguono la stessa disposizione.
- **Hover ha la forma del menu** e si apre senza lampo. Le righe dei risultati non si sovrappongono più.
- **Luce vera:** con gli sfondi che hanno una luce, le ombre delle finestre cadono dalla parte giusta. Funziona anche sui PC installati dalla ISO, dove prima non partiva.
- **Sblocco continuo:** l'orologio della schermata di blocco diventa quello dell'isola e le finestre tornano al loro posto.
- **Tolte da Studio** tre regolazioni che non facevano più niente: pulsanti di accensione del menu, opacità delle schede, opacità della selezione di Hover.

### Mocha AI

- **Stessa forma del resto:** a sinistra la conversazione e le azioni pronte divise per argomento, con la ricerca. In basso si scrive, da qualunque pagina.
- **Si può ricominciare** una conversazione da capo, senza chiudere la finestra.
- **Impostazioni più chiare:** in alto che IA usi, sotto una riga per scelta, chiave e modello. Ora la chiave si può togliere e il modello può tornare automatico.
- **Se cambi IA** mentre la finestra è aperta, se ne accorge da sola.

### Mocha TV

- **Il film scelto riparte da solo:** TMDB aveva cambiato la sua pagina e si apriva sempre la ricerca. Ora c'è anche una seconda fonte.
- **Le serie ripartono da dove eri:** si apre la pagina della serie e si preme «Riprendi», mai il primo episodio dell'elenco.

### Meno lavoro per il PC

- **Lo sfondo vivo pesa circa la metà, o meno:** con la pioggia da 76% a 40% di un core, con la neve da 88% a 29%, con le nuvole da 25% a 15%. Anche la scheda grafica lavora molto meno.
- **Un servizio in meno:** a guardare quali app sono aperte ora ci pensa uno solo, per Modalità Gioco e profili insieme.
- **Posta e calendario** usano meno memoria: tolti quattro account vuoti mai configurati.
- **L'isola** carica il calendario solo quando lo apri o se mostra il prossimo impegno, e non si blocca più se il desktop è fermo.
- **Il widget Musica** non dà più errori quando un brano non ha il testo.
- **A monitor spenti lavora quasi niente:** l'orologio della schermata di blocco si ferma, l'isola controlla più di rado e le impostazioni rapide aspettano che torni.
- **Isola e automatismi** pesano da tre a quattro volte meno anche mentre usi il PC: non rileggono più tutti i programmi aperti ogni pochi secondi.
- **Il controllo degli aggiornamenti** si fa una volta sola per tutti gli strumenti che lo mostrano: prima ognuno lo ripeteva, con 440 MB di memoria ogni volta. «Controlla ora» ricontrolla sempre.
- **KDE Connect** non tiene più il Bluetooth in ricerca continua: usa il Wi-Fi.
- **Le impostazioni rapide** si aprono in modo più fluido, come il menu.

### Strumenti più chiari

- **«Testo rapido» ora si chiama «Frasi pronte»,** «Mixer delle app» è «Mixer audio» e le scorciatoie dicono «Windows» invece di «Meta». I nomi vecchi funzionano ancora nella ricerca.
- **Impostazioni:** «Sottotitoli dal vivo» è in Suono; «Trasmetti alla TV», «Cattura» e «Cattura lunga» sono in Schermi.
- **Menu più corto:** fuori le voci tecniche in inglese come Btrfs Assistant. Restano installate.

- **Widget:** le scritte secondarie più tenui ora si leggono meglio.

### Installazione

- **La chiavetta si avvia prima:** non rifà più a ogni avvio un lavoro che lasciava lo schermo nero per 22 secondi.
- **I PC con 3 GB di memoria** si possono installare davvero: prima l'installatore li rifiutava pur dicendo che bastavano.
- **Nel dock l'installatore ha un'icona sola,** e mentre installi non compare più il consiglio sui driver.
- **La schermata di accesso** segue sempre il tuo colore: a volte restava lilla, anche appena installato Mocha OS.
- **Chi installa Mocha OS e non usa il calendario** ha circa 120 MB di memoria liberi in più: posta e promemoria si accendono da soli la prima volta che apri Merkuro.
- **Se dopo un'interruzione di corrente non si avvia,** la guida di installazione spiega come rimediare: i file restano al loro posto.
- **Chi aggiorna dalla 1.0** trova le pillole che si ritirano e nessun resto dei servizi tolti.

## 0.11 — 29 dicembre 2026

### Tutto lo schermo alle app

- **Le tre pillole si ritirano** quando un'app è ingrandita, a schermo intero o ci passa sotto: l'app usa anche lo spazio in alto. Si riaffacciano portando il mouse sul bordo in alto, con lo sfondo pieno come l'isola.
- **A schermo intero (giochi, film, desktop remoto) il bordo resta all'app:** nessuna pillola torna col mouse. L'isola mostra solo volume, avvisi urgenti e attività nuove, per qualche secondo.
- **Per tornare a prima:** Mocha Studio › Pannelli e dock › Visibilità › «Sempre visibile».

### Widget Musica

- **Spotify suona subito:** scegli un brano, un album o un artista dalla ricerca e parte in sottofondo, senza aprire la finestra. Prima mostrava solo la sua ricerca. Se il brano non si trova, si apre la ricerca di Spotify come prima.
- **La ricerca resta anche mentre suona:** nel widget grande c'è una lente nell'angolo in alto a destra. Prima spariva appena partiva la musica.
- **Per trovarlo** il widget manda titolo e artista a ListenBrainz e, se serve, a Deezer, Spotify e MusicBrainz. Non serve collegare l'account.

## 0.10 — 25 dicembre 2026

### Strumenti nuovi

- **Giornata** prende il posto di «Oggi»: impegni, note, tempo d'uso e «Riprendi» in un posto solo.
- **Salute** riunisce controlli, driver, punti di ripristino e copie. **«Perché non si apre»** cerca il motivo quando un'app non parte.
- **Cattura** (Windows + Alt + C): foto, video, testo, pagina intera e colore. **Appunti:** quello che hai copiato e le frasi pronte. **Schermi** ha una finestra sua.
- **Detta ovunque** (Windows + Alt + D): parli e il testo compare dove stai scrivendo.
- **Telefono:** ci trascini i file, li mandi anche dal tasto destro e lo usi come webcam con lo sfondo sfocato. Il driver della webcam si installa solo se lo vuoi.
- **Il tuo Mocha in un file:** salvi aspetto e scrivania, e li riprendi su un altro PC.
- **Menu più corto:** gli altri strumenti si trovano dentro questi e con Hover.

### Finestre e scrivania

- **Testata delle finestre:** icona, nome dell'app e tre pulsanti tondi, con lo stesso vetro del resto. Per la barra di prima: `mocha-barra darkly`.
- **Apertura e chiusura delle finestre:** niente lampo e niente finestra che ricompare.
- **Tutto si usa anche da tastiera** e le scritte seguono la grandezza del testo scelta in Impostazioni.
- **Calendario:** Merkuro. **Promemoria** che si ripetono.
- **Uscita, riavvio e spegnimento** durano circa 5 secondi in meno. Se lo spegnimento è lento, una frase dice cosa succede.
- **Con il disco pieno** si riesce comunque a entrare, e un avviso arriva prima.

### Correzioni

- **La schermata di accesso** non mette più nella password lo spazio che la sveglia. La password scritta subito dopo il risveglio non va persa.
- **Dopo il primo accesso** Alt+Spazio e le altre scorciatoie continuano a funzionare.
- **Senza Internet** il meteo non fa più aspettare.
- **Sfondi con #, ? o % nel nome** funzionano.
- **Il volume** non compare più due volte e **il Contagocce** legge il colore giusto.
- **La Custodia** funziona anche sui PC appena installati.
- **Quando lo schermo si blocca** il risparmio energetico si accende da solo soltanto a batteria.

## 0.9 — 24 dicembre 2026

### Programmi Windows

- **Una finestra sola:** mostra i programmi Windows installati, con Apri, Apri cartella e Disinstalla. Ci trascini un .exe, un .msi o uno .zip per installarlo o usarlo subito. È nel menu, in Hover e in Impostazioni › App.
- **Niente terminale:** su un PC nuovo il pulsante «Attiva» scarica Wine e chiede la password.
- **Disinstalla funziona davvero:** controlla che il programma sia sparito e, se resta la sua cartella, propone di spostarla nel Cestino. C'è anche col tasto destro nel menu e nel dock.
- **Cartella dei programmi a portata di mano:** «Programmi Windows» nella barra laterale di Dolphin e disco P: nelle finestre Apri e Salva di Windows, accanto a «Le tue cartelle» (D:) con Scaricati, Scrivania e le altre.
- **Cartelle permesse:** di serie vedono Scrivania, Scaricati, Documenti, Immagini, Musica e Video. Il resto della cartella personale e gli altri dischi per loro non esistono. Possono ancora usare Internet e vedere le finestre di alcune app meno recenti.
- **I file .iso, .zip e gli altri** restano alle app di Mocha OS: un programma Windows non può più prenderseli.
- **La prima volta chiede:** da dove viene il file, chi dice di averlo fatto e, quando c'è, il programma equivalente per Linux.

### Hover

- **Programmi Windows anche da Hover:** un file .exe o .msi si apre con la finestra «Programmi Windows» e il suo avviso, come da Dolphin. Prima dava un errore.
- **Menu del tasto destro:** si chiude insieme a Hover e si vede intero anche con un solo risultato. Il clic che lo chiude non apre più il file che c'è sotto.
- **Niente testo deformato** quando la finestra cambia misura.

### Temi fatti da te

- **«Crea un tema» in Mocha Studio > Temi:** scegli nome, sfondo (uno dei nostri o una tua foto), colori dello sfondo, accento, forma delle icone e suoni, e vedi subito giorno e notte.
- **Una foto basta:** la notte (o il giorno) si ricava dalla stessa immagine. Se vuoi puoi scegliere una seconda foto.
- **I tuoi temi compaiono prima di quelli pronti** e si possono modificare o eliminare. Quelli pronti restano come sono.
- **«Torna a com'era»** ritrova lo sfondo di prima anche se la sua copia non c'è più, quando l'originale è rimasto.
- **«Salva e applica» mette subito il tuo sfondo:** prima, con un tema appena creato, poteva restare quello vecchio. Mentre un tema si applica, Mocha Studio rimanda la preparazione degli altri.

### Come nella presentazione

- **Barra e dock:** in alto restano le tre pillole (menu, isola, notifiche e icone). Il dock ha le proporzioni della presentazione in una misura più contenuta. Le misure si cambiano in Studio.
- **Icone della barra sempre leggibili:** se dietro è chiaro diventano scure, se è scuro tornano chiare. Seguono lo sfondo, il giorno e la notte e la finestra che ci passa sotto. Se in Studio scegli tu il colore, resta quello.
- **Isola più grande con musica, timer e download**, piccola quando mostra solo l'ora. Si riduce da sola solo quando sotto c'è una finestra.
- **«Incolla come…»** riconosce le tabelle e le incolla vere, per esempio in Writer.
- **Ricerca nei documenti:** sotto al file si legge la frase trovata. Con il pulsante accanto si apre la sua cartella.
- **Modalità Gioco da sola:** quando parte un gioco si accende e dice cosa ha cambiato, poi torna tutto come prima.
- **Attività** mostra le app che sta aprendo e **«Dove eravamo»** ricorda anche dov'erano le finestre.
- **Finestre di Mocha OS:** quando le chiudi si allontanano verso il fondo.
- **Menu di avvio:** si vedono più voci e, quando non ci stanno tutte, compare la barra di scorrimento.
- **Cambio tema più rapido:** circa 5 secondi invece di 9 e mezzo.
- **PC appena installati:** sfondo «Curva di luce» e colore pesca, anche nell'avvio e nell'installatore. Con un altro sfondo il colore lo decide lui. Dock con le app della presentazione, isola con la sola ora e un solo widget, l'orologio in alto a sinistra. Meteo, musica e gli altri si aggiungono da Studio. Sugli schermi piccoli il dock si riduce in proporzione. Al primo avvio la schermata di accesso non si blocca più, il «Buongiorno» non copre più il Benvenuto, Alt+Spazio apre sempre Hover e la finestra della password è sempre quella di Mocha OS.

### Mocha AI anche senza un'IA

- **Azioni pronte:** musica, file, Wi-Fi, app, stato del PC, meteo e molte altre funzionano senza collegare un'IA. Le stesse valgono in Hover. Con F1 Mocha AI mostra l'elenco.
- **Capisce anche le frasi imprecise:** «copia la fattura in Scaricati» cerca il file da solo e, se ne trova più d'uno, chiede quale. I file si possono trascinare nella finestra.
- **Niente sorprese:** quello che non si può recuperare chiede conferma, un file con lo stesso nome non viene sostituito senza chiedere e «annulla» rimette a posto l'ultima copia.

### Meno KDE in vista

- **Finestre dei permessi in stile Mocha:** condivisione dello schermo, permessi delle app, password del Wi-Fi e abbinamento Bluetooth. Se la nostra finestra non parte, risponde quella di KDE.
- **Studio e Store** usano interruttori, menu e cursori di Mocha. Le domande di «Converti immagini», «Condividi» e degli strumenti PDF sono in una scheda Mocha.
- **Tasto destro nei campi di testo:** Taglia, Copia, Incolla e Seleziona tutto.
- **Dock, menu di Dolphin e Kate in italiano.** Kate era a metà in inglese perché il pacchetto non porta la traduzione: la nostra si toglie da sola quando arriva quella vera.

### Più difficile sbagliare

- **«Sicuro?» prima di cancellare** note da fare, testi pronti, sessioni, chiavi e telefoni collegati. Un doppio clic non basta a confermare.
- **Tastiera:** Tab, Invio ed Esc funzionano in tutte le finestre degli strumenti.
- **Avvisi che dicono cosa fare:** senza Internet, con un PDF protetto o con una cartella in cui non si può scrivere. Se manca un programma c'è il pulsante «Installa».
- **Colore d'accento sempre leggibile:** un colore fisso troppo scuro viene schiarito.

### Aggiornarsi senza reinstallare

- **Un file e un comando:** chi ha già Mocha OS 1.0, 1.1 o 1.2 passa alla 1.3 e ritrova documenti, tema, sfondo, dock e widget. Le misure nuove di barra, dock e Hover arrivano da sole, tranne dove le hai cambiate tu.

### Correzioni

- **Programmi Windows:** nome intero e icona giusta anche per Notepad++ e per gli altri con segni particolari nel nome.
- **L'isola** non si blocca più quando gli schermi si spengono.
- **La schermata di blocco** consuma meno: lo sfondo animato si ferma a schermo spento.
- **Widget:** niente più icone che diventano macchie piene, scritte più leggibili.
- **«Giochi», «Oggi» e gli altri strumenti** hanno una schermata utile anche su un PC appena installato.
- **PC appena installati:** la luce notturna segue di nuovo alba e tramonto, il riavvio dallo Store e i widget messi da Studio funzionano. Mancava un comando che non tutti i PC hanno. Le icone partono nella forma del tema Mocha.
- **Testo dalle immagini e PDF da cercare:** i programmi che servono arrivano insieme a Mocha OS.
- **«Non disturbare per un'ora»**, chiesto a Mocha AI o a Hover, si spegne da solo. Vale anche con i minuti o «fino alle 18:30».

## 0.8 — 23 dicembre 2026

### Per chi installa Mocha OS

- **Cattura lunga e testo rapido** funzionano subito: il pacchetto porta con sé il programma che gira la rotella e incolla.
- **Aggiornamenti:** la prossima ISO tiene attive le fonti di Darkly (stile delle finestre) e Panel Colorizer (vetro della barra). Prima quei due pacchetti non si aggiornavano più.
- **«App pronte dopo l'accesso» è già accesa.** Si spegne da Impostazioni › App.
- **Acqua e pause** resta spento finché non lo accendi. Anche Telegram nascosto all'accesso, che per ora si accende solo dal terminale.

- **Video e foto in ogni formato:** i codec non saranno nella ISO, per via dei brevetti. Li aggiunge un clic nel Benvenuto, alla pagina Programmi, oppure Driver.
- **Marchi di Fedora:** nella ricetta della ISO i pacchetti con nome e logo di Fedora sono sostituiti da quelli neutri. L'avviso che Mocha OS non è fornito né assistito dal Progetto Fedora sta nell'installatore, in Impostazioni › Sistema e nella pagina del progetto.

### Lo schermo dell'iPhone sul PC

- **Lo vedi e lo comandi:** da Telefono premi «Schermo e controllo», poi sull'iPhone «Duplica schermo». Un clic è un tocco nello stesso punto, la rotella scorre, il clic destro tiene premuto, la tastiera scrive.
- **Fluido:** con la scheda video AMD di questo PC resta quasi sempre a 60 immagini al secondo.
- **Quando qualcosa manca lo dice:** Bluetooth spento o non adatto, codec da installare, clic che non arrivano. Con l'iPhone in orizzontale un pulsante scambia i lati.
- **Adesso è nel pacchetto,** per chiunque installi Mocha OS. Ricevitore, Bluetooth e porte del firewall si accendono solo mentre la finestra è aperta.
- **Che cosa serve:** PC e iPhone nella stessa rete. Per comandarlo, un Bluetooth adatto e, nell'Accessibilità dell'iPhone, Zoom acceso e AssistiveTouch spento. I film protetti restano neri.
- **Da sapere:** finché la finestra è aperta, chi è nella stessa rete vede il PC fra gli schermi disponibili. Aprila in una rete di cui ti fidi.

### Impostazioni senza cambiare finestra

- **48 pagine** che prima aprivano quelle di KDE ora sono dentro Impostazioni, con lo stesso stile: rete, Bluetooth, schermi, energia, finestre, tastiera, mouse, stampanti e altre.
- **Restano a KDE** quelle dove un errore costa caro o che qui non si possono provare: schermata di accesso, password e altri utenti, account online, calibrazione dei colori, tavolette grafiche.

### Cambiare tema senza scatti

- **Prima si prepara, poi cambia tutto insieme.** Compare «Preparo il tema…» e, quando è tutto pronto, una lama di luce scopre sfondo, colori, icone e barra nello stesso momento, su ogni monitor. Vale anche per «Torna a com'era».
- **Più veloce:** circa 8 secondi invece di oltre 15; la prima volta di ogni tema può volerci qualche secondo in più. Per circa 5 secondi lo schermo resta fermo e non prende clic.
- **Se qualcosa si blocca** il caricamento sparisce da solo.
- **Icone:** nel cambio di tema passano con la luce; se cambi solo la forma, nel dock si trasformano come prima.

### Lo sfondo cambia come nel video

- Il nuovo sfondo entra dietro una **lama di luce obliqua** del colore d'accento. Vale quando scegli uno sfondo o un tema, con la rotazione e nel passaggio tra giorno e notte, che è più lento. Serve «Sfondi vivi» acceso.

### Più facile da leggere

- **Niente scritte sotto i 12 punti** nei widget, in Mocha Store, in Studio, nel menu delle app e nelle Impostazioni rapide.
- **Un solo interruttore** in tutte le finestre degli strumenti: stessa misura, e si usa anche da tastiera.

### Ancora sperimentale

Queste novità sono state provate con dati e dispositivi finti, o solo per poco:

- **Schermo e controllo dell'iPhone:** usati davvero con un solo iPhone e un solo PC (scheda video AMD). Altri iPhone, schede Intel e NVIDIA e l'iPhone in orizzontale sono da provare.
- **Il resto di Telefono:** file, telecomando e icona sulla Home non ancora usati con un iPhone vero. Android mai provato.
- **Pagine nuove di Impostazioni:** da provare davvero hotspot, reti nuove, stampanti e cambio di risoluzione.
- **Menu di avvio con il mouse:** pronto, ma non attivo. È stato provato solo in una macchina virtuale.
- **Temi, orologio, notifiche animate, acqua e pause:** controllati uno per uno nelle prove, non ancora nell'uso di tutti i giorni.
- **Installazione:** il pacchetto si installa, si apre e si toglie su una Fedora KDE pulita in macchina virtuale. Su un secondo PC vero non ancora.

### Telefono

- **Al posto di «Ponte rapido»:** una finestra sola per collegare un telefono, mandargli file, aprire quelli ricevuti e scegliere chi può comandare il PC. I telefoni già collegati restano.
- **Telecomando per ogni telefono:** ognuno ha il suo interruttore. «Scollega» ferma subito chi sta comandando, che riprende solo quando premi «Consenti» sul PC. Mai a schermo bloccato, come prima.
- **Pagina del telefono più semplice:** Telecomando in cima, foto, file e testo subito sotto. I file scelti sul PC compaiono da soli.
- **iPhone:** la pagina si tiene come icona sulla schermata Home, senza collegare il telefono una seconda volta.

### Temi pronti

- **Sette temi** in Mocha Studio › Temi: Mocha, Caffè, Lago, Bosco, Oceano, Ciliegia e Mosaico. Ognuno cambia insieme sfondo, colore, forma delle icone e suoni. «Ascolta» fa sentire un suono prima di scegliere.
- **Giorno e notte:** l'immagine resta la stessa e cambiano solo i colori. Il passaggio segue «Segui la giornata».
- **Tornare indietro:** «Torna a com'era» rimette sfondi, icone, suoni e trasparenza di prima.
- **Colorazioni:** in Studio › Sfondi ogni sfondo Mocha OS ha sei colorazioni. Può seguire giorno e notte, oppure restare fisso.
- **Forme delle icone:** dieci, in Studio › Icone, uguali per tutte le app. Nel dock le icone passano da una forma all'altra. Limite noto: le finestre degli strumenti Mocha aperte nel dock cambiano forma senza animazione.
- **Suoni:** sei timbri nuovi, ognuno con una versione più morbida per la notte.
- **Mocha Store** ha un'icona nuova, una tazza a linea che prende il colore d'accento.

### Apertura delle app

- **La dock risponde subito:** l'icona cede appena la premi, fa un piccolo salto e poi respira finché non arriva la finestra. Se l'app non si apre, dopo 8 secondi torna ferma. Con le animazioni spente si allunga solo la pillola sotto l'icona.
- **Prima apertura dopo l'accesso:** Mocha OS rilegge in anticipo i file di programma delle app della dock, a priorità bassissima. Non avvia le app, non apre finestre, non va in rete e non guarda i tuoi dati. La memoria usata è quella di scorta, che Linux libera da solo.
- **Che cosa segna:** ogni 30 minuti annota quali file di programma usano le app della dock aperte in quel momento. Resta tutto sul PC, in `~/.local/state/mochaglass-pronte.json`; niente orari, documenti o contenuti. Si spegne da Impostazioni › App › «App pronte dopo l’accesso»: il timer si ferma e l’elenco viene cancellato.
- **Telegram già pronto (spento, lo scegli tu):** con `pronte.py telegram on` parte nascosto insieme all'accesso. Resta collegato e tiene occupati circa 400 MB.
- **Prove di Mocha OS:** i desktop virtuali non toccano più l'indice delle app di quello vero. Prima, finché uno restava aperto, Plasma teneva occupato quasi un core.

### Notifiche con icona animata

- **Ogni avviso si anima quando arriva,** una volta sola e per meno di un secondo: la spunta si disegna, la batteria si svuota fino al livello vero, la campanella dondola, la freccia del download cade. Sedici disegni in tutto.
- **Le altre app tengono il loro marchio:** l'icona entra intera, con un'onda del suo colore.
- **Anche gli avvisi di Mocha OS e di KDE** (batteria, rete, disco) ora arrivano nell'isola e non più nel riquadro in alto a destra. Se l'isola si ferma, i riquadri tornano da soli.
- **Urgenti:** restano finché non li tocchi. Se arriva altro, tornano subito dopo. Passano anche con «Non disturbare», come in KDE.
- **Risposte:** se arriva un avviso mentre scrivi, aspetta che tu abbia finito.
- Con le animazioni spente il disegno compare già finito. Nella cronologia le icone sono ferme.

### Acqua e pause

- **Due promemoria gentili:** bere un bicchiere d'acqua e alzarti un momento. Ognuno si accende per conto suo, e finché non lo fai restano spenti. Si trovano nelle Impostazioni rapide (riquadro «Acqua e pause»), nel menu e in Impostazioni › Notifiche.
- **Tempi di partenza:** acqua ogni 90 minuti dalle 9 alle 21, pausa ogni 60 minuti davvero al PC. «Perché questi tempi» mostra le fonti. Intervallo, orari, rinvio e suono si cambiano.
- **Quando tacciono:** film, giochi, schermo intero, presentazioni, «Non disturbare» e schermo bloccato. Se ti alzi da solo, la pausa conta lo stesso.
- **Il vecchio invito alla pausa** si fa da parte quando accendi quello nuovo.

### Orologio della scrivania: digitale o analogico

- **Dodici modelli:** sei digitali (Classico, Torre, Schede, Capsule, Riga, Parole) e sei analogici (Vetro, Numeri, Anello, Petalo, Punti, Quadrato). Si scelgono dalle anteprime in Mocha Studio › Orologio della scrivania, o col tasto destro sull'orologio › Personalizza. Finché non scegli, resta quello di prima.
- **Cambio dell'ora animato:** si muovono solo le cifre che cambiano, per un quarto di secondo; nell'analogico scattano le lancette. I secondi cambiano senza animazione. Si ferma con le animazioni di sistema spente, o con «Anima il cambio dell'ora».
- **Per i temi:** il modello si indica con `clock.tipo`, `clock.digitale` e `clock.analogico`.

### Ritocchi prima della ISO

- **Finestre su misura:** Pulizia, Note, «Perché è lento?» e Custodia sono alte quanto quello che mostrano. Sui portatili piccoli nessuna finestra esce più dallo schermo.
- **Scritte più leggibili:** negli strumenti le più piccole passano da 11 a 12 pixel.
- **Impostazioni:** icone a linea e di un colore solo; restano a colori quelle delle app di Mocha OS. Quelle sul fondo colorato ora si vedono bene.
- **Finestre più rapide:** si aprono e si chiudono in circa un quinto di tempo in meno. L'isola resta com'era.
- **Promemoria:** quando ne scade uno senti un suono, tranne con «Non disturbare».
- **Dock di chi installa Mocha OS:** c'è Writer; Terminale e Mocha Studio restano nel menu.
- **Controller Xbox:** attivando la fonte dei driver gli aggiornamenti di sistema non si bloccano più.

### Mocha TV: scrivere e cercare con il controller

- **Tastiera a schermo:** ora compare anche quando clicchi un campo col puntatore (levetta destra) e quando il campo si apre in ritardo, come le lenti di ricerca. Se la selezione è su un campo, in basso leggi «A per scrivere».
- **Pagine di accesso:** su Netflix le frecce saltavano il campo dell'email; ora ci passano. Il campo dove scrivi non resta più coperto dalla tastiera.
- **Password:** una terza pagina di segni (tasto «<^€») per quelli che mancavano, come < > ^ € £.
- **Cerca un film o una serie:** le frecce non si spostavano tra i risultati né tra i servizi. Ora sì, con controller, tastiera e telefono. Lo stesso nell'elenco delle piattaforme aggiunte.
- **Accessi in due passi:** dopo l'email e Invio, la tastiera si riapre da sola sulla password.
- **Uscire dai servizi:** con B, dal secondo servizio aperto in poi, restava una pagina bianca. Ora si torna sempre alla schermata principale. Se il sito non risponde, basta premere B di nuovo.

### Mocha TV: scrivere dal telefono

- **Ricerca:** il telefono diceva sempre «Prima scegli un campo di testo sulla TV». Ora il campo viene riconosciuto.
- **Scrittura in diretta:** quello che scrivi sul telefono compare subito sulla TV, correzioni comprese. Il pulsante «Scrivi» non serve più.
- **Cancellare:** funziona il tasto della tastiera del telefono, e c'è un pulsante apposta che continua se lo tieni premuto. Le password restano nascoste.

### Mocha TV: piattaforme e ricerca

- **Disney+ e Mediaset Infinity si aprono dalla scheda del film:** prima Mocha TV si bloccava mentre copiava il titolo.
- **Il film parte da solo:** scegli il servizio dalla scheda e Mocha TV apre proprio quel film e preme «Riproduci». Se servono accesso, profilo o PIN li metti tu, poi riprende. Noleggi e acquisti si fermano sempre alla pagina del film.
- **Togliere le piattaforme aggiunte da te:** sulla scheda premi X (△ su PlayStation), Canc o il tasto destro, due volte. Oppure usa «Aggiungi o togli piattaforme». Quelle già presenti restano.

### Telecomando del PC dal telefono

- **Sempre a portata di mano:** nella pagina che si apre sul telefono c'è il pulsante «Telecomando», anche senza Mocha TV. Muove il puntatore, scrive, cambia volume, mette in pausa e apre Mocha TV. Se Mocha TV è davanti, passa da solo ai suoi comandi.
- **Spento finché non lo accendi:** si accende nella finestra Telefono, e KDE chiede conferma. Vale solo per i telefoni abbinati e nella rete di casa.
- **Si vede sempre:** finché un telefono comanda il PC l'isola lo mostra, con «Scollega». A schermo bloccato si ferma.

### Volume

- **Tasti del volume:** dopo aver staccato e ricollegato le casse USB, il componente di KDE continuava a regolare l'uscita interna: la barra si muoveva, l'audio no. L'ho riavviato. Se ricapita, Mocha se ne accorge e lo riavvia da sola.

## 0.7 — 22 dicembre 2026

### Sottotitoli dal vivo, cattura lunga, trasmetti alla TV

- **Sottotitoli dal vivo:** una striscia in basso scrive quello che si sente dal PC. Capisce da sola la lingua. Il microfono non si ascolta e niente viene salvato. Si accende e si spegne dal menu, da Hover o da Isola › Scorciatoie.
- **Cattura lunga:** tre secondi per mettere il puntatore sulla pagina, poi scorre da sola. Esce una sola immagine, oppure un PDF. Le barre fisse non si ripetono.
- **Trasmetti alla TV:** lo schermo del PC su una TV vicina, senza cavo. Usa il programma «Schermi di rete» di GNOME.
- **Dettatura molto più veloce:** ora usa la scheda grafica. Una frase richiede uno o due secondi, prima anche un minuto. Dove la grafica non va, resta il processore.

### Foto dell'iPhone, mappa dello spazio, chi usa la rete

- **Foto dell'iPhone:** colleghi il cavo e compare la scheda con le foto nuove. Vanno in Immagini › iPhone, una cartella per mese. Dal telefono si legge soltanto. Se il cavo si stacca, si riprende da dove era.
- **Pulizia › Mappa:** più grande è il riquadro, più spazio occupa. Clic per entrare, clic destro per aprire la cartella. «Tutto il PC» guarda anche il sistema.
- **Perché è lento? › Rete:** quale programma scarica o invia, e quanto. Si apre anche con un clic sul widget Rete. Quello che non si può attribuire (alcuni giochi, chiamate, certi video) compare come «Altro».

### Custodia

- **Copie dei tuoi file** su un disco esterno: Documenti, Immagini, Scrivania e l'aspetto di Mocha OS. Sono cifrate e salvano solo le novità.
- **Da sola:** colleghi il disco e, se l'ultima copia ha più di 20 ore, parte. L'isola mostra a che punto è.
- **Tornare indietro:** scegli il giorno, apri le cartelle, premi Riprendi. Oppure clic destro su un file › Versioni precedenti… Quello che riprendi arriva accanto all'originale e non sovrascrive niente.
- **Foglio di recupero:** la chiave sta nel portafoglio del PC e su un foglio da stampare. Senza chiave le copie non si aprono.
- **Check-up** avvisa se l'ultima copia ha più di 14 giorni o se alcuni file non si possono leggere.
- Dove: menu › Custodia, oppure Impostazioni › Sistema.

### Ponte rapido e telefono come telecomando

- **Ponte rapido** (menu, o Impostazioni › Rete e Internet): accendi, inquadri il codice col telefono e la pagina che si apre manda al PC foto, video, file, link e testo. Nessuna app. L'arrivo compare nell'isola; i file vanno in Scaricati › Dal telefono, testo e link sono già copiati.
- **Prendi dal PC:** dalla stessa pagina prendi quello che hai copiato sul PC e i file nello scaffale dell'isola. Le password copiate non partono.
- **Menu Condividi dell'iPhone:** la pagina spiega come prepararlo una volta con Comandi rapidi.
- **Mocha TV › Usa il telefono:** inquadri il codice e il telefono fa da telecomando, piano tattile e tastiera. Quando sulla TV c'è un campo di testo, il telefono lo capisce e nasconde le password. Vale finché Mocha TV è aperta.
- **Protezione:** spento finché non lo accendi. Risponde solo nella rete di casa scelta e solo ai telefoni abbinati. Il codice vale una volta, per due minuti. La pagina parla cifrata col PC; il comando Condividi no, e usa un indirizzo segreto.

### Due strumenti nuovi

- **Incolla come… (Meta+Shift+V):** accanto al puntatore compaiono le forme utili di quello che hai copiato: senza formattazione, su una riga, elenco, maiuscole, link senza tracciamento, tabella Markdown, JSON ordinato, testo di un'immagine. Scegli con un numero. Le password non le mostra. C'è anche nell'isola, in Scorciatoie.
- **Perché non si apre:** se un'app si chiude nei primi secondi, l'isola dice il motivo (libreria mancante, disco pieno, driver, base Flatpak…). Quando può c'è «Ripara», che chiede la password. «Dettagli» mostra cosa ha scritto l'app.
- **Testo rapido:** dopo aver incollato, negli appunti tornano anche i file e le immagini, e una password resta segnata come tale.

### Terzo giro: isola, widget, avvio

- **Animazione di avvio:** riscritta. Prima, se la scheda video si accendeva a metà, il cerchio ripartiva dopo la firma e l'avvio restava fermo. Ora l'ordine è fisso: cerchio, poi firma «Mocha OS» (serve un comando).
- **Isola, conversioni:** l'MP4 non funzionava, ora sì (con la scheda video, più veloce). Nuovi: PDF in immagini o testo, SVG, più foto in un PDF unico, «Più leggero». Si vede l'avanzamento e si può annullare.
- **Isola, misure:** copi «5 miles», «72 °F», «$49.99» o «3 PM EST» e compare il valore italiano. Nei Comandi puoi scrivere «20 dollari in euro» o «20 km in miglia». I cambi sono quelli del giorno della Banca Centrale Europea.
- **Isola, testo dallo schermo:** ora legge davvero il testo della zona scelta e lo copia. Prima faceva solo una cattura.
- **Isola, file:** trascini un file sull'isola e scegli se convertirlo o tenerlo nello scaffale.
- **Isola, schede:** cursori per volume e luminosità, luce notturna che si spegne anche, giorni cliccabili nel calendario, barra del brano, barre delle temperature, icone tutte uguali. Il tempo della registrazione ora scorre.
- **Tempo d'uso:** contava anche le ore in cui eri via col PC acceso, e il consiglio diceva «sei al PC da 31 ore». Ora si ferma dopo 3 minuti senza mouse e tastiera, tranne con video, musica o giochi.
- **Widget:** Foto con la data in italiano e senza schermate, Batterie con nomi corti, Concentrazione non esce più dal bordo.
- **Mocha Studio › Tema e finestre:** nuovi «Angoli attivi» e «Le nuove finestre possono interromperti». Tolta una voce delle Impostazioni rapide che non faceva nulla.

### Giro di verifica prima della ISO

- **Privacy:** Mocha TV finiva nel pacchetto con i cookie dei siti. Tolta da progetto e pacchetto; il controllo prima della ISO ora guarda anche i file binari.
- **Desktop più leggero:** lo sfondo vivo si ridisegnava 240 volte al secondo. Ora 30, e si ferma se una finestra copre lo schermo. A riposo Plasma scende da circa 67% a 12% di un core, KWin da 27% a 12%.
- **Impostazioni rapide:** da chiuse leggono solo ciò che si vede nella barra (prima circa 40 comandi ogni 8 secondi). All'apertura non aspettano più il telefono.
- **Memoria:** a PC fermo Plasma cresceva di circa 3 MB al minuto, per colpa delle Impostazioni rapide. Ora resta quasi ferma.
- **Mocha TV, controller:** tastiera a schermo (si apre con A su un campo di testo, anche nei siti), puntatore con la levetta destra, Y per il video a tutto schermo, croce tenuta premuta che ripete.
- **Mocha TV, siti:** negli avvisi dei cookie si parte dal pulsante che rifiuta. Sistemati Mediaset Infinity e Twitch.
- **Mocha TV, Netflix e simili:** se manca Widevine si installa da lì con un sì. Se il PC non sa leggere un video, lo dice.
- **Widget musica:** sceglie da solo l'app installata. Dalla ricerca, Deezer apre il brano e Spotify la sua ricerca già scritta; le altre app passano da YouTube Music nel browser.
- **Mocha Studio:** menu diviso in Aspetto, Scrivania e Sistema, con icone tutte diverse. L'anteprima «Tema e finestre» ora segue davvero le tue scelte.
- **Testi tagliati:** nomi interi nelle Impostazioni rapide («Non disturbare», «Luce notturna»), nel menu e in Mocha Studio.
- **Impostazioni:** titoli e pulsanti di nuovo allineati ai bordi; un indirizzo sbagliato apre la home, non una pagina vuota.
- **Strumenti:** stessa X per chiudere ovunque, animazioni con le stesse durate, descrizioni e parole chiave per trovarli dal menu. Tolto il doppione «Riepilogo della settimana» (è in «Tempo d'uso»). «Oggi» di notte dice «Buonanotte».
- **Velocità delle animazioni:** «Lentezza animazioni» di Mocha Studio ora vale anche per strumenti, Store, widget, menu e Impostazioni rapide. A zero le animazioni di apertura e passaggio si spengono (restano le rotelle di attesa). Un'app già aperta la segue dalla volta dopo.
- **Sfondo vivo:** a tratti scopriva una striscia scura sul bordo destro. Ora il margine basta sempre.
- **Mixer e Rinomina:** testo in fondo non più tagliato; il contatore dei numeri ha lo stile di Mocha.
- **Avvio:** quando la schermata iniziale si blocca, si chiude in 7 secondi invece di 22 (serve il comando del mattino).
- **Prossima ISO:** decodifica video per schede AMD e Intel già inclusa.

---

## 0.6 — 21 dicembre 2026

### Prova della ISO in macchina virtuale

La ISO di prova è stata installata su un disco finto, dall'inizio alla fine. Le correzioni qui sotto valgono dalla prossima ISO.

- **Installatore:** il pulsante «Installa» ora apre davvero l'installatore. Disco in Btrfs come previsto, avvio creato correttamente, riepilogo in italiano, copia più leggera.
- **Disco cifrato:** l'installazione si fermava subito; la causa era la misura dei settori.
- **Durante la prova** lo schermo non si blocca più e il PC non si sospende.
- **Avvio:** menu e logo di Mocha OS anche nella ISO. Sistemati la cornice della voce scelta e i colori delle icone.
- **Schermata di accesso:** sfondo e colori di Mocha già al primo avvio. L'orologio si adatta agli schermi piccoli, dove prima spariva.
- **Icone:** nel pacchetto mancava metà del tema, quindi le app avevano le icone originali.
- **Programmi:** tolti dalla ISO posta, giochi e doppioni che arrivavano da Fedora KDE. Circa 900 MB in meno da scaricare.
- **Primo accesso:** sparito un avviso d'errore; il logo di caricamento ha lo stesso colore dell'avvio.
- **Meteo:** se la rete non è ancora pronta riprova dopo 20 secondi, non dopo 10 minuti.
- **Sfondi vivi:** senza accelerazione grafica restano fermi, così il PC non rallenta.
- **Tastiera italiana** anche nella console di testo.
- **Primo accesso:** a volte barra e dock nascevano squadrati e la scrivania nera. Ora un controllo rimette ciò che manca.
- **PC vecchi con BIOS:** l'installatore preparava il disco nel formato sbagliato per l'avvio.
- **Menu di avvio:** il nome «Mocha OS (Linux …)» resta anche dopo gli aggiornamenti del kernel.
- **Più utenti:** l'orologio della schermata di accesso si vede anche con due o tre persone.
- **Disco cifrato:** all'avvio la password si chiede in italiano.
- **Installatore:** corretta una frase italiana sbagliata nel riepilogo delle partizioni.
- **Aggiornamenti:** al primo accesso l'avviso compare una volta sola, nell'isola.
- **Aggiornamenti di Mocha:** se arrivano a sessione aperta, la home si aggiorna solo a installazione finita.

### Clic destro, nuovo Benvenuto, prova live e installatore

- **Clic destro:** «Sfondo e aspetto…», «Personalizza…» su widget, dock e pannelli e le voci che portavano alle impostazioni di KDE ora aprono Mocha Studio o le Impostazioni di Mocha OS, già nel punto giusto. Le pagine KDE restano da «Tutte le impostazioni KDE».
- **«Imposta come sfondo»** in Dolphin non spegne più gli sfondi vivi.
- **Benvenuto:** finestra piena nel colore dell'accento, con animazioni. Con due monitor propone già gli sfondi estesi.
- **Funzioni:** sfondi vivi, Mocha TV, isola, colore dalla musica, giorno e notte e modalità Gioco si accendono o spengono da lì. Mocha AI e programmi Windows si configurano.
- **Programmi:** 40 suggerimenti in sette categorie, nessuno già spuntato. Poi una ricerca nel Mocha Store con «Installa» accanto a ogni app.
- **ISO, sessione live:** si apre con «Prova» o «Installa»; l'installatore resta nel dock.
- **ISO, installatore:** colori di Mocha OS, sfondi che scorrono durante la copia, Italia già selezionata, una sola password.
- **iPhone e AirPlay:** il nome del PC è quello di chi lo usa, non più fisso.
- **Versione:** la prima uscita è Mocha OS 1.0. Si legge in Impostazioni, nel terminale e nell'installatore.
- **Prova in macchina virtuale:** pronti il comando per la ISO di prova e la macchina virtuale con un disco finto. La ISO non è ancora stata creata.
- **Creazione della ISO:** trovate le fonti dei pacchetti che restavano spente, più spazio per l'immagine, nessun file scritto sul PC. Se un tentativo viene interrotto, quello dopo riparte pulito. Risolti anche l'errore sull'utente amministratore e un controllo finale sbagliato.
- Video in questa cartella: «Intro» e «Live e installazione».

### Tutto pronto per la ISO (che non è ancora stata creata)

- **Primo avvio deciso insieme:** sfondo «Notte di luna», barra in alto, dock in basso e tre widget (orologio, meteo, musica). Si adatta da solo a qualunque schermo.
- **Benvenuto rifatto.** Il logo si disegna da solo e si può saltare.
- **Nuovo «Ripristina Mocha OS»** nel menu, con tre livelli:
  - «Ripara»: rimette a posto i file di Mocha OS e lascia le tue scelte.
  - «Torna all'inizio»: aspetto e scrivania come al primo avvio, con una copia di quello che avevi.
  - «Torna indietro»: annulla gli ultimi aggiornamenti del sistema.
  - Su questo PC i primi due sono spenti, perché qui Mocha OS si sviluppa.
- **Nella ISO:** i 12 sfondi nuovi e i programmi essenziali. Steam, Telegram e gli altri si scelgono nel Benvenuto.
- **Corretti i pezzi che sarebbero mancati:** alcuni strumenti, le icone, i suoni e parte dei servizi non finivano nella ISO.
- **Meta+/ e Hover** ora funzionano anche su altri PC: prima usavano un numero valido solo su questo.
- **Nessun dato tuo nella ISO.** Un controllo automatico (`controlla-iso.py`) lo verifica ogni volta, insieme a file mancanti, servizi e pacchetti.
- **Mocha Studio:** la modalità Concentrazione torna a usare il profilo energetico bilanciato.
- **Crediti:** elencati autori e licenze di icone, cursori, dock e barra.

## 0.5 — 18 dicembre 2026

### Mocha TV: cerca un film o una serie

- Nuova scheda **«Cerca un film o una serie»** nella riga «Guarda»: scrivi un titolo e vedi locandine, trama e voto.
- Scegli un titolo e Mocha TV ti dice **dove guardarlo in Italia** (abbonamento, gratis, noleggio, acquisto). Invio sul servizio lo apre già sulla ricerca giusta (Netflix, Prime Video, RaiPlay, YouTube). Per Disney+ e Mediaset il titolo viene copiato: basta incollarlo.
- Usa il catalogo di TMDB, solo servizi legali. La prima volta chiede una chiave gratuita di TMDB, che resta solo sul PC.
- Si usa tutto con tastiera o controller.

### Mocha TV: aggiungi una piattaforma con un link

- Nuova scheda **«Aggiungi una piattaforma»**: incolli un link (es. crunchyroll.com, hbomax.com, oppure 192.168.1.20:8096 per un server di casa come Jellyfin) e Mocha TV ne trova da sola nome, colore e immagine.
- La piattaforma compare nella riga «Guarda» e si apre dentro Mocha TV. Se un film è disponibile lì, la ricerca la propone.
- Dalla stessa schermata puoi rinominarle o toglierle.

- **Mocha TV: le login non si perdono più**. Col cambio di nome da «Mocha Glass» a «Mocha OS» il motore web salvava in una cartella nuova e vuota. Ora le login stanno in una cartella fissa (`~/.local/share/mochaglass-tv/web`) che non dipende dal nome; le login vecchie e quelle fatte dopo il cambio sono state unite.
- **Mocha TV**: le pagine pubblicitarie di altri siti che provano ad aprirsi (anche con un clic qualsiasi) vengono ignorate; si resta sul sito che stai guardando. I login di Google, Disney, Apple, Amazon e Microsoft restano permessi.
- **Blocco pubblicità**: lo script `adblock-popup.sh` (da lanciare con sudo) aggiunge l'elenco HaGeZi delle pagine pubblicitarie a comparsa e installa uBlock Origin in Firefox, per le finestre pubblicitarie aperte dagli script.
- **Meta+/** (pannello delle scorciatoie): sulla tastiera italiana la barra è Maiusc+7, quindi la combinazione non arrivava mai. Ora funziona anche **Meta+Maiusc+7**.
- **Sfondo vivo**: lo zoom e lo scivolamento dell'immagine girano sul thread grafico. Prima si fermavano per un attimo ogni volta che Plasma era occupato con altro (i piccoli scatti di mezzo secondo); ora sono anche più fluidi.
- **Isola › Converti copiato**: oltre a numeri, misure e colori converte anche i **file copiati**: immagini (PNG, JPG, WEBP, PDF), audio (MP3, WAV, FLAC, OGG), video (MP4, WEBM, GIF, solo audio MP3) e documenti (PDF, DOCX, ODT, XLSX, PPTX…). Il file nuovo nasce accanto all'originale, con i pulsanti Apri e Mostra.
- **Orologio**: l'anteprima in Studio non sparisce più dopo qualche modifica. L'ombra viene disegnata in modo che si ricrei da sola; stessa correzione nel widget sul desktop, che poteva sparire spegnendo e riaccendendo il monitor.
- **Widget Musica**: quando Flow era chiuso il brano scelto spesso non partiva (la richiesta arrivava prima che Flow fosse pronto). Ora riprova finché la musica parte davvero. Flow si avvia del tutto nascosto: non si vede più nemmeno l'animazione di riduzione a icona.
- **Menu in alto a sinistra**: si apre in 10-30 ms invece di 150-400 ms. La sua finestra copriva tutto lo schermo (2560×1440) e andava preparata a ogni apertura; ora copre solo l'area del menu. Resta più lenta solo la prima apertura dopo l'avvio.

## 0.4 — 17 dicembre 2026

### Sera: Mocha OS ha una licenza (GPL-3.0)

- **Scelta la licenza GNU GPL versione 3 o successiva**, la stessa famiglia di KDE e di quasi tutto ciò su cui si basa Mocha.
  - In pratica: chiunque può usare, studiare, modificare e ridistribuire Mocha OS, ma chi ne distribuisce una versione modificata deve lasciarla libera allo stesso modo e pubblicarne il codice.
- Nel repository c'è ora il file `LICENSE` con il testo completo, e il README spiega la licenza in poche righe.
- Il pacchetto RPM (0.4) e tutti i widget di Mocha riportano la nuova licenza. I pezzi presi da altri tengono la loro: login derivato da Breeze (LGPL) e colori Catppuccin (MIT).
- **Ancora niente è stato pubblicato su GitHub:** lo facciamo insieme quando vuoi.

### Pomeriggio: la memoria grafica si regola, consigli in tutti i widget e due widget nuovi

- **Memoria grafica nelle Impostazioni** (Sistema). Ora non solo la vedi: decidi quanta RAM può prendere la grafica integrata.
  - Tre scelte: «Automatica» (metà della RAM, come prima), «Più grafica» (per giochi pesanti), «Massima» (per IA e grafica 3D). In «Opzioni avanzate» il valore preciso, GB per GB.
  - Almeno 4 GB restano sempre ai programmi, e la grafica prende la memoria solo quando le serve.
  - Vale dal riavvio. La prima volta serve attivarla con la password (`grafica-setup.sh`), poi basta la finestra password di Mocha.
  - La piccola parte riservata dal BIOS (0,5 GB) si cambia solo dal BIOS: la scheda spiega dove.
- **Consigli intelligenti anche in Orologio e Musica**, così tutti i widget del desktop ne hanno:
  - Orologio: spegnimento programmato (con «Annulla»), cambio dell'ora legale, modalità Relax se si fa tardi;
  - Musica: volume troppo alto (soprattutto in cuffia), colore che segue la copertina.
- **Due widget nuovi, da provare** (si tolgono da Mocha Studio › Widget del desktop):
  - **Rete**: velocità di download e upload in tempo reale, con il grafico dell'ultimo minuto. Avvisa se sei offline o se il Wi-Fi è debole;
  - **Conto alla rovescia**: quanti giorni mancano a Natale, Pasqua e alle tue date. Con «+» ne aggiungi una scrivendo «12/03 Compleanno di Anna».
- Il video accelerato per la scheda AMD si installa con un comando (vedi resoconto) o da Driver.

### Mattina: Mocha OS per tutti i PC (Intel, NVIDIA) e il nuovo strumento Driver

- **Nuovo strumento: Driver** (menu, oppure «driver» in Hover).
  - Mostra i dispositivi collegati, divisi per tipo, con lo stato «Funziona» o «Senza driver» e i driver consigliati.
  - Puoi anche **descrivere un dispositivo** («8BitDo Ultimate», «stampante Epson», «volante G29»): cerca nelle fonti e divide i risultati in driver ufficiali Fedora, RPM Fusion, aggiornamenti firmware, driver della comunità (segnalati come non verificati, con una conferma in più) e app di configurazione.
  - Installa con un clic, passando dalla finestra password di Mocha. Se serve, attiva da solo la fonte giusta (per esempio RPM Fusion).
  - Per le schede **NVIDIA** sceglie la versione giusta del driver (recente, oppure i rami per le schede 2012-2018). Se l'avvio sicuro è attivo, ti dà il codice da scrivere nella schermata blu al riavvio.
- **Avviso all'accesso.** Qualche minuto dopo l'accesso Mocha controlla i dispositivi e avvisa una sola volta se manca qualcosa d'importante: driver NVIDIA, Wi-Fi Broadcom, video accelerato. Su questo PC propone il video accelerato completo per la scheda AMD (decodifica H.264/H.265).
- **Mocha non dipende più da AMD.** Prima su Intel e NVIDIA alcune cose non andavano:
  - «Perché è lento?» mostrava la grafica sempre a 0%: ora legge NVIDIA, e dove il driver non lo dice scrive «n/d»;
  - Mocha AI leggeva solo le temperature AMD;
  - le Impostazioni ripulivano bene solo il nome delle schede AMD (ora anche PC con due schede);
  - lo script dell'avvio fluido forzava il driver AMD: ora usa quello della scheda presente.
- **La ISO è pronta per ogni PC.** Contiene già le fonti RPM Fusion, solo configurate e senza driver non liberi preinstallati, più gli strumenti per firmware, avvio sicuro e controller.
- **Memoria video, chiarimento.** La grafica integrata tiene per sé solo 0,5 GB. Gli altri fino a 7,5 GB li usa soltanto quando servono, poi li restituisce. Con una scheda video separata non toglie nulla alla RAM.

### Mattina: Spotlight diventa Hover, con il clic destro

- **Nuovo nome: Hover.** La ricerca che si apre con Alt+Spazio si chiama ora Hover in tutto Mocha OS: Studio (sezione «Menu e Hover»), benvenuto, impostazioni, suggerimenti di Mocha AI, note, promemoria, notifiche e documentazione. Anche i nomi interni sono cambiati (widget, effetto di KWin, cartella degli appunti, emoji e timer). La scorciatoia resta Alt+Spazio e le tue impostazioni restano com'erano.
- **Vai dove sta il file.** Clic destro su un file o una cartella tra i risultati:
  - **Apri** (Invio);
  - **Mostra nella cartella** (Ctrl+Invio): si apre Dolphin nella cartella che lo contiene, con il file già selezionato;
  - **Copia percorso**: il percorso completo finisce negli appunti.
- **Pacchetto RPM costruito.** Con rpm-build installato sono nati i pacchetti `mocha-os` e `mocha-os-login`, più il sorgente da caricare su Copr. Sono in `~/Progetti/mocha-os/build/`. Corretto anche il collegamento alla libreria della schermata di accesso, che nel pacchetto puntava alla cartella sbagliata.

### Mattina: Mocha OS diventa un pacchetto installabile

- **Pacchetto RPM pronto da costruire.** Mocha OS si potrà installare e aggiornare come un qualsiasi programma di Fedora, con due pacchetti:
  - `mocha-os`: tutto il sistema;
  - `mocha-os-login`: la schermata di accesso, facoltativa.
- **Aggiornamenti che rispettano le tue modifiche.** A ogni accesso il nuovo programma `mochaos-aggiorna` porta la versione nuova nella home. Le preferenze e i preset che hai cambiato restano tuoi. Se hai modificato a mano un file di codice, viene sostituito ma la copia vecchia viene conservata. Se arriva un aggiornamento mentre sei al computer, compare un avviso.
- **Questo PC non viene toccato.** Qui c'è la versione «di sviluppo» (il file `~/.config/mochaos/sviluppo`), quindi anche installando il pacchetto `mochaos-aggiorna` non cambierà nulla.
- **Per costruirlo** serve `rpm-build`: `sudo dnf install rpm-build systemd-rpm-macros`, poi `bash ~/Progetti/mocha-os/setup/pacchetto/costruisci-rpm.sh`. In alternativa, senza password, si può costruire in un container Fedora con l'opzione `--container`.
- **Repository più completo e più pulito.** L'esportazione per GitHub lasciava fuori per errore lo strumento delle scorciatoie, il widget Tasti e i temi di Steam. Ora li include, mentre esclude le immagini e i file di stato personali (colore attuale, ritagli dello sfondo). Il percorso della tua home nei file è sostituito da un segnaposto, e il CHANGELOG mantiene gli elenchi annidati.

### Mattina: il menu si apre all'istante

- **Via il blocco all'apertura del menu.** A ogni apertura il menu ricostruiva da capo l'elenco di tutte le app installate, e per circa due decimi di secondo la barra restava ferma prima che partisse l'animazione. Ora l'elenco si aggiorna da solo quando installi o togli un'app, e a menu chiuso. L'animazione parte in circa 10 millesimi di secondo invece di oltre 200.
- **Niente scatti a metà animazione.** La sezione «Riprendi» veniva ricostruita a ogni apertura proprio mentre il menu si allargava; ora si aggiorna solo se è cambiato qualcosa. Anche la «foto» della capsula non viene più scattata durante l'animazione (vale anche per i toggle).
- **KWin più tranquillo.** L'effetto delle finestre segnalava migliaia di errori all'ora mentre muovevi il mouse, e il vetro appannato poteva non accorgersi della finestra sotto il puntatore. Corretto.

### Notte: pagina delle funzioni, changelog e preparazione per GitHub

- **Nuova pagina «Mocha OS - Funzioni e novità.html»** (in questa cartella). Ha tre schede:
  - **Funzioni**: tutte le 69 funzioni divise in 10 aree, con ricerca, filtri e scorciatoie;
  - **Novità**: questo registro, giorno per giorno, con un numero di versione per ogni giorno (oggi v0.4);
  - **Da attivare**: i comandi ancora da lanciare, con il pulsante «Copia».
  Si rigenera con `python3 ~/.local/share/mochaglass-docs/genera.py`, e ogni nuova voce di questo file ci finisce da sola.
- **Password di sistema più leggera.** L'agente sempre attivo ora occupa 32 MB invece di 223. La finestra si carica solo quando serve e resta pronta per due minuti.
- **Menu più pulito.** Nascoste 21 voci doppie o tecniche: Wine, strumenti di debug, l'installatore del disco live e simili. Le app restano installate. Per rimetterle: `bash ~/.local/share/mochaglass-fixes/app-nascoste.sh --ripristina`. Lo script del mattino propone anche di togliere davvero le quattro più inutili; chiede conferma prima.
- **Repository per GitHub pronto in `~/Progetti/mocha-os`.** Contiene solo codice e temi di Mocha: niente dati personali, cache, video o chiavi, né i widget di altri autori. Ci sono anche README, istruzioni di installazione, CHANGELOG e la pagina delle funzioni. **Non è stato pubblicato né salvato con commit.** Prima di pubblicarlo vanno guardati `PRIVACY-CHECK.md` e la licenza da scegliere. Si aggiorna con `python3 ~/.local/share/mochaglass-docs/esporta-repo.py ~/Progetti/mocha-os`.

### Notte: menu e toggle si aprono prima

- **Partenza immediata.** All'apertura il menu e i toggle aspettavano una «foto» della pillola, fino a un decimo di secondo: ora ne tengono una pronta e partono subito. La foto si rinnova da sola dopo ogni chiusura.
- **Niente doppia dissolvenza.** KWin aggiungeva la sua dissolvenza sopra la nostra espansione, e il pannello sembrava partire in ritardo. Ora le finestre di Mocha che si animano da sole (menu, toggle, password di sistema, attività) non la ricevono più.
- **Scorciatoia più leggera.** Con Alt+F1 Plasma creava di nascosto il suo riquadro standard prima di aprire il nostro: ora il widget gestisce la scorciatoia direttamente e quel riquadro non c'è più.

### Notte: addio alle ultime finestre di KDE

- **Finestra della password di sistema in stile Mocha.** Quando un programma chiede i permessi (installare, cambiare impostazioni) ora compare una scheda di vetro al centro, con la tua foto, il campo a pillola e «Autorizza». Se sbagli trema e te lo dice; Esc annulla; «Dettagli» mostra quale programma chiede cosa. La password la controlla sempre il sistema: la finestra la passa e basta. Se un giorno non dovesse partire, torna da sola quella di KDE.
- **Il portafoglio KDE non chiede più nulla.** Si apre da solo con l'accesso e resta aperto fino allo spegnimento.
- **Schermata di accesso uguale alla schermata di blocco.** Stesso orologio grande di Mocha (con le impostazioni dello Studio), stesso campo password, pulsanti di vetro. Si allinea da sola quando cambi orologio, colori o sfondo della lockscreen. Si attiva con un solo comando (password): `sudo bash ~/.local/share/mochaglass-fixes/mattina.sh`, che attiva anche gli interruttori di «Sicurezza e rete». Se qualcosa non va, la schermata standard torna da sola; per tornare indietro a mano: lo stesso comando con `--ripristina-accesso`.

### Notte: icone per gli strumenti di Mocha

**Ogni strumento di Mocha OS ha la sua icona**, nello stesso stile della «M» delle Impostazioni e della «✦» di Mocha AI: tessera scura, bordo e simbolo nel colore d'accento. Quando cambi accento, cambiano anche loro. Sono 23 disegni originali, ad esempio:
- Studio: pennello;
- Contagocce: pipetta con goccia;
- Pulizia: scopa;
- Perché è lento?: tachimetro;
- Tempo d'uso: clessidra;
- Oggi: calendario;
- Schermi: due monitor;
- Mixer: cursori;
- Giochi: controller;
- Il tuo Mocha: coppa;
- Mocha TV, Mocha Lens, Note, Testo rapido e gli altri.

Si vedono nel menu, in Spotlight, nel dock, nelle Impostazioni di Mocha e sulla finestra dello Studio.

### Notte: Sicurezza e rete nello Studio

**Nuova pagina «Sicurezza e rete» in Mocha Studio.** Tutte le protezioni in un posto, con interruttori al posto dei comandi da terminale:
- **Blocco pubblicità e siti dannosi**: acceso o spento, quanti siti blocca e di quando è l'elenco, «Aggiorna ora», e i **siti consentiti** da scrivere in un riquadro (se un sito non funziona per colpa del blocco);
- **Firewall**: acceso o spento, e cosa lasciare entrare: telefono (KDE Connect) e AirPlay;
- **Accesso remoto (SSH)**: acceso o spento;
- in **Opzioni avanzate**: aggiornamenti di sicurezza automatici (solo correzioni di sicurezza, mai riavvii da soli) e **backup dei tuoi file** con Déjà Dup (disco esterno o Google Drive).

Ogni cambio chiede la password nella finestra di sistema, poi per 5 minuti non la richiede. Per attivare la pagina serve una volta `sicurezza-setup.sh` (password). Lo stato si vede già anche prima.

### Notte: sesto giro

**Registrare lo schermo, solo il riquadro che scegli.** Puoi avviarla da tre punti:
- il pulsante **Registra** nei toggle in alto a destra;
- la scheda Scorciatoie dell'isola;
- i tasti **Meta+Maiusc+R**.

Disegni il riquadro col mouse e, appena lasci, la registrazione parte. Mentre registra, l'isola mostra un cronometro rosso con **Ferma**, e nei toggle il pulsante diventa «Ferma». Il video va in Video › Screencast e si apre in Spectacle, pronto da tagliare o condividere.

**Menu e toggle si aprono come l'isola.** La capsula del pannello diventa il pannello: parte dalla pillola com'è, con le sue icone, si allarga sopra la barra senza sovrapposizioni e alla chiusura torna capsula.

**Widget più intelligenti.** Ogni widget ora può darti un suggerimento al momento giusto: una capsula di vetro che sale dal fondo del widget, con un pulsante, e sparisce dopo 20 secondi.

| Widget | Il suggerimento |
|---|---|
| Calendario | «Tra 12 min: riunione»; la sera, a che ora parte domani |
| Sistema | memoria quasi piena (e quale app la usa), disco pieno con «Libera spazio», processore caldo |
| Tempo d'uso | «Sei al PC da 1 h 30: alzati 5 minuti»; quanto meno di ieri; un limite di ore se lo vuoi |
| Batterie | «iPhone al 15%: mettilo in carica» |
| Foto | «Un anno fa, oggi: 4 foto», con «Guarda» |
| Concentrazione | se la mattina è ancora libera, propone una sessione |
| Giochi | se non giochi da qualche giorno, la sera propone di riprendere |
| Note | se una nota ha una data («chiamare Marco domani alle 9»), propone il promemoria |
| Promemoria | quelli in ritardo si spostano a domani alle 9 con un clic |

In Studio › Widget del desktop ogni widget ha ora la sua sezione: l'interruttore dei suggerimenti e una o due regolazioni (quando avvisare, ogni quanto cambiare foto, quale cartella di foto, quanto dura una sessione…). Il resto sta in «Opzioni avanzate».

### Notte: quinto giro

**Widget Musica, ricerca vera.** Le due scritte sotto «Niente in riproduzione» non ci sono più. La lente apre una finestra di ricerca che interroga da sola il catalogo musicale (lo stesso di Flow). I risultati sono divisi in Brani, Album, Playlist e Artisti, con le copertine. Un clic e il brano parte in Flow, che resta in sottofondo ridotto a icona, anche se era chiuso. La lente c'è anche mentre suona un altro brano.

**Sfondi Mocha OS, rifatti da zero.** Ora sono generati dalla scheda video: disegnati al doppio della risoluzione e poi ridotti a 4K (3840×2160), nitidi e senza bande. Sono sette stili, ciascuno con e senza logo:
- Seta: drappo di raso;
- Dune: deserto al tramonto;
- Vetro: forme lucide iridescenti;
- Vette: montagne di notte con la luna;
- Marmo: inchiostri con venature dorate;
- Scia: fili di luce a lunga esposizione;
- Nebulosa.

I vecchi sono in archivio.

**Schermata di blocco.** A riposo l'orologio sta esattamente dove l'hai messo. Quando compare l'accesso e l'orologio coprirebbe avatar e password, scivola sopra di essi e si rimpicciolisce quanto basta. Quando torna a riposo, rientra al suo posto.

**Menu «Momenti» (in alto a sinistra).** Ti saluta in base all'ora e contiene:
- **Riprendi**: l'ultimo file, l'ultimo gioco Steam e l'ultimo brano, a un clic;
- **Per la sera / la notte…**: le app che usi di più a quell'ora del giorno, imparate da come usi il PC;
- **Fissate**;
- la **ricerca in basso**: scrivi e basta, Tab apre tutte le app.

**Apertura come l'isola.** Il menu e i toggle non usano più il riquadro di Plasma. La forma nasce dalla capsula del pulsante e si allarga come l'isola, in larghezza e in altezza; alla chiusura torna capsula. I pannelli in alto hanno ora lo stesso aspetto dell'isola: vetro scuro, bordo d'accento, alti uguali. Si regola in Studio › Pannelli e dock.

**App più belle al posto di quelle vecchie** (script da lanciare con la password, `app-nuove.sh`):

| Prima | Ora |
|---|---|
| KWrite | Kate |
| Dragon | Haruna |
| KCalc | Kalk |
| KOrganizer e KAddressBook | Merkuro, che usa gli stessi dati: il calendario Google resta |

Via anche KFind e il Centro aiuto. Gwenview, Okular, Spectacle, Ark e Dolphin restano: sono già i migliori.

## 0.3 — 16 dicembre 2026

### Notte: quarto giro

**Avvio.** I monitor si spegnevano e riaccendevano a metà avvio perché il driver della scheda video arrivava tardi: la schermata di avvio partiva su un'immagine provvisoria e poi cambiava. L'animazione invece veniva tagliata: la chiusura della schermata si bloccava e dopo 6 secondi veniva interrotta di forza. Lo script `avvio-fluido.sh` (va lanciato con la password) carica il driver subito e lascia all'animazione il tempo di finire.

**Memoria.** A sistema fermo i processi di Mocha OS e Plasma occupano circa 1,1 GB. Il resto del «3 GB» è memoria della scheda video presa dalla RAM (circa 0,5–1 GB), più la cache del sistema, che si libera da sola. Cosa ho cambiato:
- Mocha Store e Mocha Studio si aprono una volta sola: se sono già aperti, tornano davanti. Prima ogni clic apriva un'altra copia dello Store da circa 500 MB.
- Plasma e KWin sprecano meno memoria per la frammentazione col tempo.

**Blocco pubblicità per tutto il sistema.** Lo script `protezione-rete.sh` (va lanciato con la password) blocca circa 80.000 domini di pubblicità e malware per ogni browser e app. L'elenco si aggiorna da solo ogni settimana. Un sito non va? Aggiungilo in `/etc/mochaos-adblock/consentiti.txt`.

**Sicurezza.** Lo stesso script chiude il firewall: prima erano aperte tutte le porte dalla 1025 in su. Ora restano aperti solo il telefono (KDE Connect) e AirPlay. Toglie anche SSH, che non usavi, e la risposta ai nomi chiesti dagli altri PC della rete.

**Terminale: Kitty al posto di Ghostty.** Kitty viene dall'archivio ufficiale di Fedora, quindi è stabile. Ha il cursore animato: scivola quando scrivi, cancelli o vai a capo, e lampeggia sfumando. Ha gli stessi colori, la stessa trasparenza e lo stesso accento. Va installato con `terminale-kitty.sh` (password).

**Poche opzioni, il resto in «Opzioni avanzate».** In ogni gruppo di Mocha Studio restano visibili solo 2–5 regolazioni essenziali. Le altre stanno chiuse sotto «Opzioni avanzate» e si aprono con un clic: vale per tutte le sezioni. Il numero accanto dice anche quante ne hai cambiate. La ricerca continua a trovare tutto. L'orologio della scrivania ora ha 10 opzioni visibili invece di 25, e ha finalmente l'anteprima.

**Widget Musica.** Quando non suona niente:
- ▶ avvia l'app musicale scelta in sottofondo, ridotta a icona (per te Flow);
- 🔍 cerca un brano: Spotify cerca direttamente; Flow non accetta ricerche da altre app, quindi si apre con il testo già copiato da incollare;
- l'ultimo pulsante apre l'app.

L'app si sceglie in Studio › Widget del desktop › Musica.

**Widget Meteo.** Un clic mostra un consiglio animato in base al tempo, all'ora e alla stagione: «Porta l'ombrello», «Ottimo per una passeggiata!», ecc. Le animazioni sono pioggia, neve, lampi, sole che pulsa, stelle o nuvole che ondeggiano. Un altro clic mostra i prossimi giorni.

**Sfondi Mocha OS.** Sei sfondi fatti apposta, ciascuno con e senza logo: Aurora, Vetro, Onde, Mocha, Notte, Linee (3840×2160). Li trovi in Studio › Sfondi, nel nuovo gruppo «Mocha OS». Il pulsante per prendere un'immagine dal PC ora c'è davvero: «Dal tuo PC…» in alto e «Scegli dal PC…» su ogni monitor.

### Notte: Ghostty non si apriva

Il terminale funzionava, ma dal menu, dal dock e con Ctrl+Alt+T non compariva nessuna finestra. Il sistema si rifiutava di avviarlo, per un'incompatibilità tra questa versione di Ghostty e la versione nuova di systemd. Ho aggiunto una regola che lo fa partire nel modo classico. Ho anche sistemato Ctrl+Alt+T, che era registrata senza tasti. Ora si apre da tutte e tre le parti.

### Notte: terzo giro

**Karere non parte più all'avvio.** Lo apri tu quando vuoi. Ho tolto l'avvio automatico sia dal desktop sia dall'impostazione interna dell'app.

**Icone delle app rifatte.** Vale per le app senza un'icona fatta apposta, come Flow. Il colore principale del logo ora diventa la forma intera (squircle, cerchio o la forma che hai scelto) e il simbolo ci sta sopra, come nell'esempio di qBittorrent. Se il logo non ha un colore principale netto, il simbolo va su una tessera chiara. Nessuna app ha più il bordo colorato: o tutte o nessuna, e ora è nessuna.

**Stile dei widget: poche scelte con anteprima.** In Studio → «Widget del desktop» ora ci sono:
- **Quali widget**: tutti e 12, con un interruttore ciascuno. Acceso lo aggiunge in un posto libero, spento lo toglie.
- **Stile**: Vetro scuro, Vetro chiaro, Colore (tinta d'accento), Pieno, Nudo (solo il contenuto, senza riquadro).
- **Trasparenza**, **Angoli** e **Ombra**.
- **Un widget diverso dagli altri**: se vuoi, puoi dare a un solo widget uno stile suo.

A destra c'è l'anteprima sul tuo sfondo, che cambia mentre regoli. Le vecchie opzioni sparse sono state tolte.

**Studio molto più veloce.**
- Apertura: da circa 2,3 secondi a circa mezzo secondo.
- Cambio di scheda: da fino a 6 secondi a meno di mezzo secondo.
- Il motivo: a ogni cambio, Studio ricopiava da Python l'elenco intero delle circa 500 impostazioni, e ogni riga creava tutti i tipi di controllo (cursore, interruttore, menu, colore…) anche se ne mostrava uno solo. Ora l'elenco si legge una volta sola e ogni riga crea solo il controllo che serve.

**Il nome ora è «Mocha OS».** «Mocha Glass Studio» diventa «Mocha Studio», e «Mocha Glass» diventa «Mocha OS» ovunque si vede: menu delle app, notifiche, widget, Alt+Tab, suoni, tema dell'editor, profilo predefinito di Studio. Il vetro resta uno degli stili disponibili.
- Le cartelle interne (`mochaglass-…`) restano com'erano, per non rompere niente.
- Restano col vecchio nome il tema di avvio (serve la password per cambiarlo) e questa cartella dei documenti.
- Copia dei file com'erano prima del cambio: `mochaglass-archivio/nome-mocha-glass-*.tar.gz`.

### Notte: secondo giro di segnalazioni

**Comandi senza IA.** Spotlight e Mocha AI capiscono da soli, senza chiedere all'IA, le azioni sul sistema:
- luminosità e volume, anche detti in modo vago: «abbassa la luminosità» = −15%, «abbassa molto» = −40%, «un po'» = −8%; «volume al 30», «muto»;
- riavvia, spegni, esci (con 30 secondi per annullare), sospendi, blocca lo schermo;
- cerca un file o una cartella, apri un percorso (es. `~/Documenti`);
- note, timer, promemoria, Non disturbare, luce notturna, modalità, concentrazione, aprire un'app;
- più azioni insieme: «ricordami di andare dal dentista domani alle 9 e abbassa la luminosità al 40%».

In Spotlight compare come primo risultato («Promemoria domani alle 09:00… · Luminosità al 40%»): Invio e lo fa. Mocha AI risponde in un attimo. L'IA serve solo per il resto.

**Isola a schede.** Aprendo l'isola ci sono le schede **Calendario**, **Meteo** (ore e prossimi giorni), **Media**, **Scorciatoie** (copia, incolla, taglia, appunti, converti il testo copiato, testo dallo schermo, cattura, registra, Mocha Lens, frasi pronte, emoji, note) e **Comandi** (Non disturbare, luce notturna, muto, blocca, luminosità e volume ±, timer, sospendi, Mocha AI, più un campo dove scrivere un comando). In Mocha Studio › Isola scegli quali schede vuoi.

**Widget: tutti in Studio.** In Mocha Studio › Widget del desktop ci sono tutti i 12 widget di Mocha: accendine o spegnine uno e solo quello viene aggiunto (in un posto libero) o tolto, gli altri restano dove sono. Puoi anche regolare l'aspetto di tutti (opacità, colore d'accento, angoli, ombra, bordo) o di uno solo. Tasto destro su un widget › **Personalizza questo widget…** apre lo Studio nel punto giusto.

**Icone: si adattano solo quelle senza un'icona fatta apposta.** Steam, lo Store e le icone del tema restano come sono. Ora vengono messe su una tessera solo Flow (il logo rettangolare rosso), Gemini e ArtCraft. In Studio › Icone puoi sempre scegliere «Tutte le app».

**Terminale: Ghostty.** Ghostty è un terminale moderno e veloce, con lo stesso vetro sfocato e gli stessi colori di Mocha (segue l'accento). Si installa con `sudo bash ~/.local/share/mochaglass-fixes/terminale-ghostty.sh`, che toglie anche Konsole, Ptyxis («Terminale») e Kitty, lo mette nel dock al posto di Konsole e gli assegna Ctrl+Alt+T. Dolphin resta: per Mocha non c'è niente di meglio.

**Memoria.** Il sistema da solo, senza app aperte, ora usa circa 1,1 GB di programmi (prima ~1,5 GB); con la parte del kernel e della scheda video si arriva intorno ai 2 GB. Tolti: KRunner (il vecchio cercatore, 385 MB: Spotlight non lo usa), tre servizi del colorizzatore dei pannelli che Mocha non usa, ~190 MB di memoria video dell'isola, l'avvio automatico di Gemini. Karere (WhatsApp, ~800 MB) resta all'avvio per non perdere i messaggi.

### Sera: correzioni e personalizzazioni (le tue segnalazioni)

**Riavvio che si blocca.** I log dicono cosa succedeva: dopo un riavvio la schermata di caricamento non si chiudeva e teneva occupata la scheda video, quindi la schermata di accesso non arrivava mai. In più, al riavvio Mocha ridisegnava la schermata di avvio (1-2 minuti a schermo fermo). La correzione va lanciata una volta: `sudo bash ~/.local/share/mochaglass-fixes/riavvio-sicuro.sh`. Dopo, se la schermata di caricamento si inceppa viene chiusa da sola, e il ridisegno dell'avvio si fa in sottofondo, non più allo spegnimento.

**Sfondo che spariva.** Non era il riavvio: il riordino automatico di «Scaricati» spostava l'immagine dello sfondo in Scaricati/Immagini. Ora non sposta più i file che usi come sfondo o schermata di blocco, e lo sfondo vivo riprova da solo se l'immagine non si apre. Lo sfondo è stato rimesso.

**Meno memoria.** Lo sfondo vivo teneva in memoria due foto e una tela enorme per monitor anche quando non servivano; l'immagine del profilo nel menu era caricata a grandezza piena; i servizi di Mocha ora restituiscono la memoria libera. Plasma è sceso da circa 560 a circa 410-440 MB, l'isola da 150 a 130 MB. La parte più grande dei 4 GB all'avvio però non è di Mocha: Karere (WhatsApp) ≈ 830 MB, Gemini ≈ 420 MB, Claude ≈ 1 GB.

**Rispondere dall'isola.** «Rispondi» ora apre un campo di testo dentro l'isola: scrivi e premi Invio.
- App con risposta rapida (Telegram, KDE Connect, Thunderbird…): la risposta arriva davvero all'app, senza aprirla.
- Karere e le altre app WhatsApp: l'isola apre la chat del messaggio e scrive la risposta per te.

**Scegli cosa mostra l'isola** (Mocha Studio › **Isola**): notifiche, musica, timer, download, microfono/webcam, volume, testo copiato, spegnimento programmato; a riposo solo l'ora, ora e giorno, ora e data o un puntino, più secondi, meteo, prossimo impegno e modalità attiva; opacità, bordo e apertura al passaggio del mouse.

**Orologio della scrivania personalizzabile** (Mocha Studio › **Orologio della scrivania**), come quello della schermata di blocco: carattere, spessore, grandezza, 12/24 ore, secondi, ore e minuti uno sopra l'altro, colori di ore e minuti (anche nel colore d'accento), data sopra o sotto con formato e maiuscole, allineamento, ombra, bagliore, sfondo di vetro. I cambi si vedono in due secondi.

**Icone tutte nello stesso stile** (Mocha Studio › **Icone**): forma squircle, quadrato arrotondato (con l'arrotondamento che vuoi, fino al cerchio), cerchio o originale; per tutte le app o solo per quelle senza un'icona adatta. Le icone senza fondo finiscono su una tessera scura, nel colore d'accento, chiara o del loro colore; le app senza nessuna icona ricevono una tessera con l'iniziale. Valgono in dock, menu e Spotlight e si aggiornano da sole quando installi un'app o cambi accento. Ora è attiva la squircle.

**Mocha Store › GitHub.** Accanto a ogni progetto compaiono i sistemi per cui pubblica file (Linux, Windows, macOS, Android). «Installa» c'è solo se esiste davvero un file installabile su questo PC; altrimenti c'è il motivo («Solo Windows», «Nessuna versione da scaricare»…). La casella **Solo installabili** nasconde gli altri.

**Mocha Windows** (programmi Windows): doppio clic su un `.exe` o `.msi`. Dal 24 dicembre 2026 c'è la finestra «Programmi Windows», vedi in alto.

---

## 0.2 — 14 dicembre 2026

### Pomeriggio: l'OS come nel video, più IA e GitHub nello Store

**Mocha AI con l'IA che preferisci.** Oltre a Claude ora puoi usare **ChatGPT (OpenAI), Gemini, Mistral, DeepSeek, Grok, Groq, OpenRouter**, un'IA **sul PC** (Ollama o LM Studio, senza chiave e senza internet) o un servizio compatibile a tua scelta. In Impostazioni › **Mocha AI** scegli il fornitore, incolli la chiave (resta solo sul PC) e scegli il modello. Gli strumenti (Non disturbare, luminosità, modalità, app…) funzionano con tutti; nella chat compaiono come etichette, es. «Non disturbare · acceso».

**Mocha Store cerca anche su GitHub.** Quando cerchi qualcosa, sotto le app di Fedora, Flathub, COPR ecc. compaiono i progetti GitHub con stelle e descrizione: **Installa** sceglie da solo il file giusto per Fedora (pacchetto .rpm, poi Flatpak, AppImage o programma da riga di comando in ~/.local/bin) e **Rimuovi** lo toglie. Si può spegnere da Sorgenti. Senza account GitHub si possono fare circa 10 ricerche al minuto. Se le app trovate sono poche, i risultati di GitHub salgono subito sotto.

**Notifiche: «Rispondi».** Per le app che offrono la risposta rapida (es. Telegram, messaggi di KDE Connect, ZapZap/WhatsApp, Thunderbird) l'isola mostra **Rispondi**, che apre la chat giusta. Scrivere la risposta dentro l'isola non è possibile: Plasma non permette ad altri programmi di consegnare le risposte.

**Come nel video:**
- **Orologio grande sulla scrivania** (ora + «Lunedì 14 dicembre») sopra meteo e musica.
- **Spotlight** risponde con Mocha AI direttamente nella finestra: scrivi «?» e la domanda, Invio; un secondo Invio continua in Mocha AI.
- I file trovati «dentro» i documenti mostrano dove: «contiene «fattura» · Documenti › Casa».
- **Colore d'accento** in Impostazioni › Aspetto: «A» = automatico dallo sfondo, oppure uno dei sei colori.
- **Dock**: Dolphin, Konsole, KWrite, Mocha Store, Firefox, Impostazioni e Mocha AI; Impostazioni e Mocha AI hanno icone nuove nel colore d'accento.
- **Pulizia**: «1 scelto» (prima diceva «1 scelti»). «Perché è lento?»: sistemati i colori dello stato che non comparivano.

**Video di presentazione v3** (1 min e 52 s): nuove scene **Mocha Store** (ricerca, risultato da GitHub, installazione) e **Manutenzione** (Pulizia e «Perché è lento?»), testi identici a quelli veri, «La tua IA» in «E molto altro».

### Mattina: Island e Mocha TV come nella presentazione

**Mocha Island** ora è identica al filmato: pillola nera con bordo nel colore d'accento, ora e giorno in italiano, copertina e barre per la musica, anello che gira per il timer, passaggi morbidi tra uno stato e l'altro.
- **Le notifiche arrivano nell'isola**, con l'icona dell'app, il testo e i loro pulsanti (es. *Rispondi*, *Più tardi*). Toccandole si apre l'app. Restano di più se sono urgenti e non spariscono finché ci tieni sopra il mouse. Mentre è attivo, i popup di Plasma per quelle app vengono spenti; si torna come prima da Impostazioni › Notifiche › **Notifiche nell'isola**.
- Con **Non disturbare** acceso le notifiche restano silenziose anche nell'isola.
- L'isola **non sparisce più** quando un monitor va in standby o si scollega: si sposta da sola sullo schermo principale e torna al suo posto.

**Mocha TV** rifatta come nella presentazione: titolo grande dell'elemento scelto, sfondo che sfuma dall'immagine del gioco, righe di copertine che scorrono.
- Riga **Recenti** in alto con le ultime cose aperte.
- **I tuoi video** si guardano dentro Mocha TV, con anteprime; Invio pausa, ← → per tornare indietro o andare avanti, ↑↓ volume, Home per uscire. Se un formato non si apre, parte il lettore predefinito.
- **Controller** usabile anche senza Steam: croce o levetta per muoversi, A apre, B torna indietro, tasto Guida torna a Mocha TV.
- Netflix, Prime Video, Disney+ e Mediaset Infinity si aprono nella **finestra TV**; quando la chiudi (Alt+F4 o tasto Guida) torni da solo a Mocha TV.
- Per guardarli **dentro** Mocha TV serve il modulo Widevine di Google: `python3 ~/.local/share/mochaglass-tools/mt.py tv widevine` lo scarica dal canale ufficiale (lo stesso di Firefox), ne controlla la firma e lo installa.

### Notte: il grande giro

**L'isola è diventata l'orologio.** In alto al centro ora c'è sempre una pillola con l'ora: cliccala e si apre il mese, con i pallini nei giorni con impegni, gli appuntamenti del giorno e i promemoria. Quando c'è un'attività (musica, timer, download, registrazione…) l'isola mostra quella e l'ora si sposta a destra. Il vecchio orologio di KDE nel pannello è stato tolto.

**Niente più tremolio** aprendo il calendario o i menu in alto: i popup ora compaiono solo in dissolvenza e il vetro dietro le finestre non si accende e spegne più quando un popup prende il fuoco.

**Mocha AI** (Windows + X): l'assistente del sistema, fatto con Claude. Risponde in italiano e fa le cose per te: modalità, Non disturbare, luminosità, volume, luce notturna, promemoria, sessioni di concentrazione, aprire app e impostazioni, cercare file, dire perché il PC è lento. Lo trovi anche:
- in Spotlight: scrivi **«?»** e la domanda;
- nell'isola: copi un testo lungo e compaiono **Riassumi / Traduci / Correggi**;
- in Dolphin: tasto destro su un documento, un PDF o un'immagine › **Chiedi a Mocha AI**;
- nel Centro di controllo: **Riassumi** le notifiche.
Usa il tuo **abbonamento a Claude** passando da Claude Code: niente chiave API e nessun costo in più (conta nei limiti d'uso dell'abbonamento). Può usare il computer solo attraverso gli strumenti di Mocha: ogni altro comando viene rifiutato. Se un giorno smette di rispondere, apri Claude e rifai l'accesso. In Impostazioni › **Mocha AI** puoi passare a una chiave API, se mai ti servisse.

**Mocha Lens** (Windows + Shift + X): selezioni un pezzo di schermo e chiedi cosa c'è, lo traduci o ne estrai il testo.

**Centro di controllo**: ora ha le **notifiche recenti** (apri, chiudi, cancella, riassumi) e i pulsanti per Mocha AI e per le nuove Impostazioni.

**Mocha TV**: dal menu, a tutto schermo, da usare dal divano con frecce e Invio (o col controller via Steam): giochi con le copertine, siti di streaming, i tuoi video, Steam Big Picture, modalità Gioco, musica, spegnimento.

**Sfondi vivi** (Impostazioni › Aspetto): lo sfondo si muove piano e segue il meteo vero: ombre di nuvole, pioggia, neve, nebbia, lampi nei temporali, stelle nelle notti serene, una lama di luce nei giorni di sole. Per vedere un effetto subito: `python3 ~/.local/share/mochaglass-accent/vivi.py prova neve` (anche pioggia, temporale, nebbia, nuvole, stelle, sole). Si ferma da solo in modalità Gioco e Presentazione. Rotazione, Studio e colore d'accento funzionano come prima.

**Suoni Mocha 2**: ogni modalità ha il suo accordo, la fine della concentrazione ha la sua melodia, Mocha AI e Lens hanno un tocco leggero. Dalle 21 alle 7 parte da solo il tema **notte**, più morbido.

**Profili per app** (Impostazioni › App): OBS accende la Presentazione, Zoom/Teams la Concentrazione, Kodi/Stremio il Relax; chiusa l'app torna tutto com'era. Se una modalità l'hai accesa tu, resta la tua.

**Ricerca dentro i file**: in Spotlight scrivi **«dentro …»** e trovi i documenti che contengono quella parola (ora indicizzati anche Scaricati e Scrivania). In Dolphin ci sono i luoghi **Sfondi** e **Schermate**.

**Il tuo Mocha**: dal menu, l'anno in numeri, una scheda alla volta: ore al PC, app preferite, musica, giochi, concentrazione, promemoria, sfondi.

**Video di presentazione**: «Mocha OS - presentazione.mp4» in questa cartella (80 secondi, 1080p, musica originale).

**ISO di Mocha OS (in preparazione)**: gli script sono pronti in `~/.local/share/mochaglass-fixes/iso/`. La ISO contiene Mocha OS ripulito dai dati personali; installazione grafica con Calamares in stile Mocha e Benvenuto al primo avvio. Manca solo la costruzione (scarica ~3-4 GB, chiede la password).

**L'isola sul monitor giusto**: ora sta sul monitor principale (quello di destra). Per spostarla sull'altro: **clic destro sull'isola**, e se lo ricorda.

**Mocha TV, streaming dentro l'app**: YouTube (versione TV, si comanda con le frecce), RaiPlay e Twitch si guardano dentro Mocha TV; gli accessi restano salvati. Per tornare alle righe: tasto **Home** o il pulsante «← Mocha TV» che compare muovendo il mouse. Netflix, Prime Video, Disney+ e Mediaset Infinity usano una protezione (Widevine) che il motore web di Mocha TV non ha: si aprono nella **finestra TV di Firefox**, a tutto schermo e senza barre, con un profilo separato. La prima volta Firefox scarica da solo il componente per i contenuti protetti. Si chiude con Alt+F4.

Sistemato anche: le Impostazioni non restano più ferme 15 secondi quando il gestore dello scheduler (scx_loader) non risponde.

### Widget che si adattano allo spazio

Ingrandisci un widget (in modalità modifica, trascinando il bordo) e mostra più cose invece di ingrandirsi e basta.
Sulla griglia del desktop: **6×3** è la forma di sempre, **6×6** è quella grande, **12×6** quella larga.
- **Musica**: grande = copertina grande, titolo, album e comandi. Più alto (6×9) o largo (12×6) = anche il **testo che scorre con la canzone** (clic su una riga per saltare lì).
- **Meteo**: grande = percepita, umidità, vento, **alba e tramonto**, **12 ore con la probabilità di pioggia** e **7 giorni**.
- **Sistema**: grande = **andamento degli ultimi 2 minuti** (processore, memoria, rete) e i **programmi che consumano di più adesso**.
- **Tempo d'uso**: grande = anello grande, **la giornata ora per ora** e **tutte le app** con la loro barra.
- **Calendario**: più alto = più impegni; largo = il mese a sinistra e **l'agenda** dei prossimi giorni a destra.

### Mocha OS ovunque

- **Informazioni sul sistema** (Impostazioni) ora dice **Mocha OS**, con il logo nel colore d'accento.
- **Riepilogo nel terminale** (`fastfetch`): logo Mocha OS e colori dell'accento (prima aveva i colori di un altro tema).
- **Avvio**: tolta la scritta "Mocha Glass" in basso. ⚠️ Serve lanciarla una volta tu: `sudo bash ~/.local/share/mochaglass-fixes/avvio-senza-scritta.sh`
- **Menu di avvio (GRUB)**: le voci si chiamano **Mocha OS (Linux X.Y.Z)** e **Mocha OS (ripristino)**, anche dopo gli aggiornamenti del kernel. ⚠️ Da lanciare una volta: `sudo bash ~/.local/share/mochaglass-fixes/avvio-mocha-os.sh` (con `annulla` alla fine torni ai nomi di Fedora).

### Impostazioni nuove, in stile Mocha OS

**Windows + I** (o «Impostazioni» nel menu) apre le Impostazioni di Mocha OS: barra laterale con 11 categorie (Rete e Internet, Suono, Schermi, Aspetto, Notifiche, Energia, Tastiera e mouse, App, Account e privacy, Sistema, Accessibilità) e ricerca che capisce anche senza accenti («luminosita»).
- In ogni pagina, prima i **comandi rapidi** (Wi-Fi, Bluetooth, volume, microfono, luminosità, luce notturna, non disturbare, prestazioni, modalità…), poi le **pagine complete** (↗ apre la pagina KDE, › apre uno strumento Mocha).
- **Sistema** mostra la scheda del PC: processore, grafica, memoria, disco, da quanto è acceso.
- Le impostazioni KDE originali restano a un clic: «Tutte le impostazioni KDE» in fondo alla barra laterale. Per tornare a quelle di prima, cancella `~/.local/share/applications/systemsettings.desktop`.

### Cinque widget nuovi (cerca «Mocha OS» in «Aggiungi oggetti»)

- **Promemoria**: le cose da ricordare con la spunta; scrivi «domani alle 9 chiama…» direttamente nel widget. Sono gli stessi di «ricordami» in Spotlight.
- **Giochi recenti**: copertine Steam, un clic e il gioco parte. Grande: l'ultimo gioco in evidenza con «Gioca».
- **Foto**: le foto di Immagini (senza schermate) una dopo l'altra con dissolvenza; rotella = prossima, clic = apri. Finché non ci sono foto mostra gli sfondi.
- **Batterie**: mouse, cuffie e controller Bluetooth, telefono con KDE Connect.
- **Concentrazione**: timer da 25, 50 o 90 minuti; accende la modalità Concentrazione (notifiche in silenzio) e la spegne a fine sessione, con un avviso. Conta i minuti fatti oggi.

### Benvenuto in Mocha OS

Una guida di cinque pagine: scorciatoie, app di Mocha OS (si aprono con un clic), widget. Compare da sola al prossimo accesso, una volta; poi la trovi nel menu come «Benvenuto in Mocha OS».

---

### 14 dicembre 2026 — Video di presentazione v2

- Nuovo filmato `Mocha OS - presentazione.mp4` (92 s, 1080p 60 fps, ~84 MB): pagine simulate dal vivo (Island, Spotlight, Mocha AI, Impostazioni, Mocha TV), camera animata, musica originale.
- Controllo qualità fotogramma per fotogramma: niente bordi neri negli zoom, sfondi senza gradini di colore, codifica ad alta qualità (SSIM 0,99 rispetto all'originale senza perdita).
- Sorgenti in `~/.local/share/mochaglass-promo/v2/` (rigenerabile con `finale.sh`).

### 14 dicembre 2026 – Sera

- **Menu di avvio (GRUB) nuovo**: logo Mocha OS, pannello di vetro con icone per ogni voce, conto alla rovescia, voci in italiano («Impostazioni del firmware (UEFI)», «Riavvia», «Spegni»). Si annulla con `sudo bash ~/.local/share/mochaglass-fixes/boot/menu-avvio.sh --ripristina`.
- **Dettatura vocale** in Mocha AI e in Spotlight (microfono o Ctrl+D), tutta sul PC. Si attiva da Impostazioni › Mocha AI › Dettatura vocale › Attiva (scarica motore e modello italiano, ~500 MB).
- **Mocha TV**: Widevine installato (Netflix, Prime Video, Disney+ dentro Mocha TV).
- **Isola**: ombra sfumata vera al posto dell'alone scuro a gradino; «Testo copiato» ha l'icona di copia invece della «ⓘ».
- **Impostazioni**: icone della barra laterale tutte nello stesso stile monocromatico; Mocha AI con l'icona ✦; riga «Dettatura vocale».
- **Tempo d'uso / La tua settimana**: niente più «Agente di autenticazione di PolicyKit» né voci strane («15»); le finestre di Mocha sono raccolte in «Strumenti di Mocha».
- **Oggi**: copertina del brano nella scheda Musica; durante il controllo aggiornamenti non dice più «Il sistema è a posto».
- **Finestre di Mocha**: il contenuto entra con una breve salita in dissolvenza; pulsante di chiusura uguale ovunque (Note, Settimana, USB, Anteprima, Rinomina).
- Benvenuto: tolta la parola «vetro».
- **Spotlight**: i risultati entrano con una breve dissolvenza, uno dopo l'altro.
- **Pannello rapido**: Mocha AI e «Riassumi» con l'icona ✦ al posto della «ⓘ».
- **Mocha TV**: i giochi senza copertina verticale mostrano l'immagine grande del gioco invece di un riquadro vuoto.
- **Icone**: «Impostazioni di debug KDE» e «Navigatore journald» ora hanno l'icona nello stile del tema; tolta dal menu la voce dell'installer («Installa il sistema»), che serve solo nella ISO.
- **Mocha TV, siti di streaming con tastiera e controller**: in Netflix, Prime Video, Disney+ e gli altri le frecce (o croce/levetta) spostano una cornice d'accento tra i titoli, Invio/A apre, Esc/B chiude l'anteprima o torna alla pagina prima (ed esce solo alla fine); Home/Guida torna a Mocha TV. Mentre il video va a tutto schermo le frecce restano al sito (avanti/indietro, volume). Backspace non chiude più il sito, così si può scrivere nella ricerca.
- **Mocha TV**: le anteprime che partono da sole (trailer in cima, video nella scheda del titolo) non bloccano più le frecce; solo il lettore vero si tiene le frecce. Niente più mini anteprime aperte dalla selezione.
- **Mocha TV**: aprendo un titolo la selezione va subito su «Riprendi»/«Riproduci»: basta un secondo Invio (o A) per far partire il video.
- **Mocha TV, pulsanti del lettore**: durante un video, freccia giù (o su) mostra la barra in basso e seleziona Pausa; sinistra/destra tra i pulsanti (−10, +10, Episodi, Sottotitoli…), Invio li preme, Esc/B torna al video. La barra resta visibile finché la usi.
- **Mocha TV**: corretto il lettore di Netflix: i pulsanti della barra si cercano in tutto il lettore (prima solo nel riquadro del video, dove non ci sono). Mocha TV muove davvero il puntatore per tenere la barra visibile.
- **Mocha TV**: nel lettore di Netflix il contenitore grande quanto lo schermo non «copre» più i pulsanti: ora si selezionano Pausa, −10, +10, Prossimo, Episodi, Sottotitoli.
- **Mocha TV**: un gruppo che contiene più pulsanti (la barra del lettore di Netflix) non si seleziona più al posto dei pulsanti; la navigazione entra anche nei lettori «incapsulati» come quello di Disney+.
- **Mocha TV**: nel lettore la pagina non scorre più quando ti muovi tra i pulsanti (prima il video «scappava» oltre la pagina); nelle altre pagine scorre solo se il titolo scelto è fuori dallo schermo.
- **Dove eravamo / Sessioni**: «Riapri questo momento» e le sessioni salvate avviano le app vere (prima aprivano pagine di errore in Firefox); niente più finestre di sistema tra le app del momento; le app già aperte non si raddoppiano.
- **Correzione importante**: le app aperte dagli strumenti di Mocha (immagini da «Dove eravamo», file, link, app da «Riapri questo momento», dall'isola…) non ereditano più le impostazioni dei pannelli di Mocha: prima, ad esempio, Gwenview si apriva senza bordi e incollato a tutto il monitor.
- **Mocha TV e controller**: il controller funziona anche con Steam aperto (prima veniva ignorato); sul Pro Controller Nintendo A conferma e B torna indietro, come su Switch. **Mocha TV si apre da sola** quando colleghi o accendi un controller (non se è già aperta, se stai giocando o se lo schermo è bloccato). Per spegnerla: `python3 ~/.local/share/mochaglass-tools/mt.py tv controller spento` (riaccendi con `acceso`).

## 0.1 — 13 dicembre 2026

### Aspetto

- **Avvio del desktop** con la schermata Mocha Glass nel colore dell'accento.
- **Arrivederci**: allo spegnimento o al riavvio il logo si ricompone al contrario.
- **Schermata di blocco "ambiente"**: quando il PC è bloccato e fermo mostra meteo e brano in ascolto.
- **Finestre**: si aprono crescendo dal punto del clic, con un lampo di luce; quelle dietro diventano smerigliate (Meta+Alt+F per spegnere/accendere).
- **Scuoti una finestra** e le altre si riducono a icona; scuotila di nuovo e tornano.
- **L'accento "respira"**: si scalda verso il rosa quando il processore lavora tanto (`mt accento respira off` per spegnerlo).
- **Accento dalla musica**: se vuoi, il colore segue la copertina del brano.
- **Notifiche** con entrata a rimbalzo e **bordo di luce** del colore dell'app che le manda.
- **Stessi colori ovunque**: terminale, Konsole, VS Code, Firefox (anche la pagina nuova scheda), Telegram, ZapZap, Okular, l'editor di testo KDE, MangoHud.
- **Steam e Big Picture** con il tema Mocha Glass (Millennium) e il bagliore delle copertine.
- **Vassoio di sistema** ripulito dalle icone inutili.

### Mocha Island (la pillola in alto al centro)

- Mostra musica, timer, download, microfono/fotocamera in uso, registrazione dello schermo, spegnimento programmato.
- Sostituisce l'avviso del volume.
- **Appunti che capiscono**: se copi un'email, un IBAN, un colore, un telefono, un indirizzo, un codice di spedizione o un conto, propone l'azione giusta.
- **Scaffale**: linguetta sul bordo destro dove parcheggiare file trascinandoli dentro e fuori.

### Strumenti nuovi (con scorciatoia)

| Cosa | Come si apre |
|---|---|
| Oggi (saluto, meteo, impegni, promemoria, da fare) | Meta+Alt+O, e da solo al primo accesso del mattino |
| Dove eravamo (la giornata su una linea del tempo) | Meta+Z |
| Testo rapido (frasi e dati che scrivi spesso) | Meta+Alt+T, oppure `;codice` in Spotlight |
| Perché è lento? (chi usa processore, memoria, disco) | Meta+Esc (il Monitor di sistema KDE ora è Ctrl+Shift+Esc) |
| Note veloci | Meta+Alt+N |
| Contagocce | Meta+Shift+C |
| Mocha Giochi | Meta+Shift+G |
| Schermi | Meta+Shift+P |
| Mixer audio / uscita audio successiva | Meta+Alt+M / Meta+Alt+A |
| Attività (Lavoro, Studio, Serata) | Meta+Alt+W |
| Finestra sempre in primo piano | Meta+Shift+T |
| Pulizia (cosa occupa spazio) | Spotlight: «pulizia» |
| Tempo d'uso e riepilogo della settimana | Spotlight o widget |
| Guida alle scorciatoie | Meta+/ |

### Spotlight (Alt+Spazio): cose che ora capisce

- «ricordami domani alle 9 di chiamare Luca» → promemoria nel calendario, in Oggi e con avviso all'ora giusta.
- «nota …», «timer 10 minuti», «spegni tra 1 ora» / «annulla spegnimento».
- «salva sessione Lavoro» e «sessioni» per riaprire finestre e file com'erano.
- «lavoro», «studio», «serata», «giochi», «schermi», «accento musica», «dove eravamo».
- Appunti recenti, emoji con `:`, testo da screenshot, registrazione dello schermo.

### File e documenti (tasto destro in Dolphin)

- **Immagini**: imposta come sfondo, converti, riduci peso, copia il testo dell'immagine.
- **PDF**: unisci, dividi, estrai pagine, ruota, riduci peso, rendi ricercabile, firma con la tua firma. L'originale non viene mai toccato.
- **Condividi** con KDE Connect o LocalSend.
- **Scaricati** ordinati per tipo da soli (non cancella mai niente).

### Automatismi (lavorano da soli)

- **Modalità Gioco** automatica quando avvii un gioco Steam, con lo scheduler veloce.
- **Risparmio energetico** a schermo bloccato, e al rientro torna il profilo di prima (anche dopo un riavvio).
- **Orari**: Concentrazione lun-ven 9-13, Relax 22-6.
- **Cuffie Bluetooth**: l'audio passa a loro quando le colleghi.
- **Pause gentili** dopo tanto tempo al PC.
- **Avvisi**: chiavette USB, riepilogo della domenica sera, promemoria.
- **Guardiano degli aggiornamenti**: dopo ogni aggiornamento rimette a posto temi e Steam.

### Widget sul desktop

- Tempo d'uso, note, aggiornamenti, meteo: tutti in vetro e con l'accento del momento.

### Prestazioni e sicurezza del sistema

- **Memoria compressa più efficiente** (zram zstd) e gestione della memoria adatta a 16 GB.
- **Scheduler veloce per i giochi** (si accende solo in modalità Gioco).
- **Avvio più rapido**: il menu di avvio è nascosto (tieni Shift per vederlo).
- **Controllo mensile dell'integrità del disco**, con il risultato nel check-up.
- **Copia di sicurezza** del sistema prima di ogni modifica importante.
- **Pulizia del sistema**: tolti servizi e app inutili (segnalazione errori, ecc.).
- **Profilo energetico** diverso per ogni modalità.

### Da fare a mano (facoltativo)

- **BIOS**: attivare **Fast Boot** e, se vuoi più memoria video, **UMA a 4 GB**.

### Non ancora visti dal vivo

- Smerigliatura e apertura delle finestre, "scuoti", isola sullo schermo vero: se qualcosa non convince, dimmelo.

