#!/usr/bin/python3
"""Riapplica la patch di compatibilità a Panel Colorizer (QML utente 8.x
con libreria RPM 7.0.1 priva di removeMaskRegion/setScreenEdgeMargin).
Idempotente. Uso: panel-colorizer-guard.py [--restart] [--root DIR]"""
import os, re, sys, subprocess

TAG = "MochaGlass patch"
args = sys.argv[1:]
root = os.path.expanduser("~/.local/share/plasma/plasmoids/luisbocanegra.panel.colorizer")
if "--root" in args:
    root = args[args.index("--root") + 1]
ui = os.path.join(root, "contents", "ui")

PATCHES = {
    "components/CustomBackground.qml": [
        (r"if \(main\.panelColorizer\) \{(\s*)main\.panelColorizer\.removeMaskRegion\(",
         r'if (main.panelColorizer && typeof main.panelColorizer.removeMaskRegion === "function") { // ' + TAG + r"\1main.panelColorizer.removeMaskRegion("),
        (r"function updateMaskDebounced\(\) \{(\s*)if \(rect\.throttleMaskUpdate\)",
         r"function updateMaskDebounced() {\1if (!rect || rect.throttleMaskUpdate)"),
        # l'impronta delle icone serve solo a sostituirle: da spenta, con la libreria 7, ogni icona scriveva un errore
        (r"hovered, main\.plasmaVersion, inTray, main\.panelColorizer\);",
         r"hovered, main.plasmaVersion, inTray, main.systemTrayIconsReplacementEnabled ? main.panelColorizer : null); // " + TAG),
    ],
    "main.qml": [
        (r"(function updateScreenEdgeMargin\(\) \{\s*if \(!panelView \|\| !panelColorizer \|\| !isWayland\)\s*return;)(?!\s*// " + TAG + ")",
         r'\1\n        // ' + TAG + ': libreria senza API screen-edge-margin\n        if (typeof panelColorizer.setScreenEdgeMargin !== "function")\n            return;'),
    ],
}

changed, missing = [], []
for rel, subs in PATCHES.items():
    f = os.path.join(ui, rel)
    if not os.path.exists(f):
        missing.append(rel); continue
    s = orig = open(f).read()
    for pat, rep in subs:
        s, n = re.subn(pat, rep, s, count=1)
        if n == 0 and not re.search(re.escape(TAG) + "|!rect \\|\\| rect\\.throttle", s):
            missing.append(f"{rel}: {pat[:40]}")
    if s != orig:
        open(f, "w").write(s); changed.append(rel)

print("patch applicata a:", ", ".join(changed) if changed else "niente (già a posto)")
if missing:
    print("ATTENZIONE, punti non trovati (versione cambiata?):", *missing, sep="\n  ")
if changed and "--restart" in args:
    if subprocess.run(["systemctl", "--user", "is-active", "--quiet", "plasma-plasmashell"]).returncode == 0:
        subprocess.run(["systemctl", "--user", "--no-block", "restart", "plasma-plasmashell"])
        print("plasmashell riavviato")
sys.exit(1 if missing else 0)
