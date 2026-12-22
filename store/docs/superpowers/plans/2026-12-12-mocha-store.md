# Mocha Store Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Uno store "Mocha Store" in stile Mocha Glass che unisce Fedora, RPM Fusion, Terra, COPR, Flathub, AppImage e KDE Store in una sola ricerca, senza mai bloccare la UI.

**Architecture:** Backend Python (PySide6) esposto a QML come `store` (QObject). Catalogo da `AppStream.Pool` (gi) caricato in un thread; operazioni come job `QProcess` asincroni su CLI di sistema (`flatpak`, `pkcon`, `pkexec dnf5`, `kpackagetool6`). UI QML/Kirigami con lo stile di Mocha Glass Studio.

**Tech Stack:** Python 3, PySide6 6.11, QML/Kirigami, gi AppStream-1.0, unittest.

**Spec:** `docs/2026-12-12-mocha-store-design.md`

## Global Constraints

- Radice codice: `~/.local/share/mochaglass-store/`; pacchetto Python `mochastore/`; test in `tests/` con `python3 -m unittest`.
- Nessuna dipendenza nuova da installare; solo librerie già presenti (AppStream-1.0, Flatpak CLI, PackageKit `pkcon`, `dnf5`, `kpackagetool6`).
- Colori: base `#11111b`, mantle `#181825`, testo `#cdd6f4`, testo secondario `#a6adc8`, lilla `#cba6f7`, vetro `rgba(1,1,1,0.05)`, bordo `rgba(1,1,1,0.08)`; accento da `~/.local/share/mochaglass-accent/current` (fallback `#89dceb`).
- Pillole sorgente: flathub `#89dceb`, fedora `#89b4fa`, rpmfusion `#fab387`, terra `#a6e3a1`, copr `#f9e2af`, appimage `#cba6f7`, kdestore `#f5c2e7`.
- Mai password nell'app: privilegi solo via polkit (`flatpak --system`, `pkcon`, `pkexec`).
- Nessun download/installazione/aggiunta di repository senza clic esplicito; feed AppImage e KDE Store scaricati solo dopo attivazione o apertura della sezione.
- Testi dell'interfaccia in italiano.
- Snap escluso.

## Review Focus

1. Rete che cade a metà installazione/aggiornamento → il job finisce in errore leggibile con "Riprova", la finestra resta reattiva (test in Task 4: job con processo che esce con codice ≠0 e messaggio di timeout).
2. Utente che annulla il dialogo polkit → job "annullato dall'utente", non "errore" generico (Task 4: exit code 126/127 di pkexec e messaggio "Not authorized" di flatpak/pkcon).
3. Stessa app su più sorgenti con id diversi (es. `org.videolan.VLC` Flathub e `org.videolan.vlc` Fedora) → una sola card con due pillole (Task 2).
4. Catalogo vuoto o Flathub non raggiungibile all'avvio → la UI mostra comunque Fedora e un avviso, nessun crash (Task 2: pool con zero componenti Flathub).
5. Ricerca con caratteri speciali/stringa vuota/una lettera → nessuna eccezione, nessun risultato gigantesco che blocca la UI (limite 200 risultati; Task 2).

---

### Task 1: Scheletro app, tema e avvio

**Files:**
- Create: `mochastore/__init__.py`, `mochastore/theme.py`, `store.py` (entry point), `qml/Main.qml`, `qml/Theme.qml` (singleton con `qmldir`), `mochaglass-store.desktop`
- Test: `tests/test_theme.py`

**Interfaces:**
- Produces: `theme.accent() -> str` (hex), `theme.SOURCE_COLORS: dict[str,str]`; QML context property `store` (classe `Backend` in `store.py`) con proprietà `accent: str`; finestra con sidebar a sezioni `home, explore, personalize, installed, updates, sources`.

