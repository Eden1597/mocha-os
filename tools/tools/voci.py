"""Le voci di Impostazioni e la loro ricerca, senza Qt: le usano la finestra, il menu, Hover e kcm.py."""
import os

from tools import cercare
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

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
    {"id": "rete", "sym": "network-wireless-symbolic", "title": trad("Rete e Internet"), "icon": "network-wireless", "desc": trad("Wi-Fi, Bluetooth e connessioni"),
     "quick": ["wifi", "bt"],
     "items": [P("kcm_networkmanagement", trad("Connessioni"), trad("Wi-Fi, cavo, VPN e password delle reti"), "network-wired-symbolic", trad("wifi vpn rete ethernet password")),
               P("kcm_bluetooth", "Bluetooth", trad("Cuffie, mouse e altri dispositivi"), "network-bluetooth-symbolic", trad("cuffie auricolari associa")),
               P("kcm_mobile_hotspot", "Hotspot", trad("Condividi Internet di questo PC"), "network-wireless-hotspot-symbolic", trad("hotspot tethering condividi wifi internet")),
               T("ponte", trad("Telefono"), trad("Foto, file e telecomando dal telefono, senza app"), "mochaglass-ponte", trad("telefono iphone android ponte condividi foto file airdrop telecomando qr abbina")),
               P("kcm_proxy", "Proxy", trad("Uscire su Internet passando da un server"), "preferences-system-network-proxy-symbolic", "proxy"),
               P("kcm_krdpserver", trad("Desktop remoto"), trad("Controllare questo PC da un altro"), "preferences-desktop-remote-desktop-symbolic", trad("remoto rdp"))]},
    {"id": "suono", "sym": "audio-volume-high-symbolic", "title": trad("Suono"), "icon": "audio-volume-high", "desc": trad("Volume, casse, cuffie e sottotitoli"),
     "quick": ["volume", "mic"],
     "items": [T("mixer", trad("Mixer audio"), trad("Volume di ogni app e uscita audio"), "mochaglass-mixer", trad("mixer volume app")),
               T("sottotitoli", trad("Sottotitoli dal vivo"), trad("Scrive in basso quello che si sente dal PC"), "mochaglass-sottotitoli", trad("sottotitoli trascrivi audio video chiamata sordo lingua")),
               P("kcm_pulseaudio", trad("Dispositivi audio"), trad("Casse, cuffie, microfoni e profili"), "audio-card-symbolic", trad("uscita ingresso microfono cuffie hdmi")),
               P("kcm_soundtheme", trad("Suoni di sistema"), trad("Suoni di avvisi, notifiche e avvio"), "audio-volume-high-symbolic", trad("suoni notifica"))]},
    {"id": "schermi", "sym": "video-display-symbolic", "title": trad("Schermi"), "icon": "video-display", "desc": trad("Monitor, luminosità, foto dello schermo"),
     "quick": ["bright", "night", "screens"],
     "items": [T("schermi", trad("Disposizione rapida"), trad("Duplica, estendi o un solo schermo"), "mochaglass-schermi", trad("duplica estendi proiettore")),
               T("trasmetti", trad("Trasmetti alla TV"), trad("Lo schermo del PC sulla TV, senza cavo"), "mochaglass-trasmetti", trad("trasmetti tv miracast smart view schermo proietta senza fili duplica")),
               T("cattura", trad("Cattura"), trad("Foto, video, testo o colore dallo schermo (Windows + Alt + C)"), "mochaglass-cattura", trad("cattura schermata screenshot foto video registra testo ocr colore contagocce")),
               T("cattura-lunga", trad("Cattura lunga"), trad("Una pagina intera in una sola immagine o in PDF"), "mochaglass-cattura-lunga", trad("cattura lunga schermata pagina intera scorri screenshot pdf")),
               P("kcm_kscreen", trad("Schermi"), trad("Risoluzione, frequenza, scala e posizione"), "preferences-desktop-display-symbolic", trad("risoluzione hz scala monitor")),
               P("kcm_nightlight", trad("Luce notturna"), trad("Colori più caldi la sera"), "night-light-symbolic", trad("notte caldo blu")),
               P("kcm_colord", trad("Profili colore"), trad("Calibrazione dei colori"), "color-management-symbolic", trad("icc calibrazione"))]},
    {"id": "aspetto", "sym": "preferences-desktop-wallpaper-symbolic", "title": trad("Aspetto"), "icon": "preferences-desktop-theme", "desc": trad("Colore d'accento, sfondi, modalità e temi"),
     "quick": ["accent", "vivi", "modes"],
     "items": [T("studio", "Mocha Studio", trad("Sfondi, accento, widget, schermata di blocco"), "mochaglass-studio", trad("studio sfondo accento")),
               T("accento-musica", trad("Accento dalla musica"), trad("Il colore segue la copertina del brano"), "mochaglass-accento-musica", trad("musica copertina")),
               P("kcm_fonts", trad("Caratteri"), trad("Carattere e dimensione del testo"), "preferences-desktop-font-symbolic", trad("font testo grandezza")),
               P("kcm_icons", trad("Icone"), trad("Tema delle icone"), "view-grid-symbolic", "icone"),
               P("kcm_cursortheme", trad("Puntatore"), trad("Forma e dimensione del puntatore"), "input-mouse-symbolic", trad("cursore mouse")),
               P("kcm_kwin_effects", trad("Effetti"), trad("Animazioni ed effetti delle finestre"), "view-restore-symbolic", trad("animazioni effetti")),
               P("kcm_animations", trad("Velocità animazioni"), trad("Animazioni più rapide o più lente"), "media-playback-start-symbolic", "animazioni")]},
    {"id": "notifiche", "sym": "notifications-symbolic", "title": trad("Notifiche"), "icon": "preferences-desktop-notification-bell", "desc": trad("Avvisi delle app e non disturbare"),
     "quick": ["dnd", "isola"],
     "items": [P("kcm_notifications", trad("Notifiche"), trad("Cosa può avvisarti e come"), "notifications-symbolic", trad("avvisi popup non disturbare")),
               T("benessere", trad("Acqua e pause"), trad("Due promemoria gentili: bere e alzarti un momento"), "mochaglass-benessere", trad("acqua bere pausa promemoria riposo salute alzarsi"))]},
    {"id": "energia", "sym": "preferences-system-power-symbolic", "title": trad("Energia"), "icon": "preferences-system-power-management", "desc": trad("Prestazioni, sospensione e spegnimento"),
     "quick": ["profile"],
     "items": [T("spegni", trad("Spegni più tardi"), trad("Spegnimento programmato"), "system-shutdown-symbolic", trad("timer spegnimento")),
               P("kcm_powerdevilprofilesconfig", trad("Risparmio energetico"), trad("Quando spegnere lo schermo e sospendere"), "preferences-system-power-symbolic", trad("sospensione schermo")),
               P("kcm_smserver", trad("Avvio e arresto"), trad("Cosa riaprire all'accesso"), "system-log-out-symbolic", trad("sessione accesso")),
               P("kcm_screenlocker", trad("Blocco schermo"), trad("Quando bloccare e la password al risveglio"), "system-lock-screen-symbolic", trad("blocco password"))]},
    {"id": "input", "sym": "input-keyboard-symbolic", "title": trad("Tastiera e mouse"), "icon": "input-keyboard", "desc": trad("Tastiera, scorciatoie, mouse e controller"),
     "quick": ["keys"],
     "items": [P("kcm_keys", trad("Scorciatoie"), trad("Tutte le combinazioni di tasti"), "preferences-desktop-keyboard-shortcuts-symbolic", trad("scorciatoie tasti meta")),
               P("kcm_keyboard", trad("Tastiera"), trad("Lingua della tastiera e ripetizione"), "input-keyboard-symbolic", trad("layout italiano lingua")),
               P("kcm_mouse", trad("Mouse"), trad("Velocità e pulsanti"), "input-mouse-symbolic", trad("puntatore velocità")),
               P("kcm_gamecontroller", trad("Controller"), trad("Joypad e volanti"), "input-gaming-symbolic", trad("joypad gamepad")),
               P("kcm_tablet", trad("Tavoletta grafica"), trad("Penna e tavoletta"), "input-tablet-symbolic", trad("penna wacom")),
               P("kcm_kwinoptions", trad("Comportamento finestre"), trad("Clic, focus e spostamento"), "focus-windows-symbolic", trad("finestre clic")),
               P("kcm_kwin_virtualdesktops", trad("Desktop virtuali"), trad("Più scrivanie"), "view-grid-symbolic", trad("desktop virtuali")),
               P("kcm_kwintabbox", "Alt + Tab", trad("Come si passa da una finestra all'altra"), "view-restore-symbolic", trad("alt tab cambia finestra")),
               P("kcm_kwinscreenedges", trad("Bordi dello schermo"), trad("Cosa succede portando il puntatore in un angolo"), "video-display-symbolic", trad("angoli bordi angolo attivo")),
               P("kcm_workspace", trad("Clic e suggerimenti"), trad("Un clic o due, scorrimento e suggerimenti"), "input-mouse-symbolic", trad("doppio clic singolo scorrimento tablet")),
               P("kcm_touchpad", trad("Touchpad"), trad("Tocco, gesti e scorrimento"), "input-touchpad-symbolic", trad("touchpad tocco")),
               P("kcm_virtualkeyboard", trad("Tastiera sullo schermo"), trad("Per scrivere col tocco e per le lettere accentate"), "input-keyboard-virtual-symbolic", trad("tastiera virtuale schermo touch accenti lettere accentate maiuscole"))]},
    {"id": "app", "sym": "view-app-grid-symbolic", "title": trad("App"), "icon": "preferences-desktop-default-applications", "desc": trad("App predefinite, avvio e permessi"),
     "quick": ["browser", "pronte", "profili"],
     "items": [T("store", "Mocha Store", trad("Installa e aggiorna le app"), "mochaglass-store", trad("installa aggiorna negozio")),
               T("windows", trad("Programmi Windows"), trad("Apri, disinstalla e scegli cosa possono vedere"), "mochaglass-windows", trad("windows exe msi wine programmi disinstalla cartelle permesse")),
               P("kcm_componentchooser", trad("App predefinite"), trad("Browser, posta, lettore musicale…"), "preferences-desktop-apps-symbolic", trad("predefinite browser")),
               P("kcm_filetypes", trad("Tipi di file"), trad("Con cosa aprire ogni tipo di file"), "text-x-generic-symbolic", trad("apri con estensione")),
               P("kcm_autostart", trad("Avvio automatico"), trad("App che partono all'accesso"), "system-run-symbolic", trad("avvio esecuzione automatica")),
               P("kcm_app-permissions", trad("Permessi delle app"), trad("Cosa può fare ogni app Flatpak"), "security-high-symbolic", trad("flatpak permessi")),
               P("kcm_plasmasearch", trad("Ricerca"), trad("Cosa trova Hover"), "search-symbolic", trad("hover krunner cerca")),
               P("kcm_webshortcuts", trad("Ricerche sul web"), trad("Motore di ricerca e sigle"), "applications-internet-symbolic", trad("motore ricerca google duckduckgo web")),
               P("kcm_kwinxwayland", trad("App meno recenti"), trad("Compatibilità con i programmi per X11"), "preferences-desktop-apps-symbolic", trad("x11 xwayland discord scorciatoie"))]},
    {"id": "account", "sym": "system-users-symbolic", "title": trad("Account e privacy"), "icon": "system-users", "desc": trad("Utenti, account online e sicurezza"),
     "quick": ["user"],
     "items": [T("privacy", trad("Privacy"), trad("Chi usa microfono, fotocamera e posizione"), "security-high-symbolic", trad("microfono fotocamera")),
               P("kcm_users", trad("Utente"), trad("Nome, foto e password"), "system-users-symbolic", trad("password utente foto")),
               P("kcm_kaccounts", trad("Account online"), trad("Google, Nextcloud e altri"), "applications-internet-symbolic", trad("google account")),
               P("kcm_kwallet", trad("Portafoglio"), trad("Dove sono custodite le password"), "dialog-password-symbolic", trad("password portafoglio")),
               P("kcm_recentFiles", trad("Cronologia"), trad("File e attività recenti"), "document-open-recent-symbolic", trad("recenti cronologia")),
               P("kcm_feedback", trad("Dati inviati a KDE"), trad("Statistiche d'uso anonime"), "mail-send-symbolic", trad("telemetria statistiche dati"))]},
    {"id": "sistema", "sym": "emblem-system-symbolic", "title": trad("Sistema"), "icon": "computer", "desc": trad("Informazioni, aggiornamenti e manutenzione"),
     "quick": ["about", "grafica"],
     "items": [T("salute", trad("Salute"), trad("Come sta il PC e cosa sistemare"), "mochaglass-salute", trad("checkup check-up controllo salute driver ripristina ripara problemi")),
               T("custodia", trad("Custodia"), trad("Copie dei tuoi file su un disco esterno"), "mochaglass-custodia", trad("backup copia sicurezza salva ripristina file cancellato disco esterno")),
               T("pulizia", trad("Pulizia"), trad("Libera spazio sul disco"), "mochaglass-pulizia", trad("spazio disco pulisci")),
               T("lento", trad("Perché è lento?"), trad("Cosa sta consumando adesso"), "mochaglass-lento", trad("lento lag processi")),
               P("kcm_regionandlang", trad("Lingua e formati"), trad("Lingua, date, numeri e valuta"), "preferences-desktop-locale-symbolic", trad("lingua italiano formato")),
               P("kcm_clock", trad("Data e ora"), trad("Ora, fuso orario e sincronizzazione"), "preferences-system-time-symbolic", trad("ora data fuso")),
               P("kcm_disks", trad("Dischi"), trad("Salute dei dischi"), "drive-harddisk-symbolic", trad("disco smart")),
               P("kcm_device_automounter", trad("Dischi rimovibili"), trad("Chiavette e dischi esterni"), "drive-removable-media-symbolic", trad("usb chiavetta disco esterno monta espelli")),
               P("kcm_desktoppaths", trad("Cartelle personali"), trad("Dove finiscono documenti, foto e scaricati"), "folder-symbolic", trad("cartelle documenti scaricati percorsi")),
               P("kcm_printer_manager", trad("Stampanti"), trad("Aggiungi e gestisci le stampanti"), "printer-symbolic", "stampa"),
               P("kcm_baloofile", trad("Ricerca file"), trad("Indicizzazione dei file"), "system-search-symbolic", trad("indicizza baloo")),
               P("kcm_about-distro", trad("Informazioni"), trad("Dettagli tecnici del PC"), "help-about-symbolic", trad("info versione hardware"))]},
    {"id": "ai", "sym": "mochaglass-ai-symbolic", "title": "Mocha AI", "icon": "mochaglass-ai", "desc": trad("L'assistente: Claude, ChatGPT, Gemini, Mistral o un'IA sul PC"),
     "quick": ["ai"],
     "items": [T("chiedi", trad("Apri Mocha AI"), trad("Fai una domanda o dai un comando (Windows + X)"), "mochaglass-ai", trad("assistente intelligenza artificiale claude chiedi")),
               T("lens", "Mocha Lens", trad("Seleziona un pezzo di schermo e chiedi cosa c'è (Windows + Maiusc + X)"), "mochaglass-lens", trad("lens schermo immagine traduci spiega"))]},
    {"id": "accessibilita", "sym": "preferences-desktop-accessibility-symbolic", "title": trad("Accessibilità"), "icon": "preferences-desktop-accessibility", "desc": trad("Vista, udito e movimento"),
     "quick": [],
     "items": [P("kcm_access", trad("Accessibilità"), trad("Tasti permanenti, segnali visivi, lettore"), "preferences-desktop-accessibility-symbolic", trad("accessibilità tasti lettore schermo")),
               P("kcm_fonts", trad("Testo più grande"), trad("Vale per tutto il sistema"), "preferences-desktop-font-symbolic", trad("ingrandire lettere leggere vista caratteri")),
               P("kcm_animations", trad("Meno animazioni"), trad("Rallentale, velocizzale o spegnile"), "media-playback-start-symbolic", trad("movimento fastidio nausea ridurre")),
               P("kcm_spellchecking", trad("Correttore"), trad("Controllo ortografico"), "accessories-dictionary-symbolic", "ortografia")]},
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
QUICK_NAMES = {"wifi": "Wi-Fi", "bt": "Bluetooth", "volume": trad("Volume"), "mic": trad("Microfono"), "bright": trad("Luminosità"),
               "night": trad("Luce notturna"), "screens": trad("Schermi collegati"), "accent": trad("Colore d'accento"), "modes": trad("Modalità"),
               "dnd": trad("Non disturbare"), "profile": trad("Prestazioni"), "keys": trad("Scorciatoie"), "browser": trad("Browser predefinito"),
               "user": trad("Utente"), "about": trad("Informazioni sul PC"), "ai": trad("Quale IA usare"), "vivi": trad("Sfondi vivi"), "profili": trad("Profili per app"), "pronte": trad("App pronte dopo l'accesso"), "isola": trad("Notifiche nell'isola"), "grafica": trad("Memoria grafica")}


