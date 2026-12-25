"""Schermi in un tocco: entrambi, solo il principale, duplica, solo il secondo (kscreen-doctor), e lo schermo sulla TV senza cavo."""
import json
import os
import subprocess
import sys

import core

SAVED = os.path.join(core.STATE, "schermi.json")


def outputs():
    r = subprocess.run(["kscreen-doctor", "-j"], capture_output=True, text=True)
    try:
        outs = [o for o in json.loads(r.stdout)["outputs"] if o.get("connected")]
    except (ValueError, KeyError):
        return []
    outs.sort(key=lambda o: o.get("priority") or 99)
    return outs


def layout_cmds(choice, outs, saved):
    """Argomenti per kscreen-doctor. outs[0] = principale (priorita' 1)."""
    if len(outs) < 2:
        return []
    a, b = outs[0]["name"], outs[1]["name"]
    if choice == "principale":
        return ["output.%s.enable" % a, "output.%s.disable" % b]
    if choice == "secondo":
        return ["output.%s.enable" % b, "output.%s.disable" % a]
    if choice == "duplica":
        return ["output.%s.enable" % a, "output.%s.enable" % b, "output.%s.position.0,0" % a, "output.%s.position.0,0" % b]
    # entrambi: posizioni salvate quando erano affiancati, altrimenti il secondo a sinistra
    cmds = ["output.%s.enable" % a, "output.%s.enable" % b]
    pos = saved or {}
    if a in pos and b in pos and pos[a] != pos[b]:
        cmds += ["output.%s.position.%d,%d" % (n, pos[n][0], pos[n][1]) for n in (a, b)]
    else:
        wb = outs[1].get("size", {}).get("width", 1920)
        cmds += ["output.%s.position.0,0" % b, "output.%s.position.%d,0" % (a, wb)]
    return cmds


def current(outs):
    en = [o for o in outs if o.get("enabled")]
    if len(en) == 1:
        return "principale" if en[0] is outs[0] else "secondo"
    if len(en) >= 2 and en[0]["pos"] == en[1]["pos"]:
        return "duplica"
    return "entrambi"


def remember(outs):
    """Salva le posizioni quando gli schermi sono affiancati (per tornare a 'entrambi')."""
    if current(outs) == "entrambi":
        core.save_json(SAVED, {o["name"]: [o["pos"]["x"], o["pos"]["y"]] for o in outs})


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    outs = outputs()
    if len(outs) > 1:
        remember(outs)
    mt = [sys.executable, os.path.join(core.HERE, "mt.py")]

    class Api(QObject):
        @Slot(result=str)
        def current(self):
            return current(outs) if len(outs) > 1 else "principale"

        @Slot(result="QVariantList")
        def names(self):
            """I nomi degli schermi collegati, al massimo due."""
            return [o["name"] for o in outs[:2]]

        @Slot(str)
        def choose(self, choice):
            subprocess.run(["kscreen-doctor"] + layout_cmds(choice, outs, core.load_json(SAVED, {})), capture_output=True)

        @Slot(str)
        def apri(self, cosa):
            """trasmetti: la TV senza cavo; schermi: la pagina delle Impostazioni con posizione, misura e luce notturna."""
            if cosa in ("trasmetti", "schermi"):
                subprocess.Popen(mt + (["trasmetti"] if cosa == "trasmetti" else ["impostazioni", "schermi"]), start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return core.run("Screens", Api(), layer=True)
