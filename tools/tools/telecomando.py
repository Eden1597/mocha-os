"""Il telefono comanda mouse, tastiera e volume di questo PC (lo usa il servizio del Ponte, tools/ponte.py).

Come è protetto:
  - parte solo se l'hai acceso tu in «Ponte rapido» e hai detto sì alla richiesta di KDE (portale RemoteDesktop):
    il permesso si toglie anche da Impostazioni di sistema, e i comandi passano solo da lì;
  - a schermo bloccato non passa niente; se non si riesce a sapere se è bloccato, si fa come se lo fosse;
  - il collegamento con KDE resta aperto solo mentre lo usi: dopo dieci minuti fermi si chiude;
  - finché è aperto l'isola lo mostra, con «Scollega».
"""
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time

import core

GETTONE = os.path.join(core.CONF, "telecomando-permesso")       # il sì dato a KDE: vale finché non lo togli
FERMO = 600                                                     # secondi senza comandi, poi si chiude
TASTI = {"Up": 0xff52, "Down": 0xff54, "Left": 0xff51, "Right": 0xff53, "Return": 0xff0d, "Back": 0xff1b, "Tab": 0xff09}
CANCELLA = 0xff08
SINISTRO, DESTRO = 0x110, 0x111
PORTALE = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop")
NOME = "mochaglass-ponte"                                       # il nome che KDE mostra nella domanda
RD = "org.freedesktop.portal.RemoteDesktop"


def segno():
    """Finché c'è questo file, l'isola mostra «sta comandando il PC»."""
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()), "mochaglass-telecomando")


def via_segno():
    try:
        os.remove(segno())
    except OSError:
        pass


def dimentica():
    try:
        os.remove(GETTONE)
    except OSError:
        pass


def simbolo(c):
    """Un carattere -> il suo codice di tastiera (keysym): vale per ogni lingua, non dipende dalla disposizione."""
    n = ord(c)
    return n if 0x20 <= n <= 0x7e or 0xa0 <= n <= 0xff else 0x01000000 | n


