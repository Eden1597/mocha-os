#!/usr/bin/env python3
"""Profili per app: certe app accendono da sole una modalità di Mocha OS, e la spengono quando le chiudi.

  profili.py run          il servizio (mochaglass-profili.service), controlla ogni 5 s
  profili.py elenco       le regole e se sono attive
  profili.py set ID on|off

Le regole stanno in ~/.config/mochaglass/profili.json (si possono spegnere dalle Impostazioni).
Una modalità accesa a mano non viene mai toccata: il servizio spegne solo quello che ha acceso lui.
"""
import json
import os
import re
import subprocess
import sys
import time
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/mochaglass/profili.json")
OWN = os.path.join(HOME, ".local/state/mochaglass-profili.json")      # cosa ha acceso il servizio
MODE_STATE = os.path.join(HOME, ".local/state/mochaglass-mode.json")
MODES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modes.py")

# id, nome, cosa riconosce (regex sulla riga di comando), modalità
# (i giochi di Steam -> modalità Gioco li gestisce già mochaglass-auto/auto.py)
RULES = [
    {"id": "obs", "name": "OBS Studio", "desc": trad("Modalità Presentazione mentre registri o trasmetti"),
     "match": r"(^|/)obs(\s|$)|com\.obsproject\.Studio", "mode": "presentazione"},
    {"id": "riunioni", "name": trad("Videochiamate"), "desc": trad("Concentrazione (niente notifiche) con Zoom, Teams, Webex"),
     "match": r"(^|/)zoom(\s|$)|us\.zoom\.Zoom|teams-for-linux|com\.github\.IsmaelMartinez\.teams_for_linux|webex", "mode": "concentrazione"},
    {"id": "film", "name": trad("Film a tutto schermo"), "desc": trad("Relax con Kodi o Stremio"),
     "match": r"(^|/)kodi(\s|$)|tv\.kodi\.Kodi|com\.stremio\.Stremio", "mode": "relax"},
]


def load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh)
    os.replace(tmp, path)


def enabled():
    conf = load(CONF, {})
    return {r["id"]: conf.get(r["id"], True) for r in RULES}


def cmdlines():
    out = []
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                with open("/proc/%s/cmdline" % pid, "rb") as fh:
                    c = fh.read().replace(b"\0", b" ").decode(errors="ignore").strip()
                if c:
                    out.append(c)
            except OSError:
                pass
    return out


def wanted(lines, on):
    """La prima regola attiva che combacia (l'ordine di RULES è la priorità)."""
    for r in RULES:
        if on.get(r["id"]) and any(re.search(r["match"], l) for l in lines):
            return r
    return None


def decide(rule, current_mode, own):
    """-> ("start", mode) | ("stop", None) | None.  own = modalità accesa dal servizio ("" se nessuna)."""
    if rule:
        if current_mode == rule["mode"]:
            return None
        if current_mode and current_mode != own:
            return None                         # l'utente ha scelto un'altra modalità: si rispetta
        return ("start", rule["mode"])
    if own and current_mode == own:
        return ("stop", None)
    return None


def step(righe=None):
    """Un controllo. righe: programmi aperti, se chi chiama li ha appena letti (mochaglass-auto)."""
    rule = wanted(cmdlines() if righe is None else righe, enabled())
    cur = load(MODE_STATE, {}).get("mode", "")
    own = load(OWN, {}).get("mode", "")
    if own and cur != own:                      # spenta o cambiata a mano: non è più nostra
        own = ""
        save(OWN, {})
    act = decide(rule, cur, own)
    if not act:
        return
    if act[0] == "start":
        subprocess.run([sys.executable, MODES, act[1]], check=False)
        save(OWN, {"mode": act[1], "rule": rule["id"]})
    else:
        subprocess.run([sys.executable, MODES, "off"], check=False)
        save(OWN, {})


def main(argv):
    cmd = argv[0] if argv else "elenco"
    if cmd == "run":
        while True:
            try:
                step()
            except Exception as e:              # il servizio non deve mai fermarsi
                print("profili:", e, flush=True)
            time.sleep(5)
    if cmd == "set" and len(argv) == 3:
        conf = load(CONF, {})
        conf[argv[1]] = argv[2] == "on"
        save(CONF, conf)
    on = enabled()
    print(json.dumps([dict(r, on=on[r["id"]]) for r in RULES], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
