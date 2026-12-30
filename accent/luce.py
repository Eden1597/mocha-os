#!/usr/bin/env python3
"""Luce vera: trova la luce dello sfondo (luna, sole) e la scrive per la testata delle finestre.
  luce.py             guarda gli sfondi di adesso (lo lancia accent.sh a ogni cambio di sfondo)
  luce.py si | no     accende o spegne; spenta, le ombre tornano quelle di sempre
Uno sfondo senza una luce sola (disegni astratti, sfumature) non ne ha: l'ombra resta quella di sempre.
Il risultato e' in ~/.local/state/mochaglass-luce/luce.json, la testata lo rilegge da sola."""
import json, os, re, sys

H = os.path.expanduser("~")
CARTELLA = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.join(H, ".local/state"), "mochaglass-luce")
FILE, SPENTA = os.path.join(CARTELLA, "luce.json"), os.path.join(CARTELLA, "spenta")
LATO = 400          # l'immagine si guarda in piccolo: basta e costa pochi centesimi di secondo


def _sfoca(a, r):
    import numpy as np
    for asse in (0, 1):
        n = a.shape[asse]
        for _ in range(3):
            c = np.cumsum(np.pad(a, [(r + 1, r) if k == asse else (0, 0) for k in (0, 1)], mode="edge"), axis=asse, dtype=float)
            a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), asse) - np.take(c, range(0, n), asse)) / (2 * r + 1)
    return a


def _macchia(chiaro, j, i):
    """I punti chiari attaccati a (j, i)."""
    c = chiaro & False; c[j, i] = True
    while True:
        n = c.copy()
        n[1:] |= c[:-1]; n[:-1] |= c[1:]; n[:, 1:] |= c[:, :-1]; n[:, :-1] |= c[:, 1:]
        n &= chiaro
        if (n == c).all():
            return c
        c = n


def cerca(im):
    """(x, y, colore) della luce, con x e y da 0 a 1; None se non ce n'e' una sola e netta."""
    import numpy as np
    im = im.convert("RGB"); im.thumbnail((LATO, LATO))
    a = np.asarray(im, float) / 255
    y = a @ [.2126, .7152, .0722]
    s = _sfoca(y, 4)
    m = s - .6 * _sfoca(y, 40)                       # chiaro in se' e piu' chiaro di quello che ha intorno
    j, i = np.unravel_index(int(np.argmax(m)), m.shape)
    buio = np.median(y); stacco = s[j, i] - buio
    if stacco < .18:
        return None
    chiaro = s > buio + .8 * stacco
    # una luce e' una macchia sola, piccola, staccata dai bordi e piena (la luna, il sole) o ad anello (l'eclissi):
    # cosi' non contano le onde, i disegni e il cielo chiaro attorno a un sole basso
    c = _macchia(chiaro, j, i); jj, ii = np.nonzero(c); h, w = np.ptp(jj) + 1, np.ptp(ii) + 1
    piena, tonda = c.sum() / (h * w), min(h, w) / max(h, w)
    if (chiaro.mean() > .03 or c.sum() < .9 * chiaro.sum() or c[0].any() or c[-1].any() or c[:, 0].any() or c[:, -1].any()
            or not (piena >= .52 or tonda >= .85)):
        return None
    r, g, b = a[max(0, j - 4):j + 5, max(0, i - 4):i + 5].reshape(-1, 3).mean(0)
    return (i + .5) / im.width, (j + .5) / im.height, "#%02x%02x%02x" % tuple(round(v * 255) for v in (r, g, b))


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
    print("Luce trovata: %s" % punti[0]["luce"] if punti else "Questo sfondo non ha una luce sola: ombre di sempre.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
