"""Impostazioni rapide, Mocha Menu, Mocha Hover: stile dal vivo.

Lo stile va nella chiave di configurazione "studioStyle" (JSON) di ogni widget: Plasma avvisa il
widget, che si ridisegna subito. Le voci "Elementi visibili" e l'accento delle Impostazioni rapide
vanno nelle chiavi che il widget aveva già, così la sua finestra di configurazione resta allineata."""
import json

from .common import Skip, js_str, plasma, sub
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

WIDGETS = {"qt": "org.cristiano.quicktoggles", "menu": "org.cristiano.mochamenu",
           "spot": "org.cristiano.mochahover"}
QT_OWN_KEYS = ("showWifi", "showBluetooth", "showDnd", "showNight", "showVpn", "showProfile", "showCaffeine",
               "showMic", "showPause", "showVolume", "showBrightness", "showPhone", "showActions", "showDay", "showModes",
               "useSystemAccent", "accentColor")


def script(kind, values):
    data = sub(values, kind + ".")
    own = {k: data.pop(k) for k in QT_OWN_KEYS if k in data} if kind == "qt" else {}
    writes = ['w.writeConfig("studioStyle",%s);' % js_str(json.dumps(data, sort_keys=True, separators=(",", ":")))]
    for k, v in own.items():
        writes.append("w.writeConfig(%s,%s);" % (js_str(k), js_str(v)))
    return ('var n=0;panels().forEach(function(p){p.widgets().forEach(function(w){if(w.type==%s){'
            'w.currentConfigGroup=["General"];%sn++}})});print(n)' % (js_str(WIDGETS[kind]), "".join(writes)))


def make_apply(kind):
    def apply(values, run=plasma):
        try:
            n = run(script(kind, values))
        except Skip as e:
            return trad("saltato: %s") % e
        return "ok" if n.strip() not in ("", "0") else trad("saltato: widget non presente nei pannelli")
    return apply


apply_qt = make_apply("qt")
apply_menu = make_apply("menu")
apply_spot = make_apply("spot")
