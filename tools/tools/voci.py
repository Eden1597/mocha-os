"""Le voci di Impostazioni e la loro ricerca, senza Qt: le usano la finestra, il menu, Hover e kcm.py."""
import os

from tools import cercare

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.path.join(HOME, ".local/share/mochaglass-studio/studio.py")
STORE = os.path.join(HOME, ".local/share/mochaglass-store/store.py")
MT = os.path.join(HERE, "mt.py")


def P(kcm, title, sub, icon, keys=""):
    """Pagina completa di KDE (si apre con kcmshell6)."""
    return {"kind": "kcm", "id": kcm, "title": title, "sub": sub, "icon": icon, "keys": keys}


def T(cmd, title, sub, icon, keys=""):
    """Strumento di Mocha OS (comando)."""
    return {"kind": "cmd", "id": cmd, "title": title, "sub": sub, "icon": icon, "keys": keys}


# ordine e raggruppamento pensati per chi cerca "una cosa", non per come e' fatto KDE
CATEGORIES = [
    {"id": "rete", "sym": "network-wireless-symbolic", "title": "Rete e Internet", "icon": "network-wireless", "desc": "Wi-Fi, Bluetooth e connessioni",
     "quick": ["wifi", "bt"],
     "items": [P("kcm_networkmanagement", "Connessioni", "Wi-Fi, cavo, VPN e password delle reti", "network-wired-symbolic", "wifi vpn rete ethernet password"),
               P("kcm_bluetooth", "Bluetooth", "Cuffie, mouse e altri dispositivi", "network-bluetooth-symbolic", "cuffie auricolari associa"),
               P("kcm_mobile_hotspot", "Hotspot", "Condividi Internet di questo PC", "network-wireless-hotspot-symbolic", "hotspot tethering condividi wifi internet"),
               T("sottotitoli", "Sottotitoli dal vivo", "Scrive in basso quello che si sente dal PC", "mochaglass-sottotitoli", "sottotitoli trascrivi audio video chiamata sordo lingua"),
               T("detta", "Detta ovunque", "Parli e il testo compare dove stai scrivendo (Windows + Alt + D)", "mochaglass-detta", "detta dettatura voce parla scrivi microfono testo"),
               T("cattura", "Cattura", "Foto, video, testo o colore dallo schermo (Windows + Alt + C)", "mochaglass-cattura", "cattura schermata screenshot foto video registra testo ocr colore contagocce"),
               T("cattura-lunga", "Cattura lunga", "Una pagina intera in una sola immagine o in PDF", "mochaglass-cattura-lunga", "cattura lunga schermata pagina intera scorri screenshot pdf"),
               T("trasmetti", "Trasmetti alla TV", "Lo schermo del PC sulla TV, senza cavo", "mochaglass-trasmetti", "trasmetti tv miracast smart view schermo proietta senza fili duplica"),
               T("ponte", "Telefono", "Foto, file e telecomando dal telefono, senza app", "mochaglass-ponte", "telefono iphone android ponte condividi foto file airdrop telecomando qr abbina"),
               P("kcm_proxy", "Proxy", "Uscire su Internet passando da un server", "preferences-system-network-proxy-symbolic", "proxy"),
               P("kcm_krdpserver", "Desktop remoto", "Controllare questo PC da un altro", "preferences-desktop-remote-desktop-symbolic", "remoto rdp")]},
    {"id": "suono", "sym": "audio-volume-high-symbolic", "title": "Suono", "icon": "audio-volume-high", "desc": "Volume, casse, cuffie e microfono",
     "quick": ["volume", "mic"],
     "items": [T("mixer", "Mixer delle app", "Volume di ogni app e uscita audio", "mochaglass-mixer", "mixer volume app"),
               P("kcm_pulseaudio", "Dispositivi audio", "Casse, cuffie, microfoni e profili", "audio-card-symbolic", "uscita ingresso microfono cuffie hdmi"),
               P("kcm_soundtheme", "Suoni di sistema", "Suoni di avvisi, notifiche e avvio", "audio-volume-high-symbolic", "suoni notifica")]},
    {"id": "schermi", "sym": "video-display-symbolic", "title": "Schermi", "icon": "video-display", "desc": "Monitor, luminosità e luce notturna",
     "quick": ["bright", "night", "screens"],
     "items": [T("schermi", "Disposizione rapida", "Duplica, estendi o un solo schermo", "mochaglass-schermi", "duplica estendi proiettore"),
               P("kcm_kscreen", "Schermi", "Risoluzione, frequenza, scala e posizione", "preferences-desktop-display-symbolic", "risoluzione hz scala monitor"),
               P("kcm_nightlight", "Luce notturna", "Colori più caldi la sera", "night-light-symbolic", "notte caldo blu"),
               P("kcm_colord", "Profili colore", "Calibrazione dei colori", "color-management-symbolic", "icc calibrazione")]},
    {"id": "aspetto", "sym": "preferences-desktop-wallpaper-symbolic", "title": "Aspetto", "icon": "preferences-desktop-theme", "desc": "Colore d'accento, sfondi, modalità e temi",
     "quick": ["accent", "vivi", "modes"],
     "items": [T("studio", "Mocha Studio", "Sfondi, accento, widget, schermata di blocco", "mochaglass-studio", "studio sfondo accento"),
               T("accento-musica", "Accento dalla musica", "Il colore segue la copertina del brano", "mochaglass-accento-musica", "musica copertina"),
               P("kcm_fonts", "Caratteri", "Carattere e dimensione del testo", "preferences-desktop-font-symbolic", "font testo grandezza"),
               P("kcm_icons", "Icone", "Tema delle icone", "view-grid-symbolic", "icone"),
               P("kcm_cursortheme", "Puntatore", "Forma e dimensione del puntatore", "input-mouse-symbolic", "cursore mouse"),
               P("kcm_kwin_effects", "Effetti", "Animazioni ed effetti delle finestre", "view-restore-symbolic", "animazioni effetti"),
               P("kcm_animations", "Velocità animazioni", "Animazioni più rapide o più lente", "media-playback-start-symbolic", "animazioni")]},
    {"id": "notifiche", "sym": "notifications-symbolic", "title": "Notifiche", "icon": "preferences-desktop-notification-bell", "desc": "Avvisi delle app e non disturbare",
     "quick": ["dnd", "isola"],
     "items": [P("kcm_notifications", "Notifiche", "Cosa può avvisarti e come", "notifications-symbolic", "avvisi popup non disturbare"),
               T("benessere", "Acqua e pause", "Due promemoria gentili: bere e alzarti un momento", "mochaglass-benessere", "acqua bere pausa promemoria riposo salute alzarsi")]},
    {"id": "energia", "sym": "preferences-system-power-symbolic", "title": "Energia", "icon": "preferences-system-power-management", "desc": "Prestazioni, sospensione e spegnimento",
     "quick": ["profile"],
     "items": [T("spegni", "Spegni più tardi", "Spegnimento programmato", "system-shutdown-symbolic", "timer spegnimento"),
               P("kcm_powerdevilprofilesconfig", "Risparmio energetico", "Quando spegnere lo schermo e sospendere", "preferences-system-power-symbolic", "sospensione schermo"),
               P("kcm_smserver", "Avvio e arresto", "Cosa riaprire all'accesso", "system-log-out-symbolic", "sessione accesso"),
               P("kcm_screenlocker", "Blocco schermo", "Quando bloccare e la password al risveglio", "system-lock-screen-symbolic", "blocco password")]},
    {"id": "input", "sym": "input-keyboard-symbolic", "title": "Tastiera e mouse", "icon": "input-keyboard", "desc": "Tastiera, scorciatoie, mouse e controller",
     "quick": ["keys"],
     "items": [P("kcm_keys", "Scorciatoie", "Tutte le combinazioni di tasti", "preferences-desktop-keyboard-shortcuts-symbolic", "scorciatoie tasti meta"),
               P("kcm_keyboard", "Tastiera", "Lingua della tastiera e ripetizione", "input-keyboard-symbolic", "layout italiano lingua"),
               P("kcm_mouse", "Mouse", "Velocità e pulsanti", "input-mouse-symbolic", "puntatore velocità"),
               P("kcm_gamecontroller", "Controller", "Joypad e volanti", "input-gaming-symbolic", "joypad gamepad"),
               P("kcm_tablet", "Tavoletta grafica", "Penna e tavoletta", "input-tablet-symbolic", "penna wacom"),
               P("kcm_kwinoptions", "Comportamento finestre", "Clic, focus e spostamento", "focus-windows-symbolic", "finestre clic"),
               P("kcm_kwin_virtualdesktops", "Desktop virtuali", "Più scrivanie", "view-grid-symbolic", "desktop virtuali"),
               P("kcm_kwintabbox", "Alt + Tab", "Come si passa da una finestra all'altra", "view-restore-symbolic", "alt tab cambia finestra"),
               P("kcm_kwinscreenedges", "Bordi dello schermo", "Cosa succede portando il puntatore in un angolo", "video-display-symbolic", "angoli bordi angolo attivo"),
               P("kcm_workspace", "Clic e suggerimenti", "Un clic o due, scorrimento e suggerimenti", "input-mouse-symbolic", "doppio clic singolo scorrimento tablet"),
               P("kcm_touchpad", "Touchpad", "Tocco, gesti e scorrimento", "input-touchpad-symbolic", "touchpad tocco"),
               P("kcm_virtualkeyboard", "Tastiera sullo schermo", "Per scrivere col tocco", "input-keyboard-virtual-symbolic", "tastiera virtuale schermo touch")]},
    {"id": "app", "sym": "view-app-grid-symbolic", "title": "App", "icon": "preferences-desktop-default-applications", "desc": "App predefinite, avvio e permessi",
     "quick": ["browser", "pronte", "profili"],
     "items": [T("store", "Mocha Store", "Installa e aggiorna le app", "mochaglass-store", "installa aggiorna negozio"),
               T("windows", "Programmi Windows", "Apri, disinstalla e scegli cosa possono vedere", "mochaglass-windows", "windows exe msi wine programmi disinstalla cartelle permesse"),
               P("kcm_componentchooser", "App predefinite", "Browser, posta, lettore musicale…", "preferences-desktop-apps-symbolic", "predefinite browser"),
               P("kcm_filetypes", "Tipi di file", "Con cosa aprire ogni tipo di file", "text-x-generic-symbolic", "apri con estensione"),
               P("kcm_autostart", "Avvio automatico", "App che partono all'accesso", "system-run-symbolic", "avvio esecuzione automatica"),
               P("kcm_app-permissions", "Permessi delle app", "Cosa può fare ogni app Flatpak", "security-high-symbolic", "flatpak permessi"),
               P("kcm_plasmasearch", "Ricerca", "Cosa trova Hover", "search-symbolic", "hover krunner cerca"),
               P("kcm_webshortcuts", "Ricerche sul web", "Motore di ricerca e sigle", "applications-internet-symbolic", "motore ricerca google duckduckgo web"),
               P("kcm_kwinxwayland", "App meno recenti", "Compatibilità con i programmi per X11", "preferences-desktop-apps-symbolic", "x11 xwayland discord scorciatoie")]},
    {"id": "account", "sym": "system-users-symbolic", "title": "Account e privacy", "icon": "system-users", "desc": "Utenti, account online e sicurezza",
     "quick": ["user"],
     "items": [T("privacy", "Privacy", "Chi usa microfono, fotocamera e posizione", "security-high-symbolic", "microfono fotocamera"),
               P("kcm_users", "Utente", "Nome, foto e password", "system-users-symbolic", "password utente foto"),
               P("kcm_kaccounts", "Account online", "Google, Nextcloud e altri", "applications-internet-symbolic", "google account"),
               P("kcm_kwallet", "Portafoglio", "Dove sono custodite le password", "dialog-password-symbolic", "password portafoglio"),
               P("kcm_recentFiles", "Cronologia", "File e attività recenti", "document-open-recent-symbolic", "recenti cronologia"),
               P("kcm_feedback", "Dati inviati a KDE", "Statistiche d'uso anonime", "mail-send-symbolic", "telemetria statistiche dati")]},
    {"id": "sistema", "sym": "emblem-system-symbolic", "title": "Sistema", "icon": "computer", "desc": "Informazioni, aggiornamenti e manutenzione",
     "quick": ["about", "grafica"],
     "items": [T("salute", "Salute", "Come sta il PC e cosa sistemare", "mochaglass-salute", "checkup check-up controllo salute driver ripristina ripara problemi"),
               T("custodia", "Custodia", "Copie dei tuoi file su un disco esterno", "mochaglass-custodia", "backup copia sicurezza salva ripristina file cancellato disco esterno"),
               T("pulizia", "Pulizia", "Libera spazio sul disco", "mochaglass-pulizia", "spazio disco pulisci"),
               T("lento", "Perché è lento?", "Cosa sta consumando adesso", "mochaglass-lento", "lento lag processi"),
               P("kcm_regionandlang", "Lingua e formati", "Lingua, date, numeri e valuta", "preferences-desktop-locale-symbolic", "lingua italiano formato"),
               P("kcm_clock", "Data e ora", "Ora, fuso orario e sincronizzazione", "preferences-system-time-symbolic", "ora data fuso"),
               P("kcm_disks", "Dischi", "Salute dei dischi", "drive-harddisk-symbolic", "disco smart"),
               P("kcm_device_automounter", "Dischi rimovibili", "Chiavette e dischi esterni", "drive-removable-media-symbolic", "usb chiavetta disco esterno monta espelli"),
               P("kcm_desktoppaths", "Cartelle personali", "Dove finiscono documenti, foto e scaricati", "folder-symbolic", "cartelle documenti scaricati percorsi"),
               P("kcm_printer_manager", "Stampanti", "Aggiungi e gestisci le stampanti", "printer-symbolic", "stampa"),
               P("kcm_baloofile", "Ricerca file", "Indicizzazione dei file", "system-search-symbolic", "indicizza baloo"),
               P("kcm_about-distro", "Informazioni", "Dettagli tecnici del PC", "help-about-symbolic", "info versione hardware")]},
    {"id": "ai", "sym": "mochaglass-ai-symbolic", "title": "Mocha AI", "icon": "mochaglass-ai", "desc": "L'assistente: Claude, ChatGPT, Gemini, Mistral o un'IA sul PC",
     "quick": ["ai"],
     "items": [T("chiedi", "Apri Mocha AI", "Fai una domanda o dai un comando (Windows + X)", "mochaglass-ai", "assistente intelligenza artificiale claude chiedi"),
               T("lens", "Mocha Lens", "Seleziona un pezzo di schermo e chiedi cosa c'è (Windows + Shift + X)", "mochaglass-lens", "lens schermo immagine traduci spiega")]},
    {"id": "accessibilita", "sym": "preferences-desktop-accessibility-symbolic", "title": "Accessibilità", "icon": "preferences-desktop-accessibility", "desc": "Vista, udito e movimento",
     "quick": [],
     "items": [P("kcm_access", "Accessibilità", "Tasti permanenti, segnali visivi, lettore", "preferences-desktop-accessibility-symbolic", "accessibilità tasti lettore schermo"),
               P("kcm_fonts", "Testo più grande", "Vale per tutto il sistema", "preferences-desktop-font-symbolic", "ingrandire lettere leggere vista caratteri"),
               P("kcm_animations", "Meno animazioni", "Rallentale, velocizzale o spegnile", "media-playback-start-symbolic", "movimento fastidio nausea ridurre"),
               P("kcm_spellchecking", "Correttore", "Controllo ortografico", "accessories-dictionary-symbolic", "ortografia")]},
]

