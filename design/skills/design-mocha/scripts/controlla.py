#!/usr/bin/env python3
"""Controllo automatico della guida di stile su file QML di Mocha OS. Legge soltanto.
Uso: controlla.py FILE.qml…    Esce con 1 se trova qualcosa da correggere («DA CORREGGERE»);
le voci «da guardare» chiedono un giudizio."""
import re
import sys

ANGOLI = {32, 26, 24, 20, 16, 12}
TESTI = {28, 20, 16, 14, 13, 12, 11}
TAVOLOZZA = {"cdd6f4", "11111b", "181825", "1e1e2e", "a6e3a1", "fab387", "f38ba8", "f9e2af", "b4befe"}
grave = 0


def di(f, n, peso, cosa):
    global grave
    grave += peso == "DA CORREGGERE"
    print("%s:%d  %s  %s" % (f, n, peso, cosa))


for f in sys.argv[1:]:
    testo = open(f, encoding="utf-8").read()
    for n, r in enumerate(testo.splitlines(), 1):
        r = re.sub(r"(^|\s)//.*", "", r)
        if "Infinite" not in r and "loops" not in r:
            for d in re.findall(r"duration: *(\d+) *(?=$|[;}])", r):
                if int(d) <= 600:
                    di(f, n, "DA CORREGGERE", "durata fissa %s: usa Theme.ms(%s), così segue «Lentezza animazioni»" % (d, d))
        for h in re.findall(r'"#(?:[0-9a-fA-F]{2})?([0-9a-fA-F]{6})"', r):
            di(f, n, "da guardare" if h.lower() in TAVOLOZZA | {"000000", "ffffff"} else "DA CORREGGERE",
               "colore scritto a mano #%s: usa Theme" % h)
        for a in re.findall(r"\bradius: *(\d+)\b(?! *\*)", r):
            if int(a) > 6 and int(a) not in ANGOLI:
                di(f, n, "da guardare", "angolo %s fuori scala (32 26 24 20 16 12 o metà altezza)" % a)
        for t in re.findall(r"\b(?:size|pixelSize): *(\d+(?:\.\d+)?)\b", r):
            if float(t) < 11:
                di(f, n, "DA CORREGGERE", "testo a %s pixel: il minimo è 11" % t)
            elif float(t) < 30 and float(t) not in TESTI:
                di(f, n, "da guardare", "testo a %s fuori scala (28 20 16 14 13 12 11)" % t)
        for a in re.findall(r"\balpha: *(0?\.\d+)", r):
            if float(a) < 0.6 and "enabled" not in r:
                di(f, n, "DA CORREGGERE", "testo con opacità %s: il minimo è 0.6" % a)
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', r):
            if re.search(r"[a-zàèéìòù]\.\.\.", s):
                di(f, n, "DA CORREGGERE", "usa «…» al posto di tre punti: " + s[:60])
            if re.search(r"[“”]", s):
                di(f, n, "DA CORREGGERE", "usa le virgolette « »: " + s[:60])
            if re.search(r"[a-zàèéìòù]!$", s) or re.search(r"[\U0001F300-\U0001FAFF✨✅]", s):
                di(f, n, "DA CORREGGERE", "niente punto esclamativo o emoji: " + s[:60])
    if re.search(r"^Window|\nWindow", testo):
        if "Escape" not in testo and "onEscapePressed" not in testo:
            di(f, 1, "DA CORREGGERE", "la finestra non si chiude con Esc")
        if "FramelessWindowHint" in testo and "Chiudi {" not in testo:
            di(f, 1, "da guardare", "nessuna X (componente Chiudi): va bene solo per schede e pannelli che si chiudono da soli")
sys.exit(1 if grave else 0)
