"""Palette: i colori di base dello schema CatppuccinMochaGlass, poi riapplicato con l'accento attuale."""
import os, re

from .common import H, accent, rgb, run, write_atomic
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

SCHEME = H + "/.local/share/color-schemes/CatppuccinMochaGlass.colors"
HELPER = H + "/.local/share/mochaglass-accent/apply-scheme.py"
SETS = ("View", "Window", "Button", "Header", "Tooltip")


def keys(v):
    """(sezione, chiave) -> '#rrggbb'"""
    out = {("Colors:View", "BackgroundNormal"): v["palette.base"],
           ("Colors:View", "BackgroundAlternate"): v["palette.mantle"],
           ("Colors:Window", "BackgroundNormal"): v["palette.window"],
           ("Colors:Window", "BackgroundAlternate"): v["palette.crust"],
           ("Colors:Header", "BackgroundNormal"): v["palette.header"],
           ("Colors:Header", "BackgroundAlternate"): v["palette.crust"],
           ("Colors:Button", "BackgroundNormal"): v["palette.button"],
           ("Colors:Tooltip", "BackgroundNormal"): v["palette.tooltip"]}
    for st in SETS:
        for k, pid in (("ForegroundNormal", "text"), ("ForegroundInactive", "subtext"), ("ForegroundLink", "link"),
                       ("ForegroundNegative", "negative"), ("ForegroundPositive", "positive"),
                       ("ForegroundNeutral", "neutral")):
            out[("Colors:" + st, k)] = v["palette." + pid]
    return out


def patch_text(text, v):
    sec = None
    out = []
    want = keys(v)
    for ln in text.split("\n"):
        m = re.match(r"\[(.+)\]$", ln.strip())
        if m:
            sec = m.group(1)
        elif "=" in ln and sec:
            k = ln.split("=", 1)[0]
            if (sec, k) in want:
                r, g, b, _ = rgb(want[(sec, k)])
                try:
                    cur = tuple(int(x) for x in ln.split("=", 1)[1].split(",")[:3])
                except ValueError:
                    cur = None
                if cur != (r, g, b):
                    ln = "%s=%d, %d, %d" % (k, r, g, b)
        out.append(ln)
    return "\n".join(out)


def apply(values, runner=run):
    if not os.path.exists(SCHEME):
        return trad("saltato: schema colori non trovato")
    with open(SCHEME) as fh:
        old = fh.read()
    new = patch_text(old, values)
    if new == old:
        return trad("ok (invariato)")
    write_atomic(SCHEME, new)
    # accento + cambio di nome dello schema, senza colori intermedi: script comune con
    # mochaglass-accent (Plasma ricarica pannello e menu, Dolphin le cartelle)
    r = runner("python3", HELPER, accent(), timeout=60)
    return "ok" if r is not None and r.returncode == 0 else trad("errore nell'applicare i colori")
