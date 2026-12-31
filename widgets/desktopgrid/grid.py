#!/usr/bin/env python3
"""Mocha OS — griglia magnetica per i widget del desktop.

Plasma aggancia i widget del desktop a una griglia di 16 px, invisibile. Questo script fa una
copia del desktop di Plasma (org.kde.desktopcontainment) nella home, dove Plasma la preferisce
a quella di sistema, con due modifiche:
  - celle di CELL px (64: i widget Mocha OS ne occupano 6x3 o 6x6);
  - in modalita' modifica compare la griglia (puntini e righe leggere), cosi' e' facile allinearli.
Quando Plasma si aggiorna la copia si rifa' da sola (unita' mochaglass-desktopgrid.path).

  grid.py apply [--force]   crea o aggiorna la copia (riavvia Plasma solo se serve)
  grid.py aggiorna          come apply, ma rispetta chi ha spento la griglia (guardiano e aggiornamenti)
  grid.py remove            torna al desktop originale di Plasma
"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import trad  # noqa: E402

VERSION = 4
CELL = 64
HOME = os.path.expanduser("~")
SRC = "/usr/share/plasma/plasmoids/org.kde.desktopcontainment"
DST = os.path.join(HOME, ".local/share/plasma/plasmoids/org.kde.desktopcontainment")
STAMP = os.path.join(DST, ".mochaglass-grid.json")
MARK = "// Mocha OS"
SPENTA = os.path.join(HOME, ".config/mochaglass/griglia-spenta")      # segno lasciato da «remove»


class PatchError(Exception):
    pass


OVERLAY = '''        // ---- MochaGlassGrid: griglia visibile solo in modalita' modifica
        Canvas {
            id: mochaGlassGrid
            anchors.fill: appletsLayout
            readonly property int cell: appletsLayout.cellWidth
            opacity: appletsLayout.editMode ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onVisibleChanged: if (visible) requestPaint()
            onPaint: {
                const c = getContext("2d")
                c.reset()
                c.strokeStyle = "rgba(255,255,255,0.09)"
                c.lineWidth = 1
                for (let x = cell; x < width; x += cell) { c.beginPath(); c.moveTo(x + 0.5, 0); c.lineTo(x + 0.5, height); c.stroke() }
                for (let y = cell; y < height; y += cell) { c.beginPath(); c.moveTo(0, y + 0.5); c.lineTo(width, y + 0.5); c.stroke() }
                c.fillStyle = "rgba(255,255,255,0.55)"
                for (let x = cell; x < width; x += cell)
                    for (let y = cell; y < height; y += cell) { c.beginPath(); c.arc(x + 0.5, y + 0.5, 2.2, 0, 2 * Math.PI); c.fill() }
            }
        }

'''


def patch(text, cell=CELL):
    if "MochaGlassGrid" in text:
        return text
    anchor = "        ContainmentLayoutManager.AppletsLayout {"
    old_cell = "cellWidth: Kirigami.Units.iconSizes.small"
    if text.count(anchor) != 1 or text.count(old_cell) != 1:
        raise PatchError("il desktop di Plasma e' cambiato: griglia non applicata")
    text = text.replace(old_cell, "cellWidth: %d %s: griglia magnetica" % (cell, MARK), 1)
    text = text.replace(anchor, OVERLAY + anchor, 1)
    return menu(text)


VOCE = """            onTriggered: Plasmoid.containment.configureRequested(Plasmoid)
"""
VOCE_MOCHA = """            text: """+ trad("Sfondo e aspetto…").join('""') + """
            icon.name: "preferences-desktop-wallpaper-symbolic"
            shortcut: "Ctrl+Shift+D"
            // Mocha OS: Mocha Studio al posto della finestra di Plasma. MochaMenu
            onTriggered: mochaApri.connectSource("python3 \\"$HOME/.local/share/mochaglass-studio/studio.py\\" Sfondi #" + Date.now())
        }
        MochaP5.DataSource {
            id: mochaApri
            engine: "executable"
            onNewData: (s) => disconnectSource(s)
"""


def menu(text):
    """Clic destro sulla scrivania: lo sfondo si cambia da Mocha Studio. Se Plasma ha cambiato quel punto si lascia com'è."""
    m = re.search(r"            id: configAction\n(.*?)" + re.escape(VOCE), text, re.S)
    if not m:
        return text
    text = text.replace(m.group(0), "            id: configAction\n" + VOCE_MOCHA, 1)
    i = text.index("import org.kde.plasma.plasmoid")
    return text[:i] + "import org.kde.plasma.plasma5support as MochaP5\n" + text[i:]


def source_hash(path=SRC):
    h = hashlib.sha256()
    for root, dirs, files in sorted(os.walk(path)):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(p[len(path):].encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def needs_update(stamp, src_hash, cell):
    return stamp.get("source") != src_hash or stamp.get("cell") != cell or stamp.get("version") != VERSION


def load_stamp():
    try:
        with open(STAMP) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def restart_plasma():
    if os.environ.get("MOCHAOS_DA_ACCESSO") == "1":      # primo accesso: Plasma deve ancora partire
        return
    subprocess.run(["systemctl", "--user", "restart", "plasma-plasmashell"], check=False)


def apply(force=False, cell=CELL):
    h = source_hash()
    if not force and os.path.isdir(DST) and not needs_update(load_stamp(), h, cell):
        print("griglia: gia' aggiornata")
        return False
    tmp = DST + ".new"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(SRC, tmp)
    main = os.path.join(tmp, "contents/ui/main.qml")
    with open(main) as fh:
        text = fh.read()
    try:
        text = patch(text, cell)
    except PatchError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        remove(restart=os.path.isdir(DST))
        print("griglia: " + str(e))
        return False
    with open(main, "w") as fh:
        fh.write(text)
    with open(os.path.join(tmp, ".mochaglass-grid.json"), "w") as fh:
        json.dump({"source": h, "cell": cell, "version": VERSION}, fh)
    shutil.rmtree(DST, ignore_errors=True)
    os.replace(tmp, DST)
    print("griglia: applicata (celle di %d px)" % cell)
    restart_plasma()
    return True


def remove(restart=True):
    if os.path.isdir(DST) and os.path.exists(os.path.join(DST, ".mochaglass-grid.json")):
        shutil.rmtree(DST)
        if restart:
            restart_plasma()
    print("griglia: tolta, desktop originale di Plasma")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "apply"
    # uno alla volta: dopo un aggiornamento di Fedora arrivano insieme il guardiano e l'unità della griglia
    serratura = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mochaglass-griglia.lock"), "w")
    fcntl.flock(serratura, fcntl.LOCK_EX)
    if cmd == "remove":
        os.makedirs(os.path.dirname(SPENTA), exist_ok=True)
        open(SPENTA, "w").close()
        remove()
    elif cmd == "aggiorna" and os.path.exists(SPENTA):
        print("griglia: spenta")
    else:
        if cmd == "apply" and os.path.exists(SPENTA):
            os.remove(SPENTA)
        apply(force="--force" in sys.argv)
