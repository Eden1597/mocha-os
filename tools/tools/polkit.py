"""Finestra della password di sistema di Mocha OS (agente polkit).

Sostituisce la finestra grigia di KDE: quando un programma chiede i permessi di amministratore
(installare, cambiare impostazioni di sistema…) compare una scheda di vetro al centro dello schermo.
Il controllo della password lo fa sempre polkit (polkit-agent-helper-1): qui si mostra solo la
domanda e si passa la risposta, senza salvarla da nessuna parte.

Due processi:
  mt.py password      l'agente, sempre attivo e leggero (solo GLib): parla con polkit e PAM;
  mt.py password-ui   la finestra (Qt/QML), avviata solo quando serve e chiusa dopo 2 minuti di riposo.
Si parlano con righe JSON su una pipe privata (stdin/stdout della finestra).

Se la registrazione presso polkit non riesce, l'agente esce con codice 3: il lanciatore
(mochaos-polkit-agent) avvia allora quello standard di KDE, così la password si può sempre dare.
"""
import grp
import json
import os
import pwd
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

PATH = "/org/mochaos/PolicyKit1/AuthenticationAgent"
XML = """<node><interface name="org.freedesktop.PolicyKit1.AuthenticationAgent">
 <method name="BeginAuthentication">
  <arg type="s" name="action_id" direction="in"/><arg type="s" name="message" direction="in"/>
  <arg type="s" name="icon_name" direction="in"/><arg type="a{ss}" name="details" direction="in"/>
  <arg type="s" name="cookie" direction="in"/><arg type="a(sa{sv})" name="identities" direction="in"/>
 </method>
 <method name="CancelAuthentication"><arg type="s" name="cookie" direction="in"/></method>
</interface></node>"""
RIPOSO_S = 120          # la finestra resta pronta per le richieste a raffica, poi si chiude
MT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mt.py")


def scegli_utente(identities, uid=None):
    """Dalla lista di identità di polkit, l'utente che deve scrivere la password.
    Preferisce l'utente collegato; i gruppi (es. wheel) vengono espansi nei loro membri."""
    uid = os.getuid() if uid is None else uid
    utenti = []
    for kind, det in identities:
        if kind == "unix-user":
            utenti.append(int(det.get("uid", -1)))
        elif kind == "unix-group":
            try:
                for nome in grp.getgrgid(int(det.get("gid", -1))).gr_mem:
                    try:
                        utenti.append(pwd.getpwnam(nome).pw_uid)
                    except KeyError:
                        pass
            except KeyError:
                pass
    if uid in utenti:
        return uid
    return utenti[0] if utenti else None


def programma(details):
    """Chi sta chiedendo il permesso, in parole: comando di pkexec o nome del processo."""
    cmd = details.get("command_line") or details.get("program")
    if cmd:
        return cmd
    pid = details.get("polkit.caller-pid")
    if pid:
        try:
            with open("/proc/%s/comm" % pid) as fh:
                return fh.read().strip()
        except OSError:
            pass
    return ""


def avatar(nome):
    for p in ("/var/lib/AccountsService/icons/" + nome, os.path.expanduser("~%s/.face.icon" % nome),
              os.path.expanduser("~%s/.face" % nome)):
        if os.path.isfile(p) and os.access(p, os.R_OK):
            return p
    return ""


def pulisci_prompt(testo):
    t = (testo or "").strip().rstrip(":").strip()
    return trad("Password") if t.lower() in ("", "password", "passwort", "mot de passe") else t