TOOLS = {
    "mixer": [MT, "audio"], "schermi": [MT, "schermi"], "privacy": [MT, "privacy"], "pulizia": [MT, "pulizia"],
    "lento": [MT, "lento"], "spegni": [MT, "spegni"], "accento-musica": [MT, "accento", "musica"],
    "studio": [STUDIO], "store": [STORE],
    "salute": [MT, "salute"],
    "sottotitoli": [MT, "sottotitoli"], "cattura-lunga": [MT, "cattura-lunga"], "cattura": [MT, "cattura"], "detta": [MT, "detta"], "trasmetti": [MT, "trasmetti"], "ponte": [MT, "telefono"], "benessere": [MT, "benessere"], "custodia": [MT, "custodia"],
    "chiedi": [MT, "chiedi"], "lens": [MT, "lens"],
    "windows": [MT, "windows"],
}


def available(items, have=None):
    """Toglie le pagine KDE che su questo PC non ci sono (kcm non installato)."""
    have = have if have is not None else installed_kcms()
    return [i for i in items if i["kind"] != "kcm" or (i["id"] in have and not (i["id"] == "kcm_touchpad" and not ha_touchpad()))]


def ha_touchpad():
    try:
        return "touchpad" in open("/proc/bus/input/devices").read().lower()
    except OSError:
        return True


