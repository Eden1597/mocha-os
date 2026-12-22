"""Copia di sicurezza "Mocha OS originale": presa una sola volta, sempre ripristinabile."""
import json, os, shutil, time

H = os.path.expanduser("~")
DEST = os.path.expanduser("~/.config/mochaglass/studio/originale")
FILES = [
    H + "/.config/kdeglobals", H + "/.config/kwinrc", H + "/.config/darklyrc", H + "/.config/plasmarc",
    H + "/.config/plasma-org.kde.plasma.desktop-appletsrc", H + "/.config/plasmashellrc",
    H + "/.config/kscreenlockerrc", H + "/.config/mochaglass/wallpapers.json",
    H + "/.local/share/color-schemes/CatppuccinMochaGlass.colors",
    H + "/.local/share/plasma/desktoptheme/MochaGlass",
    H + "/.local/share/mochaglass-lockscreen",
    H + "/.local/share/mochaglass-accent/accent.sh",
    H + "/.local/share/plasma/plasmoids/org.cristiano.quicktoggles",
    H + "/.local/share/plasma/plasmoids/org.cristiano.mochamenu",
    H + "/.local/share/plasma/plasmoids/org.cristiano.mochahover",
]


# Da non rimettere con "Ripristina originale": li gestisce Plasma in diretta (appletsrc, plasmashellrc)
# oppure sono codice dei widget, il cui aspetto torna originale con i valori predefiniti dello Studio.
RESTORE_SKIP = {f for f in FILES if f.endswith(("appletsrc", "plasmashellrc")) or "/plasmoids/" in f}


def snapshot(dest=DEST, files=FILES):
    """Copia i file in dest se non esiste già una copia. True se l'ha fatta."""
    if os.path.exists(os.path.join(dest, "manifest.json")):
        return False
    os.makedirs(dest, exist_ok=True)
    items = []
    for i, src in enumerate(files):
        if not os.path.exists(src):
            continue
        name = "%02d-%s" % (i, os.path.basename(src))
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dest, name), symlinks=True)
        else:
            shutil.copy2(src, os.path.join(dest, name))
        items.append({"src": src, "copy": name})
    with open(os.path.join(dest, "manifest.json"), "w") as fh:
        json.dump({"time": time.strftime("%Y-%m-%d %H:%M"), "items": items}, fh, indent=1)
    return True


def restore(dest=DEST, skip=()):
    """Rimette i file com'erano. skip: percorsi da non toccare (es. quelli gestiti da Plasma in diretta)."""
    man = json.load(open(os.path.join(dest, "manifest.json")))
    done = []
    for it in man["items"]:
        if it["src"] in skip:
            continue
        cp = os.path.join(dest, it["copy"])
        if os.path.isdir(cp):
            tmp = it["src"] + ".studio-restore"
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(cp, tmp, symlinks=True)
            shutil.rmtree(it["src"], ignore_errors=True)
            os.replace(tmp, it["src"])
        else:
            shutil.copy2(cp, it["src"])
        done.append(it["src"])
    return done
