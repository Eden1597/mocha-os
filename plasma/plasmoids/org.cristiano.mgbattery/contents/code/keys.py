#!/usr/bin/env python3
"""Le scorciatoie vere di questo PC (kglobalshortcutsrc), raggruppate per il pannello Meta+/.
Segnala anche i conflitti: la stessa combinazione assegnata a due azioni."""
import json
import os
import re

HOME = os.path.expanduser("~")
RC = os.path.join(HOME, ".config/kglobalshortcutsrc")
APPLETS = os.path.join(HOME, ".config/plasma-org.kde.plasma.desktop-appletsrc")

NAMES = {"Shift": "Maiusc", "PgUp": "Pag ↑", "PgDown": "Pag ↓", "Left": "←", "Right": "→", "Up": "↑",
         "Down": "↓", "Backspace": "⌫", "Space": "Spazio", "Return": "Invio", "Del": "Canc", "Print": "Stamp"}
# tasti dedicati della tastiera (volume, luminosita'...): non servono in un promemoria
HARDWARE = re.compile(r"^(Volume|Media|Microphone|Monitor|Keyboard|Screensaver|Sleep|Hibernate|Power|Battery|"
                      r"Launch|Search|Calculator|Mail|WWW|Favorites|Display|Tools|Touchpad|WLAN)")

SECTIONS = [
    ("Essenziali", [
        ("@mocha", None, None),
        ("kwin", "Overview", "Panoramica delle finestre"),
        ("kwin", "Show Desktop", "Mostra il desktop"),
        ("plasmashell", "show-on-mouse-pos", "Appunti"),
        ("services/org.kde.krunner.desktop", "_launch", "KRunner"),
        ("ksmserver", "Lock Session", "Blocca lo schermo"),
        ("ksmserver", "Log Out", "Spegni / Esci"),
    ]),
    ("Finestre", [
        ("kwin", "Window Quick Tile Left", "Metà sinistra"),
        ("kwin", "Window Quick Tile Right", "Metà destra"),
        ("kwin", "Window Quick Tile Top", "Metà in alto"),
        ("kwin", "Window Quick Tile Bottom", "Metà in basso"),
        ("kwin", "Window Maximize", "Massimizza"),
        ("kwin", "Window Minimize", "Riduci a icona"),
        ("kwin", "Window Restore", "Ripristina"),
        ("kwin", "Window Close", "Chiudi"),
        ("kwin", "Walk Through Windows", "Passa tra le finestre"),
        ("kwin", "Walk Through Windows of Current Application", "Finestre della stessa app"),
        ("kwin", "Window to Next Screen", "All'altro monitor"),
        ("kwin", "Edit Tiles", "Editor dei riquadri"),
        ("kwin", "Kill Window", "Chiudi un'app bloccata"),
    ]),
    ("Desktop e attività", [
        ("kwin", "Switch One Desktop to the Left", "Desktop a sinistra"),
        ("kwin", "Switch One Desktop to the Right", "Desktop a destra"),
        ("kwin", "Window One Desktop to the Left", "Porta la finestra a sinistra"),
        ("kwin", "Window One Desktop to the Right", "Porta la finestra a destra"),
        ("kwin", "Grid View", "Tutti i desktop"),
        ("plasmashell", "manage activities", "Attività"),
        ("@tasks", None, "App n. 1–9 della barra"),
    ]),
    ("Affiancamento automatico", [
        ("@group", ["PoloniumActivateLeft", "PoloniumActivateBelow", "PoloniumActivateAbove", "PoloniumActivateRight"], "Sposta lo sguardo"),
        ("@group", ["PoloniumPlaceLeft", "PoloniumPlaceBelow", "PoloniumPlaceAbove", "PoloniumPlaceRight"], "Sposta la finestra"),
        ("kwin", "PoloniumToggleActiveTiling", "Affianca o libera la finestra"),
    ]),
    ("Sistema", [
        ("org_kde_powerdevil", "powerProfile", "Profilo energetico"),
        ("kwin", "view_zoom_in", "Ingrandisci lo schermo"),
        ("kwin", "view_zoom_out", "Riduci l'ingrandimento"),
        ("KDE Keyboard Layout Switcher", "Switch to Next Keyboard Layout", "Lingua della tastiera"),
    ]),
]


