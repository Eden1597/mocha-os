#!/usr/bin/env python3
"""Tocco + tastiera Bluetooth LE (HID over GATT) per comandare l'iPhone dal PC.

Il PC si presenta all'iPhone come uno schermo tattile e una tastiera. Con Zoom acceso (Accessibilità) e AssistiveTouch
spento, iOS prende i punti mandati dal PC come dita vere, nel punto esatto: niente cerchietto da inseguire.
Gli eventi arrivano dalla finestra iphone.py tramite un socket Unix nel runtime dir dell'utente.

Protocollo del socket (datagrammi):
  b'T' + <B giù><H x><H y>   un dito, coordinate 0..10000 sullo schermo in verticale
  b'K' + 8 byte              report tastiera (mod, 0, 6 tasti)
"""
import os, signal, socket, struct, sys, time

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib

import pwd
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402
NAME = trad("PC di ") + ((pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].split() or [os.environ.get("USER", "casa")])[0])
RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
SOCK = os.path.join(RUN, "mochaglass-hid.sock")
STATE = os.path.join(RUN, "mochaglass-hid.state")

BLUEZ = "org.bluez"
PROPS = "org.freedesktop.DBus.Properties"
OM = "org.freedesktop.DBus.ObjectManager"
GATT_SVC = "org.bluez.GattService1"
GATT_CHR = "org.bluez.GattCharacteristic1"
GATT_DSC = "org.bluez.GattDescriptor1"
ADV = "org.bluez.LEAdvertisement1"
BASE = "/org/mochaglass/hid"
PASSO = 0.012      # secondi fra due punti dello stesso trascinamento

# Due servizi HID separati: con tocco e tastiera nella stessa mappa iOS ne ignora uno.
KBD_MAP = bytes([
    0x05, 0x01, 0x09, 0x06, 0xA1, 0x01,
    0x05, 0x07, 0x19, 0xE0, 0x29, 0xE7, 0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x08, 0x81, 0x02,
    0x95, 0x01, 0x75, 0x08, 0x81, 0x01,
    0x95, 0x05, 0x75, 0x01, 0x05, 0x08, 0x19, 0x01, 0x29, 0x05, 0x91, 0x02,
    0x95, 0x01, 0x75, 0x03, 0x91, 0x01,
    0x95, 0x06, 0x75, 0x08, 0x15, 0x00, 0x26, 0xFF, 0x00, 0x05, 0x07, 0x19, 0x00, 0x2A, 0xFF, 0x00, 0x81, 0x00,
    0xC0,
])
DITA = 5            # posti nel report: se ne usa uno, ma iOS si aspetta uno schermo a più dita


def mappa_tocco():
    """Digitizer / Touch Screen, report 1: per ogni dito stato, numero, X e Y (0..10000); in fondo quante dita."""
    dito = [0x05, 0x0D, 0x09, 0x22, 0xA1, 0x02,                                        # Finger
            0x09, 0x42, 0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x01, 0x81, 0x02,    # Tip Switch
            0x75, 0x07, 0x95, 0x01, 0x81, 0x03,
            0x09, 0x51, 0x75, 0x08, 0x95, 0x01, 0x15, 0x00, 0x26, 0xFF, 0x00, 0x81, 0x02,   # Contact Identifier
            0x05, 0x01, 0x09, 0x30, 0x15, 0x00, 0x26, 0x10, 0x27, 0x75, 0x10, 0x95, 0x01, 0x81, 0x02,   # X
            0x09, 0x31, 0x81, 0x02, 0xC0]                                              # Y
    return bytes([0x05, 0x0D, 0x09, 0x04, 0xA1, 0x01, 0x85, 0x01] + dito * DITA
                 + [0x05, 0x0D, 0x09, 0x54, 0x15, 0x00, 0x25, DITA, 0x75, 0x08, 0x95, 0x01, 0x81, 0x02, 0xC0])


def report_tocco(giu, x, y, dita):
    r = bytearray(6 * DITA + 1)
    struct.pack_into("<BBHH", r, 0, 1 if giu else 0, 0, x, y)
    for i in range(1, DITA):
        r[6 * i + 1] = i
    r[-1] = dita
    return bytes(r)


