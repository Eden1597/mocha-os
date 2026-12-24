#!/usr/bin/env python3
"""archivi_uguali.py NUOVA VECCHIA: se un .tar.xz ha lo stesso contenuto di quello già salvato, tiene quello vecchio.

Rifacendoli cambiano solo le date dei file, e ogni salvataggio aggiungeva 270 KB di copie identiche.
"""
import glob
import hashlib
import os
import shutil
import sys
import tarfile


def dentro(p):
    with tarfile.open(p) as t:
        return sorted((m.name, m.type, m.mode, m.linkname, hashlib.sha256(t.extractfile(m).read()).hexdigest() if m.isfile() else "") for m in t)


nuova, vecchia = sys.argv[1:3]
for p in glob.glob(os.path.join(nuova, "icone", "*.tar.xz")):
    v = os.path.join(vecchia, "icone", os.path.basename(p))
    if os.path.exists(v) and dentro(p) == dentro(v):
        shutil.copy2(v, p)
