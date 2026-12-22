#!/usr/bin/env python3
"""Mocha OS — automatismi (servizio utente mochaglass-auto).

1. Modalita' Gioco automatica: quando parte un gioco da Steam (processo "reaper SteamLaunch
   AppId=...") accende la modalita' Gioco di mochaglass-modes; quando il gioco si chiude la spegne,
   ma solo se l'aveva accesa lui e nessuno l'ha cambiata nel frattempo.
2. Risparmio a schermo bloccato: con lo schermo bloccato/salvaschermo passa al profilo
   "power-saver" e allo sblocco rimette il profilo di prima (se nessuna modalita' e' accesa).
3. Tempo d'uso: lo script KWin "mochaglass-screentime" chiama Active(app) quando cambia la
   finestra attiva; qui si sommano i secondi per app (solo a schermo sbloccato) in
   ~/.local/state/mochaglass-screentime/AAAA-MM-GG.json, letto dal widget "Tempo d'uso".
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
  <method name="Windows"><arg type="s" name="json" direction="in"/></method>
</interface></node>"""


# ------------------------------------------------------------------ logica (testata)
def steam_game_running(cmdlines):
    """True se tra le righe di comando c'e' un gioco avviato da Steam."""
    for c in cmdlines:
        if "SteamLaunch" in c and "AppId=" in c:
            return True
    return False


def game_decision(playing, mode, owned):
    """Cosa fare con la modalita' Gioco: 'on', 'off' o None.
    playing: c'e' un gioco; mode: modalita' accesa ora ('' se nessuna); owned: l'abbiamo accesa noi."""
    if playing and mode == "":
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
def cmdlines():
    out = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as fh:
                out.append(fh.read().replace(b"\0", b" ").decode(errors="ignore"))
        except OSError:
            pass
    return out


def mode_status():
    r = subprocess.run([sys.executable, MODES, "status"], capture_output=True, text=True, timeout=15)
    for line in r.stdout.splitlines():
        if line.startswith("mode="):
            return line[5:].strip()
    return ""


def notify(title, body, icon):
    subprocess.Popen(["notify-send", "-a", "Mocha OS", "-i", icon, title, body])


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
        self.infos = {}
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
            if locked and mode_status() == "":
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
        try:
            playing = not os.path.exists(GIOCO_SPENTO) and steam_game_running(cmdlines())
            if not playing and not self.owned:
                return True
            mode = mode_status()
            d = game_decision(playing, mode, self.owned)
            if d == "on":
                subprocess.run([sys.executable, MODES, "gioco"], timeout=30)
                self.owned = True
                notify("Modalità Gioco", "Accesa da sola: niente notifiche, prestazioni al massimo.", "input-gaming")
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

    def call(conn, sender, path, iface, method, params, inv):
        if method == "Active":
            auto.active(params.unpack()[0])
        elif method == "Windows":       # elenco delle finestre aperte (da uno script KWin temporaneo, per le sessioni)
            p = os.path.join(HOME, ".local/state/mochaglass-auto/finestre.json")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + ".tmp", "w") as fh:
                fh.write(params.unpack()[0])
            os.replace(p + ".tmp", p)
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