def pulito(testo):
    """Niente a capo né comandi nascosti nel testo: Invio parte solo se lo premi."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", " ", testo)[:2000]


def passi(c):
    """Un comando del telefono -> l'elenco di cose da fare. Quello che non si capisce non fa niente."""
    out = []

    def num(k):
        v = c.get(k)
        return max(-600.0, min(600.0, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else 0.0
    if c.get("tasto") in TASTI:
        out.append(("tasto", TASTI[c["tasto"]]))
    elif c.get("tasto") == "Space":
        out.append(("avvia", ("playerctl", "play-pause")))
    elif c.get("tasto") == "Home":
        out.append(("tv",))
    if c.get("volume") in ("+", "-"):
        out.append(("avvia", ("wpctl", "set-volume", "-l", "1", "@DEFAULT_AUDIO_SINK@", "5%" + c["volume"])))
    if num("dx") or num("dy"):
        out.append(("muovi", num("dx") * 1.8, num("dy") * 1.8))
    if num("scorri"):
        out.append(("scorri", -num("scorri") * 1.5))
    if c.get("clic") is True:
        out.append(("clic", SINISTRO))
    if c.get("destro") is True:
        out.append(("clic", DESTRO))
    n = c.get("cancella")
    if isinstance(n, int) and not isinstance(n, bool) and n > 0:
        out += [("tasto", CANCELLA)] * min(n, 500)
    if isinstance(c.get("testo"), str):
        out += [("tasto", simbolo(x)) for x in pulito(c["testo"])]
    if c.get("invio") is True:
        out.append(("tasto", TASTI["Return"]))
    return out


class Negato(Exception):
    """KDE, o tu alla sua domanda, avete detto di no."""


class Fermato(Exception):
    """Spento, scollegato o bloccato mentre si lavorava."""


class Telecomando:
    """Un filo solo parla col portale: i comandi restano in ordine."""
    def __init__(self, cambia=lambda: None, basta=lambda: None):
        self.cambia = cambia                 # lo chiama quando si apre o si chiude
        self.basta = basta                   # hai detto no a KDE, o hai chiuso il collegamento da lì: va spento
        self.epoca = 0                       # cresce a ogni chiusura: chi stava lavorando se ne accorge subito
        self.coda = queue.Queue()
        self.chi, self.sessione, self.bus = "", None, None
        self.chiede = False                  # KDE sta mostrando la sua domanda
        via_segno()
        threading.Thread(target=self._giro, daemon=True).start()

    # ---- da fuori
    def esegui(self, c, chi, vale=lambda: True):
        """-> ok: True fatto, False non fatto, None fermato a metà (il telefono non deve ripetere).
        perche: "bloccato" | "permesso" | "spento" | "errore". `vale` si richiede fino all'ultimo: telefono ancora abbinato e tutto acceso."""
        cose = passi(c)
        if not cose:
            return {"ok": False, "perche": "errore"}
        if self.chiede:
            return {"ok": False, "perche": "permesso"}
        esito = self._manda(("fai", cose, chi, vale, self.epoca), 4)
        if esito["r"] is True:
            return {"ok": True}
        return {"ok": None if esito["fatti"] else False, "perche": esito["r"] or ("permesso" if self.chiede else "errore")}

    def permesso(self):
        """Dalla finestra del Ponte: KDE chiede il sì. -> True se l'hai dato"""
        return self._manda(("permesso", self.epoca), 130)["r"] is True

    def chiudi(self):
        """Ferma anche quello che è in corso, domanda di KDE compresa. Questo ordine non scade mai."""
        self.epoca += 1
        self._manda(("chiudi",), 3)

    def _manda(self, cosa, attesa):
        esito = {"r": None, "scaduto": False, "fatti": 0}
        fatto = threading.Event()
        self.coda.put((cosa, esito, fatto))
        if not fatto.wait(attesa):
            esito["scaduto"] = True          # chi aspettava se n'è andato: non si esegue in ritardo
        return esito

    # ---- il filo
    def _giro(self):
        from gi.repository import GLib
        self.ctx = GLib.MainContext.new()
        self.ctx.push_thread_default()
        ultimo = time.monotonic()
        while True:
            try:
                cosa, esito, fatto = self.coda.get(timeout=0.5 if self.sessione else None)
            except queue.Empty:                       # solo mentre è aperto: ci si accorge se KDE lo chiude
                self._vivo()
                if self.sessione and (time.monotonic() - ultimo > FERMO or self.bloccato()):
                    self._chiudi()
                continue
            ultimo = time.monotonic()
            try:
                if cosa[0] == "chiudi" or not esito["scaduto"]:
                    esito["r"] = self._fai(cosa, esito)
            except Negato:
                esito["r"] = "permesso"
                self._spegni()
            except Fermato as e:
                self._chiudi()
                esito["r"] = str(e)
            except Exception as e:                    # mai il contenuto: potrebbe essere una password
                print("telecomando:", type(e).__name__, flush=True)
                self._chiudi()
                esito["r"] = "errore"
            fatto.set()

    def _fai(self, cosa, esito):
        if cosa[0] == "chiudi":
            self._chiudi()
            return True
        if self.bloccato():
            self._chiudi()
            return "bloccato"
        if cosa[0] == "permesso":
            self._apri("", cosa[1])
            self._chiudi()
            return True
        _, cose, chi, vale, epoca = cosa

        def controlla():
            if epoca != self.epoca or not vale():
                raise Fermato("spento")
            if self.bloccato():
                raise Fermato("bloccato")
        self._vivo()
        controlla()
        if self.sessione is None:
            self._apri(chi, epoca)
            controlla()
        elif chi != self.chi:
            self._segna(chi)
        if esito["scaduto"]:                          # il sì è arrivato tardi: il comando di prima non parte da solo
            return "permesso"
        for i, x in enumerate(cose):
            if i and (i % 4 == 0 or epoca != self.epoca):              # un testo lungo si ferma anche a metà
                controlla()
            esito["fatti"] += 1
            if x[0] == "avvia":
                subprocess.Popen(x[1], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            elif x[0] == "tv":                        # fuori da questo servizio, che ha limiti suoi
                subprocess.Popen(["systemd-run", "--user", "--collect", "-q", sys.executable, os.path.join(core.HERE, "mt.py"), "tv"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif x[0] == "tasto":
                for giu in (1, 0):
                    self._nota("NotifyKeyboardKeysym", "iu", x[1], giu)
            elif x[0] == "clic":
                for giu in (1, 0):
                    self._nota("NotifyPointerButton", "iu", x[1], giu)
            elif x[0] == "muovi":
                self._nota("NotifyPointerMotion", "dd", x[1], x[2])
            elif x[0] == "scorri":
                self._nota("NotifyPointerAxis", "dd", 0.0, x[1])
        return True

    # ---- schermo bloccato
    def bloccato(self):
        from gi.repository import Gio
        try:
            b = self.bus or Gio.bus_get_sync(Gio.BusType.SESSION, None)
            return bool(b.call_sync("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver", "GetActive",
                                    None, None, Gio.DBusCallFlags.NO_AUTO_START, 1000, None).unpack()[0])
        except Exception:
            return True

    # ---- portale
    def _segna(self, chi):
        self.chi = chi
        if chi:
            fd = os.open(segno(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as fh:
                fh.write(chi)
        self.cambia()

    def _vivo(self):
        """KDE o l'utente possono aver chiuso il collegamento (anche dal vassoio)."""
        while self.ctx.iteration(False):
            pass

    def _chiudi(self):
        s, self.sessione, self.chi = self.sessione, None, ""
        via_segno()
        if s:
            from gi.repository import Gio
            try:
                self.bus.call_sync(PORTALE[0], s, "org.freedesktop.portal.Session", "Close", None, None, Gio.DBusCallFlags.NONE, 2000, None)
            except Exception:
                pass
            self.cambia()

    def _collega(self):
        """Un collegamento tutto suo, con il nome del Ponte: così KDE dice chi sta chiedendo."""
        from gi.repository import Gio, GLib
        if self.bus and not self.bus.is_closed():
            return
        via = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
        F = Gio.DBusConnectionFlags
        self.bus = Gio.DBusConnection.new_for_address_sync(via, F.AUTHENTICATION_CLIENT | F.MESSAGE_BUS_CONNECTION, None, None)
        self.bus.set_exit_on_close(False)
        try:
            self.bus.call_sync(PORTALE[0], PORTALE[1], "org.freedesktop.host.portal.Registry", "Register",
                               GLib.Variant("(sa{sv})", (NOME, {})), None, Gio.DBusCallFlags.NONE, 3000, None)
        except GLib.Error:
            pass                                      # portale più vecchio: la domanda resta senza nome

    def _spegni(self):
        self.epoca += 1                               # quello che è già in coda non riapre la domanda
        self._chiudi()
        threading.Thread(target=self.basta, daemon=True).start()

    def _chiedi(self, metodo, firma, args, opz, attesa, epoca):
        """Una richiesta del portale: si aspetta il segnale con la risposta."""
        from gi.repository import Gio, GLib
        g = "m" + secrets.token_hex(8)
        via = "/org/freedesktop/portal/desktop/request/%s/%s" % (self.bus.get_unique_name()[1:].replace(".", "_"), g)
        r = []
        k = self.bus.signal_subscribe(PORTALE[0], "org.freedesktop.portal.Request", "Response", via, None, 0, lambda *a: r.append(a[5].unpack()))
        try:
            self.bus.call_sync(PORTALE[0], PORTALE[1], RD, metodo, GLib.Variant(firma, (*args, dict(opz, handle_token=GLib.Variant("s", g)))),
                               None, Gio.DBusCallFlags.NONE, 8000, None)
            fine = time.time() + attesa
            sveglia = GLib.timeout_source_new(200)
            sveglia.set_callback(lambda *_: True)
            sveglia.attach(self.ctx)
            try:
                while not r and time.time() < fine and epoca == self.epoca:
                    self.ctx.iteration(True)
            finally:
                sveglia.destroy()
        finally:
            self.bus.signal_unsubscribe(k)
        if epoca != self.epoca:
            raise Fermato("spento")
        if not r or r[0][0] != 0:
            raise Negato()
        return r[0][1]

    def _apri(self, chi, epoca):
        from gi.repository import GLib
        self._collega()
        V = GLib.Variant
        s = self._chiedi("CreateSession", "(a{sv})", (), {"session_handle_token": V("s", "m" + secrets.token_hex(8))}, 10, epoca)["session_handle"]
        self.sessione = s
        self.bus.signal_subscribe(PORTALE[0], "org.freedesktop.portal.Session", "Closed", s, None, 0, lambda *a: self._chiusa(s))
        try:
            opz = {"types": V("u", 3), "persist_mode": V("u", 2)}                      # tastiera e puntatore, niente schermo
            gettone = core.load_json(GETTONE, "")
            if isinstance(gettone, str) and gettone:
                opz["restore_token"] = V("s", gettone)
            self._chiedi("SelectDevices", "(oa{sv})", (s,), opz, 10, epoca)
            self.chiede = True
            r = self._chiedi("Start", "(osa{sv})", (s, ""), {}, 120, epoca)
            if r.get("devices", 0) & 3 != 3:
                raise Negato()
            if r.get("restore_token"):
                fd = os.open(GETTONE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w") as fh:
                    fh.write('"%s"' % r["restore_token"])
        except BaseException:
            self._chiudi()
            raise
        finally:
            self.chiede = False
        self._segna(chi)

    def _chiusa(self, s):
        if s == self.sessione:
            self.sessione, self.chi = None, ""
            self._spegni()                            # l'ha chiuso KDE, o tu dal suo vassoio
            self.cambia()

    def _nota(self, metodo, firma, *args):
        from gi.repository import Gio, GLib
        self.bus.call_sync(PORTALE[0], PORTALE[1], RD, metodo, GLib.Variant("(oa{sv}%s)" % firma, (self.sessione, {}, *args)),
                           None, Gio.DBusCallFlags.NONE, 2000, None)
