#!/usr/bin/env python3
"""Mocha Windows: programmi Windows su Mocha OS, senza pensieri.

Usa Wine (pacchetto di Fedora) in un ambiente tutto suo. La finestra «Programmi Windows» (mt.py windows) usa questo file.

  win.py run FILE                  doppio clic su .exe, .msi, .zip, .lnk: la prima volta chiede, poi avvia
  win.py install FILE [--name N]   installa senza finestra di Mocha (lo usa Mocha Store) e aspetta la fine
  win.py apps                      programmi installati (JSON)
  win.py remove NOME               disinstalla e aspetta; esce con 1 se il programma c'è ancora
  win.py voce ID                   avvia una voce del menu
  win.py cartella ID | disinstalla ID    voci del tasto destro (menu e dock)
  win.py sincronizza               rimette in pari menu, icone e cartella «Programmi Windows»
  win.py stato | configura         stato in breve | impostazioni di Wine

COME È CHIUSO. I programmi girano in un recinto di bubblewrap (lo stesso di Flatpak): vedono il sistema in sola
lettura, l'ambiente Windows e le cartelle scelte in dati/cartelle.json. Il resto della home, gli altri dischi, il
D-Bus e i programmi aperti fuori non esistono per loro. Restano visibili: Internet, audio, scheda video, controller e
lo schermo X11 (possono vedere le finestre delle app X11, non quelle Wayland). Nelle cartelle scelte possono anche
cambiare e cancellare file. Il recinto è uno solo per tutti i programmi aperti: dentro c'è «agente», che riceve i
comandi da dati/presa/s e si spegne da solo quando non c'è più niente di aperto.

Wine scrive menu, icone e tipi di file in una home finta (dati/casa): da lì qui si prendono solo menu e icone.
Perciò un programma Windows non può più prendersi i file .iso o .zip di Mocha OS.
"""
import fcntl
import glob
import json
import mmap
import os
import re
import shlex
import shutil
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import zipfile
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import cartella_mocha, trad  # noqa: E402

HOME = os.path.expanduser("~")
QUI = os.path.abspath(__file__)
BASE = os.path.join(HOME, ".local/share/mochaglass-windows")
PREFIX = os.path.join(BASE, "prefix")
DISCO_C = os.path.join(PREFIX, "drive_c")
DATI = os.path.join(BASE, "dati")
CASA = os.path.join(DATI, "casa")
ARRIVO = os.path.join(DATI, "arrivo")
PRESA = os.path.join(DATI, "presa")
PORTATILI = os.path.join(DATI, "portatili")
VISTA = cartella_mocha(DATI, "Programmi Windows")
TUE = cartella_mocha(DATI, "Le tue cartelle")
ICONE = os.path.join(DATI, "icone")
F_CARTELLE = os.path.join(DATI, "cartelle.json")
F_FIDATI = os.path.join(DATI, "fidati.json")
F_STATO = os.path.join(DATI, "programmi.json")
F_VOCI = os.path.join(DATI, "voci.json")
APPS = os.path.join(HOME, ".local/share/applications")
MT = os.path.join(HOME, ".local/share/mochaglass-tools/mt.py")
UNINST = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
TIPI = ["application/x-ms-dos-executable", "application/x-msdownload", "application/vnd.microsoft.portable-executable",
        "application/x-msi", "application/x-ms-shortcut"]
# voci del menu Start che non sono il programma
ACCESSORIE = re.compile(r"uninst|disinst|rimuovi|remove|readme|leggimi|help|guida|manual|novit|what.?s new|licen[sz]|"
                        r"website|sito web|home ?page|changelog|release notes|documentation", re.I)


class Errore(Exception):
    """Un problema da dire a chi usa il PC, con il passo dopo."""


# --------------------------------------------------------------------------- piccoli attrezzi
def carica(p, vuoto):
    try:
        with open(p) as f:
            d = json.load(f)
        return d if isinstance(d, type(vuoto)) else vuoto
    except (OSError, ValueError):
        return vuoto


