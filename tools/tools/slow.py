"""«Perché è lento?»: chi sta usando processore, memoria, disco e scheda video, detto in parole semplici,
con i pulsanti Pausa (ferma il programma senza chiuderlo), Riprendi e Chiudi. Si aggiorna ogni 2 secondi.
"""
import os
import signal
import time

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

CLK = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")
NCPU = os.cpu_count() or 1
ME = os.getuid()
NAMES = {  # nomi tecnici -> nomi che si capiscono
    "firefox": "Firefox", "firefox-bin": "Firefox", "Isolated Web Co": trad("Firefox (una scheda)"), "Web Content": trad("Firefox (una scheda)"),
    "chrome": "Chrome", "chromium": "Chromium", "steam": "Steam", "steamwebhelper": trad("Steam (finestra)"),
    "plasmashell": trad("Scrivania e widget"), "plasma-keyboard": trad("Tastiera su schermo"), "kwin_wayland": trad("Gestore delle finestre"), "Xwayland": trad("App per X11"),
    "baloo_file": trad("Indicizzazione dei file"), "baloo_file_extractor": trad("Indicizzazione dei file"),
    "packagekitd": trad("Aggiornamenti"), "dnf": trad("Aggiornamenti"), "dnf5": trad("Aggiornamenti"), "flatpak": "Flatpak",
    "pipewire": trad("Audio"), "wireplumber": trad("Audio"), "pipewire-pulse": trad("Audio"), "kswapd0": trad("Memoria piena: sposto dati sul disco"),
    "btrfs-transaction": trad("File system"), "systemd-journald": trad("Registro di sistema"), "tracker-miner-fs-3": trad("Indicizzazione dei file"),
    "akonadi_indexing_agent": trad("Indicizzazione posta e calendario"), "dolphin": "Dolphin", "konsole": "Konsole", "ghostty": trad("Terminale (Ghostty)"),
    "code": "Visual Studio Code", "electron": trad("App Electron"), "claude": "Claude", "spotify": "Spotify", "telegram-desktop": "Telegram",
    "python3": "Python", "gamescope": "Gamescope", "wine64-preloader": trad("Gioco Windows"), "wineserver": trad("Gioco Windows"),
    "kscreenlocker_g": trad("Schermata di blocco"), "blueferry-qt": trad("Messaggi dell'iPhone"), "blueferry": trad("Messaggi dell'iPhone"),
    "claude-desktop": "Claude", "karere": "Karere (WhatsApp)",
}
POSTA = trad("Posta e calendario")      # Akonadi: una ventina di programmi, ognuno piccolo
SYSTEM = {"kwin_wayland", "plasmashell", "Xwayland", "systemd", "pipewire", "wireplumber", "pipewire-pulse", "dbus-broker",
          "kded6", "ksmserver", "kactivitymanage", "mt.py",
          # i nomi dei processi si fermano a 15 lettere. Fermare questi chiuderebbe fuori o toglierebbe password e vassoio
          "kscreenlocker_g", "kscreenlocker_w", "mochaos-polkit-", "ksecretd", "kwalletd6", "xdg-desktop-por", "org_kde_powerde",
          "kwin_wayland_wr", "startplasma-way", "ksystemstats", "dbus-broker-lau", "plasma_session", "plasma-keyboard"}


# ------------------------------------------------------------------ logica (testata)
def nice_name(comm, cmdline):
    args = [a for a in cmdline.split("\0") if a] if cmdline else []
    if comm.startswith("python") and len(args) > 1:
        script = next((a for a in args[1:] if not a.startswith("-")), args[1])
        return "Mocha OS" if "mochaglass" in script else "Python: " + os.path.basename(script)
    if comm in NAMES:
        return NAMES[comm]
    if comm.startswith("akonadi") or (comm in ("mysqld", "mariadbd") and "akonadi" in cmdline):
        return POSTA
    if args and args[0].endswith(".exe"):
        return os.path.basename(args[0])[:-4]
    return comm[:1].upper() + comm[1:]


