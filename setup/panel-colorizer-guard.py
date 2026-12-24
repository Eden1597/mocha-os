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
        (r"active: rect\.themeForegroundActive\n(\s*)foreground: rect\.fgColor\n",
         r"active: rect.themeForegroundActive || rect.mochaScuro\n\1foreground: rect.mochaScuro ? rect.main.mochaInchiostro : rect.fgColor\n"),
    ],
    "main.qml": [
        (r"(function updateScreenEdgeMargin\(\) \{\s*if \(!panelView \|\| !panelColorizer \|\| !isWayland\)\s*return;)(?!\s*// " + TAG + ")",
         r'\1\n        // ' + TAG + ': libreria senza API screen-edge-margin\n        if (typeof panelColorizer.setScreenEdgeMargin !== "function")\n            return;'),
    ],
}

# aggiunte intere: (file, riga dopo cui metterle, testo). Presenti = c'è già la prima riga del testo
AGGIUNTE = [
    ("main.qml", "import QtQuick\n", "import QtCore // MochaGlass patch barra\n"),
    ("main.qml", "    property var panelView: null\n", r"""    // MochaGlass patch barra: dietro la barra in alto e' chiaro, icone e scritte scure (lo decide mochaglass-auto, barra.py)
    readonly property color mochaInchiostro: "#1e1e2e"
    property bool mochaScuro: false
    Timer {
        interval: 1000; repeat: true; triggeredOnStart: true
        running: Plasmoid.location === PlasmaCore.Types.TopEdge
        onTriggered: {
            let v = {};
            try {
                const x = new XMLHttpRequest();
                x.open("GET", StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.local/share/mochaglass-accent/barra", false);
                x.send();
                v = JSON.parse(x.responseText)[main.Screen.name] || {};
            } catch (e) {}
            const a = main.panelView?.alignment ?? 0;
            const lato = a & Qt.AlignLeft ? "left" : a & Qt.AlignRight ? "right" : "center";
            main.mochaScuro = v[lato] ?? Object.values(v)[0] ?? false;
        }
    }
"""),
    ("components/CustomBackground.qml", "        foreground: rect.mochaScuro ? rect.main.mochaInchiostro : rect.fgColor\n    }\n", r"""    // MochaGlass patch barra: scure sul chiaro, tranne dove il colore e' scelto a mano
    readonly property bool mochaScuro: !!main?.mochaScuro && !!target && !isPanel && !isTray && !themeForegroundActive && !(wRecolorCfg?.keepOriginal ?? false)
    // le icone bianche delle app (non simboliche) non seguono il tema: si tingono, quelle colorate restano come sono
    readonly property Item mochaIcona: mochaScuro && inTray && !isTrayArrow ? (target?.item?.iconContainer?.children[0] ?? null) : null
    Kirigami.ImageColors {
        id: mochaColori
        source: rect.mochaIcona?.source ?? null
    }
    readonly property bool mochaBianca: !!mochaIcona && mochaColori.average.hslSaturation < 0.15 && mochaColori.average.hslLightness > 0.6
    Binding { target: rect.mochaIcona; property: "isMask"; value: true; when: rect.mochaBianca }
    Binding { target: rect.mochaIcona; property: "color"; value: rect.main.mochaInchiostro; when: rect.mochaBianca }
"""),
]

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
    for file, dopo, testo in AGGIUNTE:
        if file != rel or testo.split("\n")[0] in s:
            continue
        if dopo in s:
            s = s.replace(dopo, dopo + testo, 1)
        else:
            missing.append(f"{rel}: {dopo.strip()[:40]}")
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