# altre parole con cui le persone cercano la stessa cosa (oltre a titolo, sottotitolo e parole chiave della voce)
SINONIMI = {
    "kcm_networkmanagement": trad("internet dns wifi lan ip modalità aereo"), "kcm_proxy": "internet",
    "kcm_mobile_hotspot": trad("condivisione internet"),
    "kcm_bluetooth": trad("casse tastiera mouse controller abbina collega"),
    "kcm_pulseaudio": trad("volume altoparlanti suono bluetooth predefinito uscita ingresso"), "mixer": trad("volume programmi"),
    "kcm_soundtheme": trad("suoneria volume avvisi silenzioso"),
    "kcm_kscreen": trad("secondo monitor schermo esterno refresh hdr rotazione ruota zoom ingrandire"), "schermi": trad("secondo monitor schermo esterno hdmi"),
    "kcm_nightlight": trad("night light filtro luce blu occhi"),
    "studio": trad("sfondo desktop scrivania wallpaper tema chiaro scuro dark mode colori aspetto barra pannello dock isola widget orologio schermata blocco trasparenza vetro personalizza"),
    "grafica": trad("scheda video vram gpu"), "vivi": trad("sfondo animato"), "accent": trad("colori tema"),
    "kcm_fonts": trad("dimensione scrittura lettere"), "kcm_cursortheme": trad("freccia"), "kcm_icons": trad("cartelle"),
    "kcm_kwin_effects": trad("trasparenza sfocatura finestre"), "kcm_animations": trad("lento veloce"),
    "kcm_notifications": trad("silenzioso popup avvisi suono"),
    "kcm_powerdevilprofilesconfig": trad("batteria sospendi sospensione standby ibernazione coperchio spegnimento schermo spegnere portatile autonomia"),
    "profile": trad("batteria risparmio energetico ventola"),
    "spegni": trad("spegnere"), "kcm_smserver": trad("spegnere riaprire finestre"),
    "kcm_screenlocker": trad("schermo bloccato schermata blocco screensaver salvaschermo"),
    "kcm_keys": trad("tasti rapidi combinazioni shortcut"), "keys": trad("tasti rapidi combinazioni"),
    "kcm_keyboard": trad("tastiera italiana layout accenti bloc num"), "kcm_mouse": trad("scorrimento naturale rotella tasto sinistro destro mancino"),
    "kcm_touchpad": trad("scorrimento naturale mouse due dita"), "kcm_virtualkeyboard": "touchscreen",
    "kcm_gamecontroller": trad("gioco giochi joystick xbox playstation"), "kcm_kwinscreenedges": trad("angolo caldo"),
    "store": trad("disinstallare rimuovere programmi aggiornamenti aggiornare scaricare"), "kcm_componentchooser": trad("browser posta video musica programma"),
    "kcm_filetypes": trad("aprire pdf predefinita programma associa"), "kcm_autostart": trad("programmi avvio accensione startup"),
    "pronte": trad("avvio veloce"), "browser": trad("internet firefox chrome"),
    "kcm_users": trad("utenti account aggiungi profilo immagine login accesso"), "user": trad("account profilo"),
    "privacy": trad("webcam videocamera"), "kcm_kwallet": trad("salvate"),
    "salute": trad("aggiornamenti ripristino reset sicurezza"), "custodia": trad("salvare"), "pulizia": trad("memoria piena cestino liberare"),
    "lento": trad("memoria ram cpu processore prestazioni task manager gestione attività"),
    "kcm_clock": trad("orologio orario calendario"), "kcm_regionandlang": trad("inglese traduzione paese"),
    "kcm_printer_manager": trad("stampante scanner"), "kcm_disks": trad("ssd memoria"),
    "kcm_about-distro": trad("versione modello processore ram scheda video"), "about": trad("nome versione"), "kcm_access": trad("ipovedenti sordo daltonismo contrasto"),
}


