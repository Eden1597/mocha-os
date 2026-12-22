#!/usr/bin/env python3
"""Ridisegna gli angoli dei FrameSvg MochaGlass senza stroke (che allarga i bounds e crea fessure)."""
import re, sys

def ring_corner(ox, oy, C, R, rot, fillop, bop, b=1.0):
    r1 = R - b
    off = C - R  # parte dritta prima della curva
    # angolo in alto a sinistra nel riquadro CxC, poi ruotato
    fill = ('M%g,%g L%g,%g L%g,%g A%g,%g 0 0 1 %g,%g L%g,%g Z' %
            (C, C, b, C, b, R, r1, r1, R, b, C, b))
    fill = 'M%g,%g L%g,%g A%g,%g 0 0 1 %g,%g L%g,%g Z' % (C, C, C - r1 - off + off - 0, C, 0, 0, 0, 0, 0, 0)  # placeholder
    # geometria esplicita: centro curva in (R,R) traslato di 0 (la curva occupa i primi R px)
    cx = cy = R
    # il riempimento arriva fino al bordo esterno, come nei pezzi dritti (bordo sopra il riempimento)
    fill = ('M%g,%g L%g,%g L%g,%g A%g,%g 0 0 1 %g,%g L%g,%g Z' %
            (C, C, 0, C, 0, cy, R, R, cx, 0, C, 0))
    ring = ('M0,%g L0,%g A%g,%g 0 0 1 %g,0 L%g,0 L%g,%g L%g,%g A%g,%g 0 0 0 %g,%g L%g,%g Z' %
            (C, cy, R, R, cx, C, C, b, cx, b, r1, r1, b, cy, b, C))
    return ('<g transform="translate(%g,%g) rotate(%d,%g,%g)">'
            '<path d="%s" fill="currentColor" fill-opacity="%s"/>'
            '<path d="%s" fill="#ffffff" fill-opacity="%s"/></g>' % (ox, oy, rot, C / 2, C / 2, fill, fillop, ring, bop))

def fix(path):
    s = open(path).read()
    n = 0
    for name, rot in (("topleft", 0), ("topright", 90), ("bottomright", 180), ("bottomleft", 270)):
        m = re.search(r'<g id="%s">(<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"[^>]*/>)'
                      r'<path d="M[^"]*A([\d.]+),[\d.]+[^"]*" fill="currentColor" fill-opacity="([\d.]+)"/>'
                      r'<path [^>]*stroke-opacity="([\d.]+)"[^>]*/></g>' % name, s)
        if not m:
            continue
        box, x, y, w, h, R, fop, bop = m.groups()
        x, y, C, R = float(x), float(y), float(w), float(R)
        new = '<g id="%s">%s%s</g>' % (name, box, ring_corner(x, y, C, R, rot, fop, bop))
        s = s[:m.start()] + new + s[m.end():]
        n += 1
    open(path, "w").write(s)
    print(path, "angoli corretti:", n)

for p in sys.argv[1:]:
    fix(p)
