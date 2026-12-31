"""Il telefono visto dal PC: messaggi, contatti, batteria, schermo e controllo, dentro la finestra «Telefono».

I messaggi dell'iPhone passano da BlueFerry (servizio a parte, via D-Bus), lo schermo da mochaglass-iphonepad,
Android da KDE Connect e scrcpy. Qui non si salva niente e non si scrive nei registri il contenuto dei messaggi.

  python3 tools/telefono.py stato     righe chiave=valore per le Impostazioni rapide
"""
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
BF = "io.weirdware.BlueFerry"
BF_POSTO = "/io/weirdware/BlueFerry"
MSG = BF + ".Messages1"
KC = "org.kde.kdeconnect"
MIO = "org.cristiano.Telefono"                       # una finestra sola
CLIENTE = BF + ".Client"                             # chi apre i messaggi quando si tocca un avviso di BlueFerry
IPHONE = "mochaglass-iphonepad.service"
INSTALLA = os.path.join(HOME, ".local/share/mochaglass-fixes/messaggi-iphone.sh")
ATTESA_ANDROID = 120
ATTESA_SCRCPY = 2.5


class Guasto(Exception):
    """Una chiamata non riuscita. `tipo` è l'ultima parte del nome dell'errore."""
    def __init__(self, tipo=""):
        super().__init__(tipo)
        self.tipo = tipo


# ------------------------------------------------------------------ D-Bus
def _bus(sistema=False):
    from gi.repository import Gio
    return Gio.bus_get_sync(Gio.BusType.SYSTEM if sistema else Gio.BusType.SESSION, None)


def chiama(nome, posto, interfaccia, metodo, firma="", valori=(), sistema=False, avvia=False, attesa=8000):
    """Una chiamata D-Bus. Di norma non accende servizi spenti: guardare lo stato non deve avviare niente."""
    from gi.repository import Gio, GLib
    try:
        r = _bus(sistema).call_sync(nome, posto, interfaccia, metodo, GLib.Variant("(%s)" % firma, tuple(valori)) if firma else None, None,
                                    Gio.DBusCallFlags.NONE if avvia else Gio.DBusCallFlags.NO_AUTO_START, attesa, None)
    except GLib.Error as e:
        raise Guasto((Gio.DBusError.get_remote_error(e) or "").rsplit(".", 1)[-1])
    v = r.unpack()
    return v[0] if len(v) == 1 else v


def proprieta(nome, posto, interfaccia, chiave, sistema=False):
    return chiama(nome, posto, "org.freedesktop.DBus.Properties", "Get", "ss", (interfaccia, chiave), sistema)


def bf(metodo, firma="", *valori, interfaccia=MSG, attesa=20000):
    return chiama(BF, BF_POSTO, interfaccia, metodo, firma, valori, attesa=attesa)


# ------------------------------------------------------------------ iPhone
def _conf(nome):
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"), nome)


def _abbinato():
    """L'indirizzo dell'iPhone scelto in BlueFerry, o «»."""
    try:
        with open(_conf("blueferry/local.env")) as f:
            m = re.search(r"^BLUEFERRY_MAC=['\"]?([0-9A-Fa-f:]{17})", f.read(), re.M)
        return m.group(1).upper() if m else ""
    except OSError:
        return ""


def _nome_bluetooth(mac):
    try:
        return proprieta("org.bluez", "/org/bluez/hci0/dev_" + mac.replace(":", "_"), "org.bluez.Device1", "Alias", sistema=True)
    except Guasto:
        return "iPhone"


def legato(mac):
    """Il Bluetooth del PC ha già un abbinamento con questo telefono."""
    try:
        return bool(proprieta("org.bluez", "/org/bluez/hci0/dev_" + mac.replace(":", "_"), "org.bluez.Device1", "Paired", sistema=True))
    except Guasto:
        return False


