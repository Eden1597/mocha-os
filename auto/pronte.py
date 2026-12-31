#!/usr/bin/env python3
"""App pronte: dopo l'accesso rilegge in anticipo i file delle app della dock, così la prima apertura non aspetta il disco.

  pronte.py impara     segna quali file usano le app della dock aperte adesso (solo programmi, mai i tuoi dati)
  pronte.py scalda     li rilegge, a priorità bassissima
  pronte.py stato      acceso o spento, app conosciute e MB
  pronte.py on|off     accende, o spegne: ferma il timer e cancella l'elenco (anche da Impostazioni › App)
  pronte.py telegram on|off   Telegram parte con l'accesso, nascosto vicino all'orologio (spento finché non lo scegli tu:
                       va in rete e tiene occupati circa 400 MB)

Non avvia nessuna app, non apre finestre e non va in rete. I file letti restano nella memoria che Linux usa
come scorta: se serve ad altro, la libera da solo.
"""
import configparser
import ctypes
import json
import os
import re
import subprocess
import sys

sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/mochaglass/pronte.json")
ELENCO = os.path.join(HOME, ".local/state/mochaglass-pronte.json")
UNITA = ("mochaglass-pronte-impara.timer", "mochaglass-pronte.service")
DOCK = os.path.join(HOME, ".config/plasma-org.kde.plasma.desktop-appletsrc")
TETTO_MB = 900              # mai più di così in tutto
TETTO_APP_MB = 350          # e per ogni app
LIBERA_MB = 3000            # con meno memoria disponibile non si legge niente
INUTILI = ("/usr/lib/locale/locale-archive",)            # 220 MB di cui ogni app usa una briciola
PROGRAMMI = ("/usr/", "/opt/", "/var/lib/flatpak/")     # fuori da qui (cartella personale) non si guarda


TELEGRAM = os.path.join(HOME, ".config/autostart/mochaos-telegram.desktop")


def telegram(on):
    if not on:
        if os.path.exists(TELEGRAM):
            os.remove(TELEGRAM)
        return
    os.makedirs(os.path.dirname(TELEGRAM), exist_ok=True)
    with open(TELEGRAM, "w") as fh:
        fh.write("[Desktop Entry]\nType=Application\nName=" + trad("Telegram (già pronto)") + "\nIcon=org.telegram.desktop\n"
                 "Exec=flatpak run --command=Telegram org.telegram.desktop -startintray\n")


def carica(p, vuoto):
    try:
        with open(p) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return vuoto