def ay(data):
    return dbus.Array([dbus.Byte(b) for b in data], signature="y")


def state(s):
    try:
        with open(STATE, "w") as fh:
            fh.write(s + "\n")
    except OSError:
        pass


class Application(dbus.service.Object):
    def __init__(self, bus):
        self.path = BASE
        self.services = []
        super().__init__(bus, self.path)

    @dbus.service.method(OM, out_signature="a{oa{sa{sv}}}")
    def GetManagedObjects(self):
        out = {}
        for s in self.services:
            out[s.path] = s.props()
            for c in s.chars:
                out[c.path] = c.props()
                for d in c.descs:
                    out[d.path] = d.props()
        return out


class Service(dbus.service.Object):
    def __init__(self, bus, idx, uuid):
        self.path = "%s/service%d" % (BASE, idx)
        self.uuid, self.chars = uuid, []
        super().__init__(bus, self.path)

    def props(self):
        return {GATT_SVC: {"UUID": self.uuid, "Primary": True,
                           "Characteristics": dbus.Array([c.path for c in self.chars], signature="o")}}

    @dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")
    def GetAll(self, iface):
        return self.props()[GATT_SVC]


class Characteristic(dbus.service.Object):
    def __init__(self, bus, svc, uuid, flags, value=b"", on_notify=None):
        self.path = "%s/char%d" % (svc.path, len(svc.chars))
        self.svc, self.uuid, self.flags = svc, uuid, flags
        self.value, self.descs, self.notifying = bytes(value), [], False
        self.on_notify = on_notify
        super().__init__(bus, self.path)
        svc.chars.append(self)

    def props(self):
        return {GATT_CHR: {"Service": dbus.ObjectPath(self.svc.path), "UUID": self.uuid,
                           "Flags": dbus.Array(self.flags, signature="s"),
                           "Descriptors": dbus.Array([d.path for d in self.descs], signature="o")}}

    @dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")
    def GetAll(self, iface):
        return self.props()[GATT_CHR]

    @dbus.service.method(GATT_CHR, in_signature="a{sv}", out_signature="ay")
    def ReadValue(self, options):
        off = int(options.get("offset", 0))
        if not off and self.uuid[4:8] == "2a4b":
            print("legge la mappa di %s" % self.svc.path.rsplit("/", 1)[1], flush=True)
        return ay(self.value[off:])

    @dbus.service.method(GATT_CHR, in_signature="aya{sv}")
    def WriteValue(self, value, options):
        self.value = bytes(value)
        print("scrive %s/%s: %s" % (self.svc.path.rsplit("/", 1)[1], self.uuid[4:8], self.value.hex()), flush=True)

    @dbus.service.method(GATT_CHR)
    def StartNotify(self):
        self.notifying = True
        print("ascolta %s/%s" % (self.svc.path.rsplit("/", 1)[1], self.uuid[4:8]), flush=True)
        if self.on_notify:
            self.on_notify()

    @dbus.service.method(GATT_CHR)
    def StopNotify(self):
        self.notifying = False
        if self.on_notify:
            self.on_notify()

    @dbus.service.signal(PROPS, signature="sa{sv}as")
    def PropertiesChanged(self, iface, changed, invalidated):
        pass

    def send(self, data):
        self.value = bytes(data)
        if self.notifying:
            self.PropertiesChanged(GATT_CHR, {"Value": ay(self.value)}, [])


class Descriptor(dbus.service.Object):
    def __init__(self, bus, chrc, uuid, flags, value):
        self.path = "%s/desc%d" % (chrc.path, len(chrc.descs))
        self.chrc, self.uuid, self.flags, self.value = chrc, uuid, flags, bytes(value)
        super().__init__(bus, self.path)
        chrc.descs.append(self)

    def props(self):
        return {GATT_DSC: {"Characteristic": dbus.ObjectPath(self.chrc.path), "UUID": self.uuid,
                           "Flags": dbus.Array(self.flags, signature="s")}}

    @dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")
    def GetAll(self, iface):
        return self.props()[GATT_DSC]

    @dbus.service.method(GATT_DSC, in_signature="a{sv}", out_signature="ay")
    def ReadValue(self, options):
        return ay(self.value)


