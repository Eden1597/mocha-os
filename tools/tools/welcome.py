"""Benvenuto in Mocha OS: intro animata e prime scelte (sfondo, scrivania, funzioni, programmi, scorciatoie).

  mt.py benvenuto            apre la guida
  mt.py benvenuto primo      la apre solo se non e' ancora stata vista (avvio automatico)
"""
import importlib.util
import json
import os
import pickle
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

from PySide6.QtCore import QCoreApplication, QObject, Signal, Slot

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import LINGUA, trad  # noqa: E402

SEEN = os.path.join(core.CONF, "benvenuto-visto")
MT = ["python3", os.path.join(core.HOME, ".local/share/mochaglass-tools/mt.py")]
# cosa si puo' aprire dalle pagine della guida
OPEN = {
    "impostazioni": MT + ["impostazioni"], "aspetto": MT + ["impostazioni", "aspetto"], "oggi": MT + ["oggi"],
    "dove": MT + ["dove"], "testo": MT + ["testo"], "giochi": MT + ["giochi"], "lento": MT + ["lento"],
    "studio": ["python3", os.path.join(core.HOME, ".local/share/mochaglass-studio/studio.py")],
    "store": ["python3", os.path.join(core.HOME, ".local/share/mochaglass-store/store.py")],
    "hover": [os.path.join(core.HERE, "attiva.sh"), "org.cristiano.mochahover"],
    "widget": ["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.toggleWidgetExplorer"],
}
SFONDI = os.path.join(core.HOME, ".local/share/mochaglass-sfondi")
# programmi proposti, per categoria: (id Flathub, comando se già installato dal sistema, nome, a cosa serve)
CATEGORIE = [
    (trad("Gioco"), "applications-games", [
        ("com.valvesoftware.Steam", "steam", "Steam", trad("Negozio e libreria di giochi")),
        ("com.heroicgameslauncher.hgl", "heroic", "Heroic", trad("Giochi di Epic, GOG e Amazon")),
        ("net.lutris.Lutris", "lutris", "Lutris", trad("Tutti i giochi in un posto")),
        ("org.prismlauncher.PrismLauncher", "prismlauncher", "Prism Launcher", trad("Minecraft con le mod")),
        ("com.usebottles.bottles", "bottles", "Bottles", trad("Giochi e programmi Windows")),
        ("com.discordapp.Discord", "discord", "Discord", trad("Chat e voce"))]),
    (trad("Emulazione"), "input-gaming", [
        ("org.libretro.RetroArch", "retroarch", "RetroArch", trad("Tante console in una")),
        ("org.DolphinEmu.dolphin-emu", "dolphin-emu", "Dolphin", trad("GameCube e Wii")),
        ("info.cemu.Cemu", "cemu", "Cemu", "Wii U"),
        ("net.pcsx2.PCSX2", "pcsx2-qt", "PCSX2", "PlayStation 2"),
        ("net.rpcs3.RPCS3", "rpcs3", "RPCS3", "PlayStation 3"),
        ("org.ppsspp.PPSSPP", "ppsspp", "PPSSPP", "PSP")]),
    (trad("Sviluppo"), "applications-development", [
        ("com.visualstudio.code", "code", "VS Code", trad("Editor di codice")),
        ("com.jetbrains.PyCharm-Community", "pycharm", "PyCharm", "Python"),
        ("org.godotengine.Godot", "godot", "Godot", trad("Creare giochi")),
        ("io.podman_desktop.PodmanDesktop", "podman-desktop", "Podman Desktop", trad("Container")),
        ("io.dbeaver.DBeaverCommunity", "dbeaver", "DBeaver", trad("Database")),
        ("com.getpostman.Postman", "postman", "Postman", trad("Prova le API"))]),
    (trad("Grafica"), "applications-graphics", [
        ("org.gimp.GIMP", "gimp", "GIMP", trad("Ritocco foto")),
        ("org.kde.krita", "krita", "Krita", trad("Disegno")),
        ("org.inkscape.Inkscape", "inkscape", "Inkscape", trad("Loghi e illustrazioni")),
        ("org.blender.Blender", "blender", "Blender", trad("3D e animazione")),
        ("org.darktable.Darktable", "darktable", "darktable", trad("Sviluppo RAW")),
        ("org.freecad.FreeCAD", "FreeCAD", "FreeCAD", trad("Progetti 3D"))]),
    (trad("Video e audio"), "applications-multimedia", [
        ("com.obsproject.Studio", "obs", "OBS Studio", trad("Registra e trasmetti")),
        ("org.kde.kdenlive", "kdenlive", "Kdenlive", trad("Montaggio video")),
        ("org.audacityteam.Audacity", "audacity", "Audacity", trad("Registra e taglia l'audio")),
        ("org.ardour.Ardour", "ardour", "Ardour", trad("Studio musicale")),
        ("org.musescore.MuseScore", "mscore", "MuseScore", trad("Spartiti")),
        ("org.videolan.VLC", "vlc", "VLC", trad("Apre qualsiasi video"))]),
    (trad("Intrattenimento"), "applications-multimedia", [
        ("com.spotify.Client", "spotify", "Spotify", trad("Musica")),
        ("tv.kodi.Kodi", "kodi", "Kodi", trad("Film e serie sul PC")),
        ("org.jellyfin.JellyfinDesktop", "jellyfinmediaplayer", "Jellyfin", trad("Il tuo server di film")),
        ("org.qbittorrent.qBittorrent", "qbittorrent", "qBittorrent", trad("Torrent"))]),
    (trad("Chat e ufficio"), "applications-office", [
        ("org.telegram.desktop", "telegram-desktop", "Telegram", trad("Messaggi")),
        ("com.rtosta.zapzap", "zapzap", "ZapZap", "WhatsApp"),
        ("org.mozilla.thunderbird", "thunderbird", "Thunderbird", trad("Posta e calendario")),
        ("md.obsidian.Obsidian", "obsidian", "Obsidian", trad("Appunti")),
        ("org.onlyoffice.desktopeditors", "desktopeditors", "ONLYOFFICE", trad("Documenti Word ed Excel")),
        ("com.bitwarden.desktop", "bitwarden", "Bitwarden", trad("Password"))]),
]
PROGRAMMI = [p for _, _, elenco in CATEGORIE for p in elenco]
STORE = os.path.join(core.HOME, ".local/share/mochaglass-store")
ICONE_STORE = "/var/lib/flatpak/appstream/flathub/x86_64/active/icons/128x128"
# il catalogo pesa: lo legge un altro processo, così le animazioni restano fluide
LEGGI_CATALOGO = ("import sys,pickle;sys.path.insert(0,sys.argv[1]);from mochastore import catalog as C;"
                  "a=C.merge(C.load_components());C.mark_installed(a,*C.installed_sets());sys.stdout.buffer.write(pickle.dumps(a))")