# ============================== agente (solo GLib) ==============================
class Agent:
    def __init__(self):
        import gi
        gi.require_version("Polkit", "1.0")
        gi.require_version("PolkitAgent", "1.0")
        from gi.repository import Gio, GLib, Polkit, PolkitAgent
        self.Gio, self.GLib, self.Polkit, self.PolkitAgent = Gio, GLib, Polkit, PolkitAgent
        self._req = None
        self._coda = []
        self._sess = None
        self._ui = None
        self._buf = b""
        self._riposo = 0

    def avvia(self):
        Gio, Polkit = self.Gio, self.Polkit
        try:
            # la connessione va tenuta viva: se si perde l'ultimo riferimento GLib la chiude e polkit ci dimentica
            self._bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            node = Gio.DBusNodeInfo.new_for_xml(XML)
            self._bus.register_object(PATH, node.interfaces[0], self._chiamata, None, None)
            subject = Polkit.UnixSession.new_for_process_sync(os.getpid(), None)
            if subject is None:
                subject = Polkit.UnixSession.new(os.environ.get("XDG_SESSION_ID") or "auto")
            self._auth = Polkit.Authority.get_sync(None)
            self._auth.register_authentication_agent_sync(subject, os.environ.get("LANG", "it_IT.UTF-8"), PATH, None)
        except Exception as e:      # altro agente già attivo, polkit assente…: lascia fare a KDE
            print("mochaos-polkit: registrazione non riuscita:", e, file=sys.stderr, flush=True)
            os._exit(3)
        print("mochaos-polkit: pronto per", subject.to_string(), file=sys.stderr, flush=True)
        try:                        # anche la password del Wi-Fi; se non va, la chiede KDE come prima
            from tools.segreti import AgenteRete
            self._rete = AgenteRete()
            self._rete.avvia(self._bus)
        except Exception as e:
            print("mochaos-polkit: agente di rete non avviato:", e, file=sys.stderr, flush=True)

    # --- D-Bus
    def _chiamata(self, conn, sender, path, iface, metodo, params, inv):
        if metodo == "BeginAuthentication":
            action_id, messaggio, _icona, details, cookie, identities = params.unpack()
            self._coda.append({"azione": action_id, "messaggio": messaggio, "details": details,
                               "cookie": cookie, "identities": identities, "inv": inv})
            if self._req is None:
                self._prossima()
        elif metodo == "CancelAuthentication":
            (cookie,) = params.unpack()
            if self._req and self._req["cookie"] == cookie:
                self._fine(annullata=True)
            else:
                for r in list(self._coda):
                    if r["cookie"] == cookie:
                        self._coda.remove(r)
                        r["inv"].return_dbus_error("org.freedesktop.PolicyKit1.Error.Cancelled", trad("Annullata"))
            inv.return_value(None)
        else:
            inv.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", metodo)

    def _prossima(self):
        if not self._coda:
            self._req = None
            return
        r = self._coda.pop(0)
        uid = scegli_utente(r["identities"])
        if uid is None:
            r["inv"].return_dbus_error("org.freedesktop.PolicyKit1.Error.Failed", trad("Nessun utente autorizzato"))
            return self._prossima()
        p = pwd.getpwuid(uid)
        r.update({"uid": uid, "nome": (p.pw_gecos.split(",")[0] or p.pw_name),
                  "foto": avatar(p.pw_name), "prog": programma(r["details"])})
        self._req = r
        self._invia({"cmd": "mostra", "messaggio": r["messaggio"], "azione": r["azione"], "prog": r["prog"],
                     "nome": r["nome"], "foto": r["foto"], "altri": "" if r["uid"] == os.getuid() else "si"})
        self._sessione()

    def _sessione(self):
        if self._sess is not None:
            try:
                self._sess.cancel()
            except Exception:
                pass
        r = self._req
        s = self.PolkitAgent.Session.new(self.Polkit.UnixUser.new(r["uid"]), r["cookie"])
        s.connect("request", self._su_richiesta)
        s.connect("show-error", lambda ss, t: ss is self._sess and self._invia({"cmd": "errore", "testo": t}))
        s.connect("show-info", lambda ss, t: ss is self._sess and self._invia({"cmd": "info", "testo": t}))
        s.connect("completed", self._su_fine)
        self._sess = s
        s.initiate()

    def _su_richiesta(self, sess, testo, echo_on):
        if sess is self._sess:
            self._invia({"cmd": "chiedi", "prompt": pulisci_prompt(testo)})

    def _su_fine(self, sess, ok):
        if sess is not self._sess:
            return
        self._sess = None
        if ok:
            self._fine()
        else:
            self._invia({"cmd": "errore", "testo": trad("Password sbagliata, riprova.")})
            self._sessione()            # nuova domanda per lo stesso permesso

    def _fine(self, annullata=False):
        r, self._req = self._req, None
        if self._sess is not None:
            s, self._sess = self._sess, None
            try:
                s.cancel()
            except Exception:
                pass
        if r is not None:
            if annullata:
                r["inv"].return_dbus_error("org.freedesktop.PolicyKit1.Error.Cancelled", trad("Annullata"))
            else:
                r["inv"].return_value(None)
        self._invia({"cmd": "chiudi"}, avvia=False)
        if self._coda:
            self.GLib.timeout_add(350, lambda: (self._req is None and self._prossima()) and False)
        else:
            self._pianifica_riposo()

    # --- finestra
    def _pianifica_riposo(self):
        if self._riposo:
            self.GLib.source_remove(self._riposo)
        self._riposo = self.GLib.timeout_add_seconds(RIPOSO_S, self._riposa)

    def _riposa(self):
        self._riposo = 0
        if self._req is None and self._ui is not None:
            self._invia({"cmd": "esci"}, avvia=False)
        return False

    def _ui_viva(self):
        return self._ui is not None and self._ui.poll() is None

    def _invia(self, msg, avvia=True):
        if not self._ui_viva():
            if not avvia:
                return
            self._avvia_ui()
        try:
            self._ui.stdin.write((json.dumps(msg) + "\n").encode())
            self._ui.stdin.flush()
        except (BrokenPipeError, OSError):
            self._ui = None
            if avvia and msg.get("cmd") == "mostra":
                self._invia(msg)

    def _avvia_ui(self):
        if self._riposo:
            self.GLib.source_remove(self._riposo)
            self._riposo = 0
        self._ui = subprocess.Popen([sys.executable, MT, "password-ui"], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, close_fds=True)
        self._buf = b""
        self.GLib.io_add_watch(self._ui.stdout.fileno(), self.GLib.PRIORITY_DEFAULT,
                               self.GLib.IOCondition.IN | self.GLib.IOCondition.HUP, self._da_ui, self._ui)

    def _da_ui(self, fd, cond, proc):
        dati = os.read(fd, 65536) if cond & self.GLib.IOCondition.IN else b""
        if not dati:                        # finestra chiusa (o caduta)
            if proc is self._ui:
                self._ui = None
                if self._req is not None:   # niente finestra: la richiesta non resta appesa
                    self._fine(annullata=True)
            proc.wait()
            return False
        self._buf += dati
        while b"\n" in self._buf:
            riga, self._buf = self._buf.split(b"\n", 1)
            try:
                m = json.loads(riga)
            except ValueError:
                continue
            if "rispondi" in m and self._sess is not None:
                self._sess.response(m["rispondi"])
            elif m.get("annulla") and self._req is not None:
                self._fine(annullata=True)
        return True

    def esegui(self):
        self.avvia()
        self.GLib.MainLoop().run()


