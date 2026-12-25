"""Ripristina Mocha OS: tre livelli, dal più leggero al più profondo. I file personali non vengono mai toccati.

  mt.py ripristina             apre la finestra
  mt.py ripristina ripara      rimette a posto i file di Mocha OS (le tue scelte restano)
  mt.py ripristina inizio      riporta aspetto e scrivania al primo avvio (prima ne salva una copia)

Il terzo livello (l'intero sistema a un punto precedente) si fa con le snapshot, da Btrfs Assistant.
"""
import json
import os
import shutil
import subprocess
import sys
import threading

from PySide6.QtCore import Property, QObject, Signal, Slot

import core

AGGIORNA = shutil.which("mochaos-aggiorna") or "/usr/bin/mochaos-aggiorna"
SVILUPPO = os.path.join(core.HOME, ".config/mochaos/sviluppo")


def pronto():
    """"" se ripara/inizio si possono usare, altrimenti il motivo."""
    if not os.path.exists(AGGIORNA):
        return "Non disponibile su questo PC"
    if os.path.exists(SVILUPPO):
        return "Non disponibile su questo PC"
    return ""


def data(t):
    """«2026-12-23 20:31:05» -> «23/12/2026, 20:31»."""
    g, _, o = t.partition(" ")
    return "%s, %s" % ("/".join(reversed(g.split("-"))), o[:5]) if g.count("-") == 2 and o else t[:16]


def parse_snapshot(testo):
    """Uscita JSON di «snapper list» -> [{n, quando, cosa}], dalla più recente."""
    try:
        righe = json.loads(testo).get("root", [])
    except (ValueError, AttributeError):
        return []
    out = [{"n": r["number"], "quando": data(r.get("date") or ""), "cosa": r.get("description") or "Punto di ripristino"}
           for r in righe if r.get("number") and r.get("date")]
    return sorted(out, key=lambda r: -r["n"])


def snapshot():
    try:
        r = subprocess.run(["snapper", "-c", "root", "--jsonout", "list"], capture_output=True, text=True, timeout=15)
        return parse_snapshot(r.stdout) if r.returncode == 0 else []
    except (OSError, subprocess.SubprocessError):
        return []


def esegui(cosa):
    motivo = pronto()
    if motivo:
        return False, motivo
    r = subprocess.run([AGGIORNA, "--" + cosa], capture_output=True, text=True)
    righe = [x for x in (r.stdout + r.stderr).strip().split("\n") if x]
    return r.returncode == 0, righe[-1] if righe else ("Fatto" if r.returncode == 0 else "Non riuscito")


class Api(QObject):
    fatto = Signal(str, bool, str)
    snapshotPronte = Signal("QVariant")

    @Property(str, constant=True)
    def motivo(self):
        return pronto()

    @Property(bool, constant=True)
    def riservati(self):
        """I punti ci sono, ma questo utente non amministra il PC."""
        return os.path.isdir("/.snapshots") and not os.access("/.snapshots", os.R_OK)

    @Property(bool, constant=True)
    def assistente(self):
        return bool(shutil.which("btrfs-assistant-launcher"))

    @Slot()
    def leggi(self):
        threading.Thread(target=lambda: self.snapshotPronte.emit(snapshot()), daemon=True).start()

    @Slot(str)
    def fai(self, cosa):
        if cosa not in ("ripara", "inizio"):
            return
        def run():
            ok, testo = esegui(cosa)
            self.fatto.emit(cosa, ok, testo)
        threading.Thread(target=run, daemon=True).start()

    @Slot()
    def apriSnapshot(self):
        subprocess.Popen(["setsid", "-f", "btrfs-assistant-launcher"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(cmd, args):
    if args and args[0] in ("ripara", "inizio"):
        ok, testo = esegui(args[0])
        print(testo, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    return core.run("Ripristina", Api())