# funzioni che si possono accendere o spegnere: (id, nome, una riga)
FUNZIONI = [
    ("vivi", trad("Sfondi vivi"), trad("Il meteo di fuori si muove sullo sfondo.")),
    ("tv", "Mocha TV", trad("Film e giochi dal divano. Si apre quando accendi un controller.")),
    ("isola", trad("Isola"), trad("Musica, timer e notifiche in alto.")),
    ("musica", trad("Colore dalla musica"), trad("I colori seguono la copertina del brano.")),
    ("giornata", trad("Giorno e notte"), trad("Luce e finestre cambiano con il sole.")),
    ("gioco", trad("Modalità Gioco"), trad("Si accende da sola quando avvii un gioco.")),
    ("ai", "Mocha AI", trad("Un assistente sempre a portata: Windows + X.")),
    ("windows", trad("Programmi Windows"), trad("Apre i file .exe con un doppio clic.")),
]
# queste non si accendono: si aprono per scegliere come usarle
DA_APRIRE = {"ai": MT + ["impostazioni", "ai"],
             "windows": MT + ["windows"]}
SERVIZI = {"tv": "mochaglass-tv-controller.service", "isola": "mochaglass-island.service"}
GIOCO_SPENTO = os.path.join(core.CONF, "gioco-auto-spento")          # lo legge mochaglass-auto
WIDGET = {"orologio": "org.cristiano.mgclock", "meteo": "org.cristiano.mgweather", "musica": "org.cristiano.mgmusic"}
NOMI = {"Lago all alba": trad("Lago all'alba"), "Caffe e latte": trad("Caffè e latte")}      # come si leggono, non come si chiamano i file
DOCK = {"evita": "dodgewindows", "sempre": "none", "nascosto": "autohide"}


