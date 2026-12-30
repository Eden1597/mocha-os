#!/usr/bin/env python3
"""Mocha OS — automatismi (servizio utente mochaglass-auto).

1. Modalita' Gioco automatica: quando parte un gioco (Steam, Heroic, Lutris, umu, o un gioco del menu)
   accende la modalita' Gioco di mochaglass-modes e mostra sopra il gioco che cosa e' cambiato
   (mt.py preparo); quando il gioco si chiude la spegne, ma solo se l'aveva accesa lui e nessuno
   l'ha cambiata nel frattempo.
2. Risparmio a schermo bloccato, solo a batteria (a corrente decide chi usa il PC): passa al profilo
   "power-saver" e allo sblocco rimette il profilo di prima (se nessuna modalita' e' accesa).
3. Tempo d'uso: lo script KWin "mochaglass-screentime" chiama Active(app) quando cambia la
   finestra attiva; qui si sommano i secondi per app (solo a schermo sbloccato) in
   ~/.local/state/mochaglass-screentime/AAAA-MM-GG.json, letto dal widget "Tempo d'uso".
4. Posti delle finestre: lo stesso script dice dove stanno (app e posizione, mai i titoli). Restano in
   ~/.local/state/mochaglass-auto/posti/AAAA-MM-GG.json, per "Dove eravamo > Riapri questo momento".
5. Profili per app (mochaglass-modes/profili.py): una modalita' che si accende con OBS, videochiamate, film.
   Prima era un servizio a parte, che ogni 5 secondi rileggeva gli stessi programmi di questo.
6. Barra in alto: icone e scritte scure quando dietro e' chiaro (barra.py).
"""
import json
import os
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
MODES = os.path.join(HOME, ".local/share/mochaglass-modes/modes.py")
GIOCO_SPENTO = os.path.join(HOME, ".config/mochaglass/gioco-auto-spento")     # scelta del Benvenuto
STATE_DIR = os.path.join(HOME, ".local/state/mochaglass-screentime")
TICK = 5            # secondi tra due controlli
LONTANO = 3 * 60     # mouse e tastiera fermi da tanto: il tempo d'uso si ferma
SAVE_EVERY = 60     # secondi tra due salvataggi del tempo d'uso

IFACE = """<node><interface name="org.cristiano.MochaAuto">
  <method name="Active"><arg type="s" name="app" direction="in"/></method>
  <method name="InPrimoPiano"><arg type="s" name="app" direction="out"/></method>
  <method name="Windows"><arg type="s" name="json" direction="in"/></method>
  <method name="Places"><arg type="s" name="json" direction="in"/></method>
  <method name="Covered"><arg type="s" name="json" direction="in"/></method>
  <method name="Full"><arg type="s" name="json" direction="in"/></method>
  <method name="Bars"><arg type="s" name="json" direction="in"/></method>
</interface></node>"""


# ------------------------------------------------------------------ logica (testata)
def steam_game_running(cmdlines):
    """True se tra le righe di comando c'e' un gioco avviato da Steam."""
    for c in cmdlines:
        if "SteamLaunch" in c and "AppId=" in c:
            return True
    return False


def altro_gioco(cmdlines):
    """Un gioco avviato da Heroic, Lutris o umu (Proton senza Steam)."""
    for c in cmdlines:
        prog = [os.path.basename(x) for x in c.split()[:3]]
        if "umu-run" in prog or "lutris-wrapper" in prog or any(x.startswith("lutris-wrapper:") for x in c.split()[:1]):
            return True
    return False


LANCIATORI = ("steam", "lutris", "heroic", "bottles", "umu", "protonplus", "protonup", "gamemode", "gamescope", "mangohud", "goverlay")
AIUTI = {"env", "gamemoderun", "mangohud", "gamescope"}
TRANQUILLI = {"CardGame", "BoardGame", "LogicGame", "KidsGame", "PackageFormat", "Settings", "PackageManager", "Emulator"}


def e_un_gioco(testo):
    """Il .desktop e' di un gioco vero? No per i negozi (Steam, Lutris...) e per carte, scacchi e rompicapi."""
    voce = testo.split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0]
    campi = dict(r.split("=", 1) for r in voce.splitlines() if "=" in r and not r.startswith("#"))
    cat = set(campi.get("Categories", "").split(";"))
    if "Game" not in cat or cat & TRANQUILLI:
        return False
    # «gamemoderun gioco» o «mangohud gioco» sono giochi: conta il programma che viene dopo
    prog = [x for x in campi.get("Exec", "").lower().split() if os.path.basename(x) not in AIUTI and not x.startswith("%")]
    return not any(x in " ".join(prog + [campi.get("Name", "").lower()]) for x in LANCIATORI)