def verdict(cpu_pct, mem_used_pct, swap_used_mb, io_mb_s, gpu_pct):
    """La risposta in una frase: cosa rallenta adesso."""
    if mem_used_pct >= 90 or (mem_used_pct >= 80 and swap_used_mb > 1500):
        return "mem", trad("La memoria è quasi piena: chiudi qualcosa che non usi")
    if cpu_pct >= 85:
        return "cpu", trad("Il processore è al massimo")
    if io_mb_s >= 120:
        return "disk", trad("Il disco sta lavorando molto")
    if gpu_pct is not None and gpu_pct >= 90:
        return "gpu", trad("La scheda video è al massimo")
    if cpu_pct >= 55:
        return "cpu", trad("Il processore è abbastanza impegnato")
    return "ok", trad("Il computer è tranquillo")


def group(rows):
    """Somma i processi dello stesso programma (le 20 schede di Firefox diventano «Firefox»)."""
    out = {}
    for r in rows:
        g = out.setdefault(r["name"], {"name": r["name"], "cpu": 0.0, "mem": 0, "io": 0.0, "pids": [], "system": r["system"],
                                       "stopped": True, "icon": r["icon"]})
        g["cpu"] += r["cpu"]
        g["mem"] += r["mem"]
        g["io"] += r["io"]
        g["pids"].append(r["pid"])
        g["stopped"] = g["stopped"] and r["stopped"]
        g["system"] = g["system"] or r["system"]
    return list(out.values())


# ------------------------------------------------------------------ lettura
def read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read().decode(errors="replace")
    except OSError:
        return ""


def meminfo():
    m = {}
    for line in read("/proc/meminfo").splitlines():
        k, _, v = line.partition(":")
        m[k] = int(v.split()[0]) * 1024 if v.split() else 0
    return m


def cpu_total():
    f = read("/proc/stat").split("\n", 1)[0].split()[1:]
    vals = [int(x) for x in f]
    return sum(vals), vals[3] + vals[4]


def gpu_busy():
    """Uso della grafica (AMD, NVIDIA); None se il driver non lo dice (es. Intel)."""
    import hw
    return hw.uso_grafica()


def disk_bytes():
    total = 0
    for line in read("/proc/diskstats").splitlines():
        p = line.split()
        if len(p) > 9 and (p[2].startswith("nvme") and "p" not in p[2][4:] or p[2] in ("sda", "sdb", "vda")):
            total += (int(p[5]) + int(p[9])) * 512
    return total


class Sampler:
    def __init__(self):
        self.prev, self.prev_t, self.prev_cpu, self.prev_disk = {}, time.time(), cpu_total(), disk_bytes()

    def sample(self):
        now = time.time()
        dt = max(0.2, now - self.prev_t)
        cur, rows = {}, []
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            stat = read("/proc/%s/stat" % pid)
            if not stat:
                continue
            try:
                comm = stat[stat.index("(") + 1:stat.rindex(")")]
                f = stat[stat.rindex(")") + 2:].split()
                ticks = int(f[11]) + int(f[12])
                rss = int(f[21]) * PAGE
                state = f[0]
                st = os.stat("/proc/" + pid)
            except (ValueError, IndexError, OSError):
                continue
            io = 0
            for line in read("/proc/%s/io" % pid).splitlines():
                if line.startswith(("read_bytes", "write_bytes")):
                    io += int(line.split()[1])
            cur[pid] = (ticks, io)
            p = self.prev.get(pid)
            if not p or rss == 0:
                continue
            cpu = (ticks - p[0]) / CLK / dt * 100 / NCPU
            rate = max(0, io - p[1]) / dt
            mine = st.st_uid == ME
            if cpu < 0.5 and rss < 150e6 and rate < 2e6 and not comm.startswith("akonadi"):
                continue
            cmd = read("/proc/%s/cmdline" % pid)
            name = nice_name(comm, cmd)
            rows.append({"pid": int(pid), "name": name, "cpu": cpu, "mem": rss, "io": rate, "stopped": state == "T",
                         "system": (not mine) or comm in SYSTEM or name == "Mocha OS", "icon": icon_for(comm, cmd)})
        self.prev, self.prev_t = cur, now
        tot, idle = cpu_total()
        dtot, didle = tot - self.prev_cpu[0], idle - self.prev_cpu[1]
        self.prev_cpu = (tot, idle)
        cpu_pct = 100 * (1 - didle / dtot) if dtot > 0 else 0
        d = disk_bytes()
        io_rate = max(0, d - self.prev_disk) / dt / 1e6
        self.prev_disk = d
        m = meminfo()
        used = m.get("MemTotal", 1) - m.get("MemAvailable", 0)
        mem_pct = 100 * used / max(1, m.get("MemTotal", 1))
        swap = (m.get("SwapTotal", 0) - m.get("SwapFree", 0)) / 1e6
        gpu = gpu_busy()
        kind, text = verdict(cpu_pct, mem_pct, swap, io_rate, gpu)
        groups = group(rows)
        key = {"cpu": "cpu", "mem": "mem", "disk": "io"}.get(kind, "cpu")
        groups.sort(key=lambda g: -g[key])
        for g in groups:
            g["cpuText"] = "%d%%" % round(g["cpu"]) if g["cpu"] >= 1 else ""
            g["memText"] = ("%.1f GB" % (g["mem"] / 1e9)).replace(".", ",") if g["mem"] >= 1e9 else "%d MB" % (g["mem"] / 1e6)
            g["ioText"] = "%d MB/s" % (g["io"] / 1e6) if g["io"] >= 1e6 else ""
            g["share"] = min(1.0, g[key] / max(1e-9, sum(x[key] for x in groups)))
        return {"kind": kind, "verdict": text, "cpu": round(cpu_pct), "mem": round(mem_pct), "memText": (trad("%.1f su %.1f GB") % (used / 1e9, m.get("MemTotal", 0) / 1e9)).replace(".", ","),
                "swap": round(swap), "disk": round(io_rate), "gpu": gpu, "apps": groups[:9]}