- [ ] Step 1: test `test_accent_reads_file` (file temporaneo con `#80d7f0\n` → `"#80d7f0"`), `test_accent_fallback` (file assente → `"#89dceb"`), `test_source_colors` (le 7 chiavi con i valori dei Global Constraints). `accent(path=None)` accetta il percorso per i test.
- [ ] Step 2: eseguire `python3 -m unittest tests.test_theme -v` → FAIL (modulo mancante).
- [ ] Step 3: implementare `theme.py`; `store.py` con `QGuiApplication`, `QQmlApplicationEngine`, `app.setDesktopFileName("mochaglass-store")`, `QQuickStyle.setStyle("org.kde.desktop")`; `Main.qml` finestra 1400×900 (min 1000×640) con header (logo cerchio accento→lilla, icona `system-software-install`, campo ricerca Ctrl+F), sidebar 220px a pillole come Studio e `StackLayout` con una pagina segnaposto per sezione. Modalità screenshot: env `MOCHASTORE_SHOT=<png>` → `grabWindow` dopo `MOCHASTORE_SHOT_MS` (default 2500) e `app.exit(0)`.
- [ ] Step 4: test PASS; `MOCHASTORE_SHOT=/tmp/…/s1.png python3 store.py` produce un PNG con sidebar visibile.
- [ ] Step 5: installare `.desktop` (Name=Mocha Store, Icon=system-software-install, Exec=python3 …/store.py, StartupWMClass=mochaglass-store) in `~/.local/share/applications/`; commit.

### Task 2: Catalogo unificato

**Files:**
- Create: `mochastore/catalog.py`
- Test: `tests/test_catalog.py`

**Interfaces:**
- Produces: `@dataclass Offer(source: str, ref: str, version: str, size: int|None, installed: bool)` (`ref` = flatpak ref `app/<id>/x86_64/stable` o nome pacchetto RPM); `@dataclass App(key: str, name: str, summary: str, description: str, icon: str, categories: list[str], screenshots: list[str], offers: list[Offer], developer: str, license: str)`; `normalize_id(cid: str) -> str`; `merge(components: Iterable[dict]) -> dict[str, App]`; `source_of(origin: str, bundle_kind: str) -> str` (→ `flathub`/`fedora`/`rpmfusion`/`terra`/`appimage`); `recommended(app: App) -> Offer`; `search(apps, query: str, limit=200) -> list[App]`; `class Catalog(QObject)` con `load()` in thread, segnale `ready()`, `apps: dict`.
- Consumes: `theme.SOURCE_COLORS` (chiavi sorgente).

- [ ] Step 1: test su dict finti (non sul Pool reale):
  - `normalize_id("org.videolan.VLC")=="org.videolan.vlc"`, `normalize_id("firefox.desktop")=="firefox"`;
  - `merge` di VLC flathub + vlc fedora → 1 App con 2 offerte (`{"flathub","fedora"}`);
  - `source_of("rpmfusion-free", "package")=="rpmfusion"`, `("terra","package")=="terra"`, `("flathub","flatpak")=="flathub"`, `("fedora","package")=="fedora"`;
  - `recommended` sceglie l'offerta installata se c'è, altrimenti flathub per app con categoria desktop, altrimenti la prima RPM;
  - `search(apps,"")==[]`, `search(apps,"v")` ≤ 200 elementi, `search(apps,"[(*")` non solleva; ordinamento: match sul nome prima del riassunto;
  - `merge([])=={}`.
- [ ] Step 2: FAIL.
- [ ] Step 3: implementare. `Catalog.load()` in `QThread`: `AppStream.Pool().load()`, converte ogni componente desktop-app/console-app in dict (`id, name, summary, description, icon` = primo icon cached/stock, `categories, screenshots` = url immagine default, `origin, bundle` = `flatpak` se ha bundle Flatpak con ref, altrimenti `package` + `pkgname`), poi `merge`. Stato installato: insieme da `flatpak list --app --columns=application,installation` e `rpm -qa --qf '%{NAME}\n'` letti nello stesso thread.
- [ ] Step 4: PASS; smoke: `python3 -c "from mochastore.catalog import Catalog; …"` stampa >3000 app e VLC con 2 offerte.
- [ ] Step 5: commit.

### Task 3: Sorgenti

**Files:**
- Create: `mochastore/sources.py`
- Test: `tests/test_sources.py`

