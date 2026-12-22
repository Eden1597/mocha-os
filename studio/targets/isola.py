"""Isola (Mocha Island): cosa mostra, cosa vede a riposo, aspetto.

Scrive le chiavi "mostra", "riposo", "aspetto", "schede" (e "notifiche") in ~/.config/mochaglass/isola.json,
lasciando le altre (monitor, popupSpenti). L'isola rilegge il file da sola entro pochi secondi."""
import json
import os

CONF = os.path.expanduser("~/.config/mochaglass/isola.json")


def build(values, old):
    c = dict(old)
    mostra, riposo, aspetto, schede = {}, {}, {}, {}
    for k, v in values.items():
        if k.startswith("isola.show."):
            name = k[len("isola.show."):]
            if name == "notifiche":
                c["notifiche"] = bool(v)
            else:
                mostra[name] = bool(v)
        elif k.startswith("isola.idle."):
            riposo[k[len("isola.idle."):]] = v
        elif k.startswith("isola.look."):
            aspetto[k[len("isola.look."):]] = v
        elif k.startswith("isola.schede."):
            schede[k[len("isola.schede."):]] = bool(v)
    c["mostra"], c["riposo"], c["aspetto"] = mostra, riposo, aspetto
    if schede:
        c["schede"] = schede
    return c


def apply(values, path=CONF):
    try:
        with open(path) as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    new = build(values, old)
    if new == old:
        return "ok"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(new, f, indent=1)
    os.replace(tmp, path)
    return "ok"
