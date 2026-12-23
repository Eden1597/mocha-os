"""Impostazioni di Mocha OS: le impostazioni di sistema riorganizzate e in stile Mocha OS.

Ogni categoria ha in alto i comandi rapidi (fatti qui, senza aprire niente: Wi-Fi, volume,
luce notturna, profilo energetico...) e sotto le pagine complete. Quasi tutte sono di Mocha OS
(tools/pagine); le poche rimaste a KDE si aprono in una finestra a parte (kcmshell6).
Le impostazioni KDE originali restano raggiungibili da "Tutte le impostazioni KDE".

Uso: mt.py impostazioni [categoria]
"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time

from PySide6.QtCore import Property, Signal, Slot

import core
from tools.pagine import PAGINE
from tools.pagine.api import Pagine

MODES_DIR = os.path.join(core.HOME, ".local/share/mochaglass-modes")
STUDIO = os.path.join(core.HOME, ".local/share/mochaglass-studio/studio.py")
STORE = os.path.join(core.HOME, ".local/share/mochaglass-store/store.py")
MT = os.path.join(core.HERE, "mt.py")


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
               T("windows", "Mocha Windows", "Programmi Windows (.exe, .msi): impostazioni di Wine", "mochaglass-windows", "windows exe msi wine programmi"),
               P("kcm_componentchooser", "App predefinite", "Browser, posta, lettore musicale...", "preferences-desktop-apps-symbolic", "predefinite browser"),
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
     "items": [T("checkup", "Check-up", "Controlla che sia tutto a posto", "checkmark-symbolic", "controllo salute"),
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
               P("kcm_spellchecking", "Correttore", "Controllo ortografico", "tools-check-spelling-symbolic", "ortografia")]},
]

TOOLS = {
    "mixer": [MT, "audio"], "schermi": [MT, "schermi"], "privacy": [MT, "privacy"], "pulizia": [MT, "pulizia"],
    "lento": [MT, "lento"], "spegni": [MT, "spegni"], "accento-musica": [MT, "accento", "musica"],
    "studio": [STUDIO], "store": [STORE],
    "checkup": [os.path.join(core.HOME, ".local/share/mochaglass-checkup/checkup.py")],
    "sottotitoli": [MT, "sottotitoli"], "cattura-lunga": [MT, "cattura-lunga"], "trasmetti": [MT, "trasmetti"], "ponte": [MT, "telefono"], "benessere": [MT, "benessere"], "custodia": [MT, "custodia"],
    "chiedi": [MT, "chiedi"], "lens": [MT, "lens"],
    "windows": ["python3", os.path.join(core.HOME, ".local/share/mochaglass-windows/win.py"), "configura"],
}
AI_DIR = os.path.join(core.HOME, ".local/share/mochaglass-ai")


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
    for d in ("/usr/share/applications", os.path.join(core.HOME, ".local/share/applications")):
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
               "user": "Utente", "about": "Informazioni sul PC", "ai": "Quale IA usare", "vivi": "Sfondi vivi", "profili": "Profili per app", "pronte": "App pronte dopo l'accesso"}


def search(query, cats):
    """Risultati per la ricerca: titolo > sottotitolo > parole chiave; senza accenti e maiuscole.
    Anche i comandi rapidi (luminosita', volume...) portano alla loro categoria (kind "page")."""
    q = norm(query)
    if not q:
        return []
    out = []
    for c in cats:
        for k in c["quick"]:
            name = QUICK_NAMES.get(k, k)
            if q in norm(name):
                out.append({"kind": "page", "id": c["id"], "title": name, "sub": "Comando rapido", "icon": c.get("sym") or c["icon"],
                            "cat": c["title"], "score": 3 if norm(name).startswith(q) else 2})
    for c in cats:
        for it in c["items"]:
            t, s, k = norm(it["title"]), norm(it["sub"]), norm(it.get("keys", ""))
            score = 3 if t.startswith(q) else 2 if q in t else 1 if (q in s or q in k or q in norm(c["title"])) else 0
            if score:
                out.append(dict(it, cat=c["title"], score=score))
    out.sort(key=lambda x: -x["score"])
    return out


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def sh(*cmd, timeout=4):
    try:
        # in inglese: le etichette (Description:, Volume:) non cambiano con la lingua del sistema
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C")).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def parse_volume(text):
    """'Volume: 0.25 [MUTED]' -> (25, True)"""
    m = re.search(r"Volume:\s*([\d.]+)", text or "")
    return (round(float(m.group(1)) * 100) if m else 0, "MUTED" in (text or ""))


def dnd_active(until, now=None):
    """plasmanotifyrc Until='aaaa,m,g,h,m,s': non disturbare attivo se la data e' nel futuro."""
    import datetime as dt
    try:
        t = dt.datetime(*[int(x) for x in until.split(",")[:6]])
    except (TypeError, ValueError):
        return False
    return t > (now or dt.datetime.now())


def human_bytes(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return (("%.0f %s" if unit in ("B", "KB", "MB") else "%.1f %s") % (n, unit)).replace(".", ",")
        n /= 1024


def about():
    """Riepilogo del PC per la pagina Sistema."""
    cpu = gpu = ""
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    import hw
    gpu = hw.nomi_schede()          # tutte le marche; due schede (portatili Intel + NVIDIA) unite da «+»
    mem = 0
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal"):
                mem = int(line.split()[1]) * 1024
    except OSError:
        pass
    st = shutil.disk_usage(core.HOME)
    ver = ""
    try:
        for line in open("/etc/os-release"):
            if line.startswith("VERSION_ID="):
                ver = line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    up = 0.0
    try:
        up = float(open("/proc/uptime").read().split()[0])
    except (OSError, ValueError):
        pass
    h, m = int(up // 3600), int(up % 3600 // 60)
    return {"name": "Mocha OS " + core.versione(), "base": "Basato su Fedora Linux " + ver, "host": platform.node(),
            "cpu": re.sub(r"\s+w/.*$", "", cpu), "gpu": gpu, "ram": human_bytes(mem),
            "disk": "%s liberi su %s" % (human_bytes(st.free), human_bytes(st.total)),
            "kernel": platform.release().split("-")[0], "plasma": sh("plasmashell", "--version").replace("plasmashell ", ""),
            "uptime": ("%d h %02d min" % (h, m)) if h else "%d min" % m}


ACCENT_ENV = os.path.join(core.HOME, ".config/mochaglass/studio/accent.env")


def read_accent_env(path=ACCENT_ENV):
    out = {}
    try:
        for line in open(path):
            if "=" in line:
                k, v = line.strip().split("=", 1)
                out[k] = v.strip("'\"")
    except OSError:
        pass
    return out


def write_accent_env(mode, color=None, path=ACCENT_ENV):
    """Cambia solo modo e colore nelle preferenze di Studio, lasciando il resto com'e'."""
    lines = open(path).read().splitlines() if os.path.exists(path) else []
    want = {"MG_MODE": mode}
    if color:
        want["MG_COLOR"] = "'%s'" % color
    out, seen = [], set()
    for ln in lines:
        k = ln.split("=", 1)[0]
        if k in want:
            out.append("%s=%s" % (k, want[k]))
            seen.add(k)
        else:
            out.append(ln)
    out += ["%s=%s" % (k, v) for k, v in want.items() if k not in seen]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")


class Api(Pagine):
    stateChanged = Signal()
    resultsChanged = Signal()
    _bg = Signal(str, object)

    def __init__(self, start=""):
        super().__init__()
        sys.path.insert(0, MODES_DIR)
        self._cats = [dict(c, items=available(c["items"])) for c in CATEGORIES]
        self._state = {}
        self._results = []
        # pagina sconosciuta: si apre la home, non una finestra vuota
        self.start = start if start.split(":")[0] in {c["id"] for c in CATEGORIES} else ""
        self._bg.connect(self._merge)
        self.refresh()

    # ---- dati per il QML ----
    @Property(str, constant=True)
    def categories(self):
        return json.dumps(self._cats, ensure_ascii=False)

    @Property(str, constant=True)
    def backdrop(self):
        """Sfondo attuale (copia ridotta fatta da accent.sh) per lo sfondo sfocato della finestra."""
        return os.path.join(core.ACCENT_DIR, "backdrop.jpg")

    @Property(str, constant=True)
    def startPage(self):
        return self.start

    @Property(str, notify=stateChanged)
    def state(self):
        return json.dumps(self._state, ensure_ascii=False)

    @Property(str, notify=resultsChanged)
    def results(self):
        return json.dumps(self._results, ensure_ascii=False)

    @Slot(str)
    def find(self, q):
        self._results = search(q, self._cats)
        self.resultsChanged.emit()

    def _merge(self, key, value):
        if isinstance(value, dict):
            self._state.update(value)
        else:
            self._state[key] = value
        self.stateChanged.emit()

    def _later(self, fn):
        """Lettura lenta in un thread: il risultato arriva con _bg (dict da unire allo stato)."""
        threading.Thread(target=lambda: self._bg.emit("", fn()), daemon=True).start()

    @Slot()
    def refresh(self):
        self._later(self._read_fast)
        self._later(lambda: {"about": about()})

    def _read_fast(self):
        s = {}
        try:
            sys.path.insert(0, AI_DIR)
            import ai
            s["ai"] = ai.status()
            s["aiProviders"] = ([{"id": "code", "name": "Claude · abbonamento"}, {"id": "api", "name": "Claude · chiave API"}]
                                + [{"id": k, "name": v["name"]} for k, v in ai.PROVIDERS.items()])
        except Exception:
            s["ai"] = {"sdk": False, "key": False}
        try:
            import voce
            s["voice"] = voce.status()
        except Exception:
            s["voice"] = {"pronta": False, "motivo": ""}
        s["wifi"] = sh("nmcli", "radio", "wifi") == "enabled"
        act = [l.split(":") for l in sh("nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active").splitlines()]
        net = [a for a in act if len(a) >= 2 and a[1] in ("802-11-wireless", "802-3-ethernet")]
        s["net"] = (net[0][0] + (" (cavo)" if net[0][1] == "802-3-ethernet" else "")) if net else "Non connesso"
        s["bt"] = "Powered: yes" in sh("bluetoothctl", "show")
        s["btDevices"] = len([l for l in sh("bluetoothctl", "devices", "Connected").splitlines() if l.startswith("Device")])
        s["volume"], s["muted"] = parse_volume(sh("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"))
        s["mic"], s["micMuted"] = parse_volume(sh("wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"))
        sink = sh("pactl", "get-default-sink")
        desc = ""
        for block in sh("pactl", "list", "sinks").split("\n\n"):
            if "Name: " + sink in block:
                m = re.search(r"Description: (.+)", block)
                desc = m.group(1) if m else ""
        s["output"] = desc
        try:
            s["profili"] = json.loads(sh(sys.executable, os.path.join(MODES_DIR, "profili.py"), "elenco") or "[]")
        except ValueError:
            s["profili"] = []
        s["pronte"] = core.load_json(os.path.join(core.HOME, ".config/mochaglass/pronte.json"), {}).get("on", True)
        s["vivi"] = "acceso" in sh(sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-accent/vivi.py"), "stato")
        try:
            import modes
            cur = modes.current()
            st = core.load_json(modes.STATE, {})
            s["night"] = cur.get("night") == "true"
            s["profile"] = cur.get("profile") or ""
            s["bright"] = cur.get("bright") if isinstance(cur.get("bright"), int) else -1
            s["mode"] = st.get("mode", "") if modes.running() else ""
            s["modes"] = [{"id": k, "title": v["title"], "icon": v["icon"]} for k, v in modes.MODES.items()]
        except Exception as e:      # le modalita' non sono essenziali
            print("modalita':", e, file=sys.stderr)
        s["isola"] = core.load_json(os.path.join(core.CONF, "isola.json"), {}).get("notifiche", True)
        s["dnd"] = dnd_active(sh("kreadconfig6", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until"))
        s["browser"] = self._app_name(sh("xdg-settings", "get", "default-web-browser"))
        s["accent"] = core.accent()
        env = read_accent_env()
        s["accentMode"] = env.get("MG_MODE", "auto")
        s["accentColor"] = env.get("MG_COLOR", "")
        s["user"] = (sh("getent", "passwd", os.environ.get("USER", "")).split(":") + [""] * 5)[4].split(",")[0]
        face = os.path.join(core.HOME, ".face.icon")
        s["face"] = face if os.path.exists(face) else ""
        s["screens"] = self._screens()
        s["grafica"] = self._grafica()
        return s

    # ---- memoria grafica (grafica integrata AMD: limite della RAM condivisa, vale dal riavvio) ----
    GRAFICA_CONF = os.path.join(core.CONF, "grafica.json")

    def _grafica(self):
        import hw
        g = hw.memoria_grafica()
        attuale = hw._cmdline_pagine()
        g["attuale"] = round(attuale / 262144) if attuale else 0          # 0 = come decide il kernel (metà)
        scelto = core.load_json(self.GRAFICA_CONF, {}).get("gb")
        g["scelto"] = g["attuale"] if scelto is None else scelto
        g["riavvio"] = g["scelto"] != g["attuale"]
        return g

    @Slot(int)
    def setGrafica(self, gb):
        """gb = 0 torna al valore del kernel. Chiede la password (finestra di Mocha) e vale dal riavvio."""
        def lavora():
            args = ["predefinito"] if gb <= 0 else ["limite", str(int(gb))]
            r = subprocess.run(["pkexec", "/usr/local/sbin/mochaos-grafica"] + args, capture_output=True, text=True)
            if r.returncode == 0:
                os.makedirs(core.CONF, exist_ok=True)
                with open(self.GRAFICA_CONF, "w") as fh:
                    json.dump({"gb": max(0, int(gb))}, fh)
                return {"grafica": self._grafica(), "graficaErrore": ""}
            msg = "Annullato" if r.returncode in (126, 127) else (r.stderr.strip() or "Non riuscito")
            return {"grafica": self._grafica(), "graficaErrore": msg}
        self._state["graficaErrore"] = ""
        self.stateChanged.emit()
        self._later(lavora)

    @Slot()
    def rileggiGrafica(self):
        self._later(lambda: {"grafica": self._grafica()})

    @Slot()
    def attivaGrafica(self):
        """Una volta sola: installa l'aiutante con la password, in un terminale."""
        script = ("echo 'Mocha OS: attivo la regolazione della memoria grafica (una volta sola).'; "
                  "sudo bash %s && echo && echo 'Fatto: torna nelle Impostazioni.'; echo; read -p 'Invio per chiudere…'"
                  % os.path.join(core.HOME, ".local/share/mochaglass-fixes/grafica-setup.sh"))
        subprocess.Popen(["mocha-terminale", "bash", "-c", script], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot()
    def riavvia(self):
        subprocess.Popen(["qdbus-qt6", "org.kde.LogoutPrompt", "/LogoutPrompt", "promptReboot"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _app_name(self, desktop):
        for d in (os.path.join(core.HOME, ".local/share/applications"), "/usr/share/applications",
                  "/var/lib/flatpak/exports/share/applications"):
            try:
                for line in open(os.path.join(d, desktop)):
                    if line.startswith("Name="):
                        return line[5:].strip()
            except OSError:
                pass
        return desktop.replace(".desktop", "")

    def _screens(self):
        try:
            j = json.loads(sh("kscreen-doctor", "-j", timeout=6) or "{}")
        except ValueError:
            return []
        out = []
        for o in j.get("outputs", []):
            if not o.get("enabled") or not o.get("connected"):
                continue
            mode = next((m for m in o.get("modes", []) if m.get("id") == o.get("currentModeId")), {})
            size = mode.get("size", {})
            out.append({"name": o.get("name", ""), "res": "%sx%s" % (size.get("width", "?"), size.get("height", "?")),
                        "hz": round(mode.get("refreshRate", 0)), "scale": round(o.get("scale", 1) * 100),
                        "primary": o.get("priority", 0) == 1})
        return out

    # ---- comandi rapidi ----
    @Slot(str, bool)
    def toggle(self, what, on):
        if what == "wifi":
            sh("nmcli", "radio", "wifi", "on" if on else "off")
        elif what == "bt":
            if on:
                sh("rfkill", "unblock", "bluetooth")
            sh("bluetoothctl", "power", "on" if on else "off")
        elif what.startswith("profilo:"):
            sh(sys.executable, os.path.join(MODES_DIR, "profili.py"), "set", what[8:], "on" if on else "off")
            self._state["profili"] = [dict(r, on=on if r["id"] == what[8:] else r["on"]) for r in self._state.get("profili", [])]
            self.stateChanged.emit()
            return
        elif what == "pronte":
            sh(sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-auto/pronte.py"), "on" if on else "off")
        elif what == "vivi":
            sh(sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-accent/vivi.py"), "on" if on else "off")
        elif what == "night":
            import modes
            modes.apply({"night": "true" if on else "false"})
        elif what == "mute":
            sh("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if on else "0")
        elif what == "micMute":
            sh("wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "1" if on else "0")
        elif what == "isola":
            # le legge Mocha Island entro pochi secondi (e rimette o toglie i popup di Plasma)
            path = os.path.join(core.CONF, "isola.json")
            conf = core.load_json(path, {})
            conf["notifiche"] = bool(on)
            os.makedirs(core.CONF, exist_ok=True)
            with open(path, "w") as fh:
                json.dump(conf, fh, indent=1)
        elif what == "dnd":
            # stesso meccanismo dell'applet notifiche ("non disturbare fino a"); --notify lo fa sapere a Plasma subito
            if on:
                sh("kwriteconfig6", "--notify", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until", "2099,12,31,23,59,0")
            else:
                sh("kwriteconfig6", "--notify", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until", "--delete")
        self._state[what] = on
        self.stateChanged.emit()
        self._later(self._read_fast)

    @Slot(str, int)
    def setLevel(self, what, value):
        value = max(0, min(150 if what == "volume" else 100, int(value)))
        if what == "volume":
            sh("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%d%%" % value)
        elif what == "mic":
            sh("wpctl", "set-volume", "@DEFAULT_AUDIO_SOURCE@", "%d%%" % value)
        elif what == "bright":
            import modes
            threading.Thread(target=modes.bright_set, args=(value,), daemon=True).start()
        self._state[what] = value
        self.stateChanged.emit()

    @Slot(str)
    def setProfile(self, p):
        import modes
        modes.apply({"profile": p})
        self._state["profile"] = p
        self.stateChanged.emit()

    @Slot(str)
    def toggleMode(self, m):
        subprocess.Popen([sys.executable, os.path.join(MODES_DIR, "modes.py"), "toggle", m],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._state["mode"] = "" if self._state.get("mode") == m else m
        self.stateChanged.emit()

    @Slot(str)
    def setAccent(self, color):
        """«auto» = dallo sfondo; altrimenti un colore fisso. Poi Mocha ricolora tutto (accent.sh)."""
        import re
        if color == "auto":
            write_accent_env("auto")
        elif re.match(r"^#[0-9a-fA-F]{6}$", color):
            write_accent_env("fixed", color.lower())
        else:
            return
        self._state.update(accentMode="auto" if color == "auto" else "fixed", accentColor=color.lower())
        self.stateChanged.emit()
        subprocess.Popen(["bash", os.path.join(core.HOME, ".local/share/mochaglass-accent/accent.sh"), "--force"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self._later(lambda: (time.sleep(6), {"accent": core.accent()})[1])

    # ---- Mocha AI ----
    @Slot(str)
    def saveAiKey(self, key):
        """La chiave resta solo qui: ~/.config/mochaglass/ai.json, leggibile solo dal tuo utente."""
        sys.path.insert(0, AI_DIR)
        import ai
        conf = ai.load_conf()
        key = key.strip()
        b = ai.backend()
        if b in ai.PROVIDERS:                       # una chiave per ogni IA: cambiando IA non si perdono
            keys = conf.setdefault("keys", {})
            if key:
                keys[b] = key
            else:
                keys.pop(b, None)
        elif key:
            conf["key"] = key
        else:
            conf.pop("key", None)
        ai.save_conf(conf)
        self._later(self._read_fast)
        self.loadAiModels()

    def _ai_set(self, group, value):
        sys.path.insert(0, AI_DIR)
        import ai
        conf = ai.load_conf()
        b = ai.backend()
        if b in ai.PROVIDERS:
            conf.setdefault(group, {})[b] = value.strip()
            ai.save_conf(conf)
        self._later(self._read_fast)

    @Slot(str)
    def setAiModel(self, model):
        self._ai_set("models", model)

    @Slot(str)
    def setAiBase(self, url):
        self._ai_set("bases", url)
        self.loadAiModels()

    @Slot()
    def loadAiModels(self):
        sys.path.insert(0, AI_DIR)
        import ai
        b = ai.backend()
        self._state["aiModels"] = []
        self.stateChanged.emit()
        if b in ai.PROVIDERS:
            self._later(lambda: {"aiModels": ai.list_models(b)[:14]})

    @Slot(str)
    def setAiBackend(self, which):
        sys.path.insert(0, AI_DIR)
        import ai
        conf = ai.load_conf()
        conf["backend"] = which
        ai.save_conf(conf)
        self._later(self._read_fast)
        self.loadAiModels()

    @Slot()
    def setupVoice(self):
        """Dettatura: apre un terminale che installa il motore (sudo dnf) e scarica il modello italiano (~466 MB)."""
        script = ("echo 'Dettatura vocale di Mocha OS: motore whisper.cpp (Fedora) + modello «small» (~466 MB, una volta sola).'; "
                  "rpm -q whisper-cpp >/dev/null || sudo dnf install -y whisper-cpp; "
                  "python3 %s scarica small && echo && echo 'Pronta: premi il microfono in Mocha AI o in Hover (Ctrl+D).'; "
                  "echo; read -p 'Invio per chiudere…'") % os.path.join(AI_DIR, "voce.py")
        subprocess.Popen(["mocha-terminale", "bash", "-c", script], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot()
    def installAi(self):
        # la libreria di Claude dal repository Terra (gia' attivo): serve la tua password
        subprocess.Popen(["setsid", "-f", "mocha-terminale", "--hold", "sudo", "dnf", "install", "-y", "python3-anthropic"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ---- aprire pagine e strumenti ----
    @Slot(str, str)
    def open(self, kind, ident):
        if kind == "kcm":
            if ident in PAGINE:
                self.vaiPagina.emit(ident)
                return
            cmd = ["kcmshell6", ident]
        elif kind == "kde-pagina":              # la pagina di KDE anche dove Mocha OS ha la sua
            cmd = ["kcmshell6", ident]
        elif kind == "kde":
            cmd = ["/usr/bin/systemsettings"] + ([ident] if ident else [])
        else:
            cmd = TOOLS.get(ident)
            if not cmd:
                return
            cmd = [sys.executable] + cmd if cmd[0].endswith(".py") else cmd
        subprocess.Popen(["setsid", "-f"] + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(cmd, args):
    return core.run("Settings", Api(args[0] if args else ""))
