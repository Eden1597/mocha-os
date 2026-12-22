#!/usr/bin/env python3
"""Sfondi vivi: accende/spegne lo sfondo animato (plugin org.cristiano.mochavivo) su tutti i monitor.

  vivi.py on | off | stato
  vivi.py prova pioggia|temporale|neve|nebbia|nuvole|stelle|sole [SECONDI]   anteprima di un effetto (60 s)
L'immagine resta la stessa: rotazione, Studio e colore d'accento continuano a funzionare.
"""
import json
import os
import subprocess
import sys

VIVO, IMAGE = "org.cristiano.mochavivo", "org.kde.image"


def plasma(script):
    r = subprocess.run(["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script],
                       capture_output=True, text=True, timeout=20)
    return r.stdout.strip()


def script(on):
    target = VIVO if on else IMAGE
    return ('var ds=desktops();for(var i=0;i<ds.length;i++){var d=ds[i];if(d.screen<0)continue;'
            'd.currentConfigGroup=["Wallpaper","%s","General"];var img=d.readConfig("Image","");'
            'd.wallpaperPlugin=%s;d.currentConfigGroup=["Wallpaper",%s,"General"];if(img)d.writeConfig("Image",img)}'
            % (IMAGE, json.dumps(target), json.dumps(target)))


def active():
    return VIVO in plasma('var o=[];var ds=desktops();for(var i=0;i<ds.length;i++)if(ds[i].screen>=0)o.push(ds[i].wallpaperPlugin);print(o.join(","))')


PROVA = os.path.expanduser("~/.cache/mochaglass-vivo-prova.json")
MOODS = {"pioggia": ("rain", None), "temporale": ("storm", None), "neve": ("snow", None), "nebbia": ("fog", None),
         "nuvole": ("cloudy", None), "stelle": ("clear", True), "sole": ("clear", False)}


def prova(name, secs=60):
    import time
    mood, night = MOODS[name]
    data = {"mood": mood, "until": time.time() + secs}
    if night is not None:
        data["night"] = night
    with open(PROVA, "w") as fh:
        json.dump(data, fh)


def main(argv):
    cmd = argv[0] if argv else "stato"
    if cmd == "prova":
        if len(argv) < 2 or argv[1] not in MOODS:
            print("effetti:", ", ".join(MOODS))
            return 2
        prova(argv[1], int(argv[2]) if len(argv) > 2 and argv[2].isdigit() else 60)
        print("anteprima «%s» entro 10 secondi" % argv[1])
        return 0
    if cmd in ("on", "off"):
        plasma(script(cmd == "on"))
    print("acceso" if active() else "spento")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