# parole che valgono per più voci: quale viene prima
PRIMA = {"password": "kcm_users", "internet": "kcm_networkmanagement", "sfondo": "studio", "sfondi": "studio", "posizione": "privacy", "batteria": "kcm_powerdevilprofilesconfig",
         "wallpaper": "studio", "wallpapers": "studio", "background": "studio", "location": "privacy", "battery": "kcm_powerdevilprofilesconfig",
         "contrasena": "kcm_users", "fondo": "studio", "ubicacion": "privacy", "bateria": "kcm_powerdevilprofilesconfig",
         "passwort": "kcm_users", "hintergrund": "studio", "hintergrundbild": "studio", "standort": "privacy", "akku": "kcm_powerdevilprofilesconfig",
         "fond": "studio", "localisation": "privacy", "batterie": "kcm_powerdevilprofilesconfig", "senha": "kcm_users", "localizacao": "privacy"}


def search(query, cats, precisa=False):
    """Risultati per la ricerca, dal più vicino. Anche i comandi rapidi (luminosità, volume…) portano alla loro categoria (kind "page")."""
    voci = [{"kind": "page", "id": c["id"], "title": QUICK_NAMES.get(k, k), "sub": trad("Comando rapido"), "icon": c.get("sym") or c["icon"],
             "cat": c["title"], "altre": SINONIMI.get(k, "")} for c in cats for k in c["quick"]]
    voci += [dict(it, cat=c["title"], altre=it.get("keys", "") + " " + SINONIMI.get(it["id"], "")) for c in cats for it in c["items"]]
    contano = [w for w in cercare.parole(query) if w not in cercare.VUOTE | cercare.DEBOLI]
    prima = PRIMA.get(contano[0]) if len(contano) == 1 else None
    trovate = cercare.cerca(
        query, voci, lambda v: [(v["title"], 4), (v["sub"], 2), (v["altre"], 2), (v["cat"], 1)], precisa)
    trovate.sort(key=lambda v: v["id"] != prima)
    return [{k: x for k, x in v.items() if k != "altre"} for v in trovate]