**Interfaces:**
- Produces: `@dataclass Source(key, name, kind, description, official: bool, enabled: bool, enable_cmd: list[str]|None, disable_cmd: list[str]|None)`; `parse_repolist(text: str) -> set[str]`; `parse_remotes(text: str) -> set[str]`; `detect(repo_ids: set, remotes: set, settings: dict) -> list[Source]`; `copr_list(repo_ids) -> list[str]` (`owner/progetto`); `copr_enable_cmd(name: str) -> list[str]` (valida `^[\w.-]+/[\w.+-]+$`, altrimenti `ValueError`). Impostazioni locali (AppImage on/off) in `~/.config/mochaglass/store.json`.
- [ ] Step 1: test con l'output reale di `dnf5 repolist` (copiato come fixture da questa macchina): `rpmfusion` risulta disattivo (ci sono solo `-nvidia-driver`/`-steam`), `fedora` attivo, 6 COPR elencati con nomi `deltacopy/darkly` ecc.; `copr_enable_cmd("a/b") == ["pkexec","dnf5","-y","copr","enable","a/b"]`; `copr_enable_cmd("a b;rm")` → ValueError; comandi RPM Fusion e Terra esattamente come nella tabella del design (con `-y` e `pkexec`).
- [ ] Step 2: FAIL. Step 3: implementare. Step 4: PASS. Step 5: commit.

### Task 4: Coda di job asincroni e rete

**Files:**
- Create: `mochastore/jobs.py`, `mochastore/network.py`
- Test: `tests/test_jobs.py`

**Interfaces:**
- Produces: `parse_progress(line: str) -> int|None` (riconosce `NN%` di flatpak e `Percentage:\tNN` di pkcon); `classify_failure(code: int, output: str) -> str` (`"cancelled"` per 126/127 o "Not authorized"/"dismissed", `"network"` per "Timeout was reached"/"Could not resolve"/"Impossibile scaricare"/"Failed to download", altrimenti `"error"`); `class Job(QObject)` (proprietà `title, state` ∈ queued/running/done/failed/cancelled, `progress`, `message`, `kind`), `class JobQueue(QObject)` con `submit(title, argv, kind) -> Job`, `cancel(job)`, `retry(job)`, segnale `changed`, un processo alla volta per `kind` (`rpm`, `flatpak`, `file`); `network.Watcher(QObject)` segnale `connectionChanged` dal D-Bus NetworkManager `PrimaryConnection`.
- [ ] Step 1: test: `parse_progress("Installing 2/3… 45%")==45`, `parse_progress("Percentage:\t70")==70`, riga senza numeri → None; `classify_failure` sui casi sopra; `JobQueue` con `argv=["sh","-c","echo 10%; echo 60%; exit 0"]` arriva a `done` con progress 100 (QCoreApplication + QEventLoop con timeout 5s); con `exit 1` e "Timeout was reached" → `failed` e `message` contenente "connessione"; due job `rpm` sottomessi insieme partono in sequenza.
- [ ] Step 2: FAIL. Step 3: implementare (QProcess, lettura incrementale stdout+stderr, nessuna chiamata bloccante). Quando `Watcher.connectionChanged` arriva con job in esecuzione, `JobQueue` emette `networkWarning(str)`. Step 4: PASS. Step 5: commit.

### Task 5: Backend Flatpak e RPM

**Files:**
- Create: `mochastore/backends/__init__.py`, `backends/flatpak.py`, `backends/rpm.py`
- Test: `tests/test_backends.py`

**Interfaces:**
- Consumes: `Offer`, `JobQueue.submit`.
- Produces: per ogni modulo `install_cmd(offer) -> list[str]`, `remove_cmd(offer)`, `update_all_cmd() -> list[str]`, `list_updates() -> list[dict(name, source, from_v, to_v)]` (eseguita nel thread di Task 2/worker, non nel thread UI). Flatpak: `["flatpak","install","--system","-y","--noninteractive","flathub",ref]`; RPM: `["pkcon","-y","--plain","install",pkg]`, aggiornamenti `["pkcon","-y","--plain","update"]`, elenco `pkcon --plain get-updates`. Inoltre `rpm.search_copr_cmd(query, repos) -> list[str]` = `["dnf5","repoquery","--quiet","--qf","%{name}\t%{version}\t%{repoid}\t%{summary}\n","--repo",<ogni copr>,"*<query>*"]` e `parse_repoquery(text) -> list[dict]`, per la sezione "Pacchetti" dei risultati (COPR non ha AppStream).
- [ ] Step 1: test sui comandi esatti e sul parsing di output finti di `flatpak remote-ls --updates --columns=application,version` e `pkcon --plain get-updates`.
- [ ] Step 2–4: FAIL → implementare → PASS. Step 5: commit.