def app_del_cgroup(nome):
    """app-org.kde.foo@123.service, app-flatpak-org.x.Y-123.scope, app-gnome-foo-123.scope -> id dell'app."""
    import re
    n = re.sub(r"\\x([0-9a-f]{2})", lambda m: chr(int(m.group(1), 16)), nome)
    if "@autostart" in n:
        return ""
    m = re.match(r"^app-(?:flatpak-|gnome-)?(.+?)(?:@[^@]*\.service|-\d+\.scope)$", n)
    return m.group(1) if m else ""


def game_decision(playing, mode, owned, spenta=False):
    """Cosa fare con la modalita' Gioco: 'on', 'off' o None.
    playing: c'e' un gioco; mode: modalita' accesa ora ('' se nessuna); owned: l'abbiamo accesa noi."""
    if playing and mode == "" and not owned and not spenta:      # spenta a mano durante il gioco: non si riaccende
        return "on"
    if not playing and owned and mode == "gioco":
        return "off"
    return None


def add_time(day, app, secs, info=None):
    """Somma secondi all'app nel giorno (dict app -> {name, icon, secs})."""
    if not app or secs <= 0:
        return day
    e = day.setdefault(app, {"name": app, "icon": "application-x-executable", "secs": 0})
    if info:
        e["name"], e["icon"] = info
    e["secs"] = int(e["secs"] + secs)
    return day


def in_riproduzione():
    """C'e' un lettore (video o musica) in riproduzione?"""
    try:
        nomi = subprocess.run(["busctl", "--user", "list", "--no-legend", "--acquired"], capture_output=True, text=True, timeout=5).stdout
        for riga in nomi.splitlines():
            n = riga.split(None, 1)[0] if riga.strip() else ""
            if n.startswith("org.mpris.MediaPlayer2."):
                r = subprocess.run(["busctl", "--user", "get-property", n, "/org/mpris/MediaPlayer2",
                                    "org.mpris.MediaPlayer2.Player", "PlaybackStatus"], capture_output=True, text=True, timeout=5)
                if "Playing" in r.stdout:
                    return True
    except (OSError, subprocess.SubprocessError):
        pass
    return False


def add_segment(timeline, app, start, end, gap=90):
    """Sequenza della giornata: [[app, inizio, fine], ...] (secondi epoch). Unisce i pezzi vicini della stessa app."""
    if not app or end <= start:
        return timeline
    if timeline and timeline[-1][0] == app and start - timeline[-1][2] <= gap:
        timeline[-1][2] = int(end)
    else:
        timeline.append([app, int(start), int(end)])
    return timeline


def app_info(app):
    """Nome e icona leggibili dall'id .desktop (o dalla classe della finestra)."""
    try:
        import gi
        try:
            gi.require_version("GioUnix", "2.0"); from gi.repository import GioUnix as DA
        except (ValueError, ImportError):
            from gi.repository import Gio as DA
        for cand in (app, app.lower(), "org.kde." + app.lower()):
            ai = DA.DesktopAppInfo.new(cand + ".desktop")
            if ai:
                icon = ai.get_icon()
                return ai.get_name(), (icon.to_string() if icon else "application-x-executable")
    except Exception:
        pass
    return app.split(".")[-1].replace("-", " ").title(), app


# ------------------------------------------------------------------ sistema
_visti = {}         # pid -> [righe lette, comando]: un programma si rilegge solo appena nato, poi non cambia più
_giri = 0


def cmdlines():
    global _giri
    _giri += 1
    if _giri % 12 == 0:                 # per sicurezza, una volta al minuto si rileggono tutti
        for pid, (_, c) in _visti.items():
            _visti[pid] = (2, c)
    vivi = {pid for pid in os.listdir("/proc") if pid.isdigit()}
    for pid in _visti.keys() - vivi:
        del _visti[pid]
    for pid in vivi:
        volte, _ = _visti.get(pid, (0, ""))
        if volte > 2:                   # un guscio può diventare un altro programma nei primi secondi, non dopo
            continue
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as fh:
                _visti[pid] = (volte + 1, fh.read().replace(b"\0", b" ").decode(errors="ignore"))
        except OSError:
            _visti.pop(pid, None)
    return [c for _, c in _visti.values()]


def mode_status():
    r = subprocess.run([sys.executable, MODES, "status"], capture_output=True, text=True, timeout=15)
    for line in r.stdout.splitlines():
        if line.startswith("mode="):
            return line[5:].strip()
    return ""