def installed_kcms():
    have = set()
    for d in ("/usr/share/applications", os.path.join(HOME, ".local/share/applications")):
        try:
            have |= {f[:-8] for f in os.listdir(d) if f.startswith("kcm_") and f.endswith(".desktop")}
        except OSError:
            pass
    # alcune pagine non hanno un .desktop ma esistono come plugin
    for d in ("/usr/lib64/qt6/plugins/plasma/kcms/systemsettings", "/usr/lib64/qt6/plugins/plasma/kcms/systemsettings_qwidgets"):
        try:
            have |= {f[:-3] for f in os.listdir(d) if f.endswith(".so")}
        except OSError:
            pass
    return have


# nomi dei comandi rapidi: cercandoli si arriva alla categoria che li contiene
QUICK_NAMES = {"wifi": "Wi-Fi", "bt": "Bluetooth", "volume": "Volume", "mic": "Microfono", "bright": "Luminosità",
               "night": "Luce notturna", "screens": "Schermi collegati", "accent": "Colore d'accento", "modes": "Modalità",
               "dnd": "Non disturbare", "profile": "Prestazioni", "keys": "Scorciatoie", "browser": "Browser predefinito",
               "user": "Utente", "about": "Informazioni sul PC", "ai": "Quale IA usare", "vivi": "Sfondi vivi", "profili": "Profili per app", "pronte": "App pronte dopo l'accesso", "isola": "Notifiche nell'isola", "grafica": "Memoria grafica"}


