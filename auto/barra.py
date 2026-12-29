"""Mocha OS — icone e scritte della barra in alto: chiare sullo scuro, scure sul chiaro.

Lo script KWin mochaglass-screentime dice dove stanno le barre e quale finestra c'e' sotto (Bars). Qui si guarda
quanto e' chiaro quello che c'e' dietro: lo sfondo di quello schermo oppure, se una finestra arriva sotto la barra,
lo schermo vero (una foto in memoria, ridotta a un numero e buttata subito). La risposta va in
~/.local/share/mochaglass-accent/barra, che Panel Colorizer rilegge ogni secondo: {"DP-1": {"right": true}} = scure.
Se la barra si nasconde da sola, sopra una finestra si vede solo richiamata dal bordo: li' e' piena come l'isola ("piene"),
cosi' non si confonde con i pulsanti della finestra, e non serve nessuna foto.
"""
import contextlib
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HOME = os.path.expanduser("~")
ACC = os.path.join(HOME, ".local/share/mochaglass-accent")
USCITA = os.path.join(ACC, "barra")
STUDIO = os.path.join(HOME, ".local/share/mochaglass-studio")
CONF = os.path.join(HOME, ".config/mochaglass/studio/current.json")
CHIARE, SCURE = "#cdd6f4", "#1e1e2e"      # le due scritte possibili


# ------------------------------------------------------------------ logica (testata)
def luce(rgb):
    lin = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(k * lin(v) for k, v in zip((.2126, .7152, .0722), rgb))


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def contrasto(a, b):
    a, b = max(a, b), min(a, b)
    return (a + .05) / (b + .05)


def scure(l, prima=False):
    """Scritte scure? Vince il contrasto migliore; vicino al pareggio resta com'era, cosi' non va avanti e indietro."""
    s, c = contrasto(l, luce(hex_rgb(SCURE))), contrasto(l, luce(hex_rgb(CHIARE)))
    return s > c * (.95 if prima else 1.05)


def ritaglio(iw, ih, schermo, barra):
    """Il pezzo d'immagine (x, y, w, h) dietro la barra: lo sfondo riempie lo schermo, centrato e senza deformarsi."""
    sx, sy, sw, sh = schermo
    bx, by, bw, bh = barra
    k = max(sw / iw, sh / ih)
    ox, oy = (iw * k - sw) / 2, (ih * k - sh) / 2
    x, y = max(0, round((bx - sx + ox) / k)), max(0, round((by - sy + oy) / k))
    return x, y, max(1, min(iw - x, round(bw / k))), max(1, min(ih - y, round(bh / k)))


def mescola(rgb, valori):
    """Il colore con sopra il vetro della barra, se ce l'ha."""
    if valori.get("top.bgMode", "custom") == "none":
        return rgb
    modo, base = valori.get("top.bgMode", "custom"), "#1e1e2e"
    if modo == "custom":
        base = valori.get("top.bgColor", "#06060a")
    elif modo == "gradient":
        a, b = hex_rgb(valori.get("top.gradFrom", "#1e1e2e")), hex_rgb(valori.get("top.gradTo", "#313244"))
        base = "#%02x%02x%02x" % tuple(round((x + y) / 2 * 255) for x, y in zip(a, b))
    elif modo == "accent":
        with contextlib.suppress(OSError, ValueError), open(os.path.join(ACC, "current")) as fh:
            base = fh.read().strip() or base
    v = hex_rgb(base)
    a = float(valori.get("top.bgAlpha", .42))
    return tuple(x * (1 - a) + y * a for x, y in zip(rgb, v))


# ------------------------------------------------------------------ misure
def media(img, pezzo):
    """Colore medio di un pezzo d'immagine, 0..1; None se non si riesce."""
    r = subprocess.run(["magick", img + "[0]", "-crop", "%dx%d+%d+%d" % (pezzo[2], pezzo[3], pezzo[0], pezzo[1]), "+repage",
                        "-resize", "1x1!", "-depth", "8", "rgb:-"], capture_output=True, timeout=20).stdout
    return tuple(v / 255 for v in r[:3]) if len(r) >= 3 else None


