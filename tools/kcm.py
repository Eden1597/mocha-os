#!/usr/bin/env python3
"""Modulo di KDE -> pagina di Mocha OS. Lo chiama ~/.local/bin/systemsettings.

  kcm.py [MODULO] [ARGOMENTI…]       kcm.py --prova MODULO   stampa soltanto cosa aprirebbe
"""
import os
import re
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))
SH = os.path.dirname(QUI)
MT = ["python3", os.path.join(QUI, "mt.py")]
STUDIO = ["python3", os.path.join(SH, "mochaglass-studio/studio.py")]
KDE = "/usr/bin/systemsettings"

# aspetto: in Mocha OS si regola da Mocha Studio
SEZIONI = {"kcm_wallpaper": trad("Sfondi"), "kcm_colors": trad("Generale"), "kcm_desktoptheme": trad("Tema e finestre"),
           "kcm_lookandfeel": trad("Generale"), "kcm_style": trad("Tema e finestre"), "kcm_kwindecoration": trad("Tema e finestre"),
           "kcm_icons": trad("Icone"), "kcm_landingpage": None}
# moduli vicini, senza una voce propria
SIMILI = {"kcm_touchpad": "input", "kcm_touchscreen": "input", "kcm_activities": None,
          "kcm_push_notifications": "notifiche"}
# lo stesso argomento con un altro nome: si apre la pagina di Mocha OS che lo contiene
ALTRI_NOMI = {"kcm_mobile_wifi": "kcm_networkmanagement", "kcm_mobile_wired": "kcm_networkmanagement", "kcm_mobile_power": "kcm_powerdevilprofilesconfig",
              "kcm_nighttime": "kcm_nightlight", "kcm_fontinst": "kcm_fonts", "kcm_plasmakeyboard": "kcm_virtualkeyboard"}


def categorie():
    """{modulo: categoria} letto dall'elenco delle Impostazioni di Mocha OS (senza caricare Qt)."""
    out, cat = {}, None
    with open(os.path.join(QUI, "tools/voci.py"), encoding="utf-8") as f:
        for r in f:
            m = re.search(r'\{"id": "(\w+)"', r)
            if m:
                cat = m.group(1)
            for k in re.findall(r'P\("(kcm_[\w-]+)"', r):
                out.setdefault(k, cat)
            if r.startswith("TOOLS"):
                break
    return out


def pulisci(args):
    """plasma-open-settings ripete il proprio argomento senza la prima lettera («kcm_mouse --args cm_mouse»): lo toglie."""
    if len(args) == 3 and args[1] == "--args" and args[2] == args[0][1:]:
        return [] if args[0].endswith("plasma-open-settings") else args[:1]
    return args


def comando(args):
    args = pulisci(args)
    modulo = next((a for a in args if not a.startswith("-")), "")
    modulo = re.sub(r"\.desktop$", "", modulo.rsplit("/", 1)[-1])
    altro = [a for a in args if a not in ("--args",) and not a.startswith("-")][1:]
    if any(a in ("--list", "--help", "-h", "--version", "-v") for a in args):
        return [KDE] + args
    if not modulo:
        return MT + ["impostazioni"]
    if SEZIONI.get(modulo):
        return STUDIO + [SEZIONI[modulo]]
    if modulo in SEZIONI:
        return MT + ["impostazioni"]
    if not altro:
        modulo = ALTRI_NOMI.get(modulo, modulo)
    cat = categorie().get(modulo) or SIMILI.get(modulo)
    if cat and not altro:
        return MT + ["impostazioni", cat + ":" + modulo]
    # una cosa precisa (quella rete, quell'attività…) o un modulo che Mocha OS non ha: resta la pagina di KDE
    return [KDE] + args


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--prova"]:
        print(" ".join(os.path.basename(x) for x in comando(a[1:])))
        sys.exit(0)
    c = comando(a)
    os.execvp(c[0], c)
