"""Modalita' (mochaglass-modes): cosa fa ognuna. Si scrive ~/.config/mochaglass/modes.json,
che modes.py legge a ogni attivazione: vale dalla prossima volta che si accende la modalita'."""
import json
import os

from .common import write_atomic

CONFIG = os.path.expanduser("~/.config/mochaglass/modes.json")


def config(values):
    out = {}
    for k, v in values.items():
        if not k.startswith("mode."):
            continue
        mode, key = k[5:].split(".", 1)
        out.setdefault(mode, {})[key] = v
    return out


def apply(values, path=None):
    write_atomic(path or CONFIG, json.dumps(config(values), indent=1, sort_keys=True))
    return "ok"