def parse(text):
    db, group = {}, None
    for line in text.splitlines():
        line = line.rstrip("\n")
        m = re.match(r"^\[(.+)\]$", line)
        if m:
            group = "/".join(re.findall(r"\[([^\]]+)\]", line)) if "][" in line else m.group(1)
            db.setdefault(group, {})
            continue
        if group is None or "=" not in line:
            continue
        action, val = line.split("=", 1)
        if action.startswith("_k_"):
            continue
        parts = val.split(",")
        active = parts[0]
        keys = [] if active in ("none", "") else [k for k in active.split("\\t") if k]
        db[group][action] = {"keys": keys, "name": parts[-1] if len(parts) > 2 else action}
    return db


def hardware(combo):
    return bool(HARDWARE.match(combo.split("+")[-1])) or bool(HARDWARE.match(combo))


def caps(combo):
    parts = combo.split("+")
    if combo.endswith("++"):
        parts = parts[:-2] + ["+"]
    return [NAMES.get(p, p) for p in parts if p != ""]


def combos(keys):
    return [caps(k) for k in keys if not hardware(k)]


def present_widget_ids(path=APPLETS):
    try:
        text = open(path).read()
    except OSError:
        return set()
    return {int(x) for x in re.findall(r"^\[Containments\]\[\d+\]\[Applets\]\[(\d+)\]$", text, re.M)}


def _stale(group, action, present):
    m = re.match(r"activate widget (\d+)$", action)
    return group == "plasmashell" and m is not None and int(m.group(1)) not in present


def mocha_widgets(db, present_widgets):
    out = []
    for action, v in sorted(db.get("plasmashell", {}).items()):
        if _stale("plasmashell", action, present_widgets) or not action.startswith("activate widget"):
            continue
        label = re.sub(r"^Attiva oggetto ", "", v["name"])
        if label.startswith("Mocha") and combos(v["keys"]):
            out.append({"label": label, "keys": combos(v["keys"])})
    return out


def conflicts(db, present_widgets):
    seen = {}
    for group, acts in db.items():
        if group.endswith("$InverseAction"):
            continue
        for action, v in acts.items():
            if _stale(group, action, present_widgets):
                continue
            if group == "plasmashell" and action == "activate application launcher":
                continue                    # apre lo stesso Mocha Menu: non è un conflitto
            for k in v["keys"]:
                if not hardware(k):
                    seen.setdefault(k, set()).add(v["name"] or action)
    return [{"keys": caps(k), "actions": sorted(names)} for k, names in sorted(seen.items()) if len(names) > 1]


def build(db, present_widgets):
    sections = []
    for title, entries in SECTIONS:
        items = []
        for group, action, label in entries:
            if group == "@mocha":
                items += mocha_widgets(db, present_widgets)
                continue
            if group == "@tasks":
                k = combos(db.get("plasmashell", {}).get("activate task manager entry 1", {}).get("keys", []))
                if k:
                    items.append({"label": label, "keys": [k[0][:-1] + ["1…9"]]})
                continue
            if group == "@group":
                ks = [combos(db.get("kwin", {}).get(a, {}).get("keys", [])) for a in action]
                if all(ks):
                    mods, last = ks[0][0][:-1], "/".join(k[0][-1] for k in ks)
                    items.append({"label": label, "keys": [mods + [last]]})
                continue
            k = combos(db.get(group, {}).get(action, {}).get("keys", []))
            if k:
                items.append({"label": label, "keys": k[:2]})
        if items:
            sections.append({"title": title, "items": items})
    return {"sections": sections, "conflicts": conflicts(db, present_widgets)}


if __name__ == "__main__":
    try:
        text = open(RC).read()
    except OSError:
        text = ""
    print(json.dumps(build(parse(text), present_widget_ids()), ensure_ascii=False))
