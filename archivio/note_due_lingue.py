#!/usr/bin/env python3
"""Unisce le novità di una versione nelle due lingue, per la pagina su GitHub.

Uso: note_due_lingue.py ITALIANO.md INGLESE.md
"""
import sys


def unisci(italiano, inglese):
    return ("<details>\n<summary><b>Italiano</b> (clic per aprire)</summary>\n\n<br>\n\n%s\n\n</details>\n\n%s\n"
            % (italiano.strip(), inglese.strip()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    testi = []
    for percorso in sys.argv[1:]:
        with open(percorso, encoding="utf-8") as f:
            testi.append(f.read())
    sys.stdout.write(unisci(*testi))
