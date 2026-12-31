#!/usr/bin/env python3
"""Luce vera: trova la luce dello sfondo (luna, sole) e la scrive per la testata delle finestre.
  luce.py             guarda gli sfondi di adesso (lo lancia accent.sh a ogni cambio di sfondo)
  luce.py si | no     accende o spegne; spenta, le ombre tornano quelle di sempre
Uno sfondo senza una luce sola (disegni astratti, sfumature) non ne ha: l'ombra resta quella di sempre.
Il risultato e' in ~/.local/state/mochaglass-luce/luce.json, la testata lo rilegge da sola."""
import json, os, re, sys
from itertools import accumulate
from statistics import median
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

H = os.path.expanduser("~")
CARTELLA = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.join(H, ".local/state"), "mochaglass-luce")
FILE, SPENTA = os.path.join(CARTELLA, "luce.json"), os.path.join(CARTELLA, "spenta")
LATO = 400          # l'immagine si guarda in piccolo: basta e costa pochi centesimi di secondo


# Niente numpy: non c'e' in un sistema appena installato, e un aggiornamento senza Internet non potrebbe aggiungerlo.
def _sfoca(righe, r):
    """Media sfocata: tre passate per verso, sulle righe e poi sulle colonne."""
    for _ in range(2):
        fuori = []
        for riga in righe:
            for _ in range(3):
                c = list(accumulate([riga[0]] * (r + 1) + riga + [riga[-1]] * r))
                riga = [(b - a) / (2 * r + 1) for a, b in zip(c, c[2 * r + 1:])]
            fuori.append(riga)
        righe = [list(x) for x in zip(*fuori)]
    return righe


def _macchia(chiari, punto):
    """I punti chiari attaccati a questo."""
    c, da_vedere = {punto}, [punto]
    while da_vedere:
        j, i = da_vedere.pop()
        for p in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if p in chiari and p not in c:
                c.add(p); da_vedere.append(p)
    return c


def cerca(im):
    """(x, y, colore) della luce, con x e y da 0 a 1; None se non ce n'e' una sola e netta."""
    im = im.convert("RGB"); im.thumbnail((LATO, LATO))
    larga, alta = im.size; b = im.tobytes()
    punti = [(.2126 * r + .7152 * g + .0722 * a) / 255 for r, g, a in zip(b[::3], b[1::3], b[2::3])]
    y = [punti[k:k + larga] for k in range(0, len(punti), larga)]
    s, largo = _sfoca(y, 4), _sfoca(y, 40)
    # chiaro in se' e piu' chiaro di quello che ha intorno
    _, j, i = max((s[j][i] - .6 * largo[j][i], -j, -i) for j in range(alta) for i in range(larga)); j, i = -j, -i
    buio = median(punti); stacco = s[j][i] - buio
    if stacco < .18:
        return None
    soglia = buio + .8 * stacco
    chiari = {(jj, ii) for jj, riga in enumerate(s) for ii, v in enumerate(riga) if v > soglia}
    # una luce e' una macchia sola, piccola, staccata dai bordi e piena (la luna, il sole) o ad anello (l'eclissi):
    # cosi' non contano le onde, i disegni e il cielo chiaro attorno a un sole basso
    c = _macchia(chiari, (j, i)); jj, ii = [p[0] for p in c], [p[1] for p in c]
    h, w = max(jj) - min(jj) + 1, max(ii) - min(ii) + 1
    piena, tonda = len(c) / (h * w), min(h, w) / max(h, w)
    if (len(chiari) > .03 * len(punti) or len(c) < .9 * len(chiari) or min(jj) == 0 or max(jj) == alta - 1 or min(ii) == 0 or max(ii) == larga - 1
            or not (piena >= .52 or tonda >= .85)):
        return None
    vicini = [im.getpixel((x, z)) for z in range(max(0, j - 4), min(alta, j + 5)) for x in range(max(0, i - 4), min(larga, i + 5))]
    return (i + .5) / larga, (j + .5) / alta, "#%02x%02x%02x" % tuple(round(sum(v) / len(v)) for v in zip(*vicini))


def _riempi(im, w, h):
    """Come lo mostra Plasma: riempie lo schermo senza deformarsi, centrato."""
    from PIL import Image
    im = im.convert("RGB"); k = max(w / im.width, h / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def trova(schermi):
    """schermi: [{x, y, w, h, file}]. I pezzi di uno sfondo esteso si guardano insieme: la luna e' una sola."""
    from PIL import Image
    gruppi = {}
    for n, s in enumerate(schermi):
        if s.get("file"):
            m = re.match(r"span-([0-9a-f]{12})-\d+\.jpg$", os.path.basename(s["file"]))
            gruppi.setdefault(m.group(1) if m else n, []).append(s)
    out = []
    for g in gruppi.values():
        bx, by = min(s["x"] for s in g), min(s["y"] for s in g)
        bw, bh = max(s["x"] + s["w"] for s in g) - bx, max(s["y"] + s["h"] for s in g) - by
        k = 2 * LATO / max(bw, bh)
        tela = Image.new("RGB", (round(bw * k), round(bh * k)))
        for s in g:
            with Image.open(s["file"]) as im:
                im.draft("RGB", (round(s["w"] * k) * 2, round(s["h"] * k) * 2))      # i JPEG si aprono gia' ridotti
                tela.paste(_riempi(im, round(s["w"] * k), round(s["h"] * k)), (round((s["x"] - bx) * k), round((s["y"] - by) * k)))
        l = cerca(tela)
        if l:
            out += [{"schermo": [s["x"], s["y"], s["w"], s["h"]], "luce": [round(bx + l[0] * bw), round(by + l[1] * bh)], "colore": l[2]} for s in g]
    return out


def scrivi(punti):
    os.makedirs(CARTELLA, exist_ok=True)
    nuovo = json.dumps({"schermi": punti}, indent=1)
    try:
        with open(FILE) as f:
            if f.read() == nuovo:
                return
    except OSError:
        pass
    with open(FILE + ".tmp", "w") as f:
        f.write(nuovo)
    os.replace(FILE + ".tmp", FILE)


def main(a):
    if a[:1] == ["no"]:
        scrivi([]); open(SPENTA, "w").close(); print("Luce vera spenta."); return 0
    if a[:1] == ["si"] and os.path.exists(SPENTA):
        os.remove(SPENTA)
    if os.path.exists(SPENTA):
        return 0
    sys.path.insert(0, os.path.join(H, ".local/share/mochaglass-studio"))
    import walls
    punti = trova(walls.screens()); scrivi(punti)
    print(trad("Luce trovata: %s") % punti[0]["luce"] if punti else trad("Questo sfondo non ha una luce sola: ombre di sempre."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