def salva(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as fh:
        json.dump(d, fh)
    os.replace(p + ".tmp", p)


def acceso():
    return carica(CONF, {}).get("on", True)


def interruttore(on):
    salva(CONF, {"on": on})
    subprocess.run(["systemctl", "--user", "enable" if on else "disable", "--now", UNITA[0]], stderr=subprocess.DEVNULL, check=False)
    subprocess.run(["systemctl", "--user", "enable" if on else "disable", UNITA[1]], stderr=subprocess.DEVNULL, check=False)
    if on:
        impara()
    elif os.path.exists(ELENCO):
        os.remove(ELENCO)


def app_della_dock(testo):
    """Gli id .desktop fissati nella dock, in ordine."""
    out = []
    for riga in re.findall(r"^launchers=(.*)$", testo, re.M):
        for x in riga.split(","):
            m = re.match(r"applications:(.+)\.desktop$", x.strip())
            if m and m[1] not in out:
                out.append(m[1])
    return out


def app_del_processo(cgroup):
    """Da .../app-org.mozilla.firefox@abc.service o app-flatpak-org.telegram.desktop-123.scope all'id dell'app."""
    nome = re.sub(r"\\x([0-9a-f]{2})", lambda m: chr(int(m[1], 16)), cgroup.strip().rsplit("/", 1)[-1])
    m = re.match(r"app-flatpak-(.+)-\d+\.scope$", nome) or re.match(r"app-(.+?)(?:@[^@]*\.service|-\d+\.scope)$", nome)
    return m[1] if m else None


def fuori_dal_recinto(f, info):
    """Un percorso visto dentro un Flatpak, tradotto in quello vero ("" se non serve)."""
    for dentro, vero in (("/app/", info.get("app-path")), ("/usr/", info.get("runtime-path"))):
        if vero and f.startswith(dentro):
            return os.path.join(vero, f[len(dentro):])
    return ""


def flatpak(pid):
    c = configparser.ConfigParser(strict=False, interpolation=None)
    try:
        with open("/proc/%s/root/.flatpak-info" % pid) as fh:
            c.read_string(fh.read())
        return dict(c["Instance"])
    except (OSError, configparser.Error, KeyError):
        return None


def aperte():
    """{pid: app} dei processi avviati come applicazioni."""
    out = {}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open("/proc/%s/cgroup" % pid) as fh:
                app = app_del_processo(fh.read())
        except OSError:
            continue
        if app:
            out[pid] = app
    return out


def impara():
    try:
        with open(DOCK) as fh:
            dock = app_della_dock(fh.read())
    except OSError:
        return
    vecchio = carica(ELENCO, {})
    trovati = {}
    for pid, app in aperte().items():
        if app not in dock:
            continue
        try:
            with open("/proc/%s/maps" % pid) as fh:
                file = {r.split(None, 5)[5].strip() for r in fh if r.count("/") and len(r.split(None, 5)) == 6}
        except OSError:
            continue
        info = flatpak(pid)
        if info:
            file = {fuori_dal_recinto(f, info) for f in file}
        trovati.setdefault(app, set()).update(f for f in file if f.startswith(PROGRAMMI) and f not in INUTILI and os.path.isfile(f))
    nuovo = {a: sorted(trovati[a]) if trovati.get(a) else vecchio[a] for a in dock if trovati.get(a) or a in vecchio}
    if nuovo != vecchio:
        salva(ELENCO, nuovo)


def da_leggere(elenco, tetto=TETTO_MB, tetto_app=TETTO_APP_MB):
    """[(file, byte)] senza doppioni (anche per collegamenti), nell'ordine della dock, entro il tetto."""
    out, visti, tot = [], set(), 0
    for file in elenco.values():
        sua = 0
        for f in file:
            try:
                s = os.stat(f)
            except OSError:
                continue                    # app aggiornata o tolta
            if not f.startswith(PROGRAMMI) or f in INUTILI or (s.st_dev, s.st_ino) in visti:
                continue
            visti.add((s.st_dev, s.st_ino))
            if tot + s.st_size > tetto << 20 or sua + s.st_size > tetto_app << 20:
                continue
            tot += s.st_size
            sua += s.st_size
            out.append((f, s.st_size))
    return out


def disponibile_mb():
    with open("/proc/meminfo") as fh:
        return int(re.search(r"MemAvailable:\s+(\d+)", fh.read())[1]) // 1024


def scalda():
    if not acceso() or disponibile_mb() < LIBERA_MB:
        return
    os.nice(19)
    ctypes.CDLL(None).syscall(251, 1, 0, 3 << 13)       # ioprio_set: disco solo quando nessun altro lo usa (x86-64)
    gia = set(aperte().values())        # quelle che partono da sole con l'accesso sono già in memoria
    for f, _ in da_leggere({a: x for a, x in carica(ELENCO, {}).items() if a not in gia}):
        try:
            with open(f, "rb", buffering=0) as fh:
                while fh.read(1 << 20):
                    pass
        except OSError:
            pass
        if disponibile_mb() < LIBERA_MB:
            return


def main(argv):
    cosa = argv[0] if argv else "stato"
    if cosa == "impara":
        if acceso():
            impara()
    elif cosa == "scalda":
        scalda()
    elif cosa in ("on", "off"):
        interruttore(cosa == "on")
    elif cosa == "telegram" and argv[1:] in (["on"], ["off"]):
        telegram(argv[1] == "on")
    elif cosa == "stato":
        e = carica(ELENCO, {})
        print(json.dumps({"on": acceso(), "telegram": os.path.exists(TELEGRAM), "app": list(e), "mb": sum(n for _, n in da_leggere(e)) >> 20}, ensure_ascii=False))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