def misura(img):
    r = subprocess.run(["magick", "identify", "-format", "%w %h", img + "[0]"], capture_output=True, text=True, timeout=20).stdout.split()
    return (int(r[0]), int(r[1])) if len(r) == 2 else None


def sotto_finestra(barra, area):
    """Colore dello schermo dietro la barra. La foto sta in memoria e sparisce subito."""
    with tempfile.TemporaryDirectory(dir=os.environ.get("XDG_RUNTIME_DIR"), prefix="mocha-barra-", ignore_cleanup_errors=True) as d:
        f = os.path.join(d, "s.png")
        subprocess.run(["spectacle", "-b", "-n", "-f", "-o", f], capture_output=True, timeout=15)
        for _ in range(20):                               # spectacle risponde prima di aver scritto
            if os.path.exists(f) and misura(f):
                break
            time.sleep(.1)
        m = misura(f) if os.path.exists(f) else None
        if not m:
            return None
        k = m[0] / area[2]                                # con lo schermo ingrandito la foto ha piu' punti
        return media(f, (round((barra[0] - area[0]) * k), round((barra[1] - area[1]) * k), round(barra[2] * k), round(barra[3] * k)))


def valori():
    try:
        with open(CONF) as fh:
            d = json.load(fh)
        return d["applied"] if "applied" in d else d.get("values", {})       # vuoto = tutto di partenza
    except (OSError, ValueError):
        return {}


class Barra:
    def __init__(self):
        self.barre, self.ora, self.numero = [], {}, 0
        for d in glob.glob(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/nessuna"), "mocha-barra-*")):
            shutil.rmtree(d, ignore_errors=True)          # il servizio si era fermato a meta' di una foto
        self.lucchetto = threading.Lock()

    def barre_nuove(self, testo):
        try:
            self.barre = json.loads(testo)
        except ValueError:
            return
        self.guarda()

    def guarda(self):
        """Rimisura in disparte; se intanto cambia qualcosa conta solo l'ultima richiesta."""
        self.numero += 1
        threading.Thread(target=self._guarda, args=(self.numero,), daemon=True).start()

    def _guarda(self, numero):
        with self.lucchetto:
            if numero != self.numero:
                return
            try:
                nuovo = self.calcola()
            except (OSError, subprocess.SubprocessError, ValueError, KeyError) as e:
                print("mochaglass-auto: barra:", e, file=sys.stderr, flush=True)
                return
            if numero != self.numero:
                return
            if nuovo != self.ora or not os.path.exists(USCITA):
                self.ora = nuovo
                with open(USCITA + ".tmp", "w") as fh:
                    json.dump(nuovo, fh)
                os.replace(USCITA + ".tmp", USCITA)

    def calcola(self):
        v = valori()
        if not self.barre or v.get("top.fgCustom"):       # colore scelto a mano in Studio: non si tocca
            return {}
        if STUDIO not in sys.path:
            sys.path.append(STUDIO)
        import walls
        schermi, out = walls.screens(), {}
        for b in self.barre:
            prima = self.ora.get(b["schermo"], {}).get(b["lato"], False)
            rett = (b["x"], b["y"], b["w"], b["h"])
            if b.get("finestra") and v.get("top.hiding", "dodgewindows") in ("dodgewindows", "autohide"):
                d = out.setdefault(b["schermo"], {})
                d[b["lato"]] = False
                d["piene"] = d.get("piene", []) + [b["lato"]]
                continue
            if b.get("finestra"):
                c = sotto_finestra(rett, b["area"])       # c'e' gia' dentro anche il vetro della barra
            else:
                s = next((s for s in schermi if s["x"] == b["sx"] and s["y"] == b["sy"]), None)
                m = misura(s["file"]) if s and s["file"] else None
                c = media(s["file"], ritaglio(*m, (s["x"], s["y"], s["w"], s["h"]), rett)) if m else None
                c = mescola(c, v) if c else None
            out.setdefault(b["schermo"], {})[b["lato"]] = scure(luce(c), prima) if c else prima
        return out