class Advertisement(dbus.service.Object):
    def __init__(self, bus):
        self.path = BASE + "/adv0"
        super().__init__(bus, self.path)

    @dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")
    def GetAll(self, iface):
        return {"Type": "peripheral",
                "ServiceUUIDs": dbus.Array(["1812"], signature="s"),
                "LocalName": NAME,
                "Appearance": dbus.UInt16(0x03C2),   # puntatore: iOS elenca solo gli accessori che riconosce
                "Discoverable": True}

    @dbus.service.method(ADV)
    def Release(self):
        pass


class Hid:
    def __init__(self, bus, adapter):
        self.bus = bus
        self.app = Application(bus)
        rep = "00002a4d-0000-1000-8000-00805f9b34fb"
        ref = "00002908-0000-1000-8000-00805f9b34fb"

        def hid_service(idx, report_map):
            h = Service(bus, idx, "00001812-0000-1000-8000-00805f9b34fb")
            Characteristic(bus, h, "00002a4a-0000-1000-8000-00805f9b34fb", ["read"], [0x11, 0x01, 0x00, 0x02])
            Characteristic(bus, h, "00002a4b-0000-1000-8000-00805f9b34fb", ["read"], report_map)
            Characteristic(bus, h, "00002a4c-0000-1000-8000-00805f9b34fb", ["write-without-response"], [0])
            Characteristic(bus, h, "00002a4e-0000-1000-8000-00805f9b34fb", ["read", "write-without-response"], [1])
            return h

        # i report richiedono il collegamento cifrato: è questo che fa partire l'abbinamento
        m = hid_service(4, mappa_tocco())
        self.tocco = Characteristic(bus, m, rep, ["read", "encrypt-read", "notify"], report_tocco(0, 0, 0, 0), self.update_state)
        Descriptor(bus, self.tocco, ref, ["read"], [1, 1])
        k = hid_service(3, KBD_MAP)
        self.kbd = Characteristic(bus, k, rep, ["encrypt-read", "notify"], bytes(8), self.update_state)
        Descriptor(bus, self.kbd, ref, ["read"], [0, 1])
        led = Characteristic(bus, k, rep, ["encrypt-read", "encrypt-write", "write-without-response"], [0])
        Descriptor(bus, led, ref, ["read"], [0, 2])
        self.boot_kbd = Characteristic(bus, k, "00002a22-0000-1000-8000-00805f9b34fb", ["read", "notify"], bytes(8))
        Characteristic(bus, k, "00002a32-0000-1000-8000-00805f9b34fb", ["read", "write", "write-without-response"], [0])
        self.cons = None
        b = Service(bus, 1, "0000180f-0000-1000-8000-00805f9b34fb")
        Characteristic(bus, b, "00002a19-0000-1000-8000-00805f9b34fb", ["read", "notify"], [100])
        d = Service(bus, 2, "0000180a-0000-1000-8000-00805f9b34fb")
        # PnP ID: fonte USB, vendor Linux Foundation (0x1d6b), prodotto 0x0246, versione 1.00
        Characteristic(bus, d, "00002a50-0000-1000-8000-00805f9b34fb", ["read"], [0x02, 0x6B, 0x1D, 0x46, 0x02, 0x00, 0x01])
        Characteristic(bus, d, "00002a29-0000-1000-8000-00805f9b34fb", ["read"], b"Mocha OS")
        self.app.services = [m, k, b, d]
        self.adv = Advertisement(bus)

        ad = bus.get_object(BLUEZ, adapter)
        props = dbus.Interface(ad, PROPS)
        props.Set("org.bluez.Adapter1", "Pairable", True)
        dbus.Interface(ad, "org.bluez.GattManager1").RegisterApplication(
            self.app.path, {}, reply_handler=lambda: print("GATT registrato", flush=True),
            error_handler=self.fatal)
        self.radio, self.acceso = props, True
        self.adman = dbus.Interface(ad, "org.bluez.LEAdvertisingManager1")
        self.annuncia()

        self.sent, self.dito, self.ultimo, self.attesa, self.quando = 0, False, (0, 0), None, 0.0
        GLib.timeout_add_seconds(5, self.report)
        self.riletture, self.attesa_le, self.lontano, self.chiamo = 0, 0, 0, False
        GLib.timeout_add_seconds(1, self.fai_rileggere)
        self.update_state()

    def annuncia(self):
        """L'annuncio può fallire per un attimo (BlueFerry usa la stessa radio): si riprova senza uscire.
        Uscendo, il servizio spariva e ricompariva e l'iPhone non si riattaccava."""
        def fatto():
            self.falliti = 0
            print("annuncio attivo:", NAME, flush=True)
            self.update_state()

        def errore(err):
            self.falliti = getattr(self, "falliti", 0) + 1
            if "AlreadyExists" in str(err.get_dbus_name()):
                return fatto()
            print("annuncio rimandato:", err, file=sys.stderr, flush=True)
            self.update_state()
            GLib.timeout_add_seconds(2, self.annuncia)
        self.adman.RegisterAdvertisement(self.adv.path, {}, reply_handler=fatto, error_handler=errore)
        return False

    def fai_rileggere(self):
        """L'iPhone legge l'elenco dei servizi quando si collega: se era già collegato prima che comparisse il tocco,
        non lo vede (visto il 23/12/2026). Gli si chiude solo il collegamento LE: rientra da solo e lo rilegge.
        Audio e messaggi (BR/EDR) restano su. Al massimo tre volte, sempre più rade."""
        try:
            acceso = bool(self.radio.Get("org.bluez.Adapter1", "Powered", timeout=2))
        except dbus.DBusException:
            acceso = False
        if acceso != self.acceso:                             # Bluetooth del PC spento o riacceso a finestra aperta
            self.acceso = acceso
            print("Bluetooth del PC", "acceso" if acceso else "spento", flush=True)
            self.update_state()
            if acceso:
                self.annuncia()
        if self.tocco.notifying:
            self.riletture = self.attesa_le = self.lontano = 0
            return True
        try:
            objs = dbus.Interface(self.bus.get_object(BLUEZ, "/"), OM).GetManagedObjects(timeout=3)
        except dbus.DBusException:
            return True
        vivi = [p for p, i in objs.items() if str(i.get("org.bluez.Device1", {}).get("Modalias", "")).lower().startswith("bluetooth:v004c")
                and i["org.bluez.Device1"].get("Paired") and i.get("org.bluez.Bearer.LE1", {}).get("Connected")]
        if not vivi:
            self.attesa_le = 0
            self.lontano += 1
            if self.lontano % 10 == 3:
                self.chiama_le(objs)
            if self.lontano > 30:                             # se n'è andato davvero: al ritorno si ricomincia
                self.riletture = 0
            return True
        self.lontano = 0
        if self.riletture >= 3:
            return True
        self.attesa_le += 1
        if self.attesa_le < (3, 25, 40)[self.riletture]:      # il tempo di agganciarsi da solo
            return True
        self.attesa_le = 0
        self.riletture += 1
        print("l'iPhone non vede il tocco: gli faccio rileggere i servizi (%d)" % self.riletture, flush=True)
        for p in vivi:
            dbus.Interface(self.bus.get_object(BLUEZ, p), "org.bluez.Bearer.LE1").Disconnect(
                reply_handler=lambda: None, error_handler=lambda e: print("rilettura non riuscita:", e.get_dbus_name(), file=sys.stderr, flush=True))
        return True

    def chiama_le(self, objs):
        """Il tocco passa solo dal Bluetooth LE. Lo apriva BlueFerry per gli avvisi delle app: con quelli spenti
        non lo apre nessuno e i clic non arrivano (visto il 25/12/2026). Lo si chiede qui, finché la finestra è aperta."""
        if self.chiamo:
            return
        for p, i in objs.items():
            le = i.get("org.bluez.Bearer.LE1", {})
            if str(i.get("org.bluez.Device1", {}).get("Modalias", "")).lower().startswith("bluetooth:v004c") and le.get("Bonded") and not le.get("Connected"):
                self.chiamo = True

                def fine(e=None):
                    self.chiamo = False
                    if e is None:
                        print("collegamento del tocco aperto", flush=True)
                dbus.Interface(self.bus.get_object(BLUEZ, p), "org.bluez.Bearer.LE1").Connect(reply_handler=fine, error_handler=fine, timeout=30)
                return

    def fatal(self, err):
        print("errore BlueZ:", err, file=sys.stderr, flush=True)
        state("errore")
        GLib.idle_add(sys.exit, 1)

    def report(self):
        if self.sent:
            print("tocchi inviati: %d (iPhone in ascolto: %s)" % (self.sent, self.tocco.notifying), flush=True)
            self.sent = 0
        return True

    def update_state(self):
        state("errore" if not getattr(self, "acceso", True) or (not self.tocco.notifying and getattr(self, "falliti", 0) >= 3)
              else "connesso" if self.tocco.notifying else "in attesa")

    # ---- eventi dalla finestra di controllo
    def handle(self, data):
        kind, body = data[:1], data[1:]
        if kind == b"T" and len(body) == 5:
            giu, x, y = struct.unpack("<BHH", body)
            self.tocca(bool(giu), min(x, 10000), min(y, 10000))
        elif kind == b"K" and len(body) == 8:
            self.kbd.send(body)
            self.boot_kbd.send(body)


    def tocca(self, giu, x, y):
        """Appoggi e stacchi partono subito. Dei movimenti conta solo l'ultimo punto: al massimo uno ogni PASSO,
        così non si forma una coda se il Bluetooth è lento."""
        if giu and self.dito:
            manca = PASSO - (time.monotonic() - self.quando)
            if self.attesa is None and manca > 0:
                GLib.timeout_add(max(1, int(manca * 1000)), self.spedisci)
                self.attesa = (x, y)
            elif self.attesa is not None:
                self.attesa = (x, y)
            else:
                self.invia(1, x, y, 1)
        elif giu:
            self.dito = True
            self.invia(1, x, y, 1)
        elif self.dito:
            self.dito, self.attesa = False, None
            if (x, y) != self.ultimo:
                self.invia(1, x, y, 1)                        # lo stacco è nello stesso punto dell'ultimo movimento
            self.invia(0, x, y, 1)
            GLib.timeout_add(12, self.vuoto)

    def spedisci(self):
        p, self.attesa = self.attesa, None
        if p and self.dito:
            self.invia(1, *p, 1)
        return False

    def vuoto(self):
        if not self.dito:
            self.invia(0, *self.ultimo, 0)
        return False

    def invia(self, giu, x, y, dita):
        self.ultimo, self.quando = (x, y), time.monotonic()
        self.tocco.send(report_tocco(giu, x, y, dita))
        self.sent += 1


