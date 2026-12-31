#!/usr/bin/env python3
"""Genera il tema cursori MochaAccent-cursors: Catppuccin Mocha con il colore d'accento.
Uso: cursors.py "#rrggbb" [scalable|xcursor|all]   (scalable: subito; xcursor: dopo)
Crea sia i cursori vettoriali (cursors_scalable, usati da Plasma/KWin) sia gli Xcursor
(cursors, usati da app GTK e XWayland), entrambi ricolorati.
"""
import json, os, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
_BASE = "icons/catppuccin-mocha-lavender-cursors"
SRC = next((p for p in (os.path.join(HOME, ".local/share", _BASE), os.path.join("/usr/share", _BASE)) if os.path.isdir(p)),
           os.path.join(HOME, ".local/share", _BASE))
DST = os.path.join(HOME, ".local/share/icons/MochaAccent-cursors")
BASE = "b4befe"              # lavanda di Catppuccin, da sostituire
SIZES = [24, 32, 48, 64]

def render(svg_path, size):
    """SVG -> pixel ARGB premoltiplicati (formato Xcursor)."""
    raw = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), svg_path],
                         capture_output=True, check=True).stdout
    rgba = subprocess.run(["magick", "png:-", "-depth", "8", "RGBA:-"], input=raw,
                          capture_output=True, check=True).stdout
    out = bytearray(len(rgba))
    for i in range(0, len(rgba), 4):
        r, g, b, a = rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]
        # little endian ARGB = B G R A in memoria, alfa premoltiplicato
        out[i] = b * a // 255; out[i + 1] = g * a // 255; out[i + 2] = r * a // 255; out[i + 3] = a
    return bytes(out)

def xcursor(frames):
    """frames: lista di (size, w, h, xhot, yhot, delay, pixels)."""
    n = len(frames)
    header = struct.pack("<4sIII", b"Xcur", 16, 0x10000, n)
    pos = 16 + n * 12
    toc, chunks = b"", b""
    for size, w, h, xh, yh, delay, px in frames:
        toc += struct.pack("<III", 0xFFFD0002, size, pos)
        chunk = struct.pack("<IIIIIIIII", 36, 0xFFFD0002, size, 1, w, h, xh, yh, delay) + px
        chunks += chunk
        pos += len(chunk)
    return header + toc + chunks

def build_cursor(name, sdir, outdir):
    meta = json.load(open(os.path.join(sdir, "metadata.json")))
    frames = []
    for size in SIZES:
        for m in meta:
            scale = size / m.get("nominal_size", 24)
            px = render(os.path.join(sdir, m["filename"]), size)
            frames.append((size, size, size, min(size - 1, round(m["hotspot_x"] * scale)),
                           min(size - 1, round(m["hotspot_y"] * scale)), int(m.get("delay", 0)), px))
    with open(os.path.join(outdir, name), "wb") as fh:
        fh.write(xcursor(frames))


def build_scalable(acc, keep_xcursors):
    """Cursori vettoriali ricolorati (quelli che usano Plasma e KWin su Wayland): pochi ms.
    keep_xcursors: conserva gli Xcursor gia' presenti, rifatti poi con part='xcursor'."""
    tmp = DST + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    # i link simbolici restano link
    shutil.copytree(os.path.join(SRC, "cursors_scalable"), os.path.join(tmp, "cursors_scalable"), symlinks=True)
    for root, _, files in os.walk(os.path.join(tmp, "cursors_scalable")):
        for f in files:
            p = os.path.join(root, f)
            if f.endswith(".svg") and not os.path.islink(p):
                s = open(p).read()
                open(p, "w").write(re.sub("#" + BASE, "#" + acc, s, flags=re.I))
    with open(os.path.join(tmp, "index.theme"), "w") as fh:
        fh.write("[Icon Theme]\nName=MochaAccent Cursors\nComment=%s\n" % trad("Catppuccin Mocha con il colore d'accento degli sfondi"))
    old = os.path.join(DST, "cursors")
    if keep_xcursors and os.path.isdir(old):
        shutil.copytree(old, os.path.join(tmp, "cursors"), symlinks=True)
    else:
        os.makedirs(os.path.join(tmp, "cursors"))
    shutil.rmtree(DST, ignore_errors=True)
    os.rename(tmp, DST)


def build_xcursors():
    """Xcursor (app GTK e XWayland) generati dagli SVG gia' ricolorati in DST: ~2 s."""
    sc = os.path.join(DST, "cursors_scalable")
    out = os.path.join(DST, "cursors.new")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    jobs = []
    for name in sorted(os.listdir(sc)):
        p = os.path.join(sc, name)
        # anche i nomi che nel tema vettoriale sono collegamenti diventano Xcursor veri
        if os.path.isfile(os.path.join(p, "metadata.json")):
            jobs.append((name, os.path.realpath(p)))
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
        list(ex.map(lambda j: build_cursor(j[0], j[1], out), jobs))
    # stessi alias (link simbolici) del tema originale
    for name in os.listdir(os.path.join(SRC, "cursors")):
        p = os.path.join(SRC, "cursors", name)
        if os.path.islink(p):
            target = os.readlink(p)
            dst = os.path.join(out, name)
            if not os.path.lexists(dst) and os.path.exists(os.path.join(out, target)):
                os.symlink(target, dst)
    old = os.path.join(DST, "cursors")
    trash = old + ".old"
    shutil.rmtree(trash, ignore_errors=True)
    if os.path.isdir(old):
        os.rename(old, trash)
    os.rename(out, old)
    shutil.rmtree(trash, ignore_errors=True)
    return len(jobs)


def main(accent, part="all"):
    """part: 'scalable' (subito), 'xcursor' (dopo, in sottofondo) o 'all'."""
    acc = accent.lstrip("#").lower()
    if part in ("all", "scalable"):
        build_scalable(acc, keep_xcursors=(part == "scalable"))
    if part in ("all", "xcursor"):
        n = build_xcursors()
        print("cursori:", n, "generati con", "#" + acc)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "all")