APPS = [os.path.join(HOME, ".local/share/applications"), os.path.join(HOME, ".local/share/flatpak/exports/share/applications"),
        "/var/lib/flatpak/exports/share/applications", "/usr/local/share/applications", "/usr/share/applications"]
_giochi = {}         # id dell'app -> e' un gioco


def gioco_del_menu(cartella="/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service/app.slice" % (os.getuid(), os.getuid())):
    """C'e' aperto un gioco lanciato dal menu, dalla dock o dalla ricerca? KDE da' a ogni app il suo gruppo."""
    try:
        nomi = os.listdir(cartella)
    except OSError:
        return False
    for n in nomi:
        a = app_del_cgroup(n) if n.startswith("app-") else ""
        if not a:
            continue
        if a not in _giochi:
            _giochi[a] = False
            for d in APPS:
                try:
                    with open(os.path.join(d, a + ".desktop"), encoding="utf-8", errors="ignore") as fh:
                        _giochi[a] = e_un_gioco(fh.read())
                    break
                except OSError:
                    continue
        if _giochi[a]:
            return True
    return False


def c_e_un_gioco(c=None):
    c = cmdlines() if c is None else c
    return steam_game_running(c) or altro_gioco(c) or gioco_del_menu()


def segna_posti(giorno, adesso, finestre, ogni=60, massimo=600):
    """Aggiunge alla giornata dove stanno le finestre: una riga quando cambia qualcosa, non piu' di una al minuto."""
    if giorno and giorno[-1]["w"] == finestre:
        return giorno
    if giorno and adesso - giorno[-1]["t"] < ogni:
        giorno[-1]["w"] = finestre
        if len(giorno) > 1 and giorno[-2]["w"] == finestre:
            giorno.pop()
    else:
        giorno.append({"t": int(adesso), "w": finestre})
    return giorno[-massimo:]


def a_batteria(base="/sys/class/power_supply"):
    """Il PC sta andando a batteria? Un fisso, o un portatile attaccato alla presa: no. Le batterie di mouse e cuffie non contano."""
    def leggi(d, f):
        try:
            with open(os.path.join(base, d, f)) as fh:
                return fh.read().strip()
        except OSError:
            return ""
    try:
        voci = os.listdir(base)
    except OSError:
        return False
    return any(leggi(d, "type") == "Battery" and leggi(d, "scope") != "Device" and leggi(d, "status") == "Discharging" for d in voci)


