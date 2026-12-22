# Mocha Store — design

Data: 2026-12-12 · Stato: approvato dall'utente ("Ok allora procedi")

## Perché
Discover si può solo ricolorare, non ridisegnare, ed è stato la fonte di blocchi
(UI ferma per minuti quando la rete cambia durante un aggiornamento). L'utente vuole
uno store **omogeneo con lo stile Mocha Glass** (vetro Catppuccin, accento dagli
sfondi, come Mocha Glass Studio) e che offra **più scelte**: le sorgenti più diffuse
oggi per Fedora, in un'unica ricerca.

## Obiettivi
- App nuova "Mocha Store" (PySide6 + QML/Kirigami, come Studio), lanciabile dal menu.
- Una sola ricerca su tutte le sorgenti; ogni app compare **una volta**, con pillole
  per sorgente; l'utente sceglie da dove installare, lo store suggerisce la migliore.
- Sezioni: Home, Esplora (categorie), Personalizza (KDE Store), Installate,
  Aggiornamenti, Sorgenti.
- La UI **non si blocca mai**: ogni operazione è un job asincrono con avanzamento,
  annullabile; un cambio di rete produce un avviso e un'opzione "riprova", non un
  freeze.
- Sorgenti attivabili con un interruttore, con descrizione in una riga e badge
  "non ufficiale" dove serve. Aggiungere un repository chiede sempre conferma.

## Non obiettivi
- Snap Store (escluso: poco integrato su Fedora, duplica Flathub).
- Sostituire/disinstallare Discover (resta come riserva).
- Aggiornamenti firmware (fwupd) e aggiornamenti offline di sistema: v1 aggiorna
  pacchetti e Flatpak "dal vivo"; per gli aggiornamenti di sistema che PackageKit
  prepara offline mostra lo stato e rimanda al riavvio.
- Recensioni/voti (ODRS): fuori v1.

## Anti-obiettivi (sarebbe un fallimento anche se funziona)
- Una finestra che si congela durante download o lettura del catalogo.
- Installare, scaricare o aggiungere repository senza un clic esplicito dell'utente.
- Chiedere o maneggiare la password: le autorizzazioni passano dal dialogo polkit
  di KDE.
- Stile diverso dal resto del sistema (colori Breeze, angoli squadrati, niente vetro).

## Vincoli
- Fedora 45, Plasma 6.8, Wayland, PySide6 6.11, Python 3; nessun pacchetto nuovo
  da installare per l'app stessa (tutto già presente: AppStream-1.0, Flatpak-1.0,
  PackageKitGlib-1.0 via gi, pkcon, flatpak, dnf5, kpackagetool6).
