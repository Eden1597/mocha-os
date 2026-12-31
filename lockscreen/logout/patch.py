#!/usr/bin/env python3
"""Applica lo stile Mocha OS alla schermata Spegni/Riavvia/Esci nella copia locale della shell.
Uso: patch.py <cartella contents/logout>. Esce con 1 (senza toccare nulla) se i file di sistema
sono cambiati troppo: in quel caso resta la schermata standard, che funziona sempre.
"""
import os, re, sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

d = sys.argv[1]
src = os.path.dirname(os.path.abspath(__file__))
fl = os.path.join(d, "Logout.qml")
fc = os.path.join(d, "LogoutControls.qml")
L = open(fl).read()
C = open(fc).read()

# ---- Logout.qml: sfondo sfocato + aurora al posto del nero all'85%
if "import QtQuick.Window\n" not in L:
    sys.exit(1)
L = L.replace("import QtQuick.Window\n", "import QtQuick.Window\nimport QtCore\nimport \"../lockscreen\"\nimport \"../lockscreen/MochaStyleData.js\" as MS\n", 1)
# la posizione va cercata DOPO aver aggiunto gli import
bg_old = re.search(r"    Rectangle \{\n        id: backgroundRect\n.*?\n    \}\n", L, re.S)
if not bg_old:
    sys.exit(1)
L = L[:bg_old.start()] + '''    Item {
        id: backgroundRect
        anchors.fill: parent
        opacity: 0
        Component.onCompleted: bgIn.start()
        NumberAnimation { id: bgIn; target: backgroundRect; property: "opacity"; to: 1; duration: 420; easing.type: Easing.OutCubic }
        Rectangle { anchors.fill: parent; color: "#11111b" }
        Image {
            anchors.fill: parent
            source: StandardPaths.writableLocation(StandardPaths.GenericDataLocation) + "/mochaglass-accent/backdrop.jpg"
            fillMode: Image.PreserveAspectCrop
            cache: false
            scale: backgroundRect.opacity < 1 ? 1.06 - 0.06 * backgroundRect.opacity : 1
        }
        Aurora { anchors.fill: parent; opacity: MS.s.logout_aurora ?? 0.6 }
        Rectangle { anchors.fill: parent; color: "#11111b"; opacity: MS.s.logout_dim ?? 0.42 }
    }
''' + L[bg_old.end():]

# ---- LogoutControls.qml: orologio + utente al posto dell'avatar standard
if "import QtQuick\n" not in C:
    sys.exit(1)
C = C.replace("import QtQuick\n", "import QtQuick\nimport \"../lockscreen\"\nimport \"../lockscreen/MochaStyleData.js\" as MS\nimport \"../lockscreen/MochaForma.js\" as Icone\n", 1)
start = C.find("    Item {\n        width: Kirigami.Units.gridUnit * 8")
end = C.find("    ColumnLayout {\n        id: column")
if start < 0 or end < 0 or "UserDelegate" not in C[start:end]:
    sys.exit(1)
C = C[:start] + open(os.path.join(src, "Header.qml.inc")).read() + C[end:]

# i controlli devono comparire subito, non solo al primo movimento del mouse
C = C.replace("    onHostRootChanged: fadeIn.restart()\n", "    onHostRootChanged: fadeIn.restart()\n    Component.onCompleted: fadeIn.restart()\n", 1)

# pulsanti più distanziati e con ingresso a cascata
C = C.replace("readonly property int spacing: Kirigami.Units.largeSpacing", "readonly property int spacing: 26", 1)
n = [0]
def order(m):
    n[0] += 1
    return m.group(0) + "\n                order: %d" % n[0]
C = re.sub(r"LogoutButton \{\n                id: \w+", order, C)
if n[0] < 4:
    sys.exit(1)

# saluto Mocha OS (il finale di avvio al contrario) prima di Spegni e Riavvia.
# Facoltativo: se i punti di aggancio sono cambiati resta il comportamento standard.
def farewell(L, C):
    calls = ["controls.hostRoot.rebootUpdateRequested();", "controls.hostRoot.rebootRequested();",
             "controls.hostRoot.haltUpdateRequested();", "controls.hostRoot.haltRequested();"]
    if not all(x in C for x in calls):
        return L, C, False
    for x in calls:
        C = C.replace(x, "controls.hostRoot.mochaFarewell(() => " + x[:-1] + ");")
    a = "return () => softwareUpdatePending ? rebootUpdateRequested() : rebootRequested();"
    b = "return () => softwareUpdatePending ? haltUpdateRequested() : haltRequested();"
    if a not in L or b not in L or not L.rstrip().endswith("}"):
        return L, C, False
    L = L.replace(a, "return () => mochaFarewell(() => softwareUpdatePending ? rebootUpdateRequested() : rebootRequested());", 1)
    L = L.replace(b, "return () => mochaFarewell(() => softwareUpdatePending ? haltUpdateRequested() : haltRequested());", 1)
    L = L.rstrip()[:-1] + """
    function mochaFarewell(fn) { countDownTimer.stop(); mochaFw.play(fn); }
    Farewell { id: mochaFw }
}
"""
    return L, C, True

L2, C2, ok = farewell(L, C)
if ok and "countDownTimer" in L:
    L, C = L2, C2
    import shutil as _sh
    _sh.copy(os.path.join(src, "Farewell.qml"), os.path.join(d, "Farewell.qml"))
else:
    print("saluto Mocha OS: aggancio non trovato, resta lo spegnimento standard", file=sys.stderr)

open(fl, "w").write(L)
open(fc, "w").write(C)
import shutil
shutil.copy(os.path.join(src, "LogoutButton.qml"), os.path.join(d, "LogoutButton.qml"))
print(trad("logout Mocha OS applicato (%d pulsanti)") % n[0])
