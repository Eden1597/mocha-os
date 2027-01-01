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
from tools.voci import CATEGORIES, TOOLS, available, search
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import misura, trad  # noqa: E402

MODES_DIR = os.path.join(core.HOME, ".local/share/mochaglass-modes")
AI_DIR = os.path.join(core.HOME, ".local/share/mochaglass-ai")


def sh(*cmd, timeout=4):
    try:
        # in inglese: le etichette (Description:, Volume:) non cambiano con la lingua del sistema
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C")).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _rfkill_bt():
    """Bluetooth presente ma spento col tasto del portatile: hci sparisce, rfkill resta."""
    for x in _nomi("/sys/class/rfkill"):
        try:
            if open("/sys/class/rfkill/%s/type" % x).read().strip() == "bluetooth":
                return True
        except OSError:
            pass
    return False


def _nomi(cartella):
    try:
        return os.listdir(cartella)
    except OSError:
        return []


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
            return misura(("%.0f %s" if unit in ("B", "KB", "MB") else "%.1f %s") % (n, unit))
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
    return {"name": "Mocha OS " + core.versione(), "base": trad("Basato su Fedora Linux ") + ver, "host": platform.node(),
            "cpu": re.sub(r"\s+w/.*$", "", cpu), "gpu": gpu, "ram": human_bytes(mem),
            "disk": trad("%s liberi su %s") % (human_bytes(st.free), human_bytes(st.total)),
            "kernel": platform.release().split("-")[0], "plasma": sh("plasmashell", "--version").replace("plasmashell ", ""),
            "uptime": ("%d h %02d min" % (h, m)) if h else trad("%d min") % m}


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
    categoriesChanged = Signal()                # la lingua è cambiata
    _bg = Signal(str, object)

    def __init__(self, start=""):
        super().__init__()
        sys.path.insert(0, MODES_DIR)
        self._cats, self._cercato = self._categorie(), ""
        self._state = {}
        self._results = []
        # pagina sconosciuta: si apre la home, non una finestra vuota
        self.start = start if start.split(":")[0] in {c["id"] for c in CATEGORIES} else ""
        self._bg.connect(self._merge)
        self.refresh()

    # ---- dati per il QML ----
    @staticmethod
    def _categorie():
        return [dict(c, items=available(c["items"])) for c in CATEGORIES]

    def lingua_cambiata(self):
        """Nomi, pagina aperta e stato del PC nella lingua nuova, con la finestra dov'è."""
        self._cats = self._categorie()
        self.categoriesChanged.emit()
        if self._cercato:
            self.find(self._cercato)
        self.riscrivi()
        self.refresh()

    @Property(str, notify=categoriesChanged)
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
        self._cercato = q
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
            s["aiNome"] = ai.nome(s["ai"])
            s["aiProviders"] = ([{"id": "code", "name": trad("Claude · abbonamento")}, {"id": "api", "name": trad("Claude · chiave API")}]
                                + [{"id": k, "name": v["name"]} for k, v in ai.PROVIDERS.items()])
        except Exception:
            s["ai"] = {"sdk": False, "key": False}
        try:
            import voce
            s["voice"] = voce.status()
        except Exception:
            s["voice"] = {"pronta": False, "motivo": ""}
        s["wific"] = any(os.path.exists("/sys/class/net/%s/phy80211" % x) for x in _nomi("/sys/class/net"))
        s["wifi"] = s["wific"] and sh("nmcli", "radio", "wifi") == "enabled"
        act = [l.split(":") for l in sh("nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active").splitlines()]
        net = [a for a in act if len(a) >= 2 and a[1] in ("802-11-wireless", "802-3-ethernet")]
        s["net"] = (net[0][0] + (trad(" (cavo)") if net[0][1] == "802-3-ethernet" else "")) if net else trad("Non connesso")
        s["btc"] = any(x.startswith("hci") for x in _nomi("/sys/class/bluetooth")) or _rfkill_bt()      # senza Bluetooth nel PC bluetoothctl non risponde mai
        s["bt"] = any(x.startswith("hci") for x in _nomi("/sys/class/bluetooth")) and "Powered: yes" in sh("bluetoothctl", "show")
        s["btDevices"] = len([l for l in sh("bluetoothctl", "devices", "Connected").splitlines() if l.startswith("Device")]) if s["bt"] else 0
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
        from tools.polkit import avatar
        s["face"] = avatar(os.environ.get("USER", ""))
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
            msg = trad("Annullato") if r.returncode in (126, 127) else (r.stderr.strip() or trad("Non riuscito"))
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
        script = (trad("echo 'Mocha OS: attivo la regolazione della memoria grafica (una volta sola).'; "
                  "sudo bash %s && echo && echo 'Fatto: torna nelle Impostazioni.'; echo; read -p 'Invio per chiudere…'")
                  % os.path.join(core.HOME, ".local/share/mochaglass-fixes/grafica-setup.sh"))
        subprocess.Popen(["mocha-terminale", "bash", "-c", script], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot()
    def riavvia(self):
        subprocess.Popen(["qdbus-qt6", "org.kde.LogoutPrompt", "/LogoutPrompt", "promptReboot"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _app_name(self, desktop):
        from tools.pagine.app import leggi_desktop
        for d in (os.path.join(core.HOME, ".local/share/applications"), "/usr/share/applications",
                  "/var/lib/flatpak/exports/share/applications"):
            e = leggi_desktop(os.path.join(d, desktop))
            if e:
                return e["nome"]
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
            core.save_json(path, conf)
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
        self._state.update(aiModels=[], aiCerca=b in ai.PROVIDERS)
        self.stateChanged.emit()

        base = ai.provider_base(b) if b in ai.PROVIDERS else ""

        def cerca():
            trovati = ai.list_models(b)[:14]
            return {"aiModels": trovati, "aiCerca": False} if ai.backend() == b and ai.provider_base(b) == base else {}      # nel frattempo è cambiato qualcosa
        if b in ai.PROVIDERS:
            self._later(cerca)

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
        script = (trad("echo 'Dettatura vocale di Mocha OS: motore whisper.cpp (Fedora) + modello «small» (~466 MB, una volta sola).'; "
                  "rpm -q whisper-cpp >/dev/null || sudo dnf install -y whisper-cpp; "
                  "python3 %s scarica small && echo && echo 'Pronta: premi il microfono in Mocha AI o in Hover (Ctrl+D).'; "
                  "echo; read -p 'Invio per chiudere…'")) % os.path.join(AI_DIR, "voce.py")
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