LINGUA_NUOVA = "MOCHA_LINGUA_NUOVA"            # nella guida riaperta dopo aver cambiato lingua


def _walls():
    p = os.path.join(core.HOME, ".local/share/mochaglass-studio/walls.py")
    spec = importlib.util.spec_from_file_location("mocha_walls", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sfondi(cartella=SFONDI):
    """Gli sfondi di Mocha OS: [{nome, file, esteso, verticale}] («» se quel formato manca). «Curva di luce», quello di partenza, per primo."""
    trovati = {}
    for f in sorted(os.listdir(cartella)) if os.path.isdir(cartella) else []:
        m = re.fullmatch(r"Mocha OS - ([^()]+?)(?: \((esteso|verticale)\))?\.(?:png|jpg)", f)
        if m:
            trovati.setdefault(m.group(1), {"file": "", "esteso": "", "verticale": ""})[m.group(2) or "file"] = os.path.join(cartella, f)
    out = [dict(v, nome=trad(NOMI.get(n, n))) for n, v in trovati.items() if v["file"]]
    return sorted(out, key=lambda s: ("Curva di luce" not in s["file"], not s["esteso"], s["nome"]))[:12]   # tanti ne entrano nella pagina


def mini_larga(f):
    """Miniatura 640x180 di uno sfondo esteso, in cache."""
    import hashlib
    d = os.path.join(core.HOME, ".cache/mochaglass-accent/gallery")
    out = os.path.join(d, "largo-%s.jpg" % hashlib.sha1(("%s%d" % (f, os.path.getmtime(f))).encode()).hexdigest()[:16])
    if not os.path.exists(out):
        from PIL import Image, ImageOps
        os.makedirs(d, exist_ok=True)
        ImageOps.fit(Image.open(f).convert("RGB"), (640, 180)).save(out, quality=88)
    return out


def estendibile(schermi):
    """Due o più monitor affiancati: lo sfondo può continuare da uno all'altro."""
    if len(schermi) < 2:
        return False
    w = max(s["x"] + s["w"] for s in schermi) - min(s["x"] for s in schermi)
    h = max(s["y"] + s["h"] for s in schermi) - min(s["y"] for s in schermi)
    return w >= 2 * h


def scelta_sfondo(s, esteso, schermi):
    """(modo, scelte) per walls.apply: esteso, oppure uno per monitor (verticale su quelli in piedi)."""
    if esteso and s["esteso"]:
        return "span", {"all": s["esteso"]}
    return "per", {str(m["id"]): s["verticale"] if m["h"] > m["w"] and s["verticale"] else s["file"] for m in schermi}


def dock_js(modo):
    """Cambia come si comporta il dock (il pannello in basso con la lista delle app)."""
    return ('var ps=panels();for(var i=0;i<ps.length;i++){var p=ps[i];'
            'if(p.widgets("io.github.daydve.fancytasksng").length)p.hiding=%s}' % json.dumps(DOCK[modo]))


# stessi posti del primo avvio (pacchetto/layout-iniziale.js): x, y, larghezza, altezza; g = schermo, c = cella della griglia
POSTI = {"orologio": "c((g.width-640)/2),c(g.height*(g.width>=1600?0.30:0.42)),640,384", "meteo": "64,64,384,256",
         "musica": "Math.max(64,c(g.width-480)),64,384,192"}


def widget_js(nome, acceso):
    """Aggiunge o toglie un widget dalla scrivania del monitor principale. Se c'è già non lo raddoppia."""
    w = json.dumps(WIDGET[nome])
    return ('var c=function(v){return Math.round(v/64)*64};var ds=desktopsForActivity(currentActivity());'
            'for(var i=0;i<ds.length;i++){var d=ds[i];var w=d.widgets(%s);if(%s){if(d.screen===0&&!w.length){'
            'var g=screenGeometry(0);d.addWidget(%s,%s)}}else for(var j=0;j<w.length;j++)w[j].remove()}' % (
                w, "true" if acceso else "false", w, POSTI[nome]))


STATO_JS = ('var o={dock:"none",widget:[]};var ps=panels();for(var i=0;i<ps.length;i++)'
            'if(ps[i].widgets("io.github.daydve.fancytasksng").length)o.dock=ps[i].hiding;'
            'var ds=desktopsForActivity(currentActivity());for(var i=0;i<ds.length;i++){var w=ds[i].widgets();'
            'for(var j=0;j<w.length;j++)o.widget.push(w[j].type)}print(JSON.stringify(o))')


def comandi(ids):
    """Solo programmi della lista proposta, mai testo arbitrario: [(id, nome, comando)]."""
    return [(p[0], p[2], ["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", p[0]])
            for p in {p[0]: p for p in PROGRAMMI}.values() if p[0] in ids]


def icona(ident):
    """Quella del tema se c'è (fatta apposta), altrimenti quella del catalogo."""
    from PySide6.QtGui import QIcon
    if QIcon.hasThemeIcon(ident):
        return ident
    for nome in (ident, ident + ".desktop", ident.lower(), ident.rsplit(".", 1)[0] + "." + ident.rsplit(".", 1)[1].lower()):
        f = os.path.join(ICONE_STORE, nome + ".png")
        if os.path.exists(f):
            return f
    return "application-x-executable"


def sh(*cmd, timeout=30):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def stato_funzioni():
    acc = os.path.join(core.HOME, ".local/share/mochaglass-accent")
    out = {k: sh("systemctl", "--user", "is-enabled", u) == "enabled" for k, u in SERVIZI.items()}
    out["vivi"] = "acceso" in sh(sys.executable, os.path.join(acc, "vivi.py"), "stato")
    out["musica"] = os.path.exists(os.path.join(core.CONF, "accento-musica"))
    out["giornata"] = bool(core.load_json(os.path.join(core.CONF, "daycycle.json"), {}).get("enabled"))
    out["gioco"] = not os.path.exists(GIOCO_SPENTO)
    return out


def cambia_funzione(nome, acceso):
    acc = os.path.join(core.HOME, ".local/share/mochaglass-accent")
    v = "on" if acceso else "off"
    if nome in SERVIZI:
        sh("systemctl", "--user", "enable" if acceso else "disable", "--now", SERVIZI[nome])
    elif nome == "vivi":
        sh(sys.executable, os.path.join(acc, "vivi.py"), v)
    elif nome == "musica":
        sh(*MT, "accento", "musica", v)
    elif nome == "giornata":
        sh(sys.executable, os.path.join(acc, "daycycle.py"), v, timeout=90)
    elif nome == "gioco":
        if acceso and os.path.exists(GIOCO_SPENTO):
            os.remove(GIOCO_SPENTO)
        elif not acceso:
            os.makedirs(core.CONF, exist_ok=True)
            open(GIOCO_SPENTO, "w").close()


def lingue(installate=None, attuale=None):
    """Le lingue di Mocha OS che questo PC sa usare: [{id, nome, codice, scelta}]."""
    from lingua import LINGUA, LINGUE, regioni
    if installate is None:
        installate = {r.split(".")[0] for r in sh("locale", "-a").splitlines() if "utf" in r.lower()}
    out = []
    for ident, nome in LINGUE.items():
        codice = next((c for c in regioni(ident) if c in installate), "")
        if codice:
            out.append({"id": ident, "nome": nome.split(" (")[0], "codice": codice, "scelta": ident == (attuale or LINGUA)})
    return out


class Api(QObject):
    sfondiPronti = Signal("QVariant")
    colore = Signal(str)
    statoPronto = Signal("QVariant")
    funzioniPronte = Signal("QVariant")
    lavori = Signal("QVariant")                # {id: "attesa" | "installo" | "fatto" | "errore"}
    programmiPronti = Signal("QVariant")
    videoManca = Signal(bool)                  # mancano i codec per alcuni video
    catalogo = Signal(str, int)                # "carico" | "scarico" | "pronto" | "errore", quante app
    trovati = Signal(str, "QVariant")          # testo cercato, risultati

    def __init__(self, start=0):
        super().__init__()
        self._start = start
        self._lavori, self._coda, self._operaio, self._chiave = {}, queue.Queue(), None, threading.Lock()
        self._app, self._carico = None, False
        self._cerca = ""
        self._video = []

    @Slot(result=int)
    def start(self):
        return self._start

    @Slot(result="QVariant")
    def lingue(self):
        return lingue()

    @Slot(result=bool)
    def linguaNuova(self):
        return bool(os.environ.get(LINGUA_NUOVA))

    @Slot(str)
    def cambiaLingua(self, ident):
        """La salva per il prossimo accesso e riapre la guida già in quella lingua."""
        from tools.pagine.base import Errore, scrivi
        codice = next((l["codice"] for l in lingue() if l["id"] == ident), "")
        if not codice:
            return
        try:
            scrivi("plasma-localerc", "Formats", "LANG", codice + ".UTF-8")
            scrivi("plasma-localerc", "Translations", "LANGUAGE", ident)
        except Errore as e:
            core.notify(trad("La lingua non è cambiata"), str(e))
            return
        env = {k: v for k, v in os.environ.items() if not k.startswith("LC_")}
        env.update({"LANG": codice + ".UTF-8", "LANGUAGE": ident, LINGUA_NUOVA: ident})
        subprocess.Popen(["setsid", "-f"] + MT + ["benvenuto"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        QCoreApplication.quit()

    def _dietro(self, f):
        threading.Thread(target=f, daemon=True).start()

    def _di(self, segnale, *v):
        try:
            segnale.emit(*v)
        except RuntimeError:
            pass                                         # la guida si è chiusa mentre si lavorava

    @Slot()
    def leggiSfondi(self):
        def run():
            w = _walls()
            try:
                sch = w.screens()
            except Exception:
                sch = []                                 # senza Plasma (prove): nessuno selezionato
            if os.environ.get("MT_SCHERMI"):             # prove: finge N monitor affiancati
                sch = [{"id": i, "x": 1920 * i, "y": 0, "w": 1920, "h": 1080, "file": ""} for i in range(int(os.environ["MT_SCHERMI"]))]
            att = next((os.path.basename(x["file"]) for x in sch if x["file"]), "")
            self._di(self.sfondiPronti, {
                "schermi": len(sch), "estendibile": estendibile(sch),
                "elenco": [dict(x, mini=w.gallery_thumb(x["file"]), larga=mini_larga(x["esteso"]) if x["esteso"] and estendibile(sch) else "", attuale=os.path.basename(x["file"]) == att) for x in sfondi()]})
        self._dietro(run)

    @Slot(str, bool)
    def mettiSfondo(self, percorso, esteso):
        s = next((x for x in sfondi() if x["file"] == percorso), None)
        if not s:
            return

        def run():
            import time
            w = _walls()
            prima = core.accent()
            sch = w.screens()
            w.apply(*scelta_sfondo(s, esteso, sch), sch)
            for _ in range(24):                          # l'accento arriva da solo dopo lo sfondo
                time.sleep(0.5)
                if core.accent() != prima:
                    self._di(self.colore, core.accent())
                    break
        self._dietro(run)

    # ---- funzioni ----
    @Slot(result="QVariant")
    def funzioni(self):
        return [{"id": i, "nome": n, "cosa": c, "apri": i in DA_APRIRE} for i, n, c in FUNZIONI]

    @Slot()
    def leggiFunzioni(self):
        self._dietro(lambda: self._di(self.funzioniPronte, stato_funzioni()))

    @Slot(str, bool)
    def cambiaFunzione(self, nome, acceso):
        if nome in [f[0] for f in FUNZIONI] and nome not in DA_APRIRE:
            self._dietro(lambda: cambia_funzione(nome, acceso))

    @Slot(str)
    def apriFunzione(self, nome):
        if nome in DA_APRIRE:
            subprocess.Popen(["setsid", "-f"] + DA_APRIRE[nome], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot()
    def leggiStato(self):
        def run():
            try:
                st = json.loads(_walls().plasma(STATO_JS))
            except Exception:
                return
            self.statoPronto.emit({"dock": next((k for k, v in DOCK.items() if v == st["dock"]), "evita"),
                                   "widget": [k for k, v in WIDGET.items() if v in st["widget"]]})
        self._dietro(run)

    @Slot(str)
    def mettiDock(self, modo):
        if modo in DOCK:
            self._dietro(lambda: _walls().plasma(dock_js(modo)))

    @Slot(str, bool)
    def mettiWidget(self, nome, acceso):
        if nome in WIDGET:
            self._dietro(lambda: _walls().plasma(widget_js(nome, acceso)))

    # ---- programmi ----
    @Slot()
    def leggiProgrammi(self):
        ic = {p[0]: icona(p[0]) for p in PROGRAMMI}        # qui e non nel thread: il tema delle icone è di Qt

        def run():
            gia = set(sh("flatpak", "list", "--app", "--columns=application").split())
            self._di(self.programmiPronti, [
                {"nome": c, "app": [{"id": i, "icona": ic[i], "nome": n, "cosa": q,
                                                  "presente": i in gia or bool(shutil.which(cmd))} for i, cmd, n, q in el]}
                for c, _, el in CATEGORIE])
        self._dietro(run)

    @Slot()
    def leggiVideo(self):
        def run():
            from tools import driver
            try:
                self._video = driver.video_mancanti(driver.panoramica())
            except Exception:                            # senza rete o senza dnf: li proporrà Driver
                self._video = []
            self._di(self.videoManca, bool(self._video))
        self._dietro(run)

    @Slot()
    def installaVideo(self):
        if self._video:
            from tools import driver
            self._accoda("codec-video", trad("Formati video"), ["pkexec", "/bin/bash", "-c", driver.comando_installa_tutti(self._video)])

    @Slot("QVariant")
    def installa(self, ids):
        for i, nome, cmd in comandi(ids.toVariant() if hasattr(ids, "toVariant") else list(ids or [])):
            self._accoda(i, nome, cmd)

    @Slot(str)
    def installaApp(self, chiave):
        """Un'app trovata con la ricerca: dalla sorgente che consiglia Mocha Store."""
        a = (self._app or {}).get(chiave)
        if not a or a.installed:
            return
        from mochastore import catalog as C
        from mochastore.backends import flatpak as FP
        from mochastore.backends import rpm as RP
        off = C.recommended(a)
        try:
            self._accoda(chiave, a.name, (FP if off.source == "flathub" else RP).install_cmd(off))
        except (AttributeError, ValueError):
            self._segna(chiave, "errore")

    def _segna(self, chiave, stato):
        self._lavori[chiave] = stato
        self._di(self.lavori, dict(self._lavori))

    def _accoda(self, chiave, nome, cmd):
        chiave = chiave.lower()                          # come le chiavi del catalogo
        if self._lavori.get(chiave) in ("attesa", "installo", "fatto"):
            return
        self._segna(chiave, "attesa")
        with self._chiave:
            self._coda.put((chiave, nome, cmd))
            if not self._operaio:
                # non «daemon»: se la guida si chiude, le installazioni in corso finiscono comunque
                self._operaio = threading.Thread(target=self._lavora)
                self._operaio.start()

    def _lavora(self):
        fatti, falliti = [], []
        while True:
            with self._chiave:
                try:
                    chiave, nome, cmd = self._coda.get_nowait()
                except queue.Empty:
                    self._operaio = None
                    break
            self._segna(chiave, "installo")
            try:
                ok = subprocess.run(cmd, capture_output=True, text=True).returncode == 0
            except OSError:
                ok = False
            (fatti if ok else falliti).append(nome)
            self._segna(chiave, "fatto" if ok else "errore")
        if falliti:
            core.notify(trad("Non installati"), ", ".join(falliti) + (trad(". Riprova da Driver.") if falliti == [trad("Formati video")] else trad(". Riprova da Mocha Store.")), "dialog-warning")
        elif fatti:
            core.notify(trad("Programmi installati"), ", ".join(fatti), "system-software-install")

    # ---- ricerca nel catalogo di Mocha Store ----
    @Slot()
    def leggiCatalogo(self):
        if self._carico or self._app:
            return
        self._carico = True

        def leggi():
            if STORE not in sys.path:
                sys.path.insert(0, STORE)
            from mochastore import catalog as C
            r = subprocess.run([sys.executable, "-c", LEGGI_CATALOGO, STORE], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            app = pickle.loads(r.stdout) if r.returncode == 0 else {}
            return app, C.flathub_count(app)

        def run():
            self._di(self.catalogo, "carico", 0)
            try:
                app, n = leggi()
                if not n:                                # primo avvio: l'elenco di Flathub non è ancora sul PC
                    self._di(self.catalogo, "scarico", 0)
                    subprocess.run(["flatpak", "update", "--appstream", "--system", "-y", "--noninteractive"], capture_output=True)
                    app, n = leggi()
            except Exception:
                app = {}
            self._carico = False
            self._app = app or None
            self._di(self.catalogo, "pronto" if app else "errore", len(app))
            if app and self._cerca:
                self.cerca(self._cerca)
        self._dietro(run)

    @Slot(str)
    def cerca(self, testo):
        self._cerca = testo.strip()
        if not self._app or not self._cerca:
            self._di(self.trovati, testo, [])
            return

        def run(app=self._app):
            from mochastore import catalog as C
            from mochastore import theme
            out = []
            for a in C.search(app, testo.strip(), 40):
                off = C.recommended(a)
                if off and a.kind != "console-application":
                    out.append({"id": a.key, "nome": a.name, "cosa": a.summary, "presente": a.installed,
                                "icona": (a.icon or "application-x-executable").replace("file://", ""),
                                "da": theme.SOURCE_NAMES.get(off.source, off.source)})
            self._di(self.trovati, testo, out[:24])
        self._dietro(run)

    @Slot(str)
    def open(self, what):
        cmd = OPEN.get(what)
        if cmd:
            subprocess.Popen(["setsid", "-f"] + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot()
    def seen(self):
        os.makedirs(core.CONF, exist_ok=True)
        open(SEEN, "w").close()

    @Slot(result=str)
    def name(self):
        import pwd
        full = pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
        return (full or os.environ.get("USER", "")).split(" ")[0]


def main(cmd, args):
    if args and args[0] == "primo":
        if os.path.exists(SEEN):
            return 0
        core.aspetta_desktop()
        fine = time.monotonic() + 12                       # al primissimo accesso l'accento arriva un attimo dopo: senza, si apre lilla
        while not os.path.exists(os.path.join(core.ACCENT_DIR, "current")) and time.monotonic() < fine:
            time.sleep(0.3)
    start = int(args[0]) - 1 if args and args[0].isdigit() else 0      # "mt.py benvenuto 3": dalla terza pagina
    return core.run("Welcome", Api(start))
