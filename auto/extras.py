"""Automatismi quotidiani di Mocha OS, dentro il servizio mochaglass-auto:

  cuffie Bluetooth   appena collegate diventano l'uscita audio (pillola OSD)
  privacy            pillola in alto quando un'app usa microfono o webcam
  chiavetta USB      scheda Apri / Importa foto / Espelli
  pause gentili      dopo 1 ora di uso continuo (mai in gioco, presentazione o con un video)
  Scaricati          ordinati in sottocartelle per tipo; ogni mese un avviso per i file vecchi
  modalita' a orario   regole in ~/.config/mochaglass/orari.json
  riepilogo          domenica sera; schermata Oggi al primo accesso del mattino
  accento musica     il colore segue la copertina del brano (se attivato)
Ogni parte e' indipendente: se una fallisce le altre continuano.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HOME = os.path.expanduser("~")
MT = os.path.join(HOME, ".local/share/mochaglass-tools/mt.py")
CONF = os.path.join(HOME, ".config/mochaglass")
STATE = os.path.join(HOME, ".local/state/mochaglass-auto")
ACCENT = os.path.join(HOME, ".local/share/mochaglass-accent")
MUSIC_FLAG = os.path.join(CONF, "accento-musica")
SCHEDULE = os.path.join(CONF, "orari.json")
DEFAULT_SCHEDULE = {
    "attivo": True,
    "regole": [
        {"modo": "concentrazione", "giorni": [1, 2, 3, 4, 5], "dalle": "09:00", "alle": "13:00"},
        {"modo": "relax", "giorni": [1, 2, 3, 4, 5, 6, 7], "dalle": "22:00", "alle": "06:00"},
    ],
}
BREAK_AFTER = 60 * 60          # uso continuo prima della pausa
AWAY_RESET = 5 * 60            # 5 minuti lontano = pausa gia' fatta
SORT_AFTER = 60 * 60           # un file si ordina dopo un'ora che non cambia
KINDS = {
    "Immagini": "png jpg jpeg webp gif heic heif svg avif bmp tif tiff",
    "Documenti": "pdf doc docx odt ott txt rtf xls xlsx ods ppt pptx odp csv md epub",
    "Archivi": "zip rar 7z tar gz tgz xz bz2 zst iso",
    "Video": "mp4 mkv webm mov avi m4v",
    "Musica": "mp3 flac ogg wav m4a opus aac",
    "Programmi": "flatpak flatpakref flatpakrepo rpm appimage run deb exe msi",
}
EXT_KIND = {e: k for k, exts in KINDS.items() for e in exts.split()}
PARTIAL = re.compile(r"\.(part|crdownload|download|tmp|!qb|opdownload)$", re.I)


# ------------------------------------------------------------------ funzioni pure (testate)
def kind_of(name):
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return EXT_KIND.get(ext)


def free_name(folder, name):
    base, dot, ext = name.rpartition(".")
    if not dot:
        base, ext = name, ""
    cand, n = name, 2
    while os.path.exists(os.path.join(folder, cand)):
        cand = "%s (%d)%s" % (base, n, "." + ext if dot else "")
        n += 1
    return cand


# file di configurazione dove un file di Scaricati puo' essere "in uso" (sfondo, schermata di blocco, accesso…)
IN_USE_CONFIGS = ["plasma-org.kde.plasma.desktop-appletsrc", "kscreenlockerrc", "plasmarc", "kdeglobals",
                  "plasmaloginrc", "mochaglass/isola.json"]


def in_use_names(folder, texts):
    """Nomi di file di `folder` citati nei testi di configurazione: non vanno mai spostati."""
    out = set()
    pre = folder.rstrip("/") + "/"
    for t in texts:
        for m in re.finditer(re.escape(pre) + r"([^/\n\r\"',]+)", t):
            out.add(m.group(1).strip())
    return out


def config_texts():
    cfg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
    out = []
    for n in IN_USE_CONFIGS:
        try:
            with open(os.path.join(cfg, n), encoding="utf-8", errors="replace") as f:
                out.append(f.read())
        except OSError:
            pass
    return out


def sort_plan(folder, now, entries, keep=()):
    """entries: [(nome, e_file, mtime)] -> [(nome, cartella_tipo)] da spostare. `keep`: nomi in uso (es. lo sfondo)."""
    out = []
    for name, is_file, mtime in entries:
        if not is_file or name.startswith(".") or PARTIAL.search(name) or now - mtime < SORT_AFTER or name in keep:
            continue
        k = kind_of(name)
        if k:
            out.append((name, k))
    return out


def _minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def scheduled_mode(conf, now):
    """Modo voluto dalle regole a quest'ora ('' se nessuna). Le fasce possono passare la mezzanotte."""
    if not conf or not conf.get("attivo", True):
        return ""
    t = now.hour * 60 + now.minute
    dow = now.isoweekday()
    for r in conf.get("regole", []):
        a, b = _minutes(r["dalle"]), _minutes(r["alle"])
        days = r.get("giorni", list(range(1, 8)))
        if a <= b:
            if dow in days and a <= t < b:
                return r["modo"]
        else:   # es. 22:00 -> 06:00: dopo mezzanotte conta il giorno in cui e' iniziata
            if (dow in days and t >= a) or ((dow - 2) % 7 + 1 in days and t < b):
                return r["modo"]
    return ""


