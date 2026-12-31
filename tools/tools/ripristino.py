"""Ripristina Mocha OS: tre livelli, dal più leggero al più profondo. I file personali non vengono mai toccati.

  mt.py ripristina             apre la finestra
  mt.py ripristina ripara      rimette a posto i file di Mocha OS (le tue scelte restano)
  mt.py ripristina inizio      riporta aspetto e scrivania al primo avvio (prima ne salva una copia)
  mt.py ripristina salva FILE | riprendi FILE     il tuo Mocha in un file (tools/tuomocha.py)

Il terzo livello (l'intero sistema a un punto precedente) si fa con le snapshot, da Btrfs Assistant.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time

from PySide6.QtCore import Property, QObject, Signal, Slot

import core
from tools import tuomocha
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import misura, trad  # noqa: E402

AGGIORNA = shutil.which("mochaos-aggiorna") or "/usr/bin/mochaos-aggiorna"
SVILUPPO = os.path.join(core.HOME, ".config/mochaos/sviluppo")


def pronto():
    """"" se ripara/inizio si possono usare, altrimenti il motivo."""
    if not os.path.exists(AGGIORNA):
        return trad("Non disponibile su questo PC")
    if os.path.exists(SVILUPPO):
        return trad("Non disponibile su questo PC")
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
    out = [{"n": r["number"], "quando": data(r.get("date") or ""), "cosa": r.get("description") or trad("Punto di ripristino")}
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
    return r.returncode == 0, righe[-1] if righe else (trad("Fatto") if r.returncode == 0 else trad("Non riuscito"))


FILTRO = trad("Mocha salvato (*.mocha)")


def umano(b):
    return misura("%d MB" % round(b / 1e6) if b >= 1e6 else "%d KB" % max(1, round(b / 1e3)))


class Api(QObject):
    fatto = Signal(str, bool, str)
    snapshotPronte = Signal("QVariant")
    scelto = Signal(str, str)                                    # file da riprendere: percorso, quando è stato salvato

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

    # ---- il tuo Mocha in un file
    @Property(bool, notify=fatto)
    def tornabile(self):
        return bool(tuomocha.ultima_copia())

    @Slot()
    def salvaFile(self):
        from PySide6.QtCore import QStandardPaths as Q
        from PySide6.QtWidgets import QFileDialog
        doc = Q.writableLocation(Q.StandardLocation.DocumentsLocation) or core.HOME
        p, _ = QFileDialog.getSaveFileName(None, trad("Salva il tuo Mocha"), os.path.join(doc, trad("Il mio Mocha") + time.strftime(" %d-%m-%Y.mocha")), FILTRO)
        if not p:
            self.fatto.emit("", True, "")
            return
        p = p if p.endswith(".mocha") else p + ".mocha"
        def run():
            try:
                r = tuomocha.salva(p)
                self.fatto.emit("salva", True, trad("Salvato in «%s» (%s)") % (r["file"].replace(core.HOME + "/", ""), umano(r["peso"])))
            except (tuomocha.Errore, OSError) as e:
                self.fatto.emit("salva", False, str(e) if isinstance(e, tuomocha.Errore) else trad("Non riesco a scrivere in quella cartella"))
        threading.Thread(target=run, daemon=True).start()

    @Slot()
    def scegliFile(self):
        from PySide6.QtWidgets import QFileDialog
        p, _ = QFileDialog.getOpenFileName(None, trad("Riprendi il tuo Mocha"), core.HOME, FILTRO)
        if not p:
            return
        try:
            self.scelto.emit(p, data(tuomocha.leggi(p)[0].get("creato") or ""))
        except tuomocha.Errore as e:
            self.fatto.emit("", False, str(e))

    @Slot(str)
    def riprendiFile(self, p):
        p = p or tuomocha.ultima_copia()
        def run():
            # in un'unità sua: riavviando la barra o l'isola, systemd chiuderebbe anche chi è partito da lì
            mt = os.path.join(core.HERE, "mt.py")
            try:
                r = subprocess.run(["systemd-run", "--user", "--collect", "--quiet", "--wait", "--pipe", sys.executable, mt, "ripristina", "riprendi", p],
                                   capture_output=True, text=True, stdin=subprocess.DEVNULL)
                ok, err = r.returncode == 0, r.stderr.strip().split("\n")[-1]
            except OSError as e:
                ok, err = False, str(e)
            self.fatto.emit("riprendi", ok, trad("Ripreso. Per vedere proprio tutto, esci e rientra.") if ok else err or trad("Non riuscito"))
        threading.Thread(target=run, daemon=True).start()

    @Slot()
    def apriSnapshot(self):
        subprocess.Popen(["setsid", "-f", "btrfs-assistant-launcher"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(cmd, args):
    if args and args[0] in ("ripara", "inizio"):
        ok, testo = esegui(args[0])
        print(testo, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    if len(args) == 2 and args[0] in ("salva", "riprendi"):
        return tuomocha.main(args)
    return core.run("Ripristina", Api())
