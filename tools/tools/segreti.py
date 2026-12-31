"""La password del Wi-Fi quando la chiede il sistema (rete cambiata, password sbagliata), nella nostra finestra.

È un agente di NetworkManager, tenuto vivo dal processo della password di sistema (tools/polkit.py). Risponde solo per
le reti di casa con la password salvata nel sistema; tutto il resto (reti aziendali, VPN, password nel portafoglio di
KDE) lo rifiuta con «NoSecrets», e NetworkManager passa la domanda all'agente di KDE, che resta attivo.
La password va solo a NetworkManager: non si scrive da nessuna parte e non passa negli argomenti dei comandi.
"""
import json
import os
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

NM = "org.freedesktop.NetworkManager"
PERCORSO = "/org/freedesktop/NetworkManager/SecretAgent"
IFACE = NM + ".SecretAgent"
MT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mt.py")
INTERAZIONE, NUOVA = 1, 2       # flag di GetSecrets: si può chiedere; quella di prima era sbagliata
XML = """<node><interface name="org.freedesktop.NetworkManager.SecretAgent">
 <method name="GetSecrets"><arg type="a{sa{sv}}" direction="in"/><arg type="o" direction="in"/><arg type="s" direction="in"/>
  <arg type="as" direction="in"/><arg type="u" direction="in"/><arg type="a{sa{sv}}" direction="out"/></method>
 <method name="CancelGetSecrets"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
 <method name="SaveSecrets"><arg type="a{sa{sv}}" direction="in"/><arg type="o" direction="in"/></method>
 <method name="DeleteSecrets"><arg type="a{sa{sv}}" direction="in"/><arg type="o" direction="in"/></method>
</interface></node>"""


def nostra(conn, impostazione, flag):
    """Il nome della rete se la domanda è per noi, altrimenti None."""
    if impostazione != "802-11-wireless-security" or not flag & INTERAZIONE:
        return None
    sic = conn.get(impostazione, {})
    if sic.get("key-mgmt") not in ("wpa-psk", "sae") or sic.get("psk-flags", 0):
        return None
    ssid = conn.get("802-11-wireless", {}).get("ssid", b"")
    return bytes(ssid).decode("utf-8", "replace") or conn.get("connection", {}).get("id") or None


class AgenteRete:
    def __init__(self):
        self.aperte = {}        # (rete, impostazione) -> {proc, inv, buf}

    def avvia(self, bus):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib, self.bus = Gio, GLib, bus
        nodo = Gio.DBusNodeInfo.new_for_xml(XML)
        bus.register_object(PERCORSO, nodo.interfaces[0], self._chiamata, None, None)
        Gio.bus_watch_name_on_connection(bus, NM, Gio.BusNameWatcherFlags.NONE, lambda *a: self._registra(), None)     # anche se NetworkManager riparte

    def _registra(self):
        def fatto(c, r):
            try:
                c.call_finish(r)
                print("rete: pronto", file=sys.stderr, flush=True)
            except self.GLib.Error as e:
                print("rete: registrazione non riuscita, resta l'agente di KDE:", e.message, file=sys.stderr, flush=True)
        self.bus.call(NM, "/org/freedesktop/NetworkManager/AgentManager", NM + ".AgentManager", "RegisterWithCapabilities",
                      self.GLib.Variant("(su)", ("org.mochaos.rete", 0)), None, self.Gio.DBusCallFlags.NONE, 10000, None, fatto)

    def _chiamata(self, conn, mittente, path, iface, metodo, params, inv):
        try:
            if metodo == "GetSecrets":
                c, percorso, imp, _sugg, flag = params.unpack()
                rete = nostra(c, imp, flag)
                if rete is None:
                    return inv.return_dbus_error(IFACE + ".NoSecrets", trad("Non è per questa finestra"))
                self._chiedi(rete, (percorso, imp), bool(flag & NUOVA), inv, c[imp]["key-mgmt"] == "sae")
            elif metodo == "CancelGetSecrets":
                a = self.aperte.pop(tuple(params.unpack()), None)
                if a:
                    a["proc"].terminate()
                    a["inv"].return_dbus_error(IFACE + ".AgentCanceled", trad("Annullata"))
                inv.return_value(None)
            elif metodo == "SaveSecrets":   # quelle affidate a un agente (portafoglio, VPN) le deve salvare KDE: un «fatto» qui le perderebbe
                inv.return_dbus_error(IFACE + ".Failed", trad("Questo agente non conserva password"))
            else:
                inv.return_value(None)
        except Exception as e:
            print("rete: %r" % type(e), file=sys.stderr, flush=True)
            inv.return_dbus_error(IFACE + ".NoSecrets", trad("Errore interno"))

    def _chiedi(self, rete, chiave, sbagliata, inv, libera=False):
        if chiave in self.aperte:
            return inv.return_dbus_error(IFACE + ".NoSecrets", trad("Già aperta"))
        p = subprocess.Popen([sys.executable, MT, "portale-ui"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, close_fds=True)
        a = self.aperte[chiave] = {"proc": p, "inv": inv, "buf": b""}
        p.stdin.write((json.dumps({"tipo": "wifi", "rete": rete, "sbagliata": sbagliata, "libera": libera}) + "\n").encode())
        p.stdin.flush()

        def leggi(fd, cond):
            pezzo = os.read(fd, 65536) if cond & self.GLib.IOCondition.IN else b""
            a["buf"] += pezzo
            if pezzo and b"\n" not in a["buf"]:
                return True
            for s in (p.stdin, p.stdout):
                try:
                    s.close()
                except OSError:
                    pass
            self.GLib.timeout_add(500, lambda: p.poll() is None)
            if self.aperte.get(chiave) is not a:        # annullata da NetworkManager: ha già avuto risposta
                return False
            del self.aperte[chiave]
            try:
                s = json.loads(a["buf"].split(b"\n", 1)[0])
            except ValueError:
                inv.return_dbus_error(IFACE + ".NoSecrets", trad("La finestra non ha risposto"))      # tocca a quella di KDE
                return False
            if s.get("no"):
                inv.return_dbus_error(IFACE + ".UserCanceled", trad("Annullata"))
            else:
                inv.return_value(self.GLib.Variant("(a{sa{sv}})", ({chiave[1]: {"psk": self.GLib.Variant("s", s["password"])}},)))
            return False
        self.GLib.io_add_watch(p.stdout.fileno(), self.GLib.PRIORITY_DEFAULT, self.GLib.IOCondition.IN | self.GLib.IOCondition.HUP, leggi)