# altre parole con cui le persone cercano la stessa cosa (oltre a titolo, sottotitolo e parole chiave della voce)
SINONIMI = {
    "kcm_networkmanagement": "internet dns wifi lan ip modalità aereo", "kcm_proxy": "internet",
    "kcm_mobile_hotspot": "condivisione internet",
    "kcm_bluetooth": "casse tastiera mouse controller abbina collega",
    "kcm_pulseaudio": "volume altoparlanti suono bluetooth predefinito uscita ingresso", "mixer": "volume programmi",
    "kcm_soundtheme": "suoneria volume avvisi silenzioso",
    "kcm_kscreen": "secondo monitor schermo esterno refresh hdr rotazione ruota zoom ingrandire", "schermi": "secondo monitor schermo esterno hdmi",
    "kcm_nightlight": "night light filtro luce blu occhi",
    "studio": "sfondo desktop scrivania wallpaper tema chiaro scuro dark mode colori aspetto barra pannello dock isola widget orologio schermata blocco trasparenza vetro personalizza",
    "grafica": "scheda video vram gpu", "vivi": "sfondo animato", "accent": "colori tema",
    "kcm_fonts": "dimensione scrittura lettere", "kcm_cursortheme": "freccia", "kcm_icons": "cartelle",
    "kcm_kwin_effects": "trasparenza sfocatura finestre", "kcm_animations": "lento veloce",
    "kcm_notifications": "silenzioso popup avvisi suono",
    "kcm_powerdevilprofilesconfig": "batteria sospendi sospensione standby ibernazione coperchio spegnimento schermo spegnere portatile autonomia",
    "profile": "batteria risparmio energetico ventola",
    "spegni": "spegnere", "kcm_smserver": "spegnere riaprire finestre",
    "kcm_screenlocker": "schermo bloccato schermata blocco screensaver salvaschermo",
    "kcm_keys": "tasti rapidi combinazioni shortcut", "keys": "tasti rapidi combinazioni",
    "kcm_keyboard": "tastiera italiana layout accenti bloc num", "kcm_mouse": "scorrimento naturale rotella tasto sinistro destro mancino",
    "kcm_touchpad": "scorrimento naturale mouse due dita", "kcm_virtualkeyboard": "touchscreen",
    "kcm_gamecontroller": "gioco giochi joystick xbox playstation", "kcm_kwinscreenedges": "angolo caldo",
    "store": "disinstallare rimuovere programmi aggiornamenti aggiornare scaricare", "kcm_componentchooser": "browser posta video musica programma",
    "kcm_filetypes": "aprire pdf predefinita programma associa", "kcm_autostart": "programmi avvio accensione startup",
    "pronte": "avvio veloce", "browser": "internet firefox chrome",
    "kcm_users": "utenti account aggiungi profilo immagine login accesso", "user": "account profilo",
    "privacy": "webcam videocamera", "kcm_kwallet": "salvate",
    "salute": "aggiornamenti ripristino reset sicurezza", "custodia": "salvare", "pulizia": "memoria piena cestino liberare",
    "lento": "memoria ram cpu processore prestazioni task manager gestione attività",
    "kcm_clock": "orologio orario calendario", "kcm_regionandlang": "inglese traduzione paese",
    "kcm_printer_manager": "stampante scanner", "kcm_disks": "ssd memoria",
    "kcm_about-distro": "versione modello processore ram scheda video", "about": "nome versione", "kcm_access": "ipovedenti sordo daltonismo contrasto",
}