def schedule_step(want, last_want, cur, owned):
    """-> (azione, nuovo_owned). azione: modo da accendere, 'off' oppure ''."""
    if want == last_want:
        return "", owned
    if owned and cur == owned:
        if want:
            return want, want
        return "off", ""
    if want and cur == "":
        return want, want
    return "", "" if cur != owned else owned


def mic_users(source_outputs):
    """Nomi delle app che stanno usando un microfono (esclusi monitor e misuratori di livello)."""
    names = []
    for so in source_outputs:
        p = so.get("properties", {})
        src = str(so.get("source", ""))
        if p.get("stream.monitor") or ".monitor" in p.get("target.object", "") or src.endswith(".monitor"):
            continue
        if so.get("flags", {}) and "PEAK_DETECT" in so.get("flags", []):
            continue
        app = p.get("application.name") or p.get("application.process.binary") or "Un'app"
        if app.lower() in ("plasmashell", "kmix", "pavucontrol", "pipewire", "wireplumber"):
            continue
        if app not in names:
            names.append(app)
    return names


def camera_users(proc="/proc"):
    """App che hanno aperto la webcam (/dev/video*), solo dei processi dell'utente."""
    uid, names = os.getuid(), []
    for pid in os.listdir(proc):
        if not pid.isdigit():
            continue
        base = os.path.join(proc, pid)
        try:
            if os.stat(base).st_uid != uid:
                continue
            comm = open(os.path.join(base, "comm")).read().strip()
            if comm in ("pipewire", "wireplumber", "kded6", "plasmashell"):
                continue
            for fd in os.listdir(os.path.join(base, "fd")):
                if os.readlink(os.path.join(base, "fd", fd)).startswith("/dev/video"):
                    if comm not in names:
                        names.append(comm)
                    break
        except OSError:
            continue
    return names


def cover_accent(path):
    """Colore d'accento da una copertina, con la stessa regola usata per gli sfondi."""
    import colorsys
    r = subprocess.run(["magick", path, "-resize", "120x120", "-kmeans", "8", "-format", "%c", "histogram:info:-"],
                       capture_output=True, text=True, timeout=20)
    best = None
    for line in r.stdout.splitlines():
        m = re.search(r"^\s*(\d+):.*#([0-9A-Fa-f]{6})", line)
        if not m:
            continue
        n, h = int(m.group(1)), m.group(2)
        rr, gg, bb = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        hh, ll, ss = colorsys.rgb_to_hls(rr, gg, bb)
        if ss < 0.18 or ll < 0.08 or ll > 0.92:
            continue
        score = (n ** 0.5) * ss * (1 - min(1, abs(ll - 0.5) * 1.4))
        if best is None or score > best[0]:
            best = (score, hh, ss)
    if best is None:
        return None
    _, hh, ss = best
    rr, gg, bb = colorsys.hls_to_rgb(hh, 0.72, max(0.55, min(0.85, ss * 1.25)))
    return "#%02x%02x%02x" % (round(rr * 255), round(gg * 255), round(bb * 255))


