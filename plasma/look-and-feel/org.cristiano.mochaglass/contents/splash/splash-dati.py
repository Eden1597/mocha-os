#!/usr/bin/python3
"""Mocha OS: prima della schermata di caricamento scrive che cosa deve mostrare (Dati.js accanto a Splash.qml).

Parte da plasma-ksplash.service (ExecStartPre), quando Plasma non è ancora pronto: legge solo file. Se qualcosa non torna,
lascia fuori quel pezzo: lo Splash ha un ripiego per tutto.
"""
import glob
import json
import os
import re
import sys

CASA = os.path.expanduser("~")
CONF = os.environ.get("XDG_CONFIG_HOME") or os.path.join(CASA, ".config")
DATI = os.environ.get("XDG_DATA_HOME") or os.path.join(CASA, ".local/share")


def leggi(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return ""


def immagine(v):
    """Indirizzo da dare allo Splash, solo se è un file che c'è."""
    p = v.strip().removeprefix("file://").rstrip("/")
    return "file://" + os.path.realpath(p) if p and os.path.isfile(p) else ""


def gruppi(testo):
    return [(re.findall(r"\[([^\]]*)\]", b.split("\n", 1)[0]), dict(r.split("=", 1) for r in b.split("\n")[1:] if "=" in r))
            for b in re.split(r"\n(?=\[)", "\n" + testo) if b.strip().startswith("[") for b in [b.strip()]]


def collegati(radice="/sys/class/drm"):
    return {re.sub(r"^card\d+-", "", os.path.basename(os.path.dirname(f)))
            for f in glob.glob(radice + "/card*-*/status") if leggi(f).strip() == "connected"}


def ordine(schermi):
    """I monitor collegati, nell'ordine di Plasma (il primo è il principale), dalla disposizione salvata da KWin."""
    try:
        d = {x["name"]: x["data"] for x in json.loads(leggi(os.path.join(CONF, "kwinoutputconfig.json")))}
        nomi = [o.get("connectorName") for o in d["outputs"]]
        for s in d["setups"]:
            accesi = [o for o in s["outputs"] if o.get("enabled") and not o.get("replicationSource")]
            if {nomi[o["outputIndex"]] for o in s["outputs"]} == schermi:
                return [nomi[o["outputIndex"]] for o in sorted(accesi, key=lambda o: o.get("priority", 99))]
    except (ValueError, KeyError, IndexError, TypeError):
        pass
    return sorted(schermi) if len(schermi) == 1 else []


def sfondi(nomi):
    g = gruppi(leggi(os.path.join(CONF, "plasma-org.kde.plasma.desktop-appletsrc")))
    att = re.search(r"^currentActivity=(.+)$", leggi(os.path.join(CONF, "kactivitymanagerdrc")), re.M)
    immagini = {(n[1], n[3]): v.get("Image", "") for n, v in g if len(n) == 5 and n[0] == "Containments" and n[2] == "Wallpaper"}
    res = {}
    for n, v in g:
        if len(n) != 2 or n[0] != "Containments" or not v.get("activityId") or not v.get("lastScreen", "").isdigit():
            continue
        if att and v["activityId"] != att[1]:
            continue
        i = int(v["lastScreen"])
        f = immagine(immagini.get((n[1], v.get("wallpaperplugin")), ""))
        if i < len(nomi) and f:
            res[nomi[i]] = f
    return res


def main(dove):
    isola = leggi(os.path.join(DATI, "plasma/shells/org.kde.plasma.desktop/contents/lockscreen/MochaIsola.js"))
    m = re.search(r'monitor = "([A-Za-z0-9_-]*)", stile = "([a-z]*)"', isola)
    acc = next((v.get("Image", "") for n, v in gruppi(leggi(os.path.join(CONF, "kscreenlockerrc")))
                if n == ["Greeter", "Wallpaper", "org.kde.image", "General"]), "")
    js = (".pragma library\n// scritto da splash-dati.py a ogni accesso\nvar accesso = %s, monitor = %s, stile = %s, schermi = %s;\n"
          % tuple(json.dumps(x) for x in (immagine(acc), m[1] if m else "", m[2] if m else "", sfondi(ordine(collegati())))))
    if leggi(dove) != js:
        with open(dove + ".nuovo", "w", encoding="utf-8") as fh:
            fh.write(js)
        os.replace(dove + ".nuovo", dove)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "Dati.js"))
