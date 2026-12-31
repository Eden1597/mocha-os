"""Contagocce: si clicca un punto dello schermo (selettore di KWin) e il colore va negli appunti.
La notifica mostra il campione e permette di copiarlo anche come rgb() o hsl(); gli ultimi
12 colori restano in ~/.local/state/mochaglass-tools/colori.json (li mostra Hover)."""
import colorsys
import os
import re
import subprocess
import time
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HIST_MAX = 12


def parse_pick(out):
    """'((4294945147,),)' o '((uint32 4294945147,),)' -> (r, g, b). Il 32 di «uint32» non è il colore."""
    m = re.search(r"\b\d+\b", out)
    v = int(m.group()) if m else None
    if v is None:
        return None
    return (v >> 16) & 255, (v >> 8) & 255, v & 255


def formats(rgb):
    r, g, b = rgb
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return {"hex": "#%02x%02x%02x" % rgb, "rgb": "rgb(%d, %d, %d)" % rgb,
            "hsl": "hsl(%d, %d%%, %d%%)" % (round(h * 360) % 360, round(s * 100), round(l * 100))}


def remember(hist, hexv):
    hist = [h for h in hist if h != hexv]
    return ([hexv] + hist)[:HIST_MAX]


def scegli():
    """Il colore di un punto dello schermo, in tutte le forme; {} se hai premuto Esc."""
    r = subprocess.run(["gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", "/ColorPicker",
                        "--method", "org.kde.kwin.ColorPicker.pick"], capture_output=True, text=True, timeout=300)
    rgb = parse_pick(r.stdout) if r.returncode == 0 else None
    return formats(rgb) if rgb else {}


def ricorda(hexv):
    """Lo mette in cima agli ultimi colori, e li restituisce."""
    import core
    path = os.path.join(core.STATE, "colori.json")
    ultimi = remember(core.load_json(path, []), hexv)
    core.save_json(path, ultimi)
    return ultimi


def main(cmd, args):
    import core
    f = scegli()
    if not f:
        return 1        # annullato (Esc)
    subprocess.run(["wl-copy", f["hex"]])
    ricorda(f["hex"])
    sw = os.path.join(os.path.expanduser("~/.cache/mochaglass-tools"), "campione-%s.png" % f["hex"][1:])
    os.makedirs(os.path.dirname(sw), exist_ok=True)
    subprocess.run(["magick", "-size", "96x96", "xc:none", "-fill", f["hex"], "-stroke", "#ffffff40",
                    "-strokewidth", "2", "-draw", "roundrectangle 4,4 91,91 22,22", sw], capture_output=True)
    act = core.notify(trad("Colore copiato: ") + f["hex"], f["rgb"] + "   ·   " + f["hsl"], sw,
                      {"rgb": trad("Copia RGB"), "hsl": trad("Copia HSL"), "again": trad("Un altro")}, wait=True)
    if act in ("rgb", "hsl"):
        subprocess.run(["wl-copy", f[act]])
    elif act == "again":
        time.sleep(0.2)
        return main(cmd, args)
    return 0
