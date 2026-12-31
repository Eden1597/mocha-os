"""Inattivita' su Wayland (protocollo ext-idle-notify-v1 di KWin) via ctypes, senza dipendenze.

    w = IdleWatcher(timeout_ms=300000, on_change=lambda idle: ...)
    w.start()          # thread in sottofondo; w.idle dice se l'utente e' inattivo

Su Wayland GetSessionIdleTime non esiste: questo e' il modo previsto dal compositor. Di suo guarda
solo mouse e tastiera; con inibitori=True rispetta i video: mentre uno blocca lo spegnimento, non risulta inattivo.
"""
import ctypes
import ctypes.util
import threading
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


class wl_message(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("signature", ctypes.c_char_p), ("types", ctypes.c_void_p)]


class wl_interface(ctypes.Structure):
    pass


wl_interface._fields_ = [("name", ctypes.c_char_p), ("version", ctypes.c_int),
                         ("method_count", ctypes.c_int), ("methods", ctypes.POINTER(wl_message)),
                         ("event_count", ctypes.c_int), ("events", ctypes.POINTER(wl_message))]


class wl_argument(ctypes.Union):
    _fields_ = [("i", ctypes.c_int32), ("u", ctypes.c_uint32), ("s", ctypes.c_char_p), ("o", ctypes.c_void_p)]


GLOBAL_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32)
REMOVE_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32)
EVENT_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)


def _messages(*pairs):
    arr = (wl_message * max(1, len(pairs)))()
    for i, (n, sig, types) in enumerate(pairs):
        arr[i].name, arr[i].signature, arr[i].types = n, sig, types
    return arr


class IdleWatcher:
    def __init__(self, timeout_ms, on_change=None, inibitori=False):
        self.inibitori = inibitori
        self.timeout = int(timeout_ms)
        self.on_change = on_change
        self.idle = False
        self.ok = False
        self._keep = []

    def start(self):
        t = threading.Thread(target=self._run, daemon=True)
        t.start()
        return t

    def _run(self):
        try:
            self._loop()
        except Exception as e:          # niente Wayland / protocollo assente: resta "attivo"
            self.error = str(e)
        self.ok = False
        self._set(False)                # collegamento caduto: nel dubbio c'è qualcuno

    def _loop(self):
        lib = ctypes.CDLL(ctypes.util.find_library("wayland-client") or "libwayland-client.so.0")
        lib.wl_display_connect.restype = ctypes.c_void_p
        lib.wl_display_connect.argtypes = [ctypes.c_char_p]
        lib.wl_proxy_marshal_array_flags.restype = ctypes.c_void_p
        lib.wl_proxy_marshal_array_flags.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p,
                                                     ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(wl_argument)]
        lib.wl_proxy_add_listener.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        lib.wl_display_roundtrip.argtypes = [ctypes.c_void_p]
        lib.wl_display_dispatch.argtypes = [ctypes.c_void_p]
        lib.wl_proxy_get_version.argtypes = [ctypes.c_void_p]
        lib.wl_proxy_get_version.restype = ctypes.c_uint32

        display_iface = ctypes.c_void_p.in_dll(lib, "wl_display_interface")
        registry_iface = wl_interface.in_dll(lib, "wl_registry_interface")
        seat_iface = wl_interface.in_dll(lib, "wl_seat_interface")
        del display_iface

        # ext_idle_notification_v1 / ext_idle_notifier_v1
        notif = wl_interface()
        notif_events = _messages((b"idled", b"", None), (b"resumed", b"", None))
        notif_methods = _messages((b"destroy", b"", None))
        notif.name, notif.version = b"ext_idle_notification_v1", 1
        notif.method_count, notif.methods = 1, notif_methods
        notif.event_count, notif.events = 2, notif_events
        types = (ctypes.c_void_p * 3)(ctypes.addressof(notif), None, ctypes.addressof(seat_iface))
        notifier = wl_interface()
        notifier_methods = _messages((b"destroy", b"", None), (b"get_idle_notification", b"nuo", ctypes.addressof(types)),
                                     (b"get_input_idle_notification", b"2nuo", ctypes.addressof(types)))
        notifier.name, notifier.version = b"ext_idle_notifier_v1", 2
        notifier.method_count, notifier.methods = 3, notifier_methods
        notifier.event_count, notifier.events = 0, None
        self._keep += [notif, notif_events, notif_methods, types, notifier, notifier_methods]

        disp = lib.wl_display_connect(None)
        if not disp:
            raise RuntimeError(trad("nessun display Wayland"))
        # wl_display.get_registry (opcode 1)
        args = (wl_argument * 1)()
        args[0].o = None
        reg = lib.wl_proxy_marshal_array_flags(disp, 1, ctypes.addressof(registry_iface), 1, 0, args)
        found = {}

        def on_global(data, registry, name, iface, version):
            if iface in (b"wl_seat", b"ext_idle_notifier_v1") and iface not in found:
                found[iface] = (name, version)

        def on_remove(data, registry, name):
            pass

        cbs = [GLOBAL_CB(on_global), REMOVE_CB(on_remove)]
        reg_listener = (ctypes.c_void_p * 2)(*[ctypes.cast(c, ctypes.c_void_p) for c in cbs])
        self._keep += [cbs, reg_listener]
        lib.wl_proxy_add_listener(reg, reg_listener, None)
        lib.wl_display_roundtrip(disp)
        if b"ext_idle_notifier_v1" not in found or b"wl_seat" not in found:
            raise RuntimeError(trad("il compositor non offre ext-idle-notify"))

        def bind(name, iface, version):
            a = (wl_argument * 4)()
            a[0].u, a[1].s, a[2].u, a[3].o = name, iface.name, version, None
            return lib.wl_proxy_marshal_array_flags(reg, 0, ctypes.addressof(iface), version, 0, a)

        seat = bind(found[b"wl_seat"][0], seat_iface, 1)
        # v2: inattivita' solo dall'input (ignora gli inibitori, es. un'app che tiene acceso lo schermo)
        ver = min(2, found[b"ext_idle_notifier_v1"][1])
        idle_mgr = bind(found[b"ext_idle_notifier_v1"][0], notifier, ver)
        self.input_only = ver >= 2 and not self.inibitori
        a = (wl_argument * 3)()
        a[0].o, a[1].u, a[2].o = None, self.timeout, seat
        note = lib.wl_proxy_marshal_array_flags(idle_mgr, 2 if self.input_only else 1, ctypes.addressof(notif), ver, 0, a)

        def idled(data, proxy):
            self._set(True)

        def resumed(data, proxy):
            self._set(False)

        ev = [EVENT_CB(idled), EVENT_CB(resumed)]
        ev_listener = (ctypes.c_void_p * 2)(*[ctypes.cast(c, ctypes.c_void_p) for c in ev])
        self._keep += [ev, ev_listener]
        lib.wl_proxy_add_listener(note, ev_listener, None)
        lib.wl_display_roundtrip(disp)
        self.ok = True
        while lib.wl_display_dispatch(disp) != -1:
            pass
        self.ok = False

    def _set(self, idle):
        if idle != self.idle:
            self.idle = idle
            if self.on_change:
                try:
                    self.on_change(idle)
                except Exception:
                    pass


if __name__ == "__main__":
    import time
    w = IdleWatcher(2000, lambda i: print("inattivo" if i else "attivo", flush=True))
    w.start()
    time.sleep(1)
    print("collegato:", w.ok, "solo input:", getattr(w, "input_only", None), getattr(w, "error", ""), flush=True)
    time.sleep(6)