def rispetta_avvisi():
    """Chi non vuole gli avvisi delle app dell'iPhone ha il file «iphone-avvisi-spenti»: abbinare di nuovo li riaccende, qui si rispengono."""
    env = _conf("blueferry/local.env")
    try:
        if not os.path.exists(_conf("mochaglass/iphone-avvisi-spenti")):
            return
        with open(env) as f:
            testo = f.read()
        nuovo = re.sub(r"^BLUEFERRY_ANCS_ENABLED=true$", "BLUEFERRY_ANCS_ENABLED=false", testo, flags=re.M)
        if nuovo == testo:
            return
        with open(os.open(env + ".mocha", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(nuovo)
        os.replace(env + ".mocha", env)
    except OSError:
        return
    subprocess.run(["systemctl", "--user", "restart", "blueferry.service"], capture_output=True)


def attivo(unita):
    return subprocess.run(["systemctl", "--user", "is-active", "-q", unita]).returncode == 0


def iphone():
    """Lo stato del collegamento Bluetooth, senza niente di personale oltre al nome."""
    mac = _abbinato()
    out = {"motore": bool(shutil.which("blueferry")), "puoInstallare": os.path.exists(INSTALLA), "abbinato": bool(mac), "nome": "iPhone", "qui": False, "batteria": -1,
           "messaggi": False, "contatti": False, "permesso": False, "audio": "", "bloccato": False, "acceso": False}
    if not out["motore"] or not mac:
        out["abbinato"] = out["abbinato"] and out["motore"]
        return out
    out["nome"] = _nome_bluetooth(mac)
    try:
        s = json.loads(bf("GetStatus"))
    except (Guasto, ValueError):
        return out
    out.update(acceso=True, qui=bool(s.get("bredr")), messaggi=bool(s.get("map")), contatti=bool(s.get("pbap")),
               permesso=bool(s.get("map")) or "message-notifications" in (s.get("verified_iphone_setup") or []),   # l'iPhone l'ha già dato
               bloccato=s.get("storage_state") not in (None, "ready"), audio=s.get("phone_audio_route") or "")
    b = s.get("phone_battery_level")
    if out["qui"] and isinstance(b, int) and 0 <= b <= 100:
        out["batteria"] = b
    return out


# ------------------------------------------------------------------ KDE Connect (Android; l'iPhone solo con la sua app aperta)
def kdeconnect():
    """Il primo telefono abbinato, meglio se raggiungibile."""
    vuoto = {"id": "", "nome": "", "tipo": "", "qui": False, "batteria": -1, "carica": False, "android": False}
    try:
        tutti = chiama(KC, "/modules/kdeconnect", KC + ".daemon", "devices", "bb", (False, True))
        vicini = set(chiama(KC, "/modules/kdeconnect", KC + ".daemon", "devices", "bb", (True, True)))
    except Guasto:
        return vuoto
    for i in sorted(tutti, key=lambda x: x not in vicini):
        p = "/modules/kdeconnect/devices/" + i
        def leggi(k, sotto="", altro=None):
            try:
                return proprieta(KC, p + ("/" + sotto if sotto else ""), KC + ".device" + ("." + sotto if sotto else ""), k)
            except Guasto:
                return altro
        tipo = leggi("type", altro="")
        if tipo not in ("phone", "smartphone", "tablet"):
            continue
        nome = leggi("name", altro=trad("Telefono"))
        b = leggi("charge", "battery", -1) if i in vicini else -1
        return {"id": i, "nome": nome, "tipo": tipo, "qui": i in vicini, "batteria": b if isinstance(b, int) else -1,
                "carica": bool(leggi("isCharging", "battery", False)) if i in vicini else False,
                "android": not re.search(r"iphone|ipad", nome, re.I)}
    return vuoto


# ------------------------------------------------------------------ messaggi
def conversazioni(limite=60):
    """Le conversazioni come servono alla finestra: niente numeri, tranne dove il nome manca."""
    out = []
    for t in json.loads(bf("ListThreads", "u", limite)):
        m = [{"testo": x.get("body") or "", "mio": bool(x.get("outgoing")), "da": x.get("sender") or "", "quando": x.get("timestamp") or "",
              "segno": x.get("handle") or ""} for x in t.get("messages", [])]
        ultimo = m[-1] if m else {"testo": "", "mio": False, "quando": ""}
        out.append({"chiave": t["key"], "nome": t.get("name") or trad("Sconosciuto"), "gruppo": bool(t.get("is_group")), "nuovi": bool(t.get("unread")),
                    "risponde": bool(t.get("reply_ready")) and not t.get("is_group"), "ultimo": ((trad("Tu: ") if ultimo["mio"] else "") + " ".join(ultimo["testo"].split()))[:160],
                    "quando": ultimo["quando"], "messaggi": m})
    return out


def frase(e):
    """Cosa dire quando un messaggio non parte."""
    forse = trad("Non so se è partito: guarda sull'iPhone prima di rimandarlo")
    return {"SendOutcomeUnknown": forse, "": forse, "NoReply": forse, "Timeout": forse, "TimedOut": forse, "Disconnected": forse,      # tempo scaduto o BlueFerry caduto a metà
            "NotReady": trad("L'iPhone non è collegato. Avvicinalo e riprova."),
            "RateLimited": trad("Troppi messaggi in poco tempo: aspetta un minuto"),
            "InvalidArgs": trad("Questo destinatario non va bene")}.get(e.tipo, trad("Il messaggio non è partito. Riprova."))


# ------------------------------------------------------------------ Android: schermo e controllo con scrcpy
def servizi_adb(testo, tipo):
    """[(nome, indirizzo)] da «adb mdns services»."""
    out = []
    for riga in testo.splitlines():
        c = riga.split()
        if len(c) >= 3 and tipo in c[-2] and re.fullmatch(r"[0-9.]+:\d+", c[-1]):
            out.append((c[0], c[-1]))
    return out


def adb(*a, attesa=15):
    try:
        r = subprocess.run(["adb", *a], capture_output=True, text=True, timeout=attesa)
        return r.stdout + r.stderr
    except (OSError, subprocess.TimeoutExpired):
        return ""


def pronti_adb():
    """(telefoni pronti, qualcuno aspetta il permesso sullo schermo)"""
    righe = [r.split("\t") for r in adb("devices").splitlines() if "\t" in r]
    return [r[0] for r in righe if r[1].strip() == "device"], any(r[1].strip() == "unauthorized" for r in righe)


def collega_adb():
    """Un telefono pronto: col cavo, o già abbinato nella rete. -> (nome o «», frase)"""
    si, chiede = pronti_adb()
    if not si and not chiede:
        for _, dove in servizi_adb(adb("mdns", "services"), "_adb-tls-connect"):
            adb("connect", dove, attesa=8)
        si, chiede = pronti_adb()
    if si:
        return si[0], ""
    return "", trad("Sul telefono tocca «Consenti» e riprova") if chiede else ""


def codice_adb():
    """Il codice da inquadrare con «Accoppia dispositivo con codice QR» di Android: vale per una volta sola."""
    nome, chiave = "mocha-" + secrets.token_hex(4), secrets.token_hex(6)
    return nome, chiave, "WIFI:T:ADB;S:%s;P:%s;;" % (nome, chiave)


def aspetta_adb(nome, chiave, fermo, pausa=1.5, limite=ATTESA_ANDROID):
    """Aspetta che il telefono inquadri il codice, poi lo abbina e lo collega. -> nome del telefono o «»."""
    fine = time.monotonic() + limite
    while time.monotonic() < fine and not fermo():
        for n, dove in servizi_adb(adb("mdns", "services"), "_adb-tls-pairing"):
            if n == nome and "Successfully paired" in adb("pair", dove, chiave):
                for _ in range(8):
                    if fermo():
                        return ""
                    s, _frase = collega_adb()
                    if s:
                        return s
                    time.sleep(pausa)
                return ""
        time.sleep(pausa)
    return ""


def apri_scrcpy(seriale):
    """True se dopo un paio di secondi la finestra è ancora in piedi."""
    p = subprocess.Popen(["scrcpy", "-s", seriale, "--window-title", trad("Telefono Android")], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        p.wait(ATTESA_SCRCPY)
        return False
    except subprocess.TimeoutExpired:
        return True


# ------------------------------------------------------------------ riassunto per le Impostazioni rapide
def riassunto():
    i, k = iphone(), kdeconnect()
    una = lambda s: " ".join(str(s).split())
    out = {"kcid": k["id"], "kcname": k["nome"], "kctype": k["tipo"], "kcreach": str(k["qui"]).lower(), "kcbat": k["batteria"], "kccharging": str(k["carica"]).lower(),
           "tel": "si" if i["abbinato"] or k["id"] else "", "telbt": "si" if i["qui"] else "", "telnome": una(i["nome"] if i["abbinato"] else k["nome"]),
           "telbat": i["batteria"] if i["batteria"] >= 0 else k["batteria"], "telmsg": "si" if i["messaggi"] else "", "telmotore": "si" if i["motore"] and i["abbinato"] else "",
           "telandroid": "si" if k["android"] and not i["abbinato"] else ""}
    if i["messaggi"]:
        try:
            c = conversazioni(12)
            out["telnuovi"] = sum(1 for x in c if x["nuovi"])
            if c:
                out["telda"], out["teltesto"], out["telchiave"] = una(c[0]["nome"]), una(c[0]["ultimo"])[:120], una(c[0]["chiave"])
        except (Guasto, ValueError, KeyError):
            pass
    return out


# ------------------------------------------------------------------ la parte della finestra
def crea(vista="", segno=""):
    """L'oggetto `tel` per Telefono.qml."""
    from PySide6.QtCore import QObject, Signal, Slot

    class Tel(QObject):
        stato = Signal("QVariantMap")
        conversazioni = Signal("QVariantList")
        contatti = Signal("QVariantList")
        esito = Signal(str, bool)
        mandato = Signal(bool)
        abbina = Signal("QVariantMap")
        android = Signal("QVariantMap")
        apri = Signal(str, str)                               # vista, conversazione

        def __init__(self):
            super().__init__()
            self.fila, self.aiuto, self.giro_android, self.giro_abbina = ThreadPoolExecutor(6), None, 0, 0
            self.da_aprire = (vista, segno)
            threading.Thread(target=self._ascolta, daemon=True).start()

        def _fai(self, f, *a):
            def giro():
                try:
                    f(*a)
                except Exception as e:                        # mai il contenuto nei registri, solo il tipo
                    print("telefono:", type(e).__name__, getattr(e, "tipo", ""), file=sys.stderr)
            self.fila.submit(giro)

        def _ascolta(self):
            """Novità di BlueFerry, e richieste di apertura da un avviso o da un secondo avvio."""
            from gi.repository import Gio, GLib
            c = GLib.MainContext()
            c.push_thread_default()
            try:
                bus = _bus()
            except GLib.Error:
                return
            bus.signal_subscribe(BF, BF + ".Events1", None, BF_POSTO, None, Gio.DBusSignalFlags.NONE, lambda *a: self._novita(a[4]))
            info = Gio.DBusNodeInfo.new_for_xml("""<node><interface name="%s"><method name="OpenMessage"><arg type="s" direction="in"/><arg type="s" direction="in"/></method>
                <method name="Dial"><arg type="s" direction="in"/><arg type="s" direction="in"/></method></interface>
                <interface name="%s"><method name="Apri"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/></method></interface></node>""" % (CLIENTE, MIO))

            def chiamata(_c, _da, _posto, _inter, metodo, par, inv):
                v = par.unpack()
                inv.return_value(None)
                if metodo == "Dial":
                    return
                os.environ["XDG_ACTIVATION_TOKEN"] = v[-1]
                if metodo == "OpenMessage":
                    self._fai(self._apri, "messaggi", v[0])
                else:
                    self._fai(self._apri, v[0], v[1])
            bus.register_object("/io/weirdware/BlueFerry/Client", info.interfaces[0], chiamata, None, None)
            bus.register_object("/org/cristiano/Telefono", info.interfaces[1], chiamata, None, None)
            Gio.bus_own_name_on_connection(bus, MIO, Gio.BusNameOwnerFlags.NONE, None, None)
            Gio.bus_own_name_on_connection(bus, CLIENTE + ".Qt", Gio.BusNameOwnerFlags.DO_NOT_QUEUE, None, None)
            GLib.MainLoop.new(c, False).run()

        def _novita(self, quale):
            if quale == "HistoryChanged":
                self._fai(self._leggi)
            elif quale == "StatusChanged":
                self._fai(self._stato)

        def _apri(self, v, s):
            chiave = ""
            if s:
                try:
                    chiave = next((c["chiave"] for c in conversazioni() if s == c["chiave"] or any(m["segno"] == s for m in c["messaggi"])), "")
                except (Guasto, ValueError):
                    pass
            self.apri.emit(v, chiave)

        def _stato(self):
            i, k = iphone(), kdeconnect()
            if i["permesso"] and i["contatti"]:              # abbinamento finito: solo ora si può riavviare BlueFerry
                rispetta_avvisi()
            self.stato.emit(dict(i, kc=k, schermo=bool(shutil.which("uxplay")) and os.path.exists(os.path.join(HOME, ".config/systemd/user", IPHONE)), aperto=attivo(IPHONE),
                                 scrcpy=bool(shutil.which("scrcpy") and shutil.which("adb"))))

        def _leggi(self):
            try:
                self.conversazioni.emit(conversazioni())
            except (Guasto, ValueError):
                self.conversazioni.emit([])

        @Slot()
        def pronta(self):
            """La finestra è in piedi: stato, messaggi e, se serve, la conversazione richiesta."""
            def giro():
                self._stato()
                self._leggi()
                if self.da_aprire[0]:
                    self._apri(*self.da_aprire)
            self._fai(giro)

        @Slot()
        def aggiorna(self):
            self._fai(self._stato)

        @Slot(str)
        def letta(self, chiave):
            self._fai(lambda: bf("MarkThreadRead", "s", chiave))

        @Slot(str, str)
        def rispondi(self, chiave, testo):
            self._manda("SendToThread", "ssb", chiave, testo, False)

        @Slot(str, str)
        def scrivi(self, indirizzo, testo):
            self._manda("Send", "ss", indirizzo, testo)

        def _manda(self, metodo, firma, *v):
            def giro():
                try:
                    bf(metodo, firma, *v, attesa=60000)
                    self.mandato.emit(True)
                    self._leggi()
                except Guasto as e:
                    self.mandato.emit(False)
                    self.esito.emit(frase(e), False)
            threading.Thread(target=giro, daemon=True).start()             # fuori dalla fila: un messaggio non aspetta altri lavori

        @Slot(str)
        def cerca(self, testo):
            def giro():
                try:
                    self.contatti.emit([{"nome": c.get("name") or c.get("address", ""), "indirizzo": c.get("address", "")} for c in json.loads(bf("FindContacts", "s", testo))][:30])
                except (Guasto, ValueError):
                    self.contatti.emit([])
            self._fai(giro)

        @Slot(bool)
        def audio(self, sul_pc):
            def giro():
                try:
                    bf("SetPhoneAudioRoute", "s", "pc" if sul_pc else "phone", interfaccia=BF + ".Media1")
                except Guasto:
                    self.esito.emit(trad("Non riesco a spostare l'audio adesso"), False)
                self._stato()
            self._fai(giro)

        @Slot()
        def riprova(self):
            """L'iPhone è lontano, o la cassaforte dei messaggi è chiusa."""
            def giro():
                try:
                    if iphone()["bloccato"]:
                        bf("UnlockStorage", attesa=120000)
                    bf("ReconnectPhone")
                except Guasto:
                    self.esito.emit(trad("Non trovo l'iPhone. Avvicinalo e accendi il suo Bluetooth."), False)
                time.sleep(2)
                self._stato()
            self._fai(giro)

        @Slot(str)
        def kc(self, cosa):
            """«ring» lo fa squillare, «clip» gli manda gli appunti."""
            def giro():
                i = kdeconnect()["id"]
                r = subprocess.run(["kdeconnect-cli", "-d", i, {"ring": "--ring", "clip": "--send-clipboard"}[cosa]], capture_output=True)
                ok = r.returncode == 0
                self.esito.emit((trad("Sta squillando") if cosa == "ring" else trad("Appunti mandati")) if ok else trad("Il telefono non risponde"), ok)
            self._fai(giro)

        # ---- abbinamento Bluetooth
        @Slot()
        def cercaTelefoni(self):
            self.fermaAbbina()
            mio = self.giro_abbina
            self.abbina.emit({"fase": "cerco"})

            def giro():
                r = subprocess.run(["blueferry", "pairing-devices-json", "--scan-seconds", "15"], capture_output=True, text=True)
                try:
                    v = json.loads(r.stdout.strip().splitlines()[-1])
                except (ValueError, IndexError):
                    v = {}
                if mio != self.giro_abbina:                   # nel frattempo sei tornato indietro
                    return
                if not isinstance(v, list):
                    self.abbina.emit({"fase": "errore", "frase": trad("Non riesco a cercare. Controlla che il Bluetooth del PC sia acceso.")})
                elif not v:
                    self.abbina.emit({"fase": "errore", "frase": trad("Non trovo l'iPhone. Tieni aperto Impostazioni › Bluetooth e riprova.")})
                else:
                    self.abbina.emit({"fase": "trovati", "telefoni": [{"mac": x.get("mac", ""), "nome": x.get("name") or "iPhone"} for x in v]})
            self._fai(giro)

        @Slot(str)
        def abbinaTelefono(self, mac):
            self.fermaAbbina()
            mio = self.giro_abbina
            self.abbina.emit({"fase": "attesa"})

            def giro():
                if mio != self.giro_abbina:
                    return
                cmd, prima = ["blueferry", "pairing-complete", mac, "--interactive-agent"], _abbinato()
                if prima == mac.upper() or legato(mac):
                    # lo stesso iPhone di nuovo: BlueFerry 0.9.1 lo toglierebbe e poi non lo troverebbe più. Si toglie prima, e si ricerca
                    self.abbina.emit({"fase": "attesa", "frase": trad("Tolgo il vecchio abbinamento e cerco di nuovo l'iPhone. Può metterci un minuto.")})
                    subprocess.run(["blueferry", "pairing-forget", mac, "--interactive-approval"], input="yes\n", capture_output=True, text=True)
                    prima = ""
                    for _ in range(3):
                        if mio != self.giro_abbina:
                            return
                        r = subprocess.run(["blueferry", "pairing-devices-json", "--scan-seconds", "15"], capture_output=True, text=True)
                        if mac.upper() in r.stdout.upper():
                            break
                    else:
                        if mio == self.giro_abbina:
                            self._stato()
                            self.abbina.emit({"fase": "errore", "frase": trad("Non trovo più l'iPhone. In Impostazioni › Bluetooth tocca ⓘ accanto a questo PC, poi «Dissocia», resta lì e riprova.")})
                        return
                    if mio != self.giro_abbina:
                        return
                    self.abbina.emit({"fase": "attesa"})
                if prima:
                    cmd += ["--replace-saved-mac", prima]
                p = self.aiuto = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
                bene = False
                if mio != self.giro_abbina:
                    p.terminate()
                try:
                    for riga in p.stdout:
                        if mio != self.giro_abbina:
                            break
                        try:
                            e = json.loads(riga)
                        except ValueError:
                            continue
                        if e.get("event") == "confirmation" and e.get("purpose") == "bind":
                            self._di("yes")                       # l'hai già scelto tu dall'elenco
                        elif e.get("event") == "confirmation":
                            self.abbina.emit({"fase": "codice", "codice": e.get("passkey", ""), "chiede": True})
                        elif e.get("event") == "display":
                            self.abbina.emit({"fase": "codice", "codice": e.get("passkey", ""), "chiede": False})
                        elif "ok" in e:
                            bene = bool(e["ok"])
                finally:
                    try:
                        p.wait(5)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()
                    if self.aiuto is p:
                        self.aiuto = None
                self._stato()
                if mio != self.giro_abbina:
                    return
                self.abbina.emit({"fase": "permessi"} if bene else
                                 {"fase": "errore", "frase": trad("L'abbinamento non è riuscito. Sull'iPhone tocca ⓘ accanto a questo PC, poi «Dissocia», e riprova.")})
            self._fai(giro)

        @Slot()
        def fermaAbbina(self):
            """«Indietro»: l'abbinamento a metà si chiude, così si può ricominciare."""
            self.giro_abbina += 1
            p, self.aiuto = self.aiuto, None
            if p:
                p.terminate()

        def chiudi(self):
            """La finestra si è chiusa."""
            self.fermaAbbina()
            self.fermaAndroid()
            self.fila.shutdown(wait=False, cancel_futures=True)

        def _di(self, parola):
            p = self.aiuto
            try:
                if p:
                    p.stdin.write(parola + "\n")
                    p.stdin.flush()
            except (OSError, ValueError):
                pass

        @Slot(bool)
        def conferma(self, uguale):
            if uguale:
                self.abbina.emit({"fase": "attesa"})
            self._di("yes" if uguale else "no")

        @Slot()
        def installa(self):
            """BlueFerry chiede la password in un terminale: la scrive chi usa il PC."""
            t = next((x for x in ("konsole", "kitty", "xterm") if shutil.which(x)), None)
            if t and os.path.exists(INSTALLA):
                subprocess.Popen([t, *([] if t == "kitty" else ["-e"]), "bash", "-c", trad('bash "$0"; read -rp "Premi Invio per chiudere"'), INSTALLA], start_new_session=True)

        # ---- schermo
        @Slot()
        def schermo(self):
            def giro():
                subprocess.run(["systemctl", "--user", "start", IPHONE], capture_output=True)
                time.sleep(1.5)
                if not attivo(IPHONE):
                    self.esito.emit(trad("Lo schermo non si è aperto. Riprova."), False)
                self._stato()
            self._fai(giro)

        @Slot()
        def schermoAndroid(self):
            """Apre scrcpy, o dice che cosa manca."""
            if not (shutil.which("scrcpy") and shutil.which("adb")):
                self.android.emit({"fase": "manca"})
                return
            self.android.emit({"fase": "cerco"})

            def giro():
                s, f = collega_adb()
                if s:
                    self._apri_android(s)
                elif f:
                    self.android.emit({"fase": "errore", "frase": f})
                else:
                    self._codice_android()
            self._fai(giro)

        def _apri_android(self, s):
            self.android.emit({"fase": "aperto"} if apri_scrcpy(s) else {"fase": "errore", "frase": trad("Lo schermo si è chiuso subito. Sblocca il telefono e riprova.")})

        def _codice_android(self):
            self.giro_android += 1
            mio = self.giro_android
            nome, chiave, url = codice_adb()
            self.android.emit({"fase": "codice", "url": url})
            s = aspetta_adb(nome, chiave, lambda: mio != self.giro_android)
            if mio != self.giro_android:
                return
            if s:
                self._apri_android(s)
            else:
                self.android.emit({"fase": "errore", "frase": trad("Non ho visto il telefono. Controlla che sia nella stessa rete e riprova.")})

        @Slot()
        def fermaAndroid(self):
            self.giro_android += 1

        @Slot()
        def installaAndroid(self):
            self.android.emit({"fase": "installo"})

            def giro():
                r = subprocess.run(["pkexec", "dnf", "-y", "install", "scrcpy", "android-tools"], capture_output=True)
                self._stato()
                if r.returncode == 0:
                    self.schermoAndroid()
                else:
                    self.android.emit({"fase": "errore", "frase": trad("scrcpy non è stato installato. Riprova e scrivi la password quando la chiede.")})
            self._fai(giro)

    return Tel()


def gia_aperta(vista, segno):
    """Se «Telefono» è già aperto lo porta davanti."""
    try:
        chiama(MIO, "/org/cristiano/Telefono", MIO, "Apri", "sss", (vista, segno, os.environ.get("XDG_ACTIVATION_TOKEN", "")), attesa=3000)
        return True
    except Guasto:
        return False


if __name__ == "__main__":
    if sys.argv[1:] == ["stato"]:
        for k, v in riassunto().items():
            print("%s=%s" % (k, v))
