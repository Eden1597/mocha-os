#!/usr/bin/env python3
"""Generatore di elementi FrameSvg per il tema Plasma MochaGlass (lineedit, viewitem).
Colori: "hl" = colore d'accento del sistema (ColorScheme-Highlight), "fg" = testo, oppure esadecimale.
"""
import os, sys

THEME = os.path.expanduser("~/.local/share/plasma/desktoptheme/MochaGlass/widgets")
STYLE = ('<style id="current-color-scheme" type="text/css">'
         '.ColorScheme-Highlight{color:#80d7f0;} .ColorScheme-Text{color:#cdd6f4;}</style>')

def paint(col, op):
    if op <= 0:
        return 'fill="#000000" fill-opacity="0"'
    if col == "hl":
        return 'fill="currentColor" class="ColorScheme-Highlight" fill-opacity="%g"' % op
    if col == "fg":
        return 'fill="currentColor" class="ColorScheme-Text" fill-opacity="%g"' % op
    return 'fill="%s" fill-opacity="%g"' % (col, op)

def frame(prefix, R, fill, border, b, ox, oy):
    """9 pezzi di un rettangolo arrotondato di raggio R, bordo spesso b."""
    F, B = paint(*fill), paint(*border)
    r1 = R - b
    out = []
    corner = ('<path %s d="M%g,%g L%g,%g A%g,%g 0 0 1 %g,%g Z"/>' % (F, R, R, R - r1, R, r1, r1, R, R - r1) +
              '<path %s d="M%g,%g A%g,%g 0 0 1 %g,%g L%g,%g A%g,%g 0 0 0 %g,%g Z"/>' % (
                  B, 0, R, R, R, R, 0, R, R - r1, r1, r1, R - r1, R))
    edge = ('<rect %s x="0" y="%g" width="%g" height="%g"/>' % (F, b, R, R - b) +
            '<rect %s x="0" y="0" width="%g" height="%g"/>' % (B, R, b))
    center = '<rect %s x="0" y="0" width="%g" height="%g"/>' % (F, R, R)
    pos = {"topleft": (0, 0, 0), "top": (1, 0, 0), "topright": (2, 0, 90), "right": (2, 1, 90),
           "bottomright": (2, 2, 180), "bottom": (1, 2, 180), "bottomleft": (0, 2, 270), "left": (0, 1, 270)}
    for name, (cx, cy, rot) in pos.items():
        shape = corner if name in ("topleft", "topright", "bottomright", "bottomleft") else edge
        x, y = ox + cx * R, oy + cy * R
        out.append('<g id="%s-%s" transform="translate(%g,%g) rotate(%d,%g,%g)">%s</g>' % (
            prefix, name, x, y, rot, R / 2, R / 2, shape))
    out.append('<g id="%s-center" transform="translate(%g,%g)">%s</g>' % (prefix, ox + R, oy + R, center))
    return "\n".join(out)

def hints(prefix, l, t, r, b, ox, oy):
    p = prefix + "-" if prefix else ""
    return "\n".join('<rect id="%shint-%s-margin" x="%g" y="%g" width="%g" height="%g" fill="none"/>' % (
        p, side, ox + i * 20, oy, w, h) for i, (side, w, h) in enumerate(
        [("left", l, 2), ("top", 2, t), ("right", r, 2), ("bottom", 2, b)]))

def write(name, body):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400">'
           '<defs>%s</defs>\n%s\n</svg>\n' % (STYLE, body))
    with open(os.path.join(THEME, name), "w") as fh:
        fh.write(svg)

def main():
    os.makedirs(THEME, exist_ok=True)
    # campo di testo a pillola: vetro, bordo che si accende d'accento al focus
    R = 14
    le = [
        frame("base", R, ("#ffffff", 0.07), ("#ffffff", 0.12), 1, 0, 0),
        # hover/focus vengono disegnati 1px fuori dal campo: raggio +1 per combaciare
        frame("hover", R + 1, ("#ffffff", 0), ("#ffffff", 0.25), 1, 60, 0),
        frame("focus", R + 1, ("#ffffff", 0), ("hl", 0.9), 2, 120, 0),
        hints("base", 14, 7, 14, 7, 0, 60),
        hints("hover", 1, 1, 1, 1, 0, 80),
        hints("focus", 1, 1, 1, 1, 0, 100),
        '<rect id="hint-focus-over-base" x="300" y="300" width="2" height="2" fill="none"/>',
        '<rect id="hint-tile-center" x="310" y="300" width="2" height="2" fill="none"/>',
    ]
    write("lineedit.svg", "\n".join(le))
    # righe di lista (risultati KRunner, menu): selezione arrotondata color accento
    R = 12
    vi = [
        frame("normal", R, ("#ffffff", 0), ("#ffffff", 0), 1, 0, 0),
        frame("hover", R, ("#ffffff", 0.07), ("#ffffff", 0.06), 1, 50, 0),
        frame("selected", R, ("hl", 0.38), ("hl", 0.7), 1, 100, 0),
        frame("selected+hover", R, ("hl", 0.46), ("hl", 0.8), 1, 150, 0),
        '<rect id="hint-tile-center" x="300" y="300" width="2" height="2" fill="none"/>',
    ]
    write("viewitem.svg", "\n".join(vi))

def bars_and_sliders():
    # barre (volume/luminosità OSD, avanzamento): pillola spessa, riempimento color accento
    R = 5
    for orient in ("horizontal", "vertical"):
        b = [
            frame("bar-inactive", R, ("#ffffff", 0.14), ("#ffffff", 0.06), 1, 0, 0),
            frame("bar-active", R, ("hl", 1.0), ("hl", 1.0), 1, 40, 0),
            '<rect id="hint-bar-size" x="300" y="300" width="10" height="10" fill="none"/>',
        ]
        write("bar_meter_%s.svg" % orient, "\n".join(b))
    # slider: binario sottile, parte riempita color accento, maniglia tonda chiara
    R = 3
    sl = [
        frame("groove", R, ("#ffffff", 0.16), ("#ffffff", 0.0), 1, 0, 0),
        frame("groove-highlight", R, ("hl", 1.0), ("hl", 1.0), 1, 30, 0),
        '<rect id="hint-handle-size" x="300" y="300" width="20" height="20" fill="none"/>',
    ]
    for o, ox in (("horizontal", 0), ("vertical", 60)):
        sl += [
            '<g id="%s-slider-shadow"><circle cx="%g" cy="110" r="10" fill="#000000" fill-opacity="0.25"/></g>' % (o, ox + 10),
            '<g id="%s-slider-handle"><circle cx="%g" cy="150" r="10" fill="#f5f6fa"/>'
            '<circle cx="%g" cy="150" r="9.25" fill="none" stroke="currentColor" class="ColorScheme-Highlight" stroke-width="1.5"/></g>' % (o, ox + 10, ox + 10),
            '<g id="%s-slider-hover"><circle cx="%g" cy="190" r="10" fill="currentColor" class="ColorScheme-Highlight" fill-opacity="0.35"/></g>' % (o, ox + 10),
            '<g id="%s-slider-focus"><circle cx="%g" cy="230" r="10" fill="currentColor" class="ColorScheme-Highlight" fill-opacity="0.45"/></g>' % (o, ox + 10),
        ]
    write("slider.svg", "\n".join(sl))

if __name__ == "__main__":
    main()
    bars_and_sliders()