def salva(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def avvisa(titolo, testo, icona="mochaglass-windows"):
    try:
        subprocess.Popen(["notify-send", "-a", trad("Programmi Windows"), "-i", icona, titolo, testo],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def slug(nome):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", nome).strip("-.") or "programma"


def dentro(p, radice):
    p, r = os.path.realpath(p), os.path.realpath(radice)
    return p == r or p.startswith(r.rstrip("/") + "/")


def c_e_wine():
    return bool(shutil.which("wine")) and bool(shutil.which("bwrap"))


def pronto():
    return os.path.exists(os.path.join(PREFIX, "system.reg"))


def nome_da_file(path):
    b = os.path.basename(path)
    n = re.sub(r"(?i)\.(exe|msi|zip|lnk)$", "", b)
    n = re.sub(r"(?i)[-_ .]*(setup|installer|install|x64|x86|win64|win32|win|amd64|64bit)(?=[-_ .\d]|$)", "", n)
    n = re.sub(r"[-_ ]+v?\d[\w.]*$|\.\d+(\.\d+)+$", "", n).strip(" -_.")
    return n or b


# --------------------------------------------------------------------------- cartelle permesse
PERSONALI = [("DESKTOP", trad("Scrivania"), "user-desktop"), ("DOWNLOAD", trad("Scaricati"), "folder-download"),
             ("DOCUMENTS", trad("Documenti"), "folder-documents"), ("PICTURES", trad("Immagini"), "folder-pictures"),
             ("MUSIC", trad("Musica"), "folder-music"), ("VIDEOS", trad("Video"), "folder-videos")]


def personali():
    """[(id, nome, icona, percorso)] delle cartelle personali che esistono davvero (mai la home intera)."""
    dirs = {}
    try:
        with open(os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"), "user-dirs.dirs")) as f:
            for m in re.finditer(r'^XDG_(\w+)_DIR="(.*)"', f.read(), re.M):
                dirs[m.group(1)] = m.group(2).replace("$HOME", HOME)
    except OSError:
        pass
    base = {"DESKTOP": "Desktop", "DOWNLOAD": "Downloads", "DOCUMENTS": "Documents", "PICTURES": "Pictures", "MUSIC": "Music", "VIDEOS": "Videos"}
    out = []
    for k, nome, ic in PERSONALI:
        p = os.path.normpath(dirs.get(k) or os.path.join(HOME, base[k]))
        if os.path.isdir(p) and not vietata(p):
            out.append((k, nome, ic, p))
    return out


def vietata(p):
    """Perché una cartella non si può dare ai programmi Windows («» se si può)."""
    p = os.path.realpath(p)
    casa = os.path.realpath(HOME)
    if not os.path.isdir(p):
        return trad("Questa cartella non c'è.")
    if casa == p or casa.startswith(p.rstrip("/") + "/"):
        return trad("Contiene tutta la tua cartella personale: scegline una più piccola.")
    if p.startswith(casa + "/") and os.path.relpath(p, casa).startswith("."):
        return trad("È una cartella nascosta con impostazioni e password delle app: scegline un'altra.")
    if not p.startswith(casa + "/") and not re.match(r"/(run/media|media|mnt|home|var/home|srv|data|dischi)/.", p):
        return trad("È una cartella di sistema: scegline un'altra.")
    return ""


def cartelle():
    """Tutte: le personali (accese di serie) e quelle aggiunte. [{id, nome, icona, percorso, accesa, mia}]"""
    c = carica(F_CARTELLE, {})
    spente = set(c.get("spente") or [])
    out = [{"id": k, "nome": n, "icona": ic, "percorso": p, "accesa": k not in spente, "mia": False} for k, n, ic, p in personali()]
    for p in c.get("aggiunte") or []:
        out.append({"id": p, "nome": os.path.basename(p) or p, "icona": "folder", "percorso": p, "accesa": p not in spente, "mia": True,
                    "manca": not os.path.isdir(p)})
    return out


def cambia_cartella(ident, accesa):
    c = carica(F_CARTELLE, {})
    s = set(c.get("spente") or [])
    s.discard(ident) if accesa else s.add(ident)
    c["spente"] = sorted(s)
    salva(F_CARTELLE, c)


def aggiungi_cartella(p):
    p = os.path.normpath(p)
    no = vietata(p)
    if no:
        raise Errore(no)
    for x in cartelle():
        if x["accesa"] and dentro(p, x["percorso"]):
            raise Errore(trad("«%s» si vede già: sta dentro «%s».") % (os.path.basename(p), x["nome"])
                         if os.path.realpath(p) != os.path.realpath(x["percorso"]) else trad("«%s» c'è già.") % x["nome"])
        if os.path.realpath(p) == os.path.realpath(x["percorso"]):
            return cambia_cartella(x["id"], True)
    c = carica(F_CARTELLE, {})
    c["aggiunte"] = sorted(set(c.get("aggiunte") or []) | {p})
    salva(F_CARTELLE, c)


def togli_cartella(ident):
    c = carica(F_CARTELLE, {})
    c["aggiunte"] = [p for p in c.get("aggiunte") or [] if p != ident]
    c["spente"] = [p for p in c.get("spente") or [] if p != ident]
    salva(F_CARTELLE, c)


def visibile(p):
    """Un programma Windows vede questo file con le scelte di adesso?"""
    return any(dentro(p, x["percorso"]) for x in cartelle() if x["accesa"]) or dentro(p, DISCO_C) or dentro(p, PORTATILI) or dentro(p, ARRIVO)


# --------------------------------------------------------------------------- il recinto
AMBIENTE = re.compile(r"^(LANG|LANGUAGE|LC_\w+|TZ|USER|LOGNAME|DISPLAY|DXVK_\w+|MESA_\w+|RADV_\w+|VK_\w+|__GL\w+|__NV\w+|DRI_PRIME)$")


def recinto():
    """Gli argomenti di bwrap. Si elenca quello che c'è: tutto il resto, dentro, non esiste."""
    uid = os.getuid()
    corsa = os.environ.get("XDG_RUNTIME_DIR") or "/run/user/%d" % uid
    a = ["bwrap", "--unshare-user", "--unshare-pid", "--unshare-uts", "--new-session", "--ro-bind", "/usr", "/usr"]
    for n in ("/bin", "/sbin", "/lib", "/lib64"):
        if os.path.islink(n):
            a += ["--symlink", os.readlink(n), n]
        elif os.path.isdir(n):
            a += ["--ro-bind", n, n]
    a += ["--ro-bind", "/etc", "/etc", "--ro-bind-try", "/opt", "/opt", "--ro-bind-try", "/sys", "/sys", "--proc", "/proc", "--dev", "/dev"]
    # niente /dev/uinput: con quello si potrebbero premere tasti al posto di chi usa il PC
    for d in ["/dev/dri", "/dev/ntsync", "/dev/snd", "/dev/input"] + sorted(glob.glob("/dev/nvidia*") + glob.glob("/dev/hidraw*")):
        a += ["--dev-bind-try", d, d]
    a += ["--tmpfs", "/tmp", "--ro-bind-try", "/tmp/.X11-unix", "/tmp/.X11-unix", "--tmpfs", "/run"]
    for d in ("/run/systemd/resolve", "/run/udev", "/run/cups"):
        a += ["--ro-bind-try", d, d]
    a += ["--perms", "0700", "--dir", corsa]
    for n in ("pulse", "pipewire-0"):
        a += ["--ro-bind-try", os.path.join(corsa, n), os.path.join(corsa, n)]
    # la home finta, poi sopra solo quello che serve
    a += ["--bind", CASA, HOME, "--bind", PREFIX, PREFIX, "--ro-bind", QUI, QUI]
    for d in (PORTATILI, ARRIVO, PRESA):
        a += ["--bind", d, d]
    a += ["--ro-bind", VISTA, VISTA, "--ro-bind", TUE, TUE]
    for d in (".local/share/fonts", ".config/user-dirs.dirs"):
        a += ["--ro-bind-try", os.path.join(HOME, d), os.path.join(HOME, d)]
    for x in cartelle():
        if x["accesa"]:
            a += ["--bind-try", x["percorso"], x["percorso"]]
        elif not x["mia"]:              # spenta: al suo posto una cartella vuota e bloccata, così niente si salva nel nulla
            a += ["--tmpfs", x["percorso"], "--remount-ro", x["percorso"]]
    a += ["--clearenv"]
    e = {k: v for k, v in os.environ.items() if AMBIENTE.match(k)}
    e.update(PATH="/usr/local/bin:/usr/bin:/bin", HOME=HOME, XDG_RUNTIME_DIR=corsa, XDG_CURRENT_DESKTOP="KDE", WINEPREFIX=PREFIX,
             WINEDEBUG="-all", PYTHONDONTWRITEBYTECODE="1",
             DBUS_SESSION_BUS_ADDRESS="unix:path=/run/nessuno")      # senza, Wine ne accende uno suo che tiene aperto il recinto
    x = os.environ.get("XAUTHORITY") or os.path.join(HOME, ".Xauthority")
    if os.path.exists(x):
        a += ["--ro-bind", x, "/run/xauth"]
        e["XAUTHORITY"] = "/run/xauth"
    for k in sorted(e):
        a += ["--setenv", k, e[k]]
    return a + ["--chdir", HOME, "/usr/bin/python3", "-I", QUI, "agente"]


# ---- dentro il recinto
SERVIZI = {"bwrap", "dbus-launch", "dbus-daemon", "wineserver", "wineserver64", "services.exe", "winedevice.exe", "plugplay.exe", "svchost.exe", "explorer.exe", "rpcss.exe",
           "tabtip.exe", "conhost.exe", "wineboot.exe", "start.exe", "winemenubuilder.exe", "mscorsvw.exe", "wine", "wine64", "wine-preloader", "wine64-preloader"}


def vivi(anche_wine=False):
    """Programmi Windows aperti nel recinto (senza i servizi di Wine): {pid: nome}."""
    out = {}
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) == os.getpid():
            continue
        try:
            with open("/proc/%s/cmdline" % p, "rb") as f:
                uno = f.read().split(b"\0")[0].decode("utf-8", "replace")
        except OSError:
            continue
        n = re.split(r"[\\/]", uno)[-1].lower()
        if not n or n in ("bwrap", "dbus-launch", "dbus-daemon"):
            continue
        if anche_wine or n not in SERVIZI:
            out[int(p)] = n
    return out


def agente():
    s = socket.socket(socket.AF_UNIX)
    via = os.path.join(PRESA, "s")
    if os.path.lexists(via):
        os.remove(via)
    s.bind(via)
    os.chmod(via, 0o600)
    s.listen(16)
    s.settimeout(1)
    lavori, blocco = [0], threading.Lock()

    def servi(c):
        try:
            r = json.loads(c.makefile("r").readline() or "{}")
            f = r.get("fai")
            if f == "vivi":
                out = {"vivi": sorted(set(vivi().values()))}
            elif f == "esegui":
                prima = set(vivi())
                cwd = r.get("dove") if os.path.isdir(r.get("dove") or "") else HOME
                try:
                    p = subprocess.Popen(r["comando"], cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE if r.get("leggi") else subprocess.DEVNULL,
                                         stderr=subprocess.STDOUT if r.get("leggi") else subprocess.DEVNULL, env=dict(os.environ, **(r.get("env") or {})))
                except OSError as e:
                    p, out = None, {"codice": 127, "testo": str(e)}
                if p and not r.get("attendi"):
                    threading.Thread(target=p.wait, daemon=True).start()
                    try:                                    # se cade subito lo si dice
                        out = {"codice": p.wait(1.5)}
                    except subprocess.TimeoutExpired:
                        out = {"codice": 0}
                elif p:
                    testo = p.communicate()[0] if r.get("leggi") else b""
                    # molti installatori si copiano altrove ed escono subito: si aspettano anche i loro figli
                    if not r.get("leggi"):
                        p.wait()
                        while set(vivi()) - prima:
                            time.sleep(0.5)
                    out = {"codice": p.returncode, "testo": (testo or b"").decode("utf-8", "replace")}
            else:
                out = {}
            c.sendall((json.dumps(out) + "\n").encode())
        except (OSError, ValueError, KeyError):
            pass
        finally:
            c.close()
            with blocco:
                lavori[0] -= 1

    calmo = 0
    while calmo < 4:
        try:
            c, _ = s.accept()
            c.settimeout(None)
            with blocco:
                lavori[0] += 1
            threading.Thread(target=servi, args=(c,), daemon=True).start()
            calmo = 0
        except TimeoutError:
            calmo = 0 if lavori[0] or vivi(anche_wine=True) else calmo + 1
    os.remove(via)
    return 0


# ---- fuori dal recinto
def _chiedi(r, attesa=None):
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(5)
        c.connect(os.path.join(PRESA, "s"))
        c.settimeout(attesa)
        c.sendall((json.dumps(r) + "\n").encode())
        with c.makefile("r") as f:
            t = f.readline()
    if not t:
        raise ConnectionError(trad("recinto chiuso"))
    return json.loads(t)


def aperto():
    try:
        _chiedi({"fai": "vivi"}, 5)
        return True
    except (OSError, ValueError):
        return False


def aperti():
    """Nomi dei programmi Windows aperti adesso."""
    try:
        return _chiedi({"fai": "vivi"}, 5).get("vivi", [])
    except (OSError, ValueError):
        return []


def estranei():
    """Wine già aperto sullo stesso ambiente ma fuori dal recinto (versioni vecchie): due insieme rovinerebbero il registro."""
    out = []
    for e in glob.glob("/proc/[0-9]*/environ"):
        try:
            if os.stat(e).st_uid != os.getuid():
                continue
            with open(e, "rb") as f:
                dati = f.read()
            with open(os.path.join(os.path.dirname(e), "comm")) as f:
                chi = f.read().strip()
        except OSError:
            continue
        if b"WINEPREFIX=" + PREFIX.encode() + b"\0" in dati + b"\0" and chi.startswith("wineserver") and _ns(e) == os.stat("/proc/self/ns/pid").st_ino:
            out.append(int(e.split("/")[2]))
    return out


def _ns(e):
    try:
        return os.stat(os.path.join(os.path.dirname(e), "ns/pid")).st_ino
    except OSError:
        return 0


def apri_recinto():
    if aperto():
        return
    if not c_e_wine():
        raise Errore(trad("I programmi Windows non sono ancora attivi: apri «Programmi Windows» e premi «Attiva»."))
    if estranei():
        raise Errore(trad("C'è un programma Windows aperto prima dell'aggiornamento: chiudilo e riprova."))
    for d in (PREFIX, CASA, ARRIVO, PRESA, PORTATILI, VISTA, TUE, ICONE):
        os.makedirs(d, exist_ok=True)
    _collega(TUE, _nomi_cartelle())
    os.chmod(DATI, 0o700)
    with open(os.path.join(DATI, "blocco"), "w") as b:
        fcntl.flock(b, fcntl.LOCK_EX)
        if aperto():
            return
        with open(os.path.join(DATI, "registro.txt"), "w") as reg:
            p = subprocess.Popen(recinto(), stdin=subprocess.DEVNULL, stdout=reg, stderr=reg, start_new_session=True, pass_fds=())
        for _ in range(100):
            if aperto():
                return
            if p.poll() is not None:
                break
            time.sleep(0.1)
    with open(os.path.join(DATI, "registro.txt")) as f:
        print(f.read()[-600:], file=sys.stderr)
    raise Errore(trad("L'ambiente Windows non si è aperto. Riavvia il PC e riprova."))


def esegui(comando, attendi=False, leggi=False, dove=None, attesa=None):
    """Un comando dentro il recinto. -> {codice, testo}"""
    for giro in (1, 2):
        apri_recinto()
        try:
            return _chiedi({"fai": "esegui", "comando": comando, "attendi": attendi or leggi, "leggi": leggi, "dove": dove}, attesa)
        except (ConnectionError, FileNotFoundError):        # si stava spegnendo proprio adesso
            if giro == 2:
                raise Errore(trad("L'ambiente Windows si è chiuso. Riprova."))
            time.sleep(1)
        except TimeoutError:
            return {"codice": 124, "testo": ""}


def chiudi_tutto():
    """Chiude i programmi Windows aperti e il recinto."""
    if not aperto():
        return
    try:
        _chiedi({"fai": "esegui", "comando": ["wineserver", "-k"], "attendi": True, "leggi": True}, 20)
    except (OSError, ValueError):
        pass
    for _ in range(100):
        if not os.path.exists(os.path.join(PRESA, "s")):
            return
        time.sleep(0.1)


VERSIONE_AMBIENTE = 2


def prepara(passo=lambda t: None):
    """Crea l'ambiente la prima volta e ci mette le impostazioni di Mocha. Si può richiamare: non rifà niente."""
    segno = os.path.join(DATI, "ambiente.json")
    if pronto() and carica(segno, {}).get("v") == VERSIONE_AMBIENTE:
        return
    trasloca()
    if not pronto():
        passo(trad("Preparo l'ambiente Windows: ci vuole circa un minuto…"))
        r = esegui(["wineboot", "--init"], attendi=True, leggi=True, attesa=600)
        if r["codice"]:
            raise Errore(trad("L'ambiente Windows non si è creato. Controlla che sul disco ci siano almeno 3 GB liberi e riprova."))
    # nessun tipo di file agganciato ai programmi Windows (oltre alla home finta, che già lo impedisce)
    r = esegui(["wine", "reg", "add", r"HKCU\Software\Wine\FileOpenAssociations", "/v", "Enable", "/d", "N", "/f"], leggi=True, attesa=90)
    esegui(["wineserver", "-w"], leggi=True, attesa=60)
    # nelle finestre Apri e Salva di Windows: D: = le cartelle permesse, P: = i programmi installati
    os.makedirs(os.path.join(PREFIX, "dosdevices"), exist_ok=True)
    for lettera, dove, nome in (("d:", TUE, trad("Le tue cartelle")), ("p:", VISTA, trad("Programmi installati"))):
        p = os.path.join(PREFIX, "dosdevices", lettera)
        if not os.path.lexists(p):
            os.symlink(dove, p)
        os.makedirs(dove, exist_ok=True)
        with open(os.path.join(dove, ".windows-label"), "w") as f:
            f.write(nome + "\n")
    if r["codice"] == 0:
        salva(segno, {"v": VERSIONE_AMBIENTE})


def trasloca():
    """Menu, tipi di file e icone che le versioni vecchie mettevano nel sistema passano nella home finta (spostati, non cancellati)."""
    nostro = PREFIX.encode()
    icone = set()
    mossi = False
    for p in glob.glob(os.path.join(APPS, "wine-extension-*.desktop")) + glob.glob(os.path.join(APPS, "wine/**/*.desktop"), recursive=True):
        try:
            with open(p, "rb") as f:
                t = f.read()
        except OSError:
            continue
        if nostro not in t:
            continue
        icone |= set(re.findall(r"^Icon=([\w. -]+)$", t.decode("utf-8", "replace"), re.M))
        q = os.path.join(CASA, os.path.relpath(p, HOME))
        os.makedirs(os.path.dirname(q), exist_ok=True)
        shutil.move(p, q)
        mossi = True
    for n in icone:
        for p in glob.glob(os.path.join(HOME, ".local/share/icons/hicolor/*/*", glob.escape(n) + ".*")):
            q = os.path.join(CASA, os.path.relpath(p, HOME))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.move(p, q)
    if mossi:
        for p in glob.glob(os.path.join(HOME, ".local/share/mime/packages/x-wine-extension-*.xml")):
            q = os.path.join(CASA, os.path.relpath(p, HOME))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.move(p, q)
        for d, _, _ in sorted(os.walk(os.path.join(APPS, "wine")), reverse=True):
            try:
                os.rmdir(d)
            except OSError:
                pass
        subprocess.run(["update-mime-database", os.path.join(HOME, ".local/share/mime")], capture_output=True)
        subprocess.run(["update-desktop-database", APPS], capture_output=True)


# --------------------------------------------------------------------------- registro di Windows
def leggi_registro(testo):
    """File .reg (di Wine o esportato) -> {chiave: {nome: valore}} solo per i programmi installati."""
    out, qui = {}, None
    for riga in testo.splitlines():
        if riga.startswith("["):
            k = re.sub(r"\]\s*\d*\s*$", "", riga[1:]).replace("\\\\", "\\")
            m = re.search(r"(?i)Microsoft\\Windows\\CurrentVersion\\Uninstall\\([^\\]+)$", k)
            qui = out.setdefault(_testo(m.group(1)), {}) if m else None
        elif qui is not None:
            m = re.match(r'"((?:[^"\\]|\\.)*)"=(?:str\(\d\):)?(?:"((?:[^"\\]|\\.)*)"|dword:([0-9a-fA-F]+))', riga)
            if m:
                qui[_testo(m.group(1)).lower()] = int(m.group(3), 16) if m.group(3) else _testo(m.group(2))
    return out


def _testo(s):
    return re.sub(r"\\(x([0-9a-fA-F]{1,4})|.)", lambda m: chr(int(m.group(2), 16)) if m.group(2) else {"n": "\n", "r": "\r", "t": "\t", "0": ""}.get(m.group(1), m.group(1)), s or "")


def registro():
    """{«HKLM|chiave»: valori}. Con il recinto aperto si chiede a Wine (il file su disco resta indietro fino a 30 secondi)."""
    out = {}
    if not pronto():
        return out
    if aperto():
        for i, (r, ch) in enumerate((("HKLM", r"HKLM\%s" % UNINST), ("HKLM", r"HKLM\%s" % UNINST.replace("Software", r"Software\Wow6432Node", 1)), ("HKCU", r"HKCU\%s" % UNINST))):
            f = "mocha-%d.reg" % i
            p = os.path.join(DISCO_C, "windows/temp", f)
            if esegui(["wine", "reg", "export", ch, r"C:\windows\temp" + "\\" + f, "/y"], leggi=True, attesa=40)["codice"] == 0:
                try:
                    with open(p, "rb") as h:
                        t = h.read()
                    os.remove(p)
                except OSError:
                    continue
                for k, v in leggi_registro(t.decode("utf-16" if t[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")).items():
                    out[r + "|" + k] = v
        return out
    for r, f in (("HKLM", "system.reg"), ("HKCU", "user.reg")):
        try:
            with open(os.path.join(PREFIX, f), encoding="utf-8", errors="replace") as h:
                for k, v in leggi_registro(h.read()).items():
                    out[r + "|" + k] = v
        except OSError:
            pass
    return out


def su_disco(p):
    r"""«C:\Program Files\X» -> il percorso vero, senza badare alle maiuscole. «» se non c'è o non è sul disco C."""
    m = re.match(r'^\s*"?([cC]):[\\/]*(.*?)"?\s*$', p or "")
    if not m:
        return ""
    q = DISCO_C
    for pezzo in [x for x in re.split(r"[\\/]+", m.group(2)) if x]:
        if pezzo in (".", ".."):
            return ""
        prova = os.path.join(q, pezzo)
        if not os.path.exists(prova):
            try:
                prova = next(os.path.join(q, x) for x in os.listdir(q) if x.lower() == pezzo.lower())
            except (StopIteration, OSError):
                return ""
        q = prova
    return q if dentro(q, DISCO_C) else ""


def _exe(comando):
    m = re.match(r'\s*"([^"]+)"|\s*(.+?\.exe)\b', comando or "", re.I)
    return (m.group(1) or m.group(2)) if m else ""


def cartella_di(v):
    """La cartella del programma, mai una condivisa (Programmi, windows, la radice)."""
    for c in (su_disco(v.get("installlocation", "")), os.path.dirname(su_disco(_exe(v.get("uninstallstring", "")))),
              os.path.dirname(su_disco(re.sub(r",-?\d+$", "", str(v.get("displayicon", "")))))):
        if c and os.path.isdir(c) and _sua(c):
            return c
    return ""


def _sua(c):
    rel = os.path.relpath(os.path.realpath(c), os.path.realpath(DISCO_C)).split("/")
    return not (rel[0].lower() in (".", "..", "windows", "programdata") or (len(rel) == 1 and rel[0].lower() in ("users", "program files", "program files (x86)"))
                or (rel[0].lower() == "users" and len(rel) < 5) or (rel[0].lower().startswith("program files") and len(rel) == 2 and rel[1].lower() == "common files"))


# --------------------------------------------------------------------------- voci di menu
def meta_lnk(p):
    """Dove porta un collegamento .lnk («» se non si capisce)."""
    try:
        with open(p, "rb") as f:
            d = f.read(65536)
        if d[:4] != b"L\0\0\0":
            return ""
        flag, i = struct.unpack_from("<I", d, 20)[0], 76
        if flag & 1:
            i += 2 + struct.unpack_from("<H", d, i)[0]
        if flag & 2:
            testa, lf = struct.unpack_from("<II", d, i + 4)
            if lf & 1:
                if testa >= 0x24:
                    o = i + struct.unpack_from("<I", d, i + 28)[0]
                    b = d[o:]
                    fine = next((k for k in range(0, len(b) - 1, 2) if b[k:k + 2] == b"\0\0"), 0)
                    return b[:fine].decode("utf-16-le", "replace")
                o = i + struct.unpack_from("<I", d, i + 16)[0]
                return d[o:d.index(b"\0", o)].decode("cp1252", "replace")
    except (OSError, struct.error, ValueError):
        pass
    return ""


def leggi_desktop(p):
    d = {}
    try:
        if os.path.islink(p) or os.path.getsize(p) > 65536:
            return d
        with open(p, encoding="utf-8", errors="replace") as f:
            for r in f:
                if r.startswith("[") and "Desktop Entry" not in r:
                    break
                k, s, v = r.rstrip("\n").partition("=")
                if s:
                    d.setdefault(k, v)
    except OSError:
        pass
    return d


def argomenti(exec_):
    """Da «env "WINEPREFIX=…" wine "C:\\\\…lnk"» a ["wine", "C:\\…lnk"]."""
    try:
        a = shlex.split(exec_.replace("\\\\", "\\"))
    except ValueError:
        return []
    if "wine" not in a:
        return []
    return ["wine"] + [x for x in a[a.index("wine") + 1:] if not re.fullmatch(r"%[a-zA-Z]", x)]


def prendi_icona(nome, ident):
    """La più grande fra le icone estratte da Wine, copiata fuori. Mai un collegamento: potrebbe puntare altrove."""
    if not re.fullmatch(r"[^/\\\x00-\x1f]+", nome or ""):       # «+», «&» e parentesi ci stanno: Notepad++
        return ""
    meglio = (0, "")
    for p in glob.glob(os.path.join(CASA, ".local/share/icons/hicolor/*/apps", glob.escape(nome) + ".png")):
        m = re.search(r"/(\d+)x\d+/apps/", p)
        if m and not os.path.islink(p) and dentro(p, CASA) and os.path.getsize(p) < 4 << 20:
            meglio = max(meglio, (int(m.group(1)), p))
    if not meglio[1]:
        return ""
    os.makedirs(ICONE, exist_ok=True)
    q = os.path.join(ICONE, ident + ".png")
    shutil.copyfile(meglio[1], q)
    return q


def voci():
    """Le voci del menu Start: {id: {nome, comando, icona, meta, gruppo, accessoria, classe}}."""
    out = {}
    base = os.path.join(CASA, ".local/share/applications/wine")
    for p in sorted(glob.glob(os.path.join(base, "**/*.desktop"), recursive=True)):
        d = leggi_desktop(p)
        com = argomenti(d.get("Exec", ""))
        if not com or not dentro(p, CASA):
            continue
        rel = os.path.relpath(p, base)[:-8]
        ident = "mochawin-" + slug(re.sub(r"^Programs/", "", rel))
        lnk = su_disco(com[-1])
        nome = d.get("Name") or os.path.basename(rel)
        pezzi = re.sub(r"^Programs/", "", rel).split("/")
        out[ident] = {"nome": nome, "comando": com, "icona": prendi_icona(d.get("Icon", ""), ident), "meta": su_disco(meta_lnk(lnk)) if lnk else "",
                      "gruppo": pezzi[0] if len(pezzi) > 1 else "", "accessoria": bool(ACCESSORIE.search(nome)), "classe": d.get("StartupWMClass", ""),
                      "commento": d.get("Comment", "")}
    return out


def _q(s):
    """Una riga di file .desktop: senza a capo."""
    return re.sub(r"[\r\n\t]+", " ", str(s)).strip().replace("\\", "\\\\")


def scrivi_voce(dove, ident, nome, commento, icona, classe="", togli=True, extra=""):
    az = "Actions=cartella;%s\n" % ("disinstalla;" if togli else "")
    t = ("[Desktop Entry]\nType=Application\nName=%s\nComment=%s\nExec=python3 \"%s\" voce %s\nIcon=%s\nCategories=X-MochaWindows;\n"
         "StartupNotify=true\n%sX-Mocha-Windows=%s\n%s%s\n[Desktop Action cartella]\nName=Apri la cartella del programma\nIcon=folder-open-symbolic\n"
         "Exec=python3 \"%s\" cartella %s\n" % (_q(nome), _q(commento or trad("Programma Windows")), QUI, ident, icona or "mochaglass-windows",
                                              "StartupWMClass=%s\n" % _q(classe) if classe else "", ident, extra, az, QUI, ident))
    if togli:
        t += "\n[Desktop Action disinstalla]\nName=Disinstalla\nIcon=edit-delete-symbolic\nExec=python3 \"%s\" disinstalla %s\n" % (QUI, ident)
    os.makedirs(dove, exist_ok=True)
    p = os.path.join(dove, ident + ".desktop")
    try:
        with open(p) as f:
            if f.read() == t:
                return False
    except OSError:
        pass
    if os.path.lexists(p):
        os.remove(p)
    with open(p, "w") as f:
        f.write(t)
    return True


def programmi(reg=None):
    """Tutti i programmi: installati, con la sola voce di menu, portatili.
    [{id, nome, versione, editore, cartella, peso, icona, voce, tipo}]"""
    reg = registro() if reg is None else reg
    vv = voci()
    out, usate, cartelle_note = [], set(), []
    for ident, v in reg.items():
        nome = str(v.get("displayname") or "").strip()
        if not nome or v.get("systemcomponent") == 1 or v.get("parentkeyname") or re.match(r"Wine (Mono|Gecko)", nome):
            continue
        if not (v.get("uninstallstring") or v.get("windowsinstaller")):
            continue
        c = cartella_di(v)
        mie = [k for k, x in vv.items() if k not in usate and ((c and x["meta"] and dentro(x["meta"], c))
               or (x["gruppo"] and len(x["gruppo"]) > 2 and nome.lower().startswith(x["gruppo"].lower())) or (len(x["nome"]) > 2 and nome.lower().startswith(x["nome"].lower())))]
        usate |= set(mie)
        buone = sorted((k for k in mie if not vv[k]["accessoria"]), key=lambda k: (not nome.lower().startswith(vv[k]["nome"].lower()), len(vv[k]["nome"]), k))
        if not c and buone and vv[buone[0]]["meta"] and _sua(os.path.dirname(vv[buone[0]]["meta"])):
            c = os.path.dirname(vv[buone[0]]["meta"])
        avvio = ""
        if not buone:
            e = su_disco(re.sub(r",-?\d+$", "", str(v.get("displayicon", ""))))
            avvio = e if e.lower().endswith(".exe") and not ACCESSORIE.search(os.path.basename(e)) else ""
        if c:
            cartelle_note.append(c)
        vers = str(v.get("displayversion") or "")
        corto = re.sub(r"\s*[\(\[]?((x64|x86|64[- ]?bit|32[- ]?bit)[\s,]*)+[\)\]]?\s*$", "", nome, flags=re.I)
        corto = re.sub(r"\s+(version |versione |v)?\d+(\.\d+)+.*$", "", corto, flags=re.I) or nome
        out.append({"id": ident, "nome": corto, "completo": nome, "versione": vers, "editore": str(v.get("publisher") or ""), "cartella": c,
                    "peso": int(v["estimatedsize"]) * 1024 if isinstance(v.get("estimatedsize"), int) else 0,
                    "icona": next((vv[k]["icona"] for k in buone if vv[k]["icona"]), ""), "voce": buone[0] if buone else "", "avvio": avvio, "voci": mie, "tipo": "installato"})
    gruppi = {}
    for k, x in vv.items():
        if k not in usate and not x["accessoria"]:
            gruppi.setdefault(x["gruppo"] or k, []).append(k)
    for g, kk in gruppi.items():
        x = vv[kk[0]]
        c = os.path.dirname(x["meta"]) if x["meta"] and _sua(os.path.dirname(x["meta"])) else ""
        out.append({"id": "voce:" + kk[0], "nome": g if g != kk[0] else x["nome"], "completo": x["nome"], "versione": "", "editore": "", "cartella": c, "peso": 0,
                    "icona": x["icona"], "voce": kk[0], "avvio": "", "voci": kk, "tipo": "voce"})
    for ident, p in carica(F_STATO, {}).get("portatili", {}).items():
        c = p.get("cartella") or os.path.dirname(p["exe"])
        out.append({"id": ident, "nome": p["nome"], "completo": p["nome"], "versione": "", "editore": "", "cartella": c, "peso": 0, "icona": p.get("icona", ""),
                    "voce": ident, "avvio": p["exe"], "voci": [ident], "tipo": "portatile", "manca": not os.path.exists(p["exe"]), "copia": bool(p.get("cartella"))})
    return sorted(out, key=lambda p: p["nome"].lower())


def sincronizza(reg=None):
    """Menu di Mocha OS, collegamenti sulla Scrivania, cartella «Programmi Windows» e barra laterale di Dolphin. -> programmi"""
    pp = programmi(reg)
    vv = voci()
    di = {k: p for p in pp for k in p["voci"]}
    nuove, cambiato = {}, False
    for k, x in vv.items():
        nuove[k] = {"comando": x["comando"], "programma": di[k]["id"] if k in di else ""}
        if not x["accessoria"]:
            cambiato |= scrivi_voce(APPS, k, x["nome"], x["commento"], x["icona"], x["classe"], k in di and di[k]["tipo"] == "installato")
    for p in pp:
        if p["tipo"] == "portatile":
            nuove[p["id"]] = {"comando": ["wine", p["avvio"]], "dove": os.path.dirname(p["avvio"]), "programma": p["id"]}
            cambiato |= scrivi_voce(APPS, p["id"], p["nome"], trad("Programma Windows"), p["icona"])
    tieni = {k for k in nuove if k not in vv or not vv[k]["accessoria"]}
    for f in glob.glob(os.path.join(APPS, "mochawin-*.desktop")):
        if os.path.basename(f)[:-8] not in tieni:
            os.remove(f)
            cambiato = True
    for f in glob.glob(os.path.join(ICONE, "*.png")):
        if os.path.basename(f)[:-4] not in nuove:
            os.remove(f)
    if nuove != carica(F_VOCI, {}):
        salva(F_VOCI, nuove)
    _scrivania(vv, di)
    _vista(pp)
    if pp:
        segnalibro()
    if cambiato:
        subprocess.run(["update-desktop-database", APPS], capture_output=True)
    return pp


def _scrivania(vv, di):
    """I collegamenti che un installatore mette sulla Scrivania: si aprono dal recinto e hanno l'icona giusta."""
    d = next((x["percorso"] for x in cartelle() if x["id"] == "DESKTOP" and x["accesa"]), "")
    if not d:
        return
    nascosti = os.path.join(d, ".hidden")
    for p in glob.glob(os.path.join(d, "*.desktop")):
        t = leggi_desktop(p)
        nome = os.path.basename(p)[:-8]
        lnk = os.path.join(d, nome + ".lnk")
        if t.get("X-Mocha-Scrivania") == "true":
            if not os.path.exists(lnk):                 # il programma è stato tolto e si è portato via il suo collegamento
                os.remove(p)
                _riga_nascosta(nascosti, nome + ".lnk", False)
            continue
        if "WINEPREFIX=" + PREFIX not in t.get("Exec", "") or not os.path.exists(lnk):
            continue
        meta = su_disco(meta_lnk(lnk))
        k = next((k for k, x in vv.items() if meta and x["meta"] == meta and not x["accessoria"]), "")
        if not k:
            continue
        os.remove(p)
        scrivi_voce(d, k, vv[k]["nome"], vv[k]["commento"], vv[k]["icona"], vv[k]["classe"], k in di and di[k]["tipo"] == "installato", "X-Mocha-Scrivania=true\n")
        os.replace(os.path.join(d, k + ".desktop"), p)
        os.chmod(p, 0o755)
        _riga_nascosta(nascosti, nome + ".lnk", True)


def _riga_nascosta(f, nome, metti):
    try:
        with open(f) as h:
            righe = h.read().splitlines()
    except OSError:
        righe = []
    if (nome in righe) == metti:
        return
    righe = righe + [nome] if metti else [r for r in righe if r != nome]
    if righe:
        with open(f, "w") as h:
            h.write("\n".join(righe) + "\n")
    elif os.path.exists(f):
        os.remove(f)


def _vista(pp):
    """dati/Programmi Windows: una cartella per programma, col suo nome, più il disco C. È quella che si vede in Dolphin e in P:"""
    os.makedirs(VISTA, exist_ok=True)
    vuoi = {trad("Disco C"): DISCO_C} if pronto() else {}
    for p in pp:
        if p["cartella"] and os.path.isdir(p["cartella"]):
            n = p["nome"].replace("/", "-").strip(". ") or trad("Programma")
            if vuoi.get(n, p["cartella"]) != p["cartella"]:
                n = p["completo"].replace("/", "-")
            vuoi[n] = p["cartella"]
    _collega(VISTA, vuoi)


def _collega(dove, vuoi):
    """In «dove» restano solo i collegamenti {nome: cartella}. Tocca soltanto collegamenti, mai file."""
    for n in os.listdir(dove):
        q = os.path.join(dove, n)
        if os.path.islink(q) and vuoi.get(n) != os.readlink(q):
            os.remove(q)
    for n, c in vuoi.items():
        if not os.path.lexists(os.path.join(dove, n)):
            os.symlink(c, os.path.join(dove, n))


def _nomi_cartelle():
    """{nome: percorso} delle cartelle permesse, per il disco D: dei programmi Windows."""
    out = {}
    for x in cartelle():
        if x["accesa"] and os.path.isdir(x["percorso"]):
            n, k = x["nome"], 2
            while n in out:
                n, k = "%s %d" % (x["nome"], k), k + 1
            out[n] = x["percorso"]
    return out


def segnalibro():
    """«Programmi Windows» nella barra laterale di Dolphin e delle finestre Apri e Salva di KDE. Una volta sola: se lo togli, resta tolto."""
    st = carica(F_STATO, {})
    f = os.path.join(HOME, ".local/share/user-places.xbel")
    if st.get("segnalibro") or not os.path.exists(f):       # il file nasce al primo avvio di Dolphin: si riprova la prossima volta
        return
    from html import escape
    from urllib.parse import quote
    try:
        with open(f, encoding="utf-8") as h:
            t = h.read()
        if "</xbel>" not in t:
            return
        u = "file://" + quote(VISTA)
        if u not in t:
            voce = (' <bookmark href="%s">\n  <title>%s</title>\n  <info>\n   <metadata owner="http://freedesktop.org">\n'
                    '    <bookmark:icon name="mochaglass-windows"/>\n   </metadata>\n   <metadata owner="http://www.kde.org">\n    <ID>%d/0</ID>\n'
                    '   </metadata>\n  </info>\n </bookmark>\n' % (u, escape(trad("Programmi Windows")), int(time.time())))
            if "xmlns:bookmark" not in t:
                voce = voce.replace("<bookmark:icon ", '<bookmark:icon xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks" ')
            t = t[:t.rindex("</xbel>")] + voce + t[t.rindex("</xbel>"):]
            import xml.dom.minidom
            xml.dom.minidom.parseString(t.encode())         # mai scrivere un file che Dolphin non saprebbe leggere
            with open(f + ".mocha", "w", encoding="utf-8") as h:
                h.write(t)
            os.replace(f + ".mocha", f)
    except Exception as e:                                  # la barra laterale non vale un errore
        print("barra laterale:", e, file=sys.stderr)
        return
    st["segnalibro"] = True
    salva(F_STATO, st)


# --------------------------------------------------------------------------- aprire e installare
def scheda(path):
    """Cosa si può dire di un file prima di aprirlo."""
    path = os.path.abspath(path)
    low = path.lower()
    out = {"percorso": path, "file": os.path.basename(path), "nome": nome_da_file(path), "peso": 0, "da": "", "dice": "", "tipo": "", "visibile": True, "vicini": False, "sconsigliato": "",
           "alternativa": "", "installa": low.endswith((".msi", ".zip"))}
    if not os.path.isfile(path):
        out["errore"] = trad("Questo file non c'è più. Cercalo nella cartella dove l'avevi messo.")
        return out
    out["peso"] = os.path.getsize(path)
    with open(path, "rb") as f:
        testa = f.read(8)
    if low.endswith(".lnk"):
        out["tipo"] = "collegamento"
    elif testa[:2] == b"MZ":
        out["tipo"] = "exe"
    elif testa == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" and low.endswith(".msi"):
        out["tipo"] = "msi"
    elif testa[:4] == b"PK\3\4" and low.endswith(".zip"):
        out["tipo"] = "zip"
        try:
            with zipfile.ZipFile(path) as z:
                if not _exe_in(z.namelist()):
                    out["errore"] = trad("In questo archivio non c'è un programma per Windows. Aprilo da Dolphin per vedere cosa contiene.")
        except (zipfile.BadZipFile, OSError):
            out["errore"] = trad("L'archivio è rovinato o incompleto: scaricalo di nuovo.")
    else:
        out["errore"] = trad("Non è un programma per Windows, oppure lo scaricamento non è finito. Prova a scaricarlo di nuovo.")
        return out
    try:
        u = os.getxattr(path, "user.xdg.origin.url").decode("utf-8", "replace")
        m = re.match(r"https?://([^/:]+)", u)
        out["da"] = m.group(1) if m else ""
    except OSError:
        pass
    if out["tipo"] == "exe":
        v = versione_pe(path)
        out["dice"] = v.get("CompanyName", "")
        if v.get("ProductName"):
            out["nome"] = v["ProductName"][:60]
        out["installa"] = bool(re.search(r"setup|install", out["file"], re.I)) or installatore(path)
    out["visibile"] = visibile(path)
    if not out["visibile"]:
        # un installatore con altri file accanto (DVD, giochi) da solo non basta
        d = os.path.dirname(path)
        try:
            out["vicini"] = any(re.search(r"\.(dll|cab|bin|msi|dat|inf|ini)$", x, re.I) and x != out["file"] for x in os.listdir(d)[:500])
        except OSError:
            pass
        out["permessa"] = not vietata(d)
    n = out["file"] + " " + out["nome"] + " " + out["dice"]
    out["sconsigliato"] = next((t for r, t in SCONSIGLIATI if re.search(r, n, re.I)), "")
    out["alternativa"] = next((t for r, t in ALTERNATIVE if re.search(r, n, re.I)), "")
    return out


# quello che si sa già che non andrà, e cosa esiste già per Linux
SCONSIGLIATI = [
    (r"valorant|vanguard|riot ?games|riot ?client|fortnite|faceit|battleye|easyanticheat|roblox",
     trad("Quasi certamente non funzionerà: il suo controllo contro i trucchi vuole Windows vero.")),
    (r"office ?(setup|365|20\d\d)|microsoft ?365|officesetup", trad("Di solito non si installa. Office funziona nel browser, su office.com.")),
    (r"creative ?cloud|photoshop|lightroom|premiere|after ?effects|adobe ?(inc|systems)", trad("Le versioni recenti di Adobe di solito non funzionano.")),
    (r"driver|geforce|nvidia|realtek|chipset|firmware", trad("Sembra un driver: su Mocha OS non serve. Guarda in Impostazioni › Driver.")),
    (r"norton|mcafee|avast|avg|kaspersky|bitdefender|malwarebytes", trad("Un antivirus per Windows qui non può proteggere il PC.")),
    (r"itunes|icloud", trad("Di solito non vede l'iPhone. Usa «Telefono» di Mocha OS.")),
]
ALTERNATIVE = [
    (r"firefox", trad("Firefox è già installato su Mocha OS.")), (r"winrar|7-?zip|winzip|peazip", trad("Per gli archivi c'è già Ark: basta un doppio clic sul file.")),
    (r"chrome", trad("Google Chrome esiste per Linux: cercalo in Mocha Store.")), (r"notepad\+\+|npp\.", trad("Kate, già installato, fa le stesse cose.")),
    (r"\bvlc", trad("VLC esiste per Linux: cercalo in Mocha Store.")), (r"spotify", trad("Spotify esiste per Linux: cercalo in Mocha Store.")),
    (r"discord", trad("Discord esiste per Linux: cercalo in Mocha Store.")), (r"telegram|tsetup", trad("Telegram esiste per Linux: cercalo in Mocha Store.")),
    (r"steamsetup|valve", trad("Steam esiste per Linux e fa girare molti giochi Windows: cercalo in Mocha Store.")),
    (r"epicgames|epic games|gog galaxy", trad("Heroic apre i giochi di Epic e GOG: cercalo in Mocha Store.")),
    (r"\bobs\b|obs-studio", trad("OBS esiste per Linux: cercalo in Mocha Store.")), (r"\bgimp", trad("GIMP esiste per Linux: cercalo in Mocha Store.")),
    (r"blender", trad("Blender esiste per Linux: cercalo in Mocha Store.")), (r"audacity", trad("Audacity esiste per Linux: cercalo in Mocha Store.")),
    (r"libreoffice", trad("LibreOffice è già installato su Mocha OS.")), (r"zoom", trad("Zoom esiste per Linux: cercalo in Mocha Store.")),
    (r"photoshop|lightroom", trad("Per le foto prova GIMP, Krita o darktable, in Mocha Store.")),
]


def versione_pe(path):
    """Nome e azienda scritti nel programma. Li scrive chi lo fa: non sono una prova."""
    out = {}
    try:
        with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            for k in ("CompanyName", "ProductName"):
                i = m.find(k.encode("utf-16-le") + b"\0\0")
                if i < 0:
                    continue
                b = m[i + len(k) * 2 + 2:i + len(k) * 2 + 400]
                j = 0
                while b[j:j + 2] == b"\0\0":
                    j += 2
                fine = next((x for x in range(j, len(b) - 1, 2) if b[x:x + 2] == b"\0\0"), len(b) // 2 * 2)
                t = b[j:fine].decode("utf-16-le", "replace").strip()
                if t and t.isprintable():
                    out[k] = t
    except (OSError, ValueError):
        pass
    return out


def installatore(path):
    """Un .exe che installa (o si scompatta), invece di un programma da usare così com'è."""
    try:
        with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            return any(m.find(t) >= 0 for t in (b"Nullsoft.NSIS", b"NullsoftInst", b"Inno Setup", b"InstallShield", b"WixBundle", b"WinRAR SFX", b"WinRAR.SFX", b"7-Zip.SFX",
                                                b"Squirrel", "InstallShield".encode("utf-16-le")))
    except (OSError, ValueError):
        return False


def _segno(path):
    s = os.stat(path)
    return [s.st_size, int(s.st_mtime)]


def fidato(path):
    path = os.path.abspath(path)
    if path.lower().endswith(".lnk"):
        return dentro(path, DISCO_C) or bool(su_disco(meta_lnk(path)) and dentro(su_disco(meta_lnk(path)), DISCO_C) and _sua(os.path.dirname(su_disco(meta_lnk(path)))))
    try:
        return carica(F_FIDATI, {}).get(path) == _segno(path)
    except OSError:
        return False


def fidati(path):
    f = {k: v for k, v in carica(F_FIDATI, {}).items() if os.path.exists(k)}
    f[os.path.abspath(path)] = _segno(path)
    salva(F_FIDATI, f)


def _portata(path):
    """Il file come lo vede il recinto: lui, oppure una copia se sta in una cartella non permessa."""
    if visibile(path):
        return path, False
    d = os.path.join(ARRIVO, "%d" % time.time_ns())
    os.makedirs(d)
    q = os.path.join(d, os.path.basename(path))
    shutil.copyfile(path, q)
    return q, True


def pulisci_arrivi():
    if not aperto():
        for d in glob.glob(os.path.join(ARRIVO, "*")):
            shutil.rmtree(d, ignore_errors=True)


def z(p):
    return "Z:" + p.replace("/", "\\")


def _comando(path):
    low = path.lower()
    if low.endswith(".msi"):
        return ["wine", "msiexec", "/i", z(path)]
    if low.endswith(".lnk"):
        return ["wine", "start", "/unix", path]
    return ["wine", path]


def apri(path, passo=lambda t: None):
    """Apre un file e aspetta che finisca. -> i programmi nuovi installati nel frattempo."""
    path = os.path.abspath(path)
    pulisci_arrivi()
    prepara(passo)
    if path.lower().endswith(".zip"):
        return [aggiungi_zip(path)]
    prima = set(registro())
    q, _ = _portata(path)
    passo("aperto")
    r = esegui(_comando(q), attendi=True, dove=os.path.dirname(q))
    reg = registro()
    pp = sincronizza(reg)
    nuovi = [p for p in pp if p["id"] in set(reg) - prima]
    if r["codice"] and not nuovi and r["codice"] not in (194, 1602, 1641, 3010 & 255, 66, 105):     # annullato, o chiede il riavvio
        print("codice", r["codice"], file=sys.stderr)
    return nuovi


def _exe_in(nomi):
    e = [n for n in nomi if n.lower().endswith(".exe") and not re.search(r"unins|setup|update|crash|redist", os.path.basename(n), re.I)]
    return sorted(e, key=lambda n: (n.count("/"), len(n)))


def _id_portatile(nome):
    st = carica(F_STATO, {}).get("portatili", {})
    ident = base = "mochawin-portatile-" + slug(nome)
    n = 2
    while ident in st:
        ident, n = "%s-%d" % (base, n), n + 1
    return ident


def aggiungi_zip(path, nome=None):
    nome = nome or nome_da_file(path)
    ident = _id_portatile(nome)
    dest = os.path.join(PORTATILI, ident)
    os.makedirs(PORTATILI, exist_ok=True)
    with zipfile.ZipFile(path) as zf:
        tot = sum(i.file_size for i in zf.infolist())
        if tot > shutil.disk_usage(PORTATILI).free - (1 << 30):
            raise Errore(trad("Non c'è abbastanza spazio sul disco per aprire l'archivio. Libera spazio da «Pulizia» e riprova."))
        for m in zf.namelist():
            if not (os.path.realpath(os.path.join(dest, m)) + os.sep).startswith(os.path.realpath(dest) + os.sep):
                raise Errore(trad("L'archivio contiene percorsi sospetti: non lo apro. Scaricalo di nuovo dal sito di chi lo fa."))
        zf.extractall(dest)
        e = _exe_in(zf.namelist())
    if not e:
        shutil.rmtree(dest, ignore_errors=True)
        raise Errore(trad("In questo archivio non c'è un programma per Windows."))
    return _registra(ident, nome, os.path.join(dest, e[0]), dest)


def aggiungi_portatile(path, nome=None):
    """Tiene nell'elenco un programma che non ha bisogno di installarsi. Il file resta dov'è."""
    path = os.path.abspath(path)
    if not visibile(path):
        raise Errore(trad("Sposta prima il file in una cartella permessa, per esempio Documenti."))
    for k, p in carica(F_STATO, {}).get("portatili", {}).items():
        if p["exe"] == path:
            return next(x for x in programmi({}) if x["id"] == k)
    n = nome or scheda(path)["nome"]
    return _registra(_id_portatile(n), n, path, "")


def _registra(ident, nome, exe, cartella):
    st = carica(F_STATO, {})
    st.setdefault("portatili", {})[ident] = {"nome": nome, "exe": exe, "cartella": cartella, "icona": icona_exe(exe, ident)}
    salva(F_STATO, st)
    fidati(exe)
    sincronizza()
    return next(p for p in programmi({}) if p["id"] == ident)


def icona_exe(path, ident):
    """L'icona dentro un .exe: la più grande in PNG, oppure la BMP più grande rimessa in un file .ico."""
    try:
        with open(path, "rb") as f:
            d = f.read(64 << 20)
        pe = struct.unpack_from("<I", d, 60)[0]
        if d[pe:pe + 4] != b"PE\0\0":
            return ""
        nsez, opt = struct.unpack_from("<H", d, pe + 6)[0], struct.unpack_from("<H", d, pe + 20)[0]
        sez = [struct.unpack_from("<IIII", d, pe + 24 + opt + 40 * i + 8) for i in range(min(nsez, 96))]
        magia = struct.unpack_from("<H", d, pe + 24)[0]
        rva = struct.unpack_from("<I", d, pe + 24 + (112 if magia == 0x20b else 96) + 16)[0]

        def off(r):
            for vs, va, rs, ro in sez:
                if va <= r < va + max(vs, rs):
                    return r - va + ro
            raise ValueError
        base = off(rva)

        def figli(o):
            n = sum(struct.unpack_from("<HH", d, base + o + 12))
            return [struct.unpack_from("<II", d, base + o + 16 + 8 * i) for i in range(min(n, 4096))]

        def dati(o):
            while o & 0x80000000:
                o = figli(o & 0x7fffffff)[0][1]
            r, n = struct.unpack_from("<II", d, base + o)
            return d[off(r):off(r) + n]
        tipi = {i: o & 0x7fffffff for i, o in figli(0)}
        gruppo = dati(figli(tipi[14])[0][1])
        ic = {i: o for i, o in figli(tipi[3])}
        voci_ = []
        for i in range(struct.unpack_from("<H", gruppo, 4)[0]):
            w, h, col, _, pi, bit, _, n = struct.unpack_from("<BBBBHHIH", gruppo, 6 + 14 * i)
            voci_.append((w or 256, bit, n, h, col))
        w, bit, n, h, col = max(voci_)
        b = dati(ic[n])
        os.makedirs(ICONE, exist_ok=True)
        q = os.path.join(ICONE, ident + ".png")
        if b[:4] == b"\x89PNG":
            with open(q, "wb") as f:
                f.write(b)
            return q
        import io
        from PIL import Image
        ico = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", w & 255, h, col, 0, 1, bit, len(b), 22) + b
        Image.open(io.BytesIO(ico)).convert("RGBA").save(q)
        return q
    except Exception:       # un'icona strana non deve fermare niente
        return ""


def trova(ident, pp=None):
    """Un programma dal suo id o da una sua voce di menu."""
    return next((p for p in (programmi() if pp is None else pp) if ident == p["id"] or ident in p["voci"]), None)


def avvia_programma(p):
    prepara()
    if p["tipo"] == "portatile" and not os.path.exists(p["avvio"]):
        raise Errore(trad("Il file di «%s» non c'è più: era in %s. Rimettilo lì, oppure toglilo dall'elenco.") % (p["nome"], os.path.dirname(p["avvio"])))
    if p["voce"]:
        return avvia_voce(p["voce"])
    if not p["avvio"]:
        raise Errore(trad("«%s» non dice quale file aprire. Aprilo dalla sua cartella.") % p["nome"])
    r = esegui(["wine", p["avvio"]], dove=os.path.dirname(p["avvio"]))
    if r["codice"]:
        raise Errore(trad("«%s» si è chiuso appena aperto. Riprova; se succede ancora, con Wine non funziona.") % p["nome"])


def avvia_voce(ident):
    v = carica(F_VOCI, {}).get(ident)
    if not v:
        sincronizza()
        v = carica(F_VOCI, {}).get(ident)
        if not v:
            raise Errore(trad("Questo programma non è più installato."))
    prepara()
    if v.get("dove") and not visibile(v["comando"][-1]):
        raise Errore(trad("Il programma sta in una cartella non più permessa. Riaccendila in «Programmi Windows» › Cartelle permesse."))
    r = esegui(v["comando"], dove=v.get("dove"))
    if r["codice"]:
        raise Errore(trad("Il programma si è chiuso appena aperto. Riprova; se succede ancora, con Wine non funziona."))


# --------------------------------------------------------------------------- disinstallare
def disinstalla(ident, passo=lambda t: None):
    """Toglie un programma e controlla che sia sparito davvero. -> {tolto, resti, nome}"""
    p = trova(ident)
    if not p:
        raise Errore(trad("Questo programma non è più installato."))
    if p["tipo"] == "portatile":
        st = carica(F_STATO, {})
        q = st.get("portatili", {}).pop(ident if ident in st.get("portatili", {}) else p["id"], {})
        if q.get("cartella") and dentro(q["cartella"], PORTATILI) and os.path.realpath(q["cartella"]) != os.path.realpath(PORTATILI):
            cestina(q["cartella"])
        salva(F_STATO, st)
        sincronizza()
        return {"tolto": True, "resti": "", "nome": p["nome"], "cestino": bool(q.get("cartella"))}
    if p["tipo"] != "installato":
        raise Errore(trad("«%s» non ha un programma per disinstallarlo. Apri la sua cartella e sposta tutto nel Cestino.") % p["nome"])
    prepara()
    v = registro().get(p["id"], {})
    chiave = p["id"].split("|", 1)[1]
    guid = re.fullmatch(r"\{[0-9A-Fa-f-]{36}\}", chiave)
    if guid and (v.get("windowsinstaller") or "msiexec" in str(v.get("uninstallstring", "")).lower()):
        com = ["wine", "msiexec", "/x", chiave, "/qb"]                  # da solo, con la barra di avanzamento
    elif v.get("quietuninstallstring"):
        com = None
        with open(os.path.join(DISCO_C, "windows/temp/mocha-togli.bat"), "w", encoding="cp1252", errors="replace", newline="") as f:
            f.write("@echo off\r\n%s\r\n" % str(v["quietuninstallstring"]).replace("%", "%%"))
        com = ["wine", "cmd", "/c", r"C:\windows\temp\mocha-togli.bat"]
    else:
        com = ["wine", "uninstaller", "--remove", chiave]               # il nome esatto della chiave, senza graffe aggiunte
        passo("segui")
    esegui(com, attendi=True)
    reg = {}
    for _ in range(5):
        reg = registro()
        if p["id"] not in reg:
            break
        time.sleep(1)
    esegui(["wine", "winemenubuilder", "-r"], leggi=True, attesa=60)    # toglie le voci di menu rimaste senza programma
    sincronizza(reg)
    tolto = p["id"] not in reg
    resti = p["cartella"] if tolto and p["cartella"] and os.path.isdir(p["cartella"]) else ""
    if resti and not any(f for _, _, f in os.walk(resti)):              # solo cartelle vuote: via
        shutil.rmtree(resti, ignore_errors=True)
        resti = ""
    return {"tolto": tolto, "resti": resti, "nome": p["nome"], "cestino": False}


def cestina(p):
    """Nel Cestino, mai cancellato. Solo cose dell'ambiente Windows."""
    if not ((dentro(p, DISCO_C) and _sua(p)) or (dentro(p, PORTATILI) and os.path.realpath(p) != os.path.realpath(PORTATILI))):
        raise Errore(trad("Questa cartella non è di un programma Windows."))
    r = subprocess.run(["gio", "trash", "--", p], capture_output=True, text=True)
    if r.returncode or os.path.exists(p):
        raise Errore(trad("Non sono riuscito a spostarla nel Cestino. Aprila e toglila da lì."))


def peso(p):
    t = 0
    for d, _, ff in os.walk(p):
        for f in ff:
            try:
                t += os.lstat(os.path.join(d, f)).st_size
            except OSError:
                pass
    return t


# --------------------------------------------------------------------------- attivare Wine
ATTIVA = "dnf install -y wine bubblewrap"


def dopo_attivazione():
    """Come utente: doppio clic sugli exe a Mocha, e le voci tecniche di Wine fuori dal menu."""
    subprocess.run(["xdg-mime", "default", "mochaglass-windows.desktop"] + TIPI, capture_output=True)
    n = os.path.join(HOME, ".local/share/mochaglass-fixes/app-nascoste.sh")
    if os.path.exists(n):
        subprocess.run(["bash", n], capture_output=True)


def finestra(*a):
    subprocess.Popen([sys.executable, MT, "windows"] + list(a), start_new_session=True, stdin=subprocess.DEVNULL)
    return 0


# --------------------------------------------------------------------------- da riga di comando
def installa_store(path, nome):
    """Per Mocha Store: chi ha premuto «Installa» lì ha già scelto."""
    prima = set(registro())
    nuovi = apri(path)
    ids = [p["id"] for p in nuovi] or sorted(set(registro()) - prima)
    if not ids:
        avvisa(trad("Non installato"), trad("«%s» non risulta fra i programmi: forse hai annullato.") % nome, "dialog-warning")
        return 1
    st = carica(F_STATO, {})
    st.setdefault("store", {})[nome] = ids
    salva(F_STATO, st)
    avvisa(trad("Installato"), trad("«%s» è nel menu.") % nome)
    return 0


def rimuovi_nome(nome):
    st = carica(F_STATO, {})
    pp = programmi()
    ids = [i for i in st.get("store", {}).get(nome, []) if trova(i, pp)]
    if not ids:
        ids = [p["id"] for p in pp if nome.lower() in (p["nome"].lower(), p["completo"].lower())]
    if not ids:
        ids = [p["id"] for p in pp if p["completo"].lower().startswith(nome.lower())][:1]
    if not ids:
        print(trad("«%s» non risulta installato") % nome, file=sys.stderr)
        return 0 if nome in st.get("store", {}) else 1
    for i in ids:
        r = disinstalla(i)
        if not r["tolto"]:
            avvisa(trad("Non disinstallato"), trad("«%s» c'è ancora: forse hai annullato.") % r["nome"], "dialog-warning")
            return 1
    st = carica(F_STATO, {})
    st.get("store", {}).pop(nome, None)
    salva(F_STATO, st)
    return 0


def figlio(cmd, cosa):
    """Il lavoro lungo della finestra, in un processo suo: se la chiudi va avanti lo stesso e alla fine avvisa."""
    padre = os.getppid()

    def di(**d):
        try:
            print(json.dumps(d, ensure_ascii=False), flush=True)
        except OSError:
            pass
    signal.signal(signal.SIGPIPE, signal.SIG_IGN)
    try:
        if cmd == "_apri":
            nuovi = apri(cosa, lambda t: di(passo=t))
            detto = trad("«%s» è nel menu.") % nuovi[0]["nome"] if len(nuovi) == 1 else trad("%d programmi nuovi nel menu.") % len(nuovi) if nuovi else ""
            di(nuovi=[p["nome"] for p in nuovi])
        else:
            r = disinstalla(cosa, lambda t: di(passo=t))
            detto = trad("«%s» non c'è più.") % r["nome"] if r["tolto"] else trad("«%s» c'è ancora: forse hai annullato.") % r["nome"]
            di(**r)
        if detto and os.getppid() != padre:
            avvisa(trad("Programmi Windows"), detto)
        return 0
    except Errore as e:
        di(errore=str(e))
        if os.getppid() != padre:
            avvisa(trad("Programmi Windows"), str(e), "dialog-warning")
        return 1


def main(a):
    cmd = a[0] if a else "stato"
    if cmd == "agente":
        return agente()
    try:
        if cmd == "run" and len(a) < 2:
            return finestra()
        if cmd == "run":
            p = os.path.abspath(a[1])
            if c_e_wine() and fidato(p) and visibile(p):
                prepara()
                r = esegui(_comando(p), dove=os.path.dirname(p))
                if r["codice"]:
                    raise Errore(trad("«%s» si è chiuso appena aperto. Riprova; se succede ancora, con Wine non funziona.") % nome_da_file(p))
                return 0
            return finestra(p)
        if cmd == "install" and len(a) >= 2:
            return installa_store(a[1], a[a.index("--name") + 1] if "--name" in a else nome_da_file(a[1]))
        if cmd == "voce" and len(a) >= 2:
            avvia_voce(a[1])
            return 0
        if cmd == "cartella" and len(a) >= 2:
            p = trova(a[1])
            if not p or not p["cartella"]:
                raise Errore(trad("Non trovo la cartella di questo programma."))
            subprocess.Popen(["xdg-open", p["cartella"]], start_new_session=True)
            return 0
        if cmd == "disinstalla" and len(a) >= 2:
            return finestra("--togli", a[1])
        if cmd in ("_apri", "_togli") and len(a) >= 2:
            return figlio(cmd, a[1])
        if cmd == "apps":
            print(json.dumps(programmi(), ensure_ascii=False))
            return 0
        if cmd == "remove" and len(a) >= 2:
            return rimuovi_nome(a[1])
        if cmd == "sincronizza":
            if c_e_wine() and pronto():
                prepara()
            sincronizza()
            return 0
        if cmd == "configura":
            prepara()
            esegui(["wine", "winecfg"])
            return 0
    except Errore as e:
        print(e, file=sys.stderr)
        avvisa(trad("Programmi Windows"), str(e), "dialog-warning")
        return 1
    print("wine=%s\nambiente=%s\nprogrammi=%d" % ("si" if c_e_wine() else "no", "pronto" if pronto() else "da creare", len(programmi()) if pronto() else 0))
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main(sys.argv[1:]) or 0)