### Task 6: Backend AppImage e KDE Store

**Files:**
- Create: `backends/appimage.py`, `backends/kdestore.py`
- Test: `tests/test_remote_backends.py`

**Interfaces:**
- Produces: `appimage.parse_feed(json: dict) -> list[dict]` (feed `https://appimage.github.io/feed.json`: name, summary, icon, categories, download url dal link GitHub releases), `appimage.desktop_entry(name, path, icon) -> str`, install = job `file` che scarica in `~/Applications/<Nome>.AppImage`, `chmod +x`, scrive `.desktop` in `~/.local/share/applications/appimage-<slug>.desktop`; `kdestore.CATEGORIES` (`plasmoids: 705`, `global_themes: 722`, `icons: 132`, `colors: 112`, `cursors: 107`), `kdestore.parse_ocs(xml: str) -> list[dict(id,name,summary,preview,downloads:list)]` da `https://api.kde-look.org/ocs/v1/content/data?categories=<n>&sortmode=high&pagesize=40`; `install_cmd(kind, file)`: plasmoids/global_themes → `kpackagetool6 -t <Plasma/Applet|Plasma/LookAndFeel> -i file`; icons/cursors → estrazione in `~/.local/share/icons`; colors → copia in `~/.local/share/color-schemes`.
- Scaricamento HTTP con `QNetworkAccessManager` (asincrono) solo su azione utente.
- [ ] Step 1: test di parsing su fixture JSON/XML piccole scritte a mano; `desktop_entry` contiene `Exec=` col percorso tra virgolette e `Categories=`; nomi con `/` o `..` vengono ripuliti (`slug("../evil")=="evil"`).
- [ ] Step 2–4. Step 5: commit.

### Task 7: Interfaccia completa

**Files:**
- Create: `qml/AppCard.qml`, `qml/AppPage.qml`, `qml/SourcePill.qml`, `qml/JobsDrawer.qml`, `qml/HomePage.qml`, `qml/ExplorePage.qml`, `qml/PersonalizePage.qml`, `qml/InstalledPage.qml`, `qml/UpdatesPage.qml`, `qml/SourcesPage.qml`, `qml/GlassCard.qml`
- Modify: `store.py` (Backend espone: `loading`, `search(q) -> list[dict]`, `featured`, `categories`, `byCategory(cat)`, `app(key) -> dict`, `install(key, source)`, `remove(key, source)`, `open(key)`, `updates`, `updateAll()`, `sources`, `toggleSource(key, on)`, `addCopr(name)`, `jobs`, `kdeBrowse(cat)`, `kdeInstall(id)`, segnali relativi).
- Test: `tests/test_backend.py` (Backend con catalogo finto: `search` restituisce dict serializzabili con chiavi `key,name,summary,icon,sources`), più screenshot di ogni pagina via `MOCHASTORE_SHOT` + env `MOCHASTORE_PAGE=<sezione>`.

- [ ] Step 1: test Backend. Step 2: FAIL. Step 3: implementare Backend + QML seguendo la sezione Interfaccia del design (Home con banner sfumato accento→lilla e righe per categoria Giochi/Grafica/Audio e video/Internet/Sviluppo/Ufficio/Sistema; ricerca a griglia; scheda app con carosello, offerte per sorgente e pulsante con avanzamento; Sorgenti con interruttori e badge "non ufficiale"; Aggiornamenti con banner rete). Lista in evidenza: `org.mozilla.firefox, org.videolan.VLC, com.obsproject.Studio, org.kde.krita, org.gimp.GIMP, com.valvesoftware.Steam, org.libreoffice.LibreOffice, com.discordapp.Discord`.
- [ ] Step 4: PASS + screenshot di tutte le 6 sezioni e di una scheda app ispezionati a vista.
- [ ] Step 5: commit.

### Task 8: Verifica dal vivo

- [ ] Avviare dal menu; ricerca "vlc", "krita", "obs" mostra pillole multiple.
- [ ] Con permesso esplicito dell'utente: un'installazione Flatpak piccola e la rimozione; verificare che la finestra resti reattiva durante il job e che annullare polkit dia "annullato".
- [ ] Attivazione di RPM Fusion/Terra solo su richiesta dell'utente.
- [ ] Eseguire tutta la suite: `python3 -m unittest discover -s tests -v` → tutti PASS. Commit finale.
