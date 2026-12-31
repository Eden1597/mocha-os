"""Dock: aspetto di Fancy Tasks (icone, indicatori, badge, anteprime)."""
import json

import schema_def
from .common import Skip, js_str, plasma
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

WIDGET = "io.github.daydve.fancytasksng"
KEYS = [p["id"] for p in schema_def.build() if p["target"] == "dock"]


# stili rapidi degli indicatori: sostituiscono le misure regolate a mano
LOOKS = {
    "dots": {"indicatorStyle": 1, "indicatorSize": 6, "indicatorLength": 6, "indicatorActiveSize": 6,
             "indicatorActiveLength": 6, "indicatorHoverSize": 6, "indicatorHoverLength": 6, "indicatorRadius": 100},
    "dash": {"indicatorStyle": 1, "indicatorSize": 4, "indicatorLength": 10, "indicatorActiveSize": 4,
             "indicatorActiveLength": 22, "indicatorHoverSize": 4, "indicatorHoverLength": 16, "indicatorRadius": 30},
    "pill": {"indicatorStyle": 1, "indicatorSize": 6, "indicatorLength": 12, "indicatorActiveSize": 6,
             "indicatorActiveLength": 30, "indicatorHoverSize": 6, "indicatorHoverLength": 20, "indicatorRadius": 100},
    "line": {"indicatorStyle": 0, "indicatorSize": 3, "indicatorLength": 3, "indicatorActiveSize": 3,
             "indicatorActiveLength": 20, "indicatorHoverSize": 3, "indicatorHoverLength": 12, "indicatorRadius": 100},
}
NOT_FANCY = {"indicatorLook", "glow", "glowMode", "glowColor", "glowSize", "glowAlpha"}


def config(values):
    out = {}
    for pid in KEYS:
        k, v = pid[len("dock."):], values[pid]
        if k in NOT_FANCY:
            continue
        if k == "indicatorColor":
            out["indicatorAccentColor"] = v == "accent"
            out["indicatorDominantColor"] = v == "dominant"
        elif k == "indicatorsEnabled":
            out[k] = 1 if v else 0
        else:
            out[k] = v
    if values.get("dock.iconSizePx"):
        out["iconSizeOverride"] = True
        out["iconScaleFromEdge"] = False                 # al centro dell'altezza: contava solo dal bordo in basso
    out.update(LOOKS.get(values.get("dock.indicatorLook", "custom"), {}))
    return out


def script(values):
    return ("var C=JSON.parse(%s),n=0;panels().forEach(function(p){p.widgets().forEach(function(w){"
            "if(w.type==%s){w.currentConfigGroup=['General'];for(var k in C)w.writeConfig(k,C[k]);n++}})});print(n)"
            % (js_str(json.dumps(config(values), separators=(",", ":"))), js_str(WIDGET)))


def apply(values, run=plasma):
    try:
        n = run(script(values))
    except Skip as e:
        return trad("saltato: %s") % e
    return "ok" if n.strip() not in ("", "0") else trad("saltato: dock non trovato")
