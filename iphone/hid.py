#!/usr/bin/env python3
"""Mouse + tastiera Bluetooth LE (HID over GATT) per comandare l'iPhone dal PC.

Il PC si presenta all'iPhone come una periferica Bluetooth (come un mouse/tastiera
qualunque): l'iPhone lo abbina da Impostazioni > Bluetooth e, con AssistiveTouch
attivo, mostra un puntatore. Gli eventi arrivano dalla finestra pad.py tramite un
socket Unix nel runtime dir dell'utente.

Protocollo del socket (datagrammi):
  b'M' + <B buttons><h dx><h dy><b wheel><b pan>   movimento/pulsanti mouse
  b'K' + 8 byte                                     report tastiera (mod, 0, 6 tasti)
"""
import os, signal, socket, struct, sys

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib

import pwd
NAME = "PC di " + ((pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].split() or [os.environ.get("USER", "casa")])[0])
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

# Due servizi HID separati e senza "report ID": iOS ignora il mouse se è nello stesso
# report map della tastiera con report numerati (la tastiera funziona, il puntatore no).
KBD_MAP = bytes([
    0x05, 0x01, 0x09, 0x06, 0xA1, 0x01,
    0x05, 0x07, 0x19, 0xE0, 0x29, 0xE7, 0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x08, 0x81, 0x02,
    0x95, 0x01, 0x75, 0x08, 0x81, 0x01,
    0x95, 0x05, 0x75, 0x01, 0x05, 0x08, 0x19, 0x01, 0x29, 0x05, 0x91, 0x02,
    0x95, 0x01, 0x75, 0x03, 0x91, 0x01,
    0x95, 0x06, 0x75, 0x08, 0x15, 0x00, 0x26, 0xFF, 0x00, 0x05, 0x07, 0x19, 0x00, 0x2A, 0xFF, 0x00, 0x81, 0x00,
    0xC0,
])
MOUSE_MAP = bytes([
    0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x09, 0x01, 0xA1, 0x00,
    0x05, 0x09, 0x19, 0x01, 0x29, 0x05, 0x15, 0x00, 0x25, 0x01, 0x95, 0x05, 0x75, 0x01, 0x81, 0x02,
    0x95, 0x01, 0x75, 0x03, 0x81, 0x03,
    0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x09, 0x38, 0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x03, 0x81, 0x06,
    0x05, 0x0C, 0x0A, 0x38, 0x02, 0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x01, 0x81, 0x06,
    0xC0, 0xC0,
])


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
                "Appearance": dbus.UInt16(0x03C2),   # mouse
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
        m = hid_service(0, MOUSE_MAP)
        self.mouse = Characteristic(bus, m, rep, ["encrypt-read", "notify"], bytes(5), self.update_state)
        Descriptor(bus, self.mouse, ref, ["read"], [0, 1])
        # report "boot": iOS può chiedere la modalità semplificata (pulsanti, X, Y)
        self.boot_mouse = Characteristic(bus, m, "00002a33-0000-1000-8000-00805f9b34fb", ["read", "notify"], bytes(3))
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
        self.adman = dbus.Interface(ad, "org.bluez.LEAdvertisingManager1")
        self.annuncia()

        self.buttons, self.acc, self.sent = 0, [0, 0, 0, 0], 0
        GLib.timeout_add_seconds(5, self.report)
        GLib.timeout_add(12, self.flush)
        self.update_state()

    def annuncia(self):
        """L'annuncio può fallire per un attimo (BlueFerry usa la stessa radio): si riprova senza uscire.
        Uscendo, il servizio spariva e ricompariva e l'iPhone non si riattaccava al mouse."""
        def errore(err):
            print("annuncio rimandato:", err, file=sys.stderr, flush=True)
            GLib.timeout_add_seconds(2, self.annuncia)
        self.adman.RegisterAdvertisement(self.adv.path, {}, error_handler=errore,
                                         reply_handler=lambda: print("annuncio attivo:", NAME, flush=True))
        return False

    def fatal(self, err):
        print("errore BlueZ:", err, file=sys.stderr, flush=True)
        state("errore")
        GLib.idle_add(sys.exit, 1)

    def report(self):
        if self.sent:
            print("report mouse inviati: %d (iPhone in ascolto: %s)" % (self.sent, self.mouse.notifying), flush=True)
            self.sent = 0
        return True

    def update_state(self):
        state("connesso" if self.mouse.notifying else "in attesa")

    # ---- eventi dalla finestra di controllo
    def handle(self, data):
        kind, body = data[:1], data[1:]
        if kind == b"M" and len(body) == 7:
            btn, dx, dy, wh, pan = struct.unpack("<Bhhbb", body)
            for i, v in enumerate((dx, dy, wh, pan)):
                self.acc[i] += v
            if btn != self.buttons:
                self.buttons = btn
                self.flush(force=True)
        elif kind == b"K" and len(body) == 8:
            self.kbd.send(body)
            self.boot_kbd.send(body)


    def flush(self, force=False):
        # al massimo qualche report per intervallo: il collegamento BLE non regge di più
        for _ in range(4):
            if not force and not any(self.acc):
                break
            part = [max(-127, min(127, v)) for v in self.acc]
            self.acc = [v - p for v, p in zip(self.acc, part)]
            self.mouse.send(struct.pack("<Bbbbb", self.buttons, *part))
            self.boot_mouse.send(struct.pack("<Bbb", self.buttons, part[0], part[1]))
            self.sent += 1
            force = False
        return True


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    objs = dbus.Interface(bus.get_object(BLUEZ, "/"), OM).GetManagedObjects()
    adapter = next((p for p, i in objs.items() if "org.bluez.GattManager1" in i
                    and "org.bluez.LEAdvertisingManager1" in i), None)
    if not adapter:
        print("nessun adattatore Bluetooth LE", file=sys.stderr)
        state("errore")
        sys.exit(1)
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