# parole che valgono per più voci: quale viene prima
PRIMA = {"password": "kcm_users", "internet": "kcm_networkmanagement", "sfondo": "studio", "sfondi": "studio", "posizione": "privacy", "batteria": "kcm_powerdevilprofilesconfig"}


def search(query, cats, precisa=False):
    """Risultati per la ricerca, dal più vicino. Anche i comandi rapidi (luminosità, volume…) portano alla loro categoria (kind "page")."""
    voci = [{"kind": "page", "id": c["id"], "title": QUICK_NAMES.get(k, k), "sub": "Comando rapido", "icon": c.get("sym") or c["icon"],
             "cat": c["title"], "altre": SINONIMI.get(k, "")} for c in cats for k in c["quick"]]
    voci += [dict(it, cat=c["title"], altre=it.get("keys", "") + " " + SINONIMI.get(it["id"], "")) for c in cats for it in c["items"]]
    contano = [w for w in cercare.parole(query) if w not in cercare.VUOTE | cercare.DEBOLI]
    prima = PRIMA.get(contano[0]) if len(contano) == 1 else None
    trovate = cercare.cerca(
        query, voci, lambda v: [(v["title"], 4), (v["sub"], 2), (v["altre"], 2), (v["cat"], 1)], precisa)
    trovate.sort(key=lambda v: v["id"] != prima)
    return [{k: x for k, x in v.items() if k != "altre"} for v in trovate]
