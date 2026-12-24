#!/usr/bin/env python3
"""Mocha OS — il colore dello sfondo di serie: «Curva di luce» nei suoi colori resta pesca, di giorno e di notte.

  accento_serie.py SFONDO…    stampa il colore se gli sfondi sono tutti quello di serie, altrimenti niente

La luce della curva e' lilla a sinistra e pesca a destra: il conto dei colori sceglierebbe il lilla.
Con un altro sfondo, o con «Curva di luce» in un'altra colorazione, l'accento lo decide lo sfondo come sempre.
"""
import json
import os
import re
import sys

NOME, COLORE = "Curva di luce", "#f2b48c"
COPPIA = os.path.expanduser("~/.local/state/mochaglass-coppia.json")      # scelto in Studio: segue giorno e notte
SUO = re.compile(r"(Mocha OS - )?%s( \((esteso|verticale)\))?\.(jpg|png)|%s - originale .*\.jpg" % (NOME, NOME))


def dalla_coppia(percorso=COPPIA):
    """I file (anche i pezzi per piu' monitor, che non hanno il nome dello sfondo) della coppia, se e' quella di serie."""
    try:
        with open(percorso) as fh:
            c = json.load(fh)
        scelte = c["scelta"].values()
        if scelte and all(isinstance(s, dict) and s.get("nome") == NOME and s.get("colore") == "originale" for s in scelte):
            return {f for m in c["sfondi"].values() for f in m.values()}
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        pass
    return set()


def di_serie(sfondi, percorso=COPPIA):
    pezzi = None
    for f in sfondi:
        if SUO.fullmatch(os.path.basename(f)):
            continue
        pezzi = dalla_coppia(percorso) if pezzi is None else pezzi
        if f not in pezzi:
            return False
    return bool(sfondi)


if __name__ == "__main__":
    if di_serie(sys.argv[1:]):
        print(COLORE)
