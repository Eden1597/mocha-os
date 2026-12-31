#!/usr/bin/env python3
"""Porta sul PC i file cambiati su GitHub, da una versione in poi (dopo «git pull»).

    python3 archivio/porta_sul_pc.py VERSIONE --prova   dice soltanto che cosa cambierebbe
    python3 archivio/porta_sul_pc.py VERSIONE           li copia; quelli di prima vanno in ~/.local/state/mochaos

VERSIONE è quella che il PC ha adesso. Un file del PC si sostituisce solo se è uguale a una versione già salvata:
se anche uno solo è stato cambiato a mano, si ferma senza toccare niente e dice quale.
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
HOME = os.path.expanduser("~")
SEGNO = b"@MOCHAOS_HOME@"
# questi usano il segnaposto nel loro codice: si copiano come sono
COM_E = {"controlla-iso.py", "mochaos-aggiorna", "esporta-repo.py", "salva.sh", "riprendi.sh"}


def git(*a, dati=None):
    return subprocess.run(("git", "-C", REPO, "-c", "core.quotepath=off") + a, input=dati, capture_output=True, check=True).stdout


def destinazione(percorso, mappa):
    for d in sorted(mappa, key=len, reverse=True):
        if percorso.startswith(d + "/"):
            return os.path.join(HOME, mappa[d], percorso[len(d) + 1:])
    return None


def impronta(testo):
    return hashlib.sha1(b"blob %d\0" % len(testo) + testo).hexdigest()            # la stessa di git


def salvate():
    """Per ogni file, le impronte di tutte le versioni salvate."""
    tutte = {}
    for r in git("log", "--format=", "--raw", "--no-abbrev", "--no-renames", "-m").decode().splitlines():
        if r.startswith(":"):
            dati, percorso = r.split("\t", 1)
            tutte.setdefault(percorso, set()).update(dati.split()[2:4])
    return tutte


def main(argv):
    prova = "--prova" in argv
    argv = [a for a in argv if a != "--prova"]
    if len(argv) != 1:
        print(__doc__)
        return 2
    mappa = json.load(open(os.path.join(REPO, "setup/pacchetto/mappa.json"), encoding="utf-8"))
    voci = git("diff", "--name-status", "--no-renames", argv[0], "HEAD").decode().splitlines()
    versioni = salvate()
    archivio = tarfile.open(fileobj=io.BytesIO(git("archive", "HEAD")))
    da_fare, cambiati, uguali, assenti = [], [], 0, []
    for v in voci:
        stato, percorso = v.split("\t", 1)
        d = destinazione(percorso, mappa)
        if d is None or stato == "D":
            continue
        voce = archivio.getmember(percorso)
        if not voce.isfile():
            continue
        nuovo = archivio.extractfile(voce).read()
        if os.path.basename(percorso) not in COM_E:
            nuovo = nuovo.replace(SEGNO, HOME.encode())
        if os.path.exists(d):
            adesso = open(d, "rb").read()
            if adesso == nuovo:
                uguali += 1
                continue
            if not {impronta(adesso), impronta(adesso.replace(HOME.encode(), SEGNO))} & versioni.get(percorso, set()):
                cambiati.append(d)
                continue
        elif stato == "M":                                       # sul PC non c'era già prima: non lo si rimette
            assenti.append(d)
            continue
        da_fare.append((percorso, d, nuovo, bool(voce.mode & 0o100)))
    if cambiati:
        print("Questi file del PC hanno modifiche non salvate: non ho cambiato niente.")
        print("\n".join("  " + c for c in cambiati))
        return 1
    print("%d file da aggiornare, %d già a posto, %d che sul PC non ci sono." % (len(da_fare), uguali, len(assenti)))
    if prova or not da_fare:
        return 0
    copie = os.path.join(HOME, ".local/state/mochaos/prima-" + time.strftime("%Y%m%d-%H%M%S"))
    for percorso, d, nuovo, esegue in da_fare:
        vero = os.path.realpath(d)
        if os.path.exists(vero):
            os.makedirs(os.path.dirname(os.path.join(copie, percorso)), exist_ok=True)
            shutil.copy2(vero, os.path.join(copie, percorso))
        os.makedirs(os.path.dirname(vero), exist_ok=True)
        with open(vero + ".nuovo", "wb") as f:                    # prima intero accanto, poi al suo posto
            f.write(nuovo)
        os.chmod(vero + ".nuovo", 0o755 if esegue else os.stat(vero).st_mode & 0o777 if os.path.exists(vero) else 0o644)
        os.replace(vero + ".nuovo", vero)
    print("Fatto. I file di prima sono in " + copie)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
