"""«Perché non si apre»: un'app si chiude appena avviata, e Mocha OS dice il motivo.

KDE avvia ogni app come unità di systemd («app-<id>@….service»). Quando una finisce con un errore nei primi
secondi, l'isola legge il suo registro, lo confronta con i casi noti (diagnosi) e mostra una scheda.
    mt.py perche            i dettagli dell'ultima app che non si è aperta
"""
import json
import os
import re
import shlex
import subprocess
import time

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

FILE = os.path.join(core.HOME, ".local/state/mochaglass-tools/perche.json")
FALLITA = "d9b373ed55a64feb8242e02dbe79a49c"      # systemd: «Failed with result …»
AVVIATA = "39f53479d3a045ac8e11786248231fbf"      # systemd: «Started …»
PRESTO = 12                                       # oltre questi secondi l'app si era aperta: non è affar nostro


# ------------------------------------------------------------------ logica (testata)
def id_app(unita):
    """«app-org.kde.gwenview@af12.service» -> «org.kde.gwenview»; None se non è un'app aperta da te."""
    m = re.fullmatch(r"app-(?:flatpak-|gnome-|kde-)?(.+)@([0-9a-f]{16,})\.service", unita or "")
    return re.sub(r"\\x([0-9a-f]{2})", lambda x: chr(int(x.group(1), 16)), m.group(1)) if m else None


def diagnosi(nome, esito, stato, righe):
    """-> {motivo, aiuto, ripara, dato}. ripara: libreria | flatpak | spazio | driver | "" (nessuna riparazione sicura)."""
    testo = "\n".join(righe)

    def r(motivo, aiuto="", ripara="", dato="", tecnico=""):
        return {"motivo": motivo, "aiuto": aiuto, "ripara": ripara, "dato": dato, "tecnico": tecnico}
    if esito == "oom-kill":
        return r(trad("La memoria era piena"), trad("Il sistema ha chiuso %s per non bloccarsi. Chiudi qualcosa e riprova.") % nome)
    if re.search(r"No space left on device|Disk quota exceeded", testo, re.I):
        return r(trad("Il disco è pieno"), trad("Libera un po' di spazio e riprova."), "spazio")
    m = re.search(r"([\w.+-]+\.so[\w.]*): cannot open shared object file", testo)
    if m:
        if m.group(1).startswith("libfuse.so.2"):
            return r(trad("Manca un pezzo"), trad("Serve alle app in un file solo, le AppImage. Posso installarlo da Fedora e riaprire %s. Ti chiederò la password.") % nome,
                     "libreria", m.group(1), trad("Manca FUSE (%s)") % m.group(1))
        return r(trad("Manca un pezzo"), trad("Posso installarlo e riaprire %s. Ti chiederò la password.") % nome, "libreria", m.group(1), trad("Manca la libreria ") + m.group(1))
    m = re.search(r"(?:runtime/|runtime )([\w.-]+)[^\n]*not installed", testo)
    if m:
        return r(trad("Manca un pezzo"), trad("È la base su cui gira %s. Posso scaricarla di nuovo e riaprire tutto.") % nome, "flatpak", tecnico=trad("Manca la base Flatpak ") + m.group(1))
    m = re.search(r"(?:undefined symbol|version [`'][^']+' not found)", testo)
    if m:
        return r(trad("Un aggiornamento è rimasto a metà"), trad("Le parti di %s non vanno d'accordo. Aggiorna tutto e riavvia.") % nome, tecnico=trad("Versioni diverse fra programma e librerie"))
    m = re.search(r"(?:ModuleNotFoundError|ImportError): No module named '([^']+)'", testo)
    if m:
        return r(trad("Manca un pezzo"), trad("Questo non so ancora aggiungerlo da solo: puoi chiedere a Mocha AI come fare."), tecnico=trad("Manca il modulo Python ") + m.group(1))
    if re.search(r"VK_ERROR_|Failed to create (?:GL|OpenGL|EGL|Vulkan)|eglInitialize.*fail|no (?:suitable )?vulkan|failed to load driver", testo, re.I):
        return r(trad("Non riesce a usare la scheda video"), trad("Di solito è il driver: lo controllo in Driver."), "driver")
    if str(stato) == "203":
        return r(trad("Il programma non c'è più"), trad("L'icona è rimasta, ma il file che apre è stato tolto o spostato."))
    if re.search(r"could not connect to display|Could not load the Qt platform plugin|cannot open display", testo, re.I):
        return r(trad("Non riesce ad aprire la finestra"), trad("Non trova lo schermo. Spesso basta uscire e rientrare."))
    if re.search(r"Address already in use|already running|SingletonLock|database is locked", testo, re.I):
        return r(trad("Risulta già aperta"), trad("Forse è rimasta una copia nascosta. Chiudila da «Perché è lento?»."))
    if re.search(r"Permission denied", testo):
        return r(trad("Non ha il permesso di aprire un suo file"), trad("Nei dettagli c'è quale."))
    if esito in ("core-dump", "signal"):
        return r(trad("Si è bloccata mentre partiva"), trad("È un errore del programma. Riprova, o guarda i dettagli."))
    return r(trad("Si è chiusa con un errore"), trad("Nei dettagli c'è quello che ha scritto prima di chiudersi."))


