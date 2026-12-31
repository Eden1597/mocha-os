"""Ponte verso mochaglass-checkup/checkup.py per la pagina Check-up di Studio."""
import json
import os
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

SCRIPT = os.path.expanduser("~/.local/share/mochaglass-checkup/checkup.py")


def cmd(*args):
    return ["python3", SCRIPT, *args]


def _run(c):
    try:
        r = subprocess.run(c, capture_output=True, text=True, timeout=400)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def report(run=_run):
    code, out = run(cmd())
    try:
        if code == 0:
            return json.loads(out)
    except ValueError:
        pass
    return {"summary": {"state": "warn", "ok": 0, "warn": 1, "bad": 0, "info": 0}, "changes": [],
            "items": [{"id": "checkup", "title": trad("Check-up"), "state": "warn", "action": "",
                       "detail": trad("Non sono riuscito a fare i controlli (manca mochaglass-checkup?)")}]}


def repair(run=_run):
    run(cmd("repair"))


def set_notify(on, run=_run):
    run(cmd("notify", "on" if on else "off"))


def headline(s):
    st = s.get("state")
    if st == "ok":
        return trad("Tutto in ordine")
    if st == "bad":
        n = s.get("bad", 1)
        return trad("C'è un problema") if n == 1 else trad("%d problemi") % n
    if st == "warn":
        n = s.get("warn", 1)
        return trad("1 cosa da guardare") if n == 1 else trad("%d cose da guardare") % n
    return trad("Controllo in corso…")
