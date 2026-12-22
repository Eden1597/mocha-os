"""Orologio della scrivania (widget org.cristiano.mgclock): stile come quello della lockscreen.

Scrive ~/.config/mochaglass/orologio.json; il widget lo rilegge ogni due secondi (niente riavvio di Plasma)."""
import json
import os

CONF = os.path.expanduser("~/.config/mochaglass/orologio.json")


def build(values):
    return {k[len("clock."):]: v for k, v in values.items() if k.startswith("clock.")}


def apply(values, path=CONF):
    new = build(values)
    try:
        with open(path) as f:
            if json.load(f) == new:
                return "ok"
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(new, f, indent=1)
    os.replace(tmp, path)
    return "ok"