def da_segnalare(app, esito, stato, durata, altre, ultime, adesso):
    """Solo app aperte da te, chiuse subito, senza un'altra copia già aperta, e senza ripetersi."""
    if not app or durata is None or durata > PRESTO or app in altre:
        return False
    if esito == "signal" and str(stato) in ("9", "15", "2"):        # chiusa apposta
        return False
    return adesso - ultime.get(app, 0) > 20


# ------------------------------------------------------------------ dati
def _righe(*args):
    out = subprocess.run(["journalctl", "--user", "--no-pager", "-o", "json"] + list(args), capture_output=True, text=True, timeout=15).stdout
    for riga in out.splitlines():
        try:
            yield json.loads(riga)
        except ValueError:
            pass


def _testo(d):
    m = d.get("MESSAGE")
    return bytes(m).decode("utf-8", "replace") if isinstance(m, list) else str(m or "")


def info_app(app):
    """Nome, icona e tipo dal file .desktop."""
    try:
        from gi.repository import GioUnix
        d = GioUnix.DesktopAppInfo.new(app + ".desktop")
        ic = d.get_icon()
        return {"nome": d.get_name(), "icona": ic.to_string() if ic else "application-x-executable",
                "flatpak": d.get_string("X-Flatpak") or "", "file": d.get_filename()}
    except Exception:
        return {"nome": app.split(".")[-1].capitalize(), "icona": "application-x-executable", "flatpak": "", "file": ""}


def esamina(ev, ultime):
    """Dall'evento di systemd alla scheda (o None)."""
    unita = ev.get("USER_UNIT", "")
    app = id_app(unita)
    if not app:
        return None
    fine = int(ev.get("__REALTIME_TIMESTAMP", 0)) / 1e6
    inizio, stato, righe = None, "", []
    for d in _righe("-n", "300", "USER_UNIT=" + unita, "+", "_SYSTEMD_USER_UNIT=" + unita):
        if d.get("MESSAGE_ID") == AVVIATA:
            inizio = int(d["__REALTIME_TIMESTAMP"]) / 1e6
        stato = d.get("EXIT_STATUS") or stato
        if d.get("SYSLOG_IDENTIFIER") not in ("systemd", "systemd-coredump"):
            righe += _testo(d).splitlines()
    if inizio is None and stato == "203":                 # il programma non è mai partito
        inizio = fine
    vive = subprocess.run(["systemctl", "--user", "list-units", "--plain", "--no-legend", "--state=active", "app-*"],
                          capture_output=True, text=True, timeout=5).stdout.split("\n")
    altre = {id_app(v.split()[0]) for v in vive if v.strip()}
    if not da_segnalare(app, ev.get("UNIT_RESULT", ""), stato, None if inizio is None else fine - inizio, altre, ultime, time.time()):
        return None
    ultime[app] = time.time()
    i = info_app(app)
    s = dict(diagnosi(i["nome"], ev.get("UNIT_RESULT", ""), stato, righe[-200:]), app=app, quando=int(fine), registro=righe[-60:], **i)
    core.save_json(FILE, s)
    return s