class Auto:
    def __init__(self, bus):
        from gi.repository import GLib
        self.GLib = GLib
        self.bus = bus
        self.owned = False                  # modalita' Gioco accesa da noi
        self.locked = False
        # profilo da ripristinare allo sblocco: salvato su file, cosi' sopravvive a riavvii fatti a schermo bloccato
        self.profile_file = os.path.join(HOME, ".local/state/mochaglass-auto/profilo-prima-del-blocco")
        try:
            self.saved_profile = open(self.profile_file).read().strip() or None
        except OSError:
            self.saved_profile = None
        self.app, self.since = "", time.monotonic()
        self.day_key, self.day = None, {}
        self.timeline = []
        self.dirty_at = time.monotonic()
        self.posti_di, self.posti_oggi = "", []
        self.spenta = False                 # modalita' Gioco spenta a mano mentre si gioca
        self.infos = {}
        self.profili = None
        try:
            import importlib.util               # non con sys.path: li' c'e' un altro «runner»
            s = importlib.util.spec_from_file_location("profili", os.path.join(os.path.dirname(MODES), "profili.py"))
            self.profili = importlib.util.module_from_spec(s)
            s.loader.exec_module(self.profili)
        except Exception as e:
            self.profili = None
            print("profili:", e, flush=True)
        self.load_day()
        # avvio a schermo sbloccato con un profilo rimasto da un blocco precedente: lo rimette
        if self.saved_profile:
            try:
                if self.profile() == "power-saver" and mode_status() == "":
                    self.profile(self.saved_profile)
            except (OSError, subprocess.SubprocessError):
                pass
            self.saved_profile = None
            if os.path.exists(self.profile_file):
                os.remove(self.profile_file)
        bus.signal_subscribe("org.freedesktop.ScreenSaver", "org.freedesktop.ScreenSaver", "ActiveChanged",
                             "/ScreenSaver", None, 0, self.on_lock)
        GLib.timeout_add_seconds(TICK, self.tick)
        self.extras = None
        try:
            from extras import Extras
            self.extras = Extras(self)
        except Exception as e:
            print("mochaglass-auto: extra non disponibili:", e, file=sys.stderr, flush=True)

    # --- tempo d'uso
    def today(self):
        return time.strftime("%Y-%m-%d")

    def load_day(self):
        self.day_key = self.today()
        try:
            with open(os.path.join(STATE_DIR, self.day_key + ".json")) as fh:
                data = json.load(fh)
            self.day = data.get("apps", {})
            self.timeline = data.get("timeline", [])
        except (OSError, ValueError):
            self.day, self.timeline = {}, []

    def save_day(self):
        os.makedirs(STATE_DIR, exist_ok=True)
        p = os.path.join(STATE_DIR, self.day_key + ".json")
        with open(p + ".tmp", "w") as fh:
            json.dump({"date": self.day_key, "apps": self.day, "timeline": self.timeline}, fh)
        os.replace(p + ".tmp", p)
        # tiene solo le ultime 4 settimane
        for f in sorted(os.listdir(STATE_DIR))[:-28]:
            os.remove(os.path.join(STATE_DIR, f))

    def lontano(self):
        """Non sei al PC: mouse e tastiera fermi da un po', e niente che si usi stando fermi (video, musica, gioco col controller)."""
        x = self.extras
        if not x or not x.away_since or time.monotonic() - x.away_since < LONTANO:
            return False
        if self.owned or "mochaglass-tv" in self.app or self.app.startswith("steam"):
            return False
        now = time.monotonic()
        if now - getattr(self, "suona_at", -99) > 20:          # se qualcosa suona basta chiederlo ogni tanto
            self.suona_at, self.suona = now, in_riproduzione()
        return not self.suona

    def account(self):
        now = time.monotonic()
        if self.app and not self.locked and not self.lontano():
            if self.app not in self.infos:
                self.infos[self.app] = app_info(self.app)
            secs = min(now - self.since, TICK * 3)
            add_time(self.day, self.app, secs, self.infos[self.app])
            wall = time.time()
            add_segment(self.timeline, self.app, wall - secs, wall)
        self.since = now

    def active(self, app):
        self.account()
        self.app = app

    # --- posti delle finestre
    def posti(self, testo):
        try:
            w = json.loads(testo)
        except ValueError:
            return
        if not w or self.locked:                     # tutto chiuso: non c'e' niente da rimettere a posto
            return
        d = os.path.join(HOME, ".local/state/mochaglass-auto/posti")
        p = os.path.join(d, self.today() + ".json")
        if self.posti_di != p:
            try:
                with open(p) as fh:
                    self.posti_oggi = json.load(fh)
            except (OSError, ValueError):
                self.posti_oggi = []
            self.posti_di = p
        if self.posti_oggi and self.posti_oggi[-1]["w"] == w:
            return
        self.posti_oggi = segna_posti(self.posti_oggi, time.time(), w)
        os.makedirs(d, exist_ok=True)
        with open(p + ".tmp", "w") as fh:
            json.dump(self.posti_oggi, fh, separators=(",", ":"))
        os.replace(p + ".tmp", p)
        for f in sorted(x for x in os.listdir(d) if x.endswith(".json"))[:-28]:
            os.remove(os.path.join(d, f))

    # --- schermo bloccato: risparmio energetico
    def profile(self, value=None):
        args = ["busctl", "get-property", "net.hadess.PowerProfiles", "/net/hadess/PowerProfiles",
                "net.hadess.PowerProfiles", "ActiveProfile"]
        if value is None:
            r = subprocess.run(args, capture_output=True, text=True, timeout=10)
            return r.stdout.split('"')[1] if '"' in r.stdout else None
        subprocess.run(["busctl", "set-property"] + args[2:] + ["s", value], capture_output=True, timeout=10)

    def on_lock(self, conn, sender, path, iface, signal, params):
        locked = bool(params.unpack()[0])
        self.account()
        self.locked = locked
        try:
            if locked and a_batteria() and mode_status() == "":
                cur = self.profile()
                if cur and cur != "power-saver":
                    self.saved_profile = cur
                    os.makedirs(os.path.dirname(self.profile_file), exist_ok=True)
                    with open(self.profile_file, "w") as fh:
                        fh.write(cur)
                    self.profile("power-saver")
            if not locked and self.extras:
                self.extras.unlocked()
            if not locked and self.saved_profile:
                if self.profile() == "power-saver" and mode_status() == "":
                    self.profile(self.saved_profile)
                self.saved_profile = None
                if os.path.exists(self.profile_file):
                    os.remove(self.profile_file)
        except (OSError, subprocess.SubprocessError):
            pass

    # --- ciclo
    def tick(self):
        self.account()
        if self.extras:
            self.extras.tick()
        if self.today() != self.day_key:
            self.save_day()
            self.load_day()
        if time.monotonic() - self.dirty_at >= SAVE_EVERY:
            self.save_day()
            self.dirty_at = time.monotonic()
        aperti = cmdlines()
        try:
            if self.profili:
                self.profili.step(aperti)
        except Exception as e:              # un guasto qui non deve fermare il resto
            print("profili:", e, flush=True)
        try:
            playing = not os.path.exists(GIOCO_SPENTO) and c_e_un_gioco(aperti)
            if not playing:
                self.spenta = False
                if not self.owned:
                    return True
            mode = mode_status()
            if playing and self.owned and mode != "gioco":
                self.owned, self.spenta = False, True
            d = game_decision(playing, mode, self.owned, self.spenta)
            if d == "on":
                # sopra il gioco, per qualche secondo: «Modalità Gioco» e che cosa e' cambiato
                subprocess.Popen([sys.executable, os.path.join(HOME, ".local/share/mochaglass-tools/mt.py"), "preparo"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                subprocess.run([sys.executable, MODES, "gioco", "zitto"], timeout=30)
                self.owned = True
            elif d == "off":
                subprocess.run([sys.executable, MODES, "off"], timeout=30)
                self.owned = False
            elif mode != "gioco":
                self.owned = False
        except (OSError, subprocess.SubprocessError):
            pass
        return True


def main():
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    auto = Auto(bus)
    node = Gio.DBusNodeInfo.new_for_xml(IFACE)
    import barra
    colori = barra.Barra()
    # sfondo nuovo, giorno e notte, tema: accent.sh lo scrive a passaggio finito. Vetro della barra: lo scrive Studio
    spie = [Gio.File.new_for_path(p).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None) for p in (os.path.join(barra.ACC, ".sfondi"), barra.CONF)]
    for s in spie:
        s.connect("changed", lambda *a: colori.guarda())

    def call(conn, sender, path, iface, method, params, inv):
        if method == "Active":
            auto.active(params.unpack()[0])
        elif method == "InPrimoPiano":  # la chiede «Detta ovunque»: nei terminali si incolla con un altro tasto
            inv.return_value(GLib.Variant("(s)", (auto.app or "",)))
            return
        elif method == "Windows":       # elenco delle finestre aperte (da uno script KWin temporaneo, per le sessioni)
            p = os.path.join(HOME, ".local/state/mochaglass-auto/finestre.json")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + ".tmp", "w") as fh:
                fh.write(params.unpack()[0])
            os.replace(p + ".tmp", p)
        elif method == "Places":
            auto.posti(params.unpack()[0])
        elif method == "Covered":       # schermi con una finestra sotto l'isola: la legge island.py
            p = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mochaglass-isola-coperta")
            with open(p + ".tmp", "w") as fh:
                fh.write(params.unpack()[0])
            os.replace(p + ".tmp", p)
        elif method == "Full":          # schermi dove una finestra occupa il posto dell'isola: island.py guarda la cartella
            d = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mochaglass-isola")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "sopra.tmp"), "w") as fh:
                fh.write(params.unpack()[0])
            os.replace(os.path.join(d, "sopra.tmp"), os.path.join(d, "sopra"))
        elif method == "Bars":          # dove stanno le barre in alto e che cosa hanno sotto
            colori.barre_nuove(params.unpack()[0])
        inv.return_value(None)

    bus.register_object("/org/cristiano/MochaAuto", node.interfaces[0], call, None, None)
    Gio.bus_own_name_on_connection(bus, "org.cristiano.MochaAuto", Gio.BusNameOwnerFlags.NONE, None, None)
    # ricarica lo script KWin: appena ripartito ci dice subito l'app in primo piano
    def resync():
        for m, a in (("org.kde.kwin.Scripting.unloadScript", "mochaglass-screentime"), ("org.kde.KWin.reconfigure", None)):
            path = "/Scripting" if "Scripting" in m else "/KWin"
            subprocess.run(["gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", path,
                            "--method", m] + ([a] if a else []), capture_output=True, timeout=10)
        return False
    GLib.timeout_add_seconds(2, resync)
    loop = GLib.MainLoop()
    try:
        loop.run()
    finally:
        auto.account()
        auto.save_day()


if __name__ == "__main__":
    main()
