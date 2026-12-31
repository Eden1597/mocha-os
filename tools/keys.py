#!/usr/bin/env python3
"""Mocha Tools — lanciatori (.desktop) e scorciatoie globali dei nuovi strumenti.

  keys.py install    crea i lanciatori in ~/.local/share/applications e registra le scorciatoie
  keys.py remove     li toglie

Le scorciatoie si registrano in KGlobalAccel come quelle create da Impostazioni di sistema
(componente = file .desktop, azione "_launch"): compaiono e si cambiano li', e nel widget Scorciatoie.
"""
import os
import sys

HOME = os.path.expanduser("~")
MT = os.path.join(HOME, ".local/share/mochaglass-tools/mt.py")
APPS = os.path.join(HOME, ".local/share/applications")

META, SHIFT, CTRL, ALT = 0x10000000, 0x02000000, 0x04000000, 0x08000000

# file, nome, icona, comando, scorciatoia (modificatori, tasto Qt), mostrata nel menu
LAUNCHERS = [
    ("mochaglass-cattura", "Cattura", "mochaglass-cattura", "cattura", (META | ALT, ord("C")), True),
    ("mochaglass-detta", "Detta ovunque", "mochaglass-detta", "detta", (META | ALT, ord("D")), False),
    ("mochaglass-colore", "Contagocce", "mochaglass-colore", "colore", (META | SHIFT, ord("C")), False),
    ("mochaglass-audio-prossima", "Uscita audio successiva", "mochaglass-audio-prossima", "audio prossima", (META | ALT, ord("A")), False),
    ("mochaglass-mixer", "Mixer audio", "mochaglass-mixer", "audio", (META | ALT, ord("M")), True),
    ("mochaglass-schermi", "Schermi", "mochaglass-schermi", "schermi", (META | SHIFT, ord("P")), True),
    ("mochaglass-giochi", "Mocha Giochi", "mochaglass-giochi", "giochi", (META | SHIFT, ord("G")), True),
    ("mochaglass-oggi", "Giornata", "mochaglass-oggi", "oggi", (META | ALT, ord("O")), True),
    ("mochaglass-note", "Note veloci", "mochaglass-note", "note", (META | ALT, ord("N")), False),
    ("mochaglass-tempo", "Tempo d'uso", "mochaglass-tempo", "tempo", None, False),
    ("mochaglass-riepilogo", "Riepilogo della settimana", "mochaglass-riepilogo", "riepilogo", None, False),
    ("mochaglass-attivita", "Attività", "mochaglass-attivita", "attivita", (META | ALT, ord("W")), True),
    ("mochaglass-accento-musica", "Accento dalla musica", "mochaglass-accento-musica", "accento musica", None, False),
    ("mochaglass-dove", "Dove eravamo", "mochaglass-dove", "dove", (META, ord("Z")), False),
    ("mochaglass-appunti", "Appunti", "mochaglass-appunti", "appunti", None, True),
    ("mochaglass-testo", "Frasi pronte", "mochaglass-testo", "testo", (META | ALT, ord("T")), False),
    ("mochaglass-incolla", "Incolla come…", "mochaglass-incolla", "incolla", (META | SHIFT, ord("V")), False),
    ("mochaglass-custodia", "Custodia", "mochaglass-custodia", "custodia", None, False),
    ("mochaglass-foto-iphone", "Foto dell'iPhone", "mochaglass-foto-iphone", "foto-iphone", None, False),
    ("mochaglass-sottotitoli", "Sottotitoli dal vivo", "mochaglass-sottotitoli", "sottotitoli", None, True),
    ("mochaglass-cattura-lunga", "Cattura lunga", "mochaglass-cattura-lunga", "cattura-lunga", None, False),
    ("mochaglass-trasmetti", "Trasmetti alla TV", "mochaglass-trasmetti", "trasmetti", None, False),
    ("mochaglass-ponte", "Telefono", "mochaglass-ponte", "telefono", None, True),
    ("mochaglass-salute", "Salute", "mochaglass-salute", "salute", None, True),
    ("mochaglass-lento", "Perché è lento?", "mochaglass-lento", "lento", (META, 0x01000000), False),
    ("mochaglass-pulizia", "Pulizia", "mochaglass-pulizia", "pulizia", None, False),
]


def key_text(keys):
    """(modificatori, tasto Qt) -> «Meta+Alt+T»."""
    mods, key = keys
    parts = [n for bit, n in ((META, "Meta"), (CTRL, "Ctrl"), (ALT, "Alt"), (SHIFT, "Shift")) if mods & bit]
    return "+".join(parts + ["Esc" if key == 0x01000000 else chr(key)])


def nomi(name):
    """Le righe Name= in tutte le lingue: il lanciatore resta giusto anche cambiando lingua."""
    return "\n".join("Name%s=%s" % ("[%s]" % l if l else "", n) for l, n in in_tutte(name).items())


def desktop_text(name, icon, cmd, shown, keys=None):
    # X-KDE-Shortcuts: senza questa riga KGlobalAccel registra il tasto ma non lo attiva (nessuna reazione ai tasti)
    return ("[Desktop Entry]\nType=Application\n%s\nIcon=%s\nExec=python3 %s %s\n"
            "Categories=Utility;\nX-MochaGlass=true\n%s%s"
            % (nomi(name), icon, MT, cmd, "X-KDE-Shortcuts=%s\n" % key_text(keys) if keys else "",
               ("" if shown else "NoDisplay=true\n") + ("StartupNotify=false\n" if cmd == "detta" else "")))   # niente icona che salta nel dock


def bus():
    from gi.repository import Gio
    return Gio.bus_get_sync(Gio.BusType.SESSION, None)


def call(method, sig, args, reply=None):
    from gi.repository import GLib
    return bus().call_sync("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel", method,
                           GLib.Variant(sig, args), GLib.VariantType(reply) if reply else None, 0, 5000, None)


def register(fid, name, keys):
    action = [fid + ".desktop", "_launch", name, name]
    call("doRegister", "(as)", (action,))
    call("setForeignShortcutKeys", "(asa(ai))", (action, [([keys[0] | keys[1]],)] if keys else []))


def install():
    os.makedirs(APPS, exist_ok=True)
    # le vecchie registrazioni "a mano" restano inattive: si tolgono e KGlobalAccel rilegge X-KDE-Shortcuts dai file
    for fid, name, icon, cmd, keys, shown in LAUNCHERS:
        if keys:
            try:
                call("unregister", "(ss)", (fid + ".desktop", "_launch"))
            except Exception:
                pass
    for fid, name, icon, cmd, keys, shown in LAUNCHERS:
        with open(os.path.join(APPS, fid + ".desktop"), "w") as fh:
            fh.write(desktop_text(name, icon, cmd, shown, keys))
    os.system("update-desktop-database -q %s 2>/dev/null; kbuildsycoca6 --noincremental >/dev/null 2>&1" % APPS)
    print("lanciatori e scorciatoie installati")


def remove():
    for fid, *_ in LAUNCHERS:
        try:
            call("unregister", "(ss)", (fid + ".desktop", "_launch"))
        except Exception:
            pass
        try:
            os.remove(os.path.join(APPS, fid + ".desktop"))
        except OSError:
            pass


if __name__ == "__main__":
    {"install": install, "remove": remove}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
