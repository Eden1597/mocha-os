#!/usr/bin/env python3
"""Mouse e tastiera finti, solo dentro il desktop virtuale delle prove (KWin EIS + libei).

Uso: mouse.py AZIONE …   azioni in ordine:
  sposta:X,Y   clic:X,Y   destro:X,Y   doppio:X,Y   tasto:CODICE[+CODICE]   giu:CODICE   su:CODICE   aspetta:SECONDI
I codici dei tasti sono quelli di linux/input-event-codes.h (28 Invio, 1 Esc, 15 Tab, 56 Alt, 125 Meta).
Si rifiuta di partire fuori da una prova: i suoi clic non devono mai arrivare al desktop vero.
"""
import ctypes as C
import os
import select
import sys
import time

import dbus

if not os.environ.get("MOCHA_FOTO") or not os.environ.get("WAYLAND_DISPLAY", "").startswith("mocha-foto-"):
    sys.exit("mouse.py funziona solo dentro foto.sh o una prova con MOCHA_FOTO")

L = C.CDLL("libei.so.1")
V = C.c_void_p
for nome, ris, arg in (("ei_new_sender", V, [V]), ("ei_configure_name", None, [V, C.c_char_p]),
                       ("ei_setup_backend_fd", C.c_int, [V, C.c_int]), ("ei_get_fd", C.c_int, [V]),
                       ("ei_dispatch", None, [V]), ("ei_get_event", V, [V]), ("ei_event_get_type", C.c_int, [V]),
                       ("ei_event_get_seat", V, [V]), ("ei_event_get_device", V, [V]), ("ei_event_unref", V, [V]),
                       ("ei_device_ref", V, [V]), ("ei_device_has_capability", C.c_bool, [V, C.c_int]),
                       ("ei_device_start_emulating", None, [V, C.c_uint32]), ("ei_now", C.c_uint64, [V]),
                       ("ei_device_frame", None, [V, C.c_uint64]),
                       ("ei_device_pointer_motion_absolute", None, [V, C.c_double, C.c_double]),
                       ("ei_device_button_button", None, [V, C.c_uint32, C.c_bool]),
                       ("ei_device_keyboard_key", None, [V, C.c_uint32, C.c_bool])):
    f = getattr(L, nome)
    f.restype, f.argtypes = ris, arg
ASSOLUTO, TASTIERA, PULSANTE = 1 << 1, 1 << 2, 1 << 5

k = dbus.SessionBus().get_object("org.kde.KWin", "/org/kde/KWin/EIS/RemoteDesktop")
fd, _ = k.connectToEIS(dbus.Int32(1 | 2 | 4), dbus_interface="org.kde.KWin.EIS.RemoteDesktop")
ei = L.ei_new_sender(None)
L.ei_configure_name(ei, b"prove di Mocha OS")
if L.ei_setup_backend_fd(ei, fd.take()) != 0:
    sys.exit("KWin non accetta il mouse finto")
mouse = tasti = None


def gira(s):
    global mouse, tasti
    fine = time.time() + s
    while (resta := fine - time.time()) > 0:
        select.select([L.ei_get_fd(ei)], [], [], resta)
        L.ei_dispatch(ei)
        while e := L.ei_get_event(ei):
            t = L.ei_event_get_type(e)
            if t == 3:
                L.ei_seat_bind_capabilities(V(L.ei_event_get_seat(e)), C.c_int(1), C.c_int(ASSOLUTO),
                                            C.c_int(TASTIERA), C.c_int(PULSANTE), None)
            elif t == 8:
                d = L.ei_device_ref(L.ei_event_get_device(e))
                L.ei_device_start_emulating(d, 1)
                if L.ei_device_has_capability(d, ASSOLUTO):
                    mouse = d
                if L.ei_device_has_capability(d, TASTIERA):
                    tasti = d
            L.ei_event_unref(e)


def fatto(d, pausa=0.06):
    L.ei_device_frame(d, L.ei_now(ei))
    gira(pausa)


def vai(x, y):
    L.ei_device_pointer_motion_absolute(mouse, x - 1, y)
    fatto(mouse)
    L.ei_device_pointer_motion_absolute(mouse, x, y)
    fatto(mouse, 0.25)


def premi(b):
    for giu in (True, False):
        L.ei_device_button_button(mouse, b, giu)
        fatto(mouse)


gira(1)
if not mouse:
    sys.exit("nessun mouse finto disponibile")
for a in sys.argv[1:]:
    cosa, _, val = a.partition(":")
    if cosa == "aspetta":
        gira(float(val))
    elif cosa in ("giu", "su"):
        L.ei_device_keyboard_key(tasti, int(val), cosa == "giu")
        fatto(tasti)
    elif cosa == "tasto":
        codici = [int(x) for x in val.split("+")]
        for giu, el in ((True, codici), (False, codici[::-1])):
            for c in el:
                L.ei_device_keyboard_key(tasti, c, giu)
                fatto(tasti)
    else:
        vai(*(float(x) for x in val.split(",")))
        for _ in range({"clic": 1, "destro": 1, "doppio": 2}.get(cosa, 0)):
            premi(0x111 if cosa == "destro" else 0x110)
    gira(0.3)