def senza():
    """Nessun Bluetooth che sappia fare da accessorio: si esce senza errore, così systemd non riprova all'infinito."""
    print("nessun adattatore Bluetooth LE", file=sys.stderr)
    state("assente")


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    try:
        c_e = any(n.startswith("hci") for n in os.listdir("/sys/class/bluetooth"))
    except OSError:
        c_e = False
    if not c_e:
        return senza()
    objs = dbus.Interface(bus.get_object(BLUEZ, "/"), OM).GetManagedObjects()
    adapter = next((p for p, i in objs.items() if "org.bluez.GattManager1" in i
                    and "org.bluez.LEAdvertisingManager1" in i), None)
    if not adapter:
        return senza()
    hid = Hid(bus, adapter)

    try:
        os.unlink(SOCK)
    except FileNotFoundError:
        pass
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    sock.bind(SOCK)
    os.chmod(SOCK, 0o600)

    def readable(fd, cond):
        while True:
            try:
                hid.handle(sock.recv(64, socket.MSG_DONTWAIT))
            except BlockingIOError:
                return True

    GLib.io_add_watch(sock.fileno(), GLib.IO_IN, readable)
    loop = GLib.MainLoop()
    try:
        from gi.repository import GLibUnix
        add = lambda sig: GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, sig, loop.quit)
    except ImportError:
        add = lambda sig: GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, loop.quit)
    for sig in (signal.SIGTERM, signal.SIGINT):
        add(sig)
    loop.run()
    state("spento")
    try:
        os.unlink(SOCK)
    except OSError:
        pass


if __name__ == "__main__":
    main()