- Accento letto da `~/.local/share/mochaglass-accent/current` (oggi #80d7f0),
  palette Mocha (#11111b base, #181825 mantle, #cdd6f4 testo, lilla #cba6f7).
- Download (cataloghi AppImage/KDE Store, repository, pacchetti) solo su azione
  dell'utente nell'app.
- Codice in `~/.local/share/mochaglass-store/` (git), launcher
  `~/.local/share/applications/mochaglass-store.desktop`.

## Approcci considerati
1. **Ricolorare Discover** (schema colori + Kirigami theme): costo minimo, ma
   layout, vetro ed effetti non cambiano e i blocchi restano. Scartato.
2. **Fork/patch di Discover (C++)**: controllo totale ma build pesante, si rompe
   a ogni aggiornamento di Plasma. Scartato.
3. **App nuova PySide6 + QML sopra le librerie di sistema** (AppStream per il
   catalogo, CLI `flatpak`/`pkcon`/`dnf5` in QProcess per le operazioni): stessa
   tecnologia di Studio, stile identico, nessuna compilazione. **Scelto.**

## Architettura
```
mochastore/
  store.py            # avvio: QGuiApplication, QQmlApplicationEngine, backend
  catalog.py          # AppStream Pool -> App unificate (merge per id normalizzato)
  sources.py          # definizione sorgenti, stato (dnf5 repolist / flatpak remotes)
  jobs.py             # coda job asincroni (QProcess), progressi, annulla, rete
  backends/
    flatpak.py        # install/remove/update --system, parsing avanzamento
    rpm.py            # pkcon install/remove/update, parsing percentuali
    appimage.py       # feed AppImageHub, download in ~/Applications, .desktop
    kdestore.py       # API OCS di store.kde.org, install via kpackagetool6/estrazione
  network.py          # NetworkManager D-Bus: cambio connessione -> avviso ai job
qml/  Main.qml, Sidebar, AppCard, AppPage, SourcePills, JobsDrawer, ...
tests/                # unittest su merge catalogo, parsing progressi, sorgenti
```
- **Catalogo**: `AppStream.Pool` carica Fedora (`swcatalog`, include RPM Fusion/
  Terra se i loro pacchetti appstream sono installati) e Flathub. Merge per id
  normalizzato (minuscolo, senza `.desktop`). Caricato in un thread; la UI mostra
  scheletri finché non è pronto. COPR non ha AppStream: le app COPR appaiono come
  risultati "Pacchetti" da `dnf5 repoquery` quando si cerca.
- **Scelta sorgente consigliata**: app desktop grafica → Flathub se disponibile,
  altrimenti Fedora/RPM Fusion/Terra; già installata da una sorgente → quella.
- **Job**: un job per operazione, eseguiti uno alla volta per backend; stato
  (in coda/in corso %/fatto/errore) in un pannello a scomparsa. Timeout di rete:
  nessun job blocca la UI; se NetworkManager segnala un cambio di connessione
  durante un job, banner "La connessione è cambiata — Riprova / Annulla".
- **Permessi**: operazioni di sistema via polkit (flatpak --system, pkcon, pkexec
  dnf5 per aggiungere repo). Nessuna password nell'app.

## Sorgenti (pagina Sorgenti)
| Sorgente | Tipo | Attivazione | Note |
|---|---|---|---|
| Fedora + Updates | RPM | sempre | ufficiale |
| Flathub | Flatpak | già attiva | ufficiale per app desktop |
| RPM Fusion Free/Nonfree | RPM | `pkexec dnf5 install rpmfusion-{free,nonfree}-release` (+ appstream-data) | codec, VLC, OBS, Discord… |
| Terra (Fyra Labs) | RPM | `pkexec dnf5 install --nogpgcheck --repofrompath 'terra,https://repos.fyralabs.com/terra$releasever' terra-release` | non ufficiale, app recenti |
| COPR | RPM | elenco dei COPR attivi; aggiungi per nome `owner/progetto` | non ufficiale, badge |
| AppImage (AppImageHub) | file | interruttore; scarica il feed solo all'attivazione | nessun sandbox, badge |
| KDE Store | temi/widget | sezione Personalizza | contenuti della comunità |

## Interfaccia
- Finestra scura #11111b, sidebar #181825 con voci a pillola (accento al 22% sulla
  voce attiva, come Studio), schede in vetro `rgba(255,255,255,0.05)` con bordo
  `rgba(255,255,255,0.08)`, angoli 14–18 px, hover che schiarisce/solleva.
- **Home**: banner con 3–5 app in evidenza (scelte da una lista curata, sfondo
  sfumato accento→lilla), poi righe orizzontali per categoria.
- **Ricerca** sempre in alto (Ctrl+F), risultati a griglia di card: icona, nome,
  riassunto, pillole sorgente colorate (Flathub azzurro, Fedora blu, RPM Fusion
  pesca, Terra verde, COPR giallo, AppImage lilla).
- **Scheda app**: screenshot a carosello, descrizione, per ogni sorgente versione/
  dimensione/licenza, pulsante Installa/Apri/Rimuovi con avanzamento inline.
- **Aggiornamenti**: elenco unico RPM + Flatpak, "Aggiorna tutto", avvisi rete.
- **Personalizza**: griglie per Widget, Temi globali, Icone, Colori, Cursori dal
  KDE Store, con anteprima e Installa.

## Lasciato al costruttore
Dettagli di layout, animazioni, lista delle app in evidenza, euristiche di parsing
dell'avanzamento delle CLI, cache delle icone remote.
