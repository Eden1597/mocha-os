# Installare Mocha OS

*[English](INSTALL.md)*

Ci sono due strade: [la ISO](#dalla-chiavetta-con-la-iso), per un PC senza Fedora, oppure [un solo comando](#su-una-fedora-che-usi-già), se hai già Fedora KDE. Lo stesso comando aggiorna un Mocha OS già installato.

## Versione 1.4: ritirata

Ha un difetto nella cornice delle finestre: con alcuni sfondi il desktop può chiudersi mentre lavori. Download e installazione sono fermi finché non è pronta la versione corretta.

Se l'hai già installata, lancia questo comando e continua a usarla come prima. Spegne solo l'effetto che causa il difetto:

```bash
python3 ~/.local/share/mochaglass-accent/luce.py no
```

## Che PC serve

| | Minimo | Consigliato |
|---|---|---|
| **Sistema** | Fedora 45 KDE a 64 bit (x86_64), Plasma 6.8 | lo stesso, aggiornato |
| **Processore** | 2 core, 2 GHz | 4 core, 2 GHz |
| **Memoria** | 4 GB | 8 GB |
| **Disco** | 5 GB liberi per aggiungere Mocha OS a Fedora, 20 GB per installare tutto dalla ISO | 40 GB, per avere posto per app e file |
| **Scheda video Intel** | Core di 5ª generazione (Broadwell, 2014) | come il minimo |
| **Scheda video AMD** | Radeon HD 7750 (GCN, 2012) | come il minimo |
| **Scheda video NVIDIA** | GeForce GTX 745 o 750 (Maxwell, 2014) | GeForce GTX 1650 o RTX 2060 e successive (Turing) |
| **Giochi Windows** | Vulkan 1.4, con Mesa 25.1 o NVIDIA 575.51.02 | come il minimo |
| **Schermo** | 1024 × 768 | 1920 × 1080 |

Computer con processore ARM (Apple M1 e successivi, Snapdragon) non sono supportati.

### Memoria misurata

Mocha OS 1.4 in una macchina virtuale con 4 core. «In uso» vuol dire Firefox con cinque pagine, gestore dei file, editor di testo, Impostazioni e musica aperti insieme.

| Memoria del PC | Usata a riposo | Usata in uso | Spostata sullo scambio, in uso | App chiuse per mancanza di memoria |
|---|---|---|---|---|
| 8 GB | 1832 MB | 3114 MB | 0 MB | nessuna |
| 4 GB | 1829 MB | 3027 MB | 10 MB | nessuna |
| 3 GB | 1803 MB | 2334 MB | 1013 MB | nessuna |
| 2 GB | 1409 MB | 1713 MB | 1699 MB | nessuna |

Con 3 GB o meno il sistema parte, ma deve spostare di continuo dati fuori dalla memoria: per questo il minimo è 4 GB. Con 2 core e 4 GB la memoria usata è la stessa (3041 MB in uso).

Fedora con KDE e Mocha OS occupano 7,4 GB sul disco dopo i primi accessi. Mocha OS da sola ne aggiunge 0,5.

### Da dove vengono questi numeri

- **Misurati in macchina virtuale:** memoria e spazio su disco.
- **Dai requisiti ufficiali di Fedora 45:** processore e schermo minimo. Lo schermo consigliato è il primo formato comune in cui tutte le finestre di Mocha OS si aprono a grandezza piena (la più grande è 1320 × 880).
- **Dall'elenco delle schede seguite dai driver** (Mesa, NVIDIA e DXVK): schede video e Vulkan.
- **Scelta nostra:** i 40 GB consigliati.
- **Provato su un PC vero:** uno solo, con Ryzen 7 8745HS, Radeon 780M e 16 GB. Le schede più vecchie della tabella non le abbiamo ancora provate.

## Dalla chiavetta, con la ISO

Per un PC senza Fedora, o per provare Mocha OS senza installarlo. **È una versione di prova:** su un PC vero è stata solo avviata da chiavetta, e l'installazione è stata provata solo in macchina virtuale. Prima fai una copia dei tuoi file.

1. Scarica la ISO e la sua impronta: tornano su [SourceForge](https://sourceforge.net/projects/mocha-os/) con la versione corretta.
2. Controlla il file scaricato. Apri il terminale in quella cartella e lancia questo comando: deve rispondere `OK`.

```bash
sha256sum -c Mocha-OS-1.4.iso.sha256
```

3. Scrivi la ISO su una chiavetta da almeno 8 GB con [Fedora Media Writer](https://fedoraproject.org/workstation/download) («Seleziona file .iso»). **Tutto quello che c'è sulla chiavetta viene cancellato.**
4. Avvia il PC dalla chiavetta, scegli la lingua e poi «Prova»: il disco non viene toccato. «Installa» apre l'installatore.

Con l'avvio sicuro acceso il menu della chiavetta è di solo testo: è normale.

## Su una Fedora che usi già

Serve **Fedora 45 con KDE Plasma**. Apri il terminale, incolla questo comando e premi Invio:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Eden1597/mocha-os/main/installa.sh)
```

Prima di cambiare qualcosa dice cosa farà e chiede conferma. Poi scarica Mocha OS, controlla che il file sia quello giusto e chiede la tua password. Alla fine riavvia il PC.

- **I tuoi file e le tue app restano.**
- **La scrivania prende l'aspetto di Mocha OS** dal primo accesso. Una copia di quello di prima resta in `~/.local/state/mochaos/aspetto-precedente/prima-di-mocha`.
- **Le tue scorciatoie da tastiera restano**, tranne quelle che servono a Mocha OS.
- **Si aggiungono due fonti di programmi** fuori da Fedora, su Copr: Darkly, lo stile delle finestre, e Panel Colorizer, il vetro delle barre.

Per tenere l'aspetto che hai, aggiungi `--keep-look` in fondo al comando. Puoi prendere quello di Mocha OS più avanti con `mochaos-aggiorna --inizio`.

Chi vuole leggere lo script prima di lanciarlo lo trova qui: [installa.sh](installa.sh).

### Lingua

Mocha OS parla italiano, inglese, spagnolo, tedesco, francese e portoghese brasiliano. Parte nella lingua del sistema, o in inglese se non è una di queste sei. Si sceglie nel Benvenuto o in Impostazioni › Sistema: Mocha OS cambia subito, il resto del sistema dal prossimo accesso.

### Aggiornamenti

Per passare a una versione nuova si rilancia lo stesso comando dell'installazione. Poi, al primo accesso, `mochaos-aggiorna` porta la versione nuova nella home:

| Il file nella home… | Cosa succede |
|---|---|
| manca | viene copiato |
| è quello della versione precedente | viene sostituito |
| è codice modificato a mano | viene sostituito; la copia vecchia va in `~/.local/state/mochaos/copie-precedenti/` |
| è un dato modificato (preset, preferenze) | resta quello dell'utente |
| non è più nel pacchetto e non è stato toccato | viene tolto |

Comandi utili:

```bash
mochaos-aggiorna --stato     # versione nel sistema e nella home
mochaos-aggiorna --prova     # cosa farebbe, senza toccare nulla
```

Chi sviluppa Mocha direttamente nella home crea `~/.config/mochaos/sviluppo`: `mochaos-aggiorna` allora non tocca nulla.

### Schermo dell'iPhone

Il ricevitore è [UxPlay](https://github.com/FDH2/UxPlay), che arriva da Fedora insieme al pacchetto. Si accende solo con la finestra aperta, e solo in quel momento si aprono le porte che gli servono (7000-7001 e 7100 TCP, 6000-6001 e 7011 UDP).

Per vedere il video serve un decodificatore H.264. Fedora KDE installa da sé quello di Cisco; se manca, la finestra lo dice e il Benvenuto propone quelli di RPM Fusion.

### Se non si avvia dopo uno spegnimento improvviso

Capita di rado: va via la corrente mentre un programma scrive, e all'accensione compare «emergency mode» con una riga
rossa «log replay failed». I file sono al loro posto: è un difetto del kernel nel recuperare gli ultimi secondi.
Vale per chi ha installato Mocha OS dalla chiavetta.

1. Avvia il PC dalla chiavetta di Mocha OS e apri il terminale con Ctrl+Alt+T.
2. Incolla queste righe. Se il disco è cifrato chiedono la sua password.

```bash
C=$(lsblk -rno PATH,FSTYPE | awk '$2=="crypto_LUKS"{print $1; exit}')
[ -n "$C" ] && sudo cryptsetup open "$C" mocha-disco
sudo btrfs rescue zero-log /dev/disk/by-label/mocha
```

3. Togli la chiavetta e riavvia. Si perde al massimo quello che era stato scritto negli ultimi 30 secondi circa.

Se la riga rossa è diversa non usare questo rimedio.

### Disinstallare

`sudo dnf remove mocha-os mocha-os-login mocha-testata` toglie la parte di sistema. I file nella home restano: sono dell'utente.

## Costruire i pacchetti

```bash
bash setup/pacchetto/costruisci-rpm.sh "$PWD"              # serve: sudo dnf install rpm-build systemd-rpm-macros
bash setup/pacchetto/costruisci-rpm.sh "$PWD" --container  # oppure dentro un container Fedora (podman)
```

La versione è l'ultima di CHANGELOG.it.md. I pacchetti finiscono in `build/RPMS/noarch/`. Il `.src.rpm` in `build/SRPMS/` è quello da caricare su [Copr](https://copr.fedorainfracloud.org) per distribuire gli aggiornamenti in automatico.

## Parti di sistema facoltative

Gli script in `setup/` (con `sudo`, da leggere prima) attivano le protezioni di «Sicurezza e rete» e altre regolazioni del sistema.

**Prestazioni**: `sudo bash ~/.local/share/mochaglass-fixes/giro-prestazioni-utility.sh` regola la memoria compressa e installa lo scheduler veloce sched_ext, usato dalla modalità Gioco.

## Cosa è ancora sperimentale

- **Custodia**: non ancora provata con un disco esterno vero.
- **Schermo e controllo dell'iPhone**: usati con un iPhone vero, ma su un solo PC con scheda video AMD. Senza un Bluetooth adatto si vede lo schermo e basta.
- **Telefono**, per file, telecomando e webcam, e **Foto dell'iPhone**: non ancora provati con un telefono vero.
- **Trasmetti alla TV**: non ancora provato con una TV.
- **Film e serie** in Mocha TV: l'avvio diretto è stato provato, ma non su tutti i servizi.
- **Programmi Windows**: mancano prove con molti installatori diversi. Lo spazio separato limita le cartelle, non è una protezione completa.
- **Luce vera, Sblocco continuo e schermata di accesso**: hanno alle spalle quasi solo prove, non l'uso di tutti i giorni.
- **Lingue diverse dall'italiano**: controllate in automatico e in simulazione, non ancora rilette da madrelingua.
- **Aggiornamenti da una versione all'altra**: provati in macchina virtuale. Mancano altri PC, più schermi e un PC che ha anche Windows.