_ICONS = {}


def icon_for(comm, cmd):
    if comm in _ICONS and not comm.startswith("python"):      # «python3» è Mocha OS o altro, secondo lo script
        return _ICONS[comm]
    guess = {"Isolated Web Co": "firefox", "Web Content": "firefox", "firefox-bin": "firefox", "steamwebhelper": "steam",
             "kwin_wayland": "preferences-system-windows", "plasmashell": "plasma", "plasma-keyboard": "input-keyboard", "baloo_file": "baloo", "baloo_file_extractor": "baloo",
             "kswapd0": "memory", "telegram-desktop": "org.telegram.desktop",
             "karere": "io.github.tobagin.karere", "kscreenlocker_g": "system-lock-screen", "blueferry-qt": "io.weirdware.BlueFerry",
             "blueferry": "io.weirdware.BlueFerry", "Xwayland": "preferences-system-windows",
             "claude": "claude-desktop"}.get(comm) or (
        "org.kde.merkuro.mail" if nice_name(comm, cmd) == POSTA else "mochaglass-tools" if nice_name(comm, cmd) == "Mocha OS" else comm.lower())
    _ICONS[comm] = guess
    return guess


def main(cmd, args):
    import sys
    from PySide6.QtCore import QObject, QTimer, Signal, Slot
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication(sys.argv[:1])          # i timer hanno bisogno dell'app

    sampler = Sampler()

    from tools import rete
    conta = rete.Contatore()

    class Api(QObject):
        update = Signal("QVariantMap")
        rete = Signal("QVariantMap")

        def __init__(self):
            super().__init__()
            self.vista = "rete" if args and args[0] == "rete" else "ora"
            self.t = QTimer(self, interval=2000, timeout=self.tick)
            self.t.start()
            QTimer.singleShot(700, self.tick)

        def smetti(self):                                         # si è passati a un altro strumento
            self.t.stop()

        def tick(self):
            if self.vista == "rete":
                r = conta.leggi()
                if r:
                    self.rete.emit(r)
                else:
                    QTimer.singleShot(700, self.tick)            # la prima lettura serve solo da partenza
            else:
                self.update.emit(sampler.sample())

        @Slot(result=str)
        def scheda(self):
            return self.vista

        @Slot(str)
        def mostra(self, vista):
            self.vista = vista
            conta.prima = None                                    # niente medie sul tempo passato altrove
            self.tick()

        def _send(self, pids, sig):
            for p in pids:
                try:
                    if os.stat("/proc/%d" % int(p)).st_uid == ME:
                        os.kill(int(p), sig)
                except (OSError, ValueError):
                    pass
            QTimer.singleShot(300, self.tick)

        @Slot("QVariantList")
        def pause(self, pids):
            self._send(pids, signal.SIGSTOP)

        @Slot("QVariantList")
        def resume(self, pids):
            self._send(pids, signal.SIGCONT)

        @Slot("QVariantList")
        def close(self, pids):
            self._send(pids, signal.SIGCONT)
            self._send(pids, signal.SIGTERM)

    return core.run("Slow", Api())
