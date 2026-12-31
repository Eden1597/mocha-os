"""Abbina un dispositivo Bluetooth mostrando i codici nella nostra finestra.

`mt.py abbina /org/bluez/hci0/dev_…`: BlueZ usa l'agente di chi chiama Pair, quindi solo per questo abbinamento le
domande arrivano qui e non alla finestra di KDE. Gli abbinamenti che partono dall'altro dispositivo restano di KDE.
Esce con 0 e niente, oppure con 1 e il nome dell'errore di BlueZ su stdout.
"""
import json
import os
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

MT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mt.py")
AGENTE = "/org/mochaos/abbina"
A = "org.bluez.Agent1"
XML = """<node><interface name="org.bluez.Agent1">
 <method name="Release"/><method name="Cancel"/>
 <method name="RequestPinCode"><arg type="o" direction="in"/><arg type="s" direction="out"/></method>
 <method name="DisplayPinCode"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
 <method name="RequestPasskey"><arg type="o" direction="in"/><arg type="u" direction="out"/></method>
 <method name="DisplayPasskey"><arg type="o" direction="in"/><arg type="u" direction="in"/><arg type="q" direction="in"/></method>
 <method name="RequestConfirmation"><arg type="o" direction="in"/><arg type="u" direction="in"/></method>
 <method name="RequestAuthorization"><arg type="o" direction="in"/></method>
 <method name="AuthorizeService"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
</interface></node>"""


def domanda(metodo, args):
    """Cosa mostrare per una chiamata dell'agente; None se basta dire di sì (l'abbinamento l'hai chiesto tu)."""
    if metodo == "RequestConfirmation":
        return {"modo": "conferma", "codice": "%06d" % args[1]}
    if metodo in ("DisplayPinCode", "DisplayPasskey"):
        return {"modo": "mostra", "codice": args[1] if metodo == "DisplayPinCode" else "%06d" % args[1]}
    if metodo in ("RequestPinCode", "RequestPasskey"):
        return {"modo": "scrivi", "numeri": metodo == "RequestPasskey"}
    return None


class Abbina:
    def __init__(self, dispositivo, bus=None):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.bus = bus or Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        self.dispositivo, self.ui, self.esito = dispositivo, None, "org.bluez.Error.Failed"
        self.loop = GLib.MainLoop()

    def esegui(self):
        V, N = self.GLib.Variant, self.Gio.DBusCallFlags.NONE
        self.bus.register_object(AGENTE, self.Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self._chiamata, None, None)
        try:
            self.nome = self.bus.call_sync("org.bluez", self.dispositivo, "org.freedesktop.DBus.Properties", "Get", V("(ss)", ("org.bluez.Device1", "Alias")),
                                           None, N, 5000, None).unpack()[0]
            self.bus.call_sync("org.bluez", "/org/bluez", "org.bluez.AgentManager1", "RegisterAgent", V("(os)", (AGENTE, "KeyboardDisplay")), None, N, 5000, None)
        except self.GLib.Error as e:
            return e.message

        def fatto(c, r):
            try:
                c.call_finish(r)
                self.esito = ""
            except self.GLib.Error as e:
                self.esito = e.message
            self._chiudi()
            self.loop.quit()
        self.bus.call("org.bluez", self.dispositivo, "org.bluez.Device1", "Pair", None, None, N, 90000, None, fatto)
        self.loop.run()
        return self.esito

    def _chiudi(self):
        if self.ui:
            self.ui.terminate()
            self.ui = None

    def _chiamata(self, conn, mittente, path, iface, metodo, params, inv):
        if metodo in ("Cancel", "Release"):
            self._chiudi()
            return inv.return_value(None)
        if params.unpack()[0] != self.dispositivo:      # BlueZ può farci agente di tutti: un altro dispositivo non passa di qui
            return inv.return_dbus_error("org.bluez.Error.Rejected", trad("Non è il dispositivo che stai abbinando"))
        d = domanda(metodo, params.unpack())
        if d is None:
            return inv.return_value(None)
        if metodo == "DisplayPasskey" and self.ui:      # arriva a ogni tasto premuto: la finestra c'è già
            return inv.return_value(None)
        self._chiudi()
        d.update({"tipo": "codice", "nome": self.nome})
        p = self.ui = subprocess.Popen([sys.executable, MT, "portale-ui"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, close_fds=True)
        p.stdin.write((json.dumps(d) + "\n").encode())
        p.stdin.flush()
        if d["modo"] == "mostra":
            inv.return_value(None)
        buf = [b""]

        def leggi(fd, cond):
            pezzo = os.read(fd, 65536) if cond & self.GLib.IOCondition.IN else b""
            buf[0] += pezzo
            if pezzo and b"\n" not in buf[0]:
                return True
            try:
                s = json.loads(buf[0].split(b"\n", 1)[0])
            except ValueError:
                s = {"no": True}
            if self.ui is p:
                self.ui = None
            if d["modo"] == "mostra":
                if s.get("no") and buf[0]:              # «Annulla» mentre si aspetta l'altro dispositivo
                    self.bus.call("org.bluez", self.dispositivo, "org.bluez.Device1", "CancelPairing", None, None, self.Gio.DBusCallFlags.NONE, 5000, None, None)
            elif s.get("no"):
                inv.return_dbus_error("org.bluez.Error.Rejected", trad("Rifiutato"))
            elif metodo == "RequestPinCode":
                inv.return_value(self.GLib.Variant("(s)", (s["password"],)))
            elif metodo == "RequestPasskey":
                inv.return_value(self.GLib.Variant("(u)", (int(s["password"]),)))
            else:
                inv.return_value(None)
            return False
        self.GLib.io_add_watch(p.stdout.fileno(), self.GLib.PRIORITY_DEFAULT, self.GLib.IOCondition.IN | self.GLib.IOCondition.HUP, leggi)


def main(name, args):
    if not args:
        return 2
    e = Abbina(args[0]).esegui()
    if e:
        print(e)
    return 1 if e else 0
