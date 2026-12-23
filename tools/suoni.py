#!/usr/bin/env python3
"""Suoni Mocha 2.

  suoni.py play NOME     suona un evento del tema attivo (es. mocha-focus-end), senza bloccare
  suoni.py auto          sceglie il tema: «notte» dalle 21 alle 7, altrimenti quello normale
Rispetta l'interruttore dei suoni di sistema di KDE (kdeglobals [Sounds] Enable).
"""
import datetime
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
DIRS = [os.path.join(HOME, ".local/share/sounds"), "/usr/share/sounds"]


def kread(key, default=""):
    r = subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "Sounds", "--key", key, "--default", default],
                       capture_output=True, text=True)
    return r.stdout.strip() or default


def find(name, theme=None):
    for th in [theme or kread("Theme", "mochaglass"), "mochaglass"]:
        for d in DIRS:
            for ext in (".oga", ".ogg", ".wav"):
                p = os.path.join(d, th, "stereo", name + ext)
                if os.path.exists(p):
                    return p
    return ""


def play(name):
    if kread("Enable", "true") == "false":
        return False
    p = find(name)
    if not p:
        return False
    subprocess.Popen(["pw-play", "--media-role", "Notification", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    return True


def is_night(now=None):
    h = (now or datetime.datetime.now()).hour
    return h >= 21 or h < 7


def auto(now=None):
    cur = kread("Theme", "mochaglass")
    if not cur.startswith("mochaglass"):
        return cur                             # tema scelto a mano: non lo tocchiamo
    base = cur.removesuffix("-notte")              # ogni timbro (mochaglass, mochaglass-legno…) ha la sua variante
    want = base + "-notte" if is_night(now) else base
    if not any(os.path.isdir(os.path.join(d, want)) for d in DIRS):
        return cur
    if want != cur:
        subprocess.run(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "Sounds", "--key", "Theme", want])
    return want


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["play"] and len(a) > 1:
        sys.exit(0 if play(a[1]) else 1)
    if a[:1] == ["auto"]:
        print(auto())
        sys.exit(0)
    print(__doc__)