# ============================== finestra (Qt) ==============================
def ui_main():
    from PySide6.QtCore import Property, QObject, QSocketNotifier, Signal, Slot
    import core

    class Ui(QObject):
        changed = Signal()
        domanda = Signal()
        chiudi = Signal()
        errore = Signal(str)

        def __init__(self):
            super().__init__()
            self._d = {}
            self._prompt = trad("Password")
            self._info = ""
            self._attesa = False
            self._buf = b""

        def _g(self, k):
            return self._d.get(k, "")

        messaggio = Property(str, lambda s: s._g("messaggio"), notify=changed)
        azione = Property(str, lambda s: s._g("azione"), notify=changed)
        prog = Property(str, lambda s: s._g("prog"), notify=changed)
        nome = Property(str, lambda s: s._g("nome"), notify=changed)
        foto = Property(str, lambda s: s._g("foto"), notify=changed)
        altri = Property(bool, lambda s: s._g("altri") == "si", notify=changed)      # serve la password di un'altra persona
        prompt = Property(str, lambda s: s._prompt, notify=changed)
        info = Property(str, lambda s: s._info, notify=changed)
        pronto = Property(bool, lambda s: s._attesa, notify=changed)

        @Slot(result=str)
        def accento(self):
            return core.accent()

        @Slot(result="QVariantList")
        def forma(self):
            return core.forma_icone()

        @Slot()
        def avvia(self):
            from PySide6.QtWidgets import QApplication
            QApplication.instance().setQuitOnLastWindowClosed(False)
            self._n = QSocketNotifier(sys.stdin.fileno(), QSocketNotifier.Read, self)
            self._n.activated.connect(self._leggi)

        def _leggi(self, *a):
            dati = os.read(sys.stdin.fileno(), 65536)
            if not dati:                    # l'agente non c'è più
                self._esci()
                return
            self._buf += dati
            while b"\n" in self._buf:
                riga, self._buf = self._buf.split(b"\n", 1)
                try:
                    self._msg(json.loads(riga))
                except ValueError:
                    pass

        def _esci(self):
            from PySide6.QtWidgets import QApplication
            self._n.setEnabled(False)
            QApplication.instance().quit()

        def _msg(self, m):
            c = m.get("cmd")
            if c == "mostra":
                self._d = m
                self._info = ""
                self._attesa = False
                self.changed.emit()
                self.domanda.emit()
            elif c == "chiedi":
                self._prompt = m.get("prompt") or trad("Password")
                self._attesa = True
                self.changed.emit()
            elif c == "errore":
                self.errore.emit(m.get("testo", ""))
            elif c == "info":
                self._info = m.get("testo", "")
                self.changed.emit()
            elif c == "chiudi":
                self._attesa = False
                self.changed.emit()
                self.chiudi.emit()
            elif c == "esci":
                self._esci()

        def _scrivi(self, m):
            sys.stdout.write(json.dumps(m) + "\n")
            sys.stdout.flush()

        @Slot(str)
        def rispondi(self, testo):
            if self._attesa:
                self._attesa = False
                self.changed.emit()
                self._scrivi({"rispondi": testo})

        @Slot()
        def annulla(self):
            self._scrivi({"annulla": 1})

    return core.run("Polkit", Ui(), layer=True)


def main(name, args):
    if name == "password-ui":
        return ui_main()
    Agent().esegui()
    return 0
