#!/usr/bin/env python3
"""Mocha OS: mette l'italiano nei widget e nelle app di altri autori che non ce l'hanno.

Per ogni NOME.json qui accanto (NOME = plasma_applet_<id>) crea il catalogo dentro il widget installato:
contents/locale/it/LC_MESSAGES/NOME.mo. Un aggiornamento del widget lo toglie: lo rimette il guardiano.
app_NOME.json: catalogo NOME di un'app, in ~/.local/share/locale. Serve finché il sistema non ha il suo:
appena arriva /usr/share/locale/it/LC_MESSAGES/NOME.mo il nostro, che è parziale, si toglie da solo.
    traduci.py            installa dove manca o è cambiato
    traduci.py --togli    toglie i cataloghi
"""
import glob
import json
import os
import struct
import sys

QUI = os.path.dirname(os.path.realpath(__file__))
DATI = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
WIDGET = os.path.join(DATI, "plasma/plasmoids")
SISTEMA = "/usr/share/locale/it/LC_MESSAGES"
FIRMA = b"X-Mocha-OS: 1"


def catalogo(voci):
    """Il file .mo (formato GNU gettext) come byte."""
    m = {"": "Content-Type: text/plain; charset=UTF-8\nLanguage: it\nX-Mocha-OS: 1\nPlural-Forms: nplurals=2; plural=(n != 1);\n"}
    for v in voci:
        chiave = (v["contesto"] + "\x04" if v.get("contesto") else "") + v["inglese"]
        if "plurale" in v:
            m[chiave + "\0" + v["plurale"]] = "\0".join(v["italiano"])
        else:
            m[chiave] = v["italiano"]
    coppie = sorted((k.encode(), t.encode()) for k, t in m.items())
    n, inizio = len(coppie), 28 + 16 * len(coppie)
    tab, testi = [[], []], b""
    for lato in (0, 1):
        for c in coppie:
            tab[lato] += [len(c[lato]), inizio + len(testi)]
            testi += c[lato] + b"\0"
    return struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 0) + struct.pack(f"<{4 * n}I", *tab[0], *tab[1]) + testi


def nostro(mo):
    with open(mo, "rb") as fh:
        return FIRMA in fh.read()


def main(togli=False):
    lavori = []                                   # (json, catalogo da scrivere, serve ancora)
    for f in sorted(glob.glob(os.path.join(QUI, "plasma_applet_*.json"))):
        nome = os.path.basename(f)[:-5]
        contenuti = os.path.join(WIDGET, nome[len("plasma_applet_"):], "contents")
        if os.path.isdir(contenuti):
            lavori.append((f, os.path.join(contenuti, "locale/it/LC_MESSAGES", nome + ".mo"), True))
    for f in sorted(glob.glob(os.path.join(QUI, "app_*.json"))):
        nome = os.path.basename(f)[4:-5] + ".mo"
        mo = os.path.join(DATI, "locale/it/LC_MESSAGES", nome)
        if os.path.exists(mo) and not nostro(mo):
            continue                              # messo da altri: non si tocca
        lavori.append((f, mo, not os.path.exists(os.path.join(SISTEMA, nome))))
    for f, mo, serve in lavori:
        nome = os.path.basename(mo)[:-3]
        if togli or not serve:
            if os.path.exists(mo):
                os.remove(mo)
                print("tolto:", nome)
            continue
        with open(f, encoding="utf-8") as fh:
            dati = catalogo(json.load(fh))
        if os.path.exists(mo):
            with open(mo, "rb") as fh:
                if fh.read() == dati:
                    continue
        os.makedirs(os.path.dirname(mo), exist_ok=True)
        with open(mo + ".tmp", "wb") as fh:
            fh.write(dati)
        os.replace(mo + ".tmp", mo)
        print("aggiornato in italiano:", nome)


if __name__ == "__main__":
    main("--togli" in sys.argv[1:])