def segui(quando_succede):
    """Resta in ascolto (thread dell'isola): costa niente finché nessuna app fallisce."""
    ultime = {}
    while True:
        p = subprocess.Popen(["journalctl", "--user", "-f", "-n", "0", "-o", "json", "MESSAGE_ID=" + FALLITA],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for riga in p.stdout:
            try:
                time.sleep(0.4)                          # le ultime righe dell'app arrivano un attimo dopo
                s = esamina(json.loads(riga), ultime)
                if s:
                    quando_succede(s)
            except Exception as e:
                print("perché non si apre:", type(e).__name__, e, flush=True)
        p.wait()
        time.sleep(5)


ETICHETTE = {"libreria": trad("Ripara e riapri"), "flatpak": trad("Ripara e riapri"), "spazio": trad("Fai spazio"), "driver": trad("Apri Driver")}


def scheda(s):
    """La scheda per l'isola."""
    az = [{"id": "perche-ripara", "label": ETICHETTE[s["ripara"]]}] if s["ripara"] else [{"id": "perche-riprova", "label": trad("Riprova")}]
    return {"kind": "perche", "icon": s["icona"], "color": "", "label": s["nome"] + trad(" non si apre"), "sub": s["motivo"],
            "detail": s["app"], "durata": 14000, "sempre": True, "actions": az + [{"id": "perche-dettagli", "label": trad("Dettagli")}]}


def comando_ripara(s):
    """Il comando che ripara, o None. I permessi li chiede la finestra della password."""
    if s["ripara"] == "libreria" and re.fullmatch(r"[\w.+-]+", s["dato"]):
        return ["pkexec", "dnf", "install", "-y", "%s()(64bit)" % s["dato"]]
    if s["ripara"] == "flatpak" and re.fullmatch(r"[\w.-]+", s["flatpak"] or ""):
        return ["flatpak", "update", "-y", "--noninteractive", s["flatpak"]]
    return None


def ripara(s):
    """Ripara e riapre l'app. -> (riuscito, frase). Da chiamare fuori dal thread dell'interfaccia."""
    mt = ["python3", os.path.join(core.HERE, "mt.py")]
    if s["ripara"] in ("spazio", "driver"):
        subprocess.Popen(mt + ["pulizia" if s["ripara"] == "spazio" else "driver"], start_new_session=True)
        return True, ""
    cmd = comando_ripara(s)
    if not cmd:
        return False, trad("Qui non so riparare da solo")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode in (126, 127) and cmd[0] == "pkexec":
        return False, trad("Riparazione annullata")
    if r.returncode:
        return False, trad("Non trovo il pezzo che manca") if s["ripara"] == "libreria" else trad("Riparazione non riuscita")
    riprova(s)
    return True, trad("Ho riparato: riapro ") + s["nome"]


def riprova(s):
    subprocess.Popen(["kstart", "--application", s["app"]], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ultima():
    return core.load_json(FILE, None)


def main(cmd, args):
    from PySide6.QtCore import QObject, Signal, Slot
    s = ultima()
    if not s:
        core.osd(trad("Nessuna app con problemi"), "emblem-ok-symbolic")
        return 0

    class Api(QObject):
        esito = Signal(bool, str)

        @Slot(result="QVariantMap")
        def dati(self):
            return dict(s, quandoTesto=time.strftime("%H:%M", time.localtime(s["quando"])), pulsante=ETICHETTE.get(s["ripara"], ""),
                        comando=shlex.join(comando_ripara(s) or []))

        @Slot()
        def ripara(self):
            import threading
            threading.Thread(target=lambda: self.esito.emit(*ripara(s)), daemon=True).start()

        @Slot()
        def riprova(self):
            riprova(s)

        @Slot()
        def copia(self):
            subprocess.run(["wl-copy"], input="%s: %s\n\n%s\n" % (s["nome"], s.get("tecnico") or s["motivo"], "\n".join(s["registro"])), text=True)

        @Slot()
        def chiedi(self):
            subprocess.Popen(["python3", os.path.join(core.HERE, "mt.py"), "chiedi", trad("%s non si apre su Fedora con KDE. %s. Il suo registro dice:\n%s\n\n"
                              "Spiegami in parole semplici cosa succede e come risolvo. Non eseguire comandi.")
                              % (s["nome"], s.get("tecnico") or s["motivo"], "\n".join(s["registro"][-20:])[-2500:])], start_new_session=True)

    return core.run("Perche", Api())