# ------------------------------------------------------------------ servizio
def _load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def mt(*args):
    return subprocess.Popen([sys.executable, MT] + list(args), stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)


def notify_async(title, body, icon, actions, on_action):
    """Notifica con pulsanti; on_action(id) viene chiamata nel thread quando si sceglie."""
    def run():
        cmd = ["notify-send", "-a", "Mocha OS", "-i", icon]
        for k, v in actions.items():
            cmd += ["-A", "%s=%s" % (k, v)]
        try:
            r = subprocess.run(cmd + [title, body], capture_output=True, text=True, timeout=3600)
            a = r.stdout.strip()
            if a:
                on_action(a)
        except (OSError, subprocess.SubprocessError):
            pass
    threading.Thread(target=run, daemon=True).start()


def dnd_attivo():
    """«Non disturbare» acceso (plasmanotifyrc, Until nel futuro)."""
    import datetime as dt
    r = subprocess.run(["kreadconfig6", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until"], capture_output=True, text=True)
    try:
        n = [int(float(x)) for x in r.stdout.strip().split(",")]
        return dt.datetime(*n[:6]) > dt.datetime.now()
    except (TypeError, ValueError):
        return False


def suono(nome):
    """Un suono di Mocha OS; suoni.py rispetta l'interruttore dei suoni di sistema."""
    subprocess.Popen([sys.executable, os.path.join(HOME, ".local/share/mochaglass-tools/suoni.py"), "play", nome],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def osd(text, icon):
    subprocess.Popen(["gdbus", "call", "--session", "--dest", "org.kde.plasmashell", "--object-path", "/org/kde/osdService",
                      "--method", "org.kde.osdService.showText", icon, text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def downloads_dir():
    r = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True)
    d = r.stdout.strip()
    return d if d and d != HOME and os.path.isdir(d) else None


def island_running():
    try:
        pid = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mochaglass-island.pid")).read().strip()
        return "island" in open("/proc/%s/cmdline" % pid).read()
    except (OSError, ValueError):
        return False


def due_reminders(items, now):
    """Promemoria da avvisare adesso: scaduti, non fatti, non ancora avvisati (o rimandati). Al massimo 1 giorno fa."""
    return [i for i in items if not i.get("done") and not i.get("notified") and now - 86400 <= i["at"] <= now]


def heat_of(load):
    """Carico del processore (0-1, gia' smussato) -> quanto scaldare l'accento: da 30% a 80% di carico."""
    return round(min(1.0, max(0.0, (load - 0.30) / 0.50)), 2)


def cpu_times():
    v = [int(x) for x in open("/proc/stat").readline().split()[1:]]
    return sum(v), v[3] + v[4]          # totale, inattivo (idle + iowait)


def leggi_uscite():
    """{nome: (volume, predefinita, sta suonando)}"""
    env = dict(os.environ, LC_ALL="C")
    pred = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, env=env).stdout.strip()
    sinks = json.loads(subprocess.run(["pactl", "-f", "json", "list", "sinks"], capture_output=True, text=True, env=env).stdout or "[]")
    return {s["name"]: (next(iter(s.get("volume", {}).values()), {}).get("value"), s["name"] == pred, s.get("state") == "RUNNING")
            for s in sinks}


def uscita_sbagliata(prima, ora):
    """Dopo aver staccato e ricollegato le casse, i tasti volume di KDE possono restare sull'uscita di prima:
    cambia il volume di un'uscita secondaria mentre quella predefinita sta suonando."""
    if not any(pred and suona for _v, pred, suona in ora.values()):
        return False
    return any(not pred and n in prima and prima[n][0] != v for n, (v, pred, _s) in ora.items())


class Extras:
    def __init__(self, auto):
        self.auto = auto
        self.st = _load(os.path.join(STATE, "stato.json"), {})
        self.pill = None
        self.used_since = time.monotonic()
        self.away_since = None
        self.snooze_until = 0
        self.last_minute = None
        self.sched_last, self.sched_owned = self.st.get("sched_last", ""), self.st.get("sched_owned", "")
        self.music_art, self.music_quiet = None, 0
        self.idle = None
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from idle import IdleWatcher
            self.idle = IdleWatcher(60 * 1000, self.on_idle)
            self.idle.start()
        except Exception:
            self.idle = None
        threading.Thread(target=self.pactl_events, daemon=True).start()
        self.usb_watch()
        self.safe(self.iphone_watch)
        auto.GLib.timeout_add_seconds(8, self.maybe_today)

    def save(self):
        self.st.update({"sched_last": self.sched_last, "sched_owned": self.sched_owned})
        _save(os.path.join(STATE, "stato.json"), self.st)

    def safe(self, fn, *a):
        try:
            return fn(*a)
        except Exception as e:          # una funzione rotta non ferma le altre
            print("mochaglass-auto:", fn.__name__, e, file=sys.stderr, flush=True)

    # chiamata dal ciclo principale ogni 5 secondi
    def tick(self):
        self.n = getattr(self, "n", 0) + 1
        if self.n % 3 == 0:        # il microfono arriva gia' dagli eventi di pactl; la webcam ogni 15 s
            self.safe(self.check_camera)
        self.safe(self.check_break)
        self.safe(self.breathe)
        m = time.strftime("%H:%M")
        if m != self.last_minute:
            self.last_minute = m
            self.safe(self.check_schedule)
            self.safe(self.check_reminders)
            self.safe(self.check_weekly)
            self.safe(self.check_music)
            if m.endswith("0"):
                self.safe(self.sort_downloads)
                self.safe(self.monthly_old_files)

    # --- promemoria («ricordami domani alle 9 di ...»): avvisa all'ora giusta, anche dopo un riavvio
    def check_reminders(self):
        path = os.path.join(CONF, "promemoria.json")
        try:
            items = json.load(open(path))
        except (OSError, ValueError):
            return
        now, changed = time.time(), False
        for it in due_reminders(items, now):
            it["notified"] = int(now)
            changed = True
            rid, text = it["id"], it["text"]

            def act(a, rid=rid):
                try:
                    data = json.load(open(path))
                except (OSError, ValueError):
                    return
                for x in data:
                    if x["id"] == rid:
                        if a == "fatto":
                            x["done"] = True
                        elif a == "dopo":
                            x["at"], x["notified"] = int(time.time()) + 600, 0
                with open(path, "w") as fh:
                    json.dump(data, fh, indent=1, ensure_ascii=False)
            notify_async("Promemoria", text, "appointment-soon", {"fatto": "Fatto", "dopo": "Tra 10 minuti"}, act)
        if changed and not dnd_attivo():
            suono("mocha-reminder")          # uno solo, anche se scadono in più insieme
        if changed:
            with open(path, "w") as fh:
                json.dump(items, fh, indent=1, ensure_ascii=False)

    # --- l'accento "respira": piu' caldo quando il PC lavora sodo
    def breathe(self):
        tot, idle = cpu_times()
        prev = getattr(self, "cpu_prev", None)
        self.cpu_prev = (tot, idle)
        if not prev or tot <= prev[0]:
            return
        load = 1 - (idle - prev[1]) / (tot - prev[0])
        self.load = 0.6 * getattr(self, "load", load) + 0.4 * load
        heat = 0.0 if os.path.exists(os.path.join(CONF, "accento-respira-spento")) else heat_of(self.load)
        last = getattr(self, "heat", None)
        if last is None or abs(heat - last) >= 0.05 or (heat == 0 and last != 0):
            self.heat = heat
            path = os.path.join(ACCENT, "calore")
            with open(path + ".tmp", "w") as fh:
                fh.write("%.2f" % heat)
            os.replace(path + ".tmp", path)

    # --- audio: eventi di PulseAudio/PipeWire (Bluetooth e microfono)
    def pactl_events(self):
        while True:
            try:
                p = subprocess.Popen(["pactl", "subscribe"], stdout=subprocess.PIPE, text=True,
                                     env=dict(os.environ, LC_ALL="C"))      # eventi in inglese, non tradotti
                volumi = None                      # volumi delle uscite, seguiti solo dopo che una si è staccata o collegata
                for line in p.stdout:
                    if "'remove' on sink #" in line or "'new' on sink #" in line:
                        volumi = self.safe(leggi_uscite) or {}
                    elif volumi is not None and "'change' on sink #" in line:
                        ora = self.safe(leggi_uscite) or volumi
                        if uscita_sbagliata(volumi, ora):
                            print("mochaglass-auto: i tasti del volume regolano un'uscita vecchia, riavvio kded", file=sys.stderr, flush=True)
                            subprocess.run(["systemctl", "--user", "restart", "plasma-kded6.service"], capture_output=True)
                            volumi = None          # una volta sola per ogni cambio di uscite
                        else:
                            volumi = ora
                    if "'new' on sink #" in line:
                        self.safe(self.new_sink, line.rsplit("#", 1)[1].strip())
                    elif "source-output" in line:
                        self.safe(self.check_privacy)
            except OSError:
                pass
            time.sleep(10)

    def new_sink(self, index):
        time.sleep(1.5)
        sinks = json.loads(subprocess.run(["pactl", "-f", "json", "list", "sinks"], capture_output=True, text=True).stdout or "[]")
        for s in sinks:
            if str(s.get("index")) == index and ("bluez" in s.get("name", "")
                                                 or s.get("properties", {}).get("device.bus") == "bluetooth"):
                subprocess.run(["pactl", "set-default-sink", s["name"]])
                inputs = json.loads(subprocess.run(["pactl", "-f", "json", "list", "sink-inputs"],
                                                   capture_output=True, text=True).stdout or "[]")
                for si in inputs:
                    subprocess.run(["pactl", "move-sink-input", str(si["index"]), s["name"]], capture_output=True)
                osd(s.get("description", "Cuffie Bluetooth"), "audio-headphones-bluetooth")

    # --- privacy
    def check_camera(self):
        if (not self.pill or self.pill.poll() is not None) and camera_users():
            self.pill = mt("privacy")

    def check_privacy(self):
        if self.pill and self.pill.poll() is None:
            return
        if island_running():          # la Mocha Island mostra gia' microfono e webcam
            return
        so = json.loads(subprocess.run(["pactl", "-f", "json", "list", "source-outputs"], capture_output=True,
                                       text=True).stdout or "[]")
        if so:      # "source" e' un numero: lo trasformo nel nome (per riconoscere i monitor)
            names = {s["index"]: s["name"] for s in json.loads(subprocess.run(
                ["pactl", "-f", "json", "list", "sources"], capture_output=True, text=True).stdout or "[]")}
            for o in so:
                o["source"] = names.get(o.get("source"), str(o.get("source")))
        if mic_users(so) or camera_users():
            self.pill = mt("privacy")

    # --- pause gentili
    def on_idle(self, idle):
        if idle:
            self.away_since = time.monotonic() - 60
        else:
            if self.away_since and time.monotonic() - self.away_since >= AWAY_RESET:
                self.used_since = time.monotonic()
            self.away_since = None

    def check_break(self):
        now = time.monotonic()
        if (_load(os.path.join(CONF, "benessere.json"), {}).get("pausa") or {}).get("attivo"):
            self.used_since = now           # ci pensa «Acqua e pause»: mai due inviti
            return
        if self.auto.locked or (self.away_since and now - self.away_since >= AWAY_RESET):
            self.used_since = now
            return
        if not self.idle or not self.idle.ok or now < self.snooze_until or now - self.used_since < BREAK_AFTER:
            return
        mode = self.auto_mode()
        inhibited = "true" in subprocess.run(
            ["gdbus", "call", "--session", "--dest", "org.freedesktop.PowerManagement", "--object-path",
             "/org/freedesktop/PowerManagement/Inhibit", "--method", "org.freedesktop.PowerManagement.Inhibit.HasInhibit"],
            capture_output=True, text=True, timeout=10).stdout
        if mode in ("gioco", "presentazione") or self.auto.owned or inhibited:
            self.snooze_until = now + 15 * 60
            return
        mins = int((now - self.used_since) // 60)
        self.snooze_until = now + 30 * 60

        def act(a):
            if a == "dopo":
                self.snooze_until = time.monotonic() + 15 * 60
            elif a == "fatta":
                self.used_since = time.monotonic()
        notify_async("Una pausa?", "Sei al computer da %d minuti. Alzati, guarda lontano, bevi un bicchiere d'acqua." % mins,
                     "preferences-desktop-screensaver",
                     {"fatta": "Fatto", "dopo": "Tra 15 minuti"}, act)

    def auto_mode(self):
        r = subprocess.run([sys.executable, os.path.join(HOME, ".local/share/mochaglass-modes/modes.py"), "status"],
                           capture_output=True, text=True, timeout=20)
        m = re.search(r"mode=(\w*)", r.stdout)
        return m.group(1) if m else ""

    # --- Scaricati
    def sort_downloads(self):
        d = downloads_dir()
        if not d:
            return
        now = time.time()
        entries = []
        for e in os.scandir(d):
            try:
                entries.append((e.name, e.is_file(follow_symlinks=False), e.stat(follow_symlinks=False).st_mtime))
            except OSError:
                pass
        moved = 0
        for name, k in sort_plan(d, now, entries, in_use_names(d, config_texts())):
            dest = os.path.join(d, k)
            os.makedirs(dest, exist_ok=True)
            try:
                shutil.move(os.path.join(d, name), os.path.join(dest, free_name(dest, name)))
                moved += 1
            except OSError:
                pass
        if moved and not self.st.get("download_spiegato"):
            self.st["download_spiegato"] = True
            self.save()
            notify_async("Scaricati in ordine", "Ho messo %d file in sottocartelle per tipo (Immagini, Documenti, "
                         "Archivi…). Da ora lo faccio da solo, un'ora dopo ogni download." % moved, "folder-download",
                         {"apri": "Apri Scaricati"}, lambda a: subprocess.Popen(["dolphin", d]))

    def monthly_old_files(self):
        month = time.strftime("%Y-%m")
        if self.st.get("vecchi_mese") == month:
            return
        d = downloads_dir()
        if not d:
            return
        self.st["vecchi_mese"] = month
        self.save()
        cutoff, n, size = time.time() - 30 * 86400, 0, 0
        for root, dirs, files in os.walk(d):
            dirs[:] = [x for x in dirs if not x.startswith(".")]
            for f in files:
                try:
                    st = os.stat(os.path.join(root, f))
                except OSError:
                    continue
                if max(st.st_mtime, st.st_atime) < cutoff:
                    n, size = n + 1, size + st.st_size
        if n:
            gb = size / 1e9
            notify_async("Scaricati: %d file non aperti da un mese" % n,
                         "Occupano %s. Dai un'occhiata e tieni solo quello che ti serve (non cancello nulla da solo)."
                         % (("%.1f GB" % gb).replace(".", ",") if gb >= 1 else "%d MB" % max(1, size // 1e6)), "folder-download",
                         {"apri": "Apri Scaricati"}, lambda a: subprocess.Popen(["dolphin", d]))

    # --- modalita' a orario
    def check_schedule(self):
        if not os.path.exists(SCHEDULE):
            _save(SCHEDULE, DEFAULT_SCHEDULE)
        want = scheduled_mode(_load(SCHEDULE, DEFAULT_SCHEDULE), datetime.datetime.now())
        if want == self.sched_last:
            return
        action, self.sched_owned = schedule_step(want, self.sched_last, self.auto_mode(), self.sched_owned)
        self.sched_last = want
        self.save()
        if action:
            subprocess.run([sys.executable, os.path.join(HOME, ".local/share/mochaglass-modes/modes.py"), action],
                           timeout=30)
            if action != "off":
                osd("Modalità %s (a orario)" % action.capitalize(), "preferences-desktop-notification-bell")

    # --- riepilogo settimanale e Oggi
    def check_weekly(self):
        now = datetime.datetime.now()
        week = now.strftime("%G-%V")
        if now.isoweekday() != 7 or now.hour < 19 or self.st.get("riepilogo") == week:
            return
        self.st["riepilogo"] = week
        self.save()
        total, apps = 0, {}
        for i in range(7):
            day = (now - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
            data = _load(os.path.join(HOME, ".local/state/mochaglass-screentime", day + ".json"), {})
            for k, v in data.get("apps", {}).items():
                total += v.get("secs", 0)
                apps[v.get("name", k)] = apps.get(v.get("name", k), 0) + v.get("secs", 0)
        if total < 600:
            return
        top = max(apps, key=apps.get)
        notify_async("La tua settimana", "%d ore e %d minuti davanti allo schermo. App più usata: %s."
                     % (total // 3600, total % 3600 // 60, top), "view-statistics",
                     {"vedi": "Vedi il riepilogo"}, lambda a: mt("riepilogo"))

    def maybe_today(self):
        now = datetime.datetime.now()
        today = now.strftime("%Y-%m-%d")
        # nella sessione di prova coprirebbe «Prova o Installa», al primo accesso il Benvenuto
        if os.path.exists("/run/initramfs/live") or not os.path.exists(os.path.join(HOME, ".config/mochaglass/benvenuto-visto")):
            return False
        if 5 <= now.hour < 13 and self.st.get("oggi") != today and not self.auto.locked:
            self.st["oggi"] = today
            self.save()
            mt("oggi")
        return False

    def unlocked(self):
        self.auto.GLib.timeout_add_seconds(3, self.maybe_today)

    # --- chiavetta USB
    def usb_watch(self):
        from gi.repository import Gio
        self.vm = Gio.VolumeMonitor.get()

        def added(vm, mount):
            try:
                drive = mount.get_drive()
                if not drive or not (drive.is_removable() or drive.can_eject()):
                    return
                root = mount.get_root().get_path()
                if root and root.startswith(("/run/media/", "/media/")):
                    mt("usb", root)
                    mt("custodia", "auto")            # è il disco delle copie? allora si copia, se è ora
            except Exception:
                pass
        self.vm.connect("mount-added", added)

    # --- iPhone col cavo: la scheda delle foto nuove
    def iphone_watch(self):
        import gi
        gi.require_version("GUdev", "1.0")
        from gi.repository import GUdev
        self.udev = GUdev.Client.new(["usb/usb_device"])

        def evento(_c, azione, d):
            if azione == "add" and d.get_property("ID_VENDOR_ID") == "05ac" and "iPhone" in (d.get_property("ID_MODEL") or ""):
                mt("foto-iphone", "auto")
        self.udev.connect("uevent", evento)

    # --- accento dalla musica
    def check_music(self):
        on = os.path.exists(MUSIC_FLAG)
        art = self.playing_art() if on else None
        if art:
            self.music_quiet = 0
            if art != self.music_art:
                self.music_art = art
                hexc = cover_accent(art)
                if hexc:
                    self.set_live(hexc)
            return
        self.music_quiet += 1
        if self.music_art and (not on or self.music_quiet >= 2):   # 2 minuti senza musica: torna l'accento normale
            self.music_art = None
            self.set_live(None)

    def playing_art(self):
        from gi.repository import Gio, GLib
        bus = self.auto.bus
        names = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames",
                              None, None, 0, 3000, None).unpack()[0]
        for n in names:
            if not n.startswith("org.mpris.MediaPlayer2."):
                continue
            try:
                props = bus.call_sync(n, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "GetAll",
                                      GLib.Variant("(s)", ("org.mpris.MediaPlayer2.Player",)), None, 0, 2000, None).unpack()[0]
            except GLib.Error:
                continue
            if props.get("PlaybackStatus") != "Playing":
                continue
            url = props.get("Metadata", {}).get("mpris:artUrl", "")
            if url.startswith("file://"):
                from urllib.parse import unquote
                p = unquote(url[7:])
                return p if os.path.exists(p) else None
            if url.startswith("http"):
                import hashlib
                import urllib.request
                cache = os.path.join(HOME, ".cache/mochaglass-auto/copertine", hashlib.sha1(url.encode()).hexdigest())
                if not os.path.exists(cache):
                    os.makedirs(os.path.dirname(cache), exist_ok=True)
                    with urllib.request.urlopen(url, timeout=10) as r, open(cache, "wb") as fh:
                        fh.write(r.read(4 * 1024 * 1024))
                return cache
        return None

    def set_live(self, hexc):
        live = os.path.join(ACCENT, "live")
        if hexc:
            with open(live, "w") as fh:
                fh.write(hexc + "\n")
        else:
            if os.path.exists(live):
                os.remove(live)
            hexc = open(os.path.join(ACCENT, "current")).read().strip()
        subprocess.run([sys.executable, os.path.join(ACCENT, "apply-scheme.py"), hexc], capture_output=True, timeout=60)
        subprocess.run([sys.executable, os.path.join(ACCENT, "notify-colors.py")], capture_output=True, timeout=60)
