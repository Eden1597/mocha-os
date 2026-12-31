"""Tema Plasma MochaGlass: popup, widget, suggerimenti, campi, selezioni, barre — rigenerati.

Gli SVG dei riquadri (9 pezzi + maschera + ombra) sono disegnati qui con raggio, opacità del
vetro, bordo e ombra scelti; campi/selezioni/barre riusano framegen.py. Poi il tema si ricarica."""
import glob, importlib.util, os

from .common import H, kwrite, run, write_atomic
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

THEME = H + "/.local/share/plasma/desktoptheme/MochaGlass"
FRAMEGEN = H + "/.local/share/mochaglass-accent/framegen.py"
STYLE = ('<style type="text/css" id="current-color-scheme">.ColorScheme-Background{color:#1e1e2e;} '
         '.ColorScheme-Text{color:#cdd6f4;} .ColorScheme-Highlight{color:#80d7f0;}</style>')


def _g(i):
    return '%g' % i


def frame_svg(R, fill, border, shadow, S=24):
    """Riquadro arrotondato di raggio R con vetro "fill", filo chiaro "border" e ombra di ampiezza S."""
    R = max(2, int(R))
    T = R + 2
    M = max(4, round(R * 0.72))
    corner = ('<path d="M{T},{T} L0,{T} L0,{R} A{R},{R} 0 0 1 {R},0 L{T},0 Z" fill="currentColor" fill-opacity="{f}"/>'
              '<path d="M0,{T} L0,{R} A{R},{R} 0 0 1 {R},0 L{T},0 L{T},1 L{R},1 A{r1},{r1} 0 0 0 1,{R} L1,{T} Z" '
              'fill="#ffffff" fill-opacity="{b}"/>').format(T=T, R=R, r1=R - 1, f=_g(fill), b=_g(border))
    # KWin disegna l'ombra solo fuori dal rettangolo della finestra: l'angolino fra la curva e lo
    # spigolo resterebbe senza ombra, un triangolino chiaro. Lo scuriamo come l'ombra al bordo.
    if shadow > 0:
        corner += '<path d="M0,0 L{R},0 A{R},{R} 0 0 0 0,{R} Z" fill="#000" fill-opacity="{s}"/>'.format(R=R, s=_g(shadow))
    out = []
    for name, cx, cy, rot in (("topleft", 0, 0, 0), ("topright", 2, 0, 90), ("bottomleft", 0, 2, 270), ("bottomright", 2, 2, 180)):
        x, y = cx * T, cy * T
        out.append('<g id="%s"><rect x="%d" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0.001"/>'
                   '<g transform="translate(%d,%d) rotate(%d,%g,%g)">%s</g></g>' % (name, x, y, T, T, x, y, rot, T / 2, T / 2, corner))
    F = 'fill="currentColor" fill-opacity="%s"' % _g(fill)
    B = 'fill="#ffffff" fill-opacity="%s"' % _g(border)
    out += ['<g id="top"><rect x="%d" y="0" width="%d" height="%d" %s/><rect x="%d" y="0" width="%d" height="1" %s/></g>' % (T, T, T, F, T, T, B),
            '<g id="bottom"><rect x="%d" y="%d" width="%d" height="%d" %s/><rect x="%d" y="%d" width="%d" height="1" %s/></g>' % (T, 2 * T, T, T, F, T, 3 * T - 1, T, B),
            '<g id="left"><rect x="0" y="%d" width="%d" height="%d" %s/><rect x="0" y="%d" width="1" height="%d" %s/></g>' % (T, T, T, F, T, T, B),
            '<g id="right"><rect x="%d" y="%d" width="%d" height="%d" %s/><rect x="%d" y="%d" width="1" height="%d" %s/></g>' % (2 * T, T, T, T, F, 3 * T - 1, T, T, B),
            '<g id="center"><rect x="%d" y="%d" width="%d" height="%d" %s/></g>' % (T, T, T, T, F)]
    # maschera (per la sfocatura dietro): stessa forma, piena
    my = 4 * T
    K = 'fill="#000000" fill-opacity="1"'
    out += ['<g id="mask-topleft"><rect x="0" y="{y}" width="{T}" height="{T}" fill="#000" fill-opacity="0.001"/>'
            '<path d="M{T},{y2} L0,{y2} L0,{yR} A{R},{R} 0 0 1 {R},{y} L{T},{y} Z" {K}/></g>'.format(y=my, y2=my + T, yR=my + R, T=T, R=R, K=K),
            '<g id="mask-topright"><rect x="{x}" y="{y}" width="{T}" height="{T}" fill="#000" fill-opacity="0.001"/>'
            '<path d="M{x},{y2} L{x2},{y2} L{x2},{yR} A{R},{R} 0 0 0 {xR},{y} L{x},{y} Z" {K}/></g>'.format(
                x=2 * T, x2=3 * T, xR=3 * T - R, y=my, y2=my + T, yR=my + R, T=T, R=R, K=K),
            '<g id="mask-bottomleft"><rect x="0" y="{y}" width="{T}" height="{T}" fill="#000" fill-opacity="0.001"/>'
            '<path d="M{T},{y} L0,{y} L0,{yR} A{R},{R} 0 0 0 {R},{y2} L{T},{y2} Z" {K}/></g>'.format(
                y=my + 2 * T, y2=my + 3 * T, yR=my + 3 * T - R, T=T, R=R, K=K),
            '<g id="mask-bottomright"><rect x="{x}" y="{y}" width="{T}" height="{T}" fill="#000" fill-opacity="0.001"/>'
            '<path d="M{x},{y} L{x2},{y} L{x2},{yR} A{R},{R} 0 0 1 {xR},{y2} L{x},{y2} Z" {K}/></g>'.format(
                x=2 * T, x2=3 * T, xR=3 * T - R, y=my + 2 * T, y2=my + 3 * T, yR=my + 3 * T - R, T=T, R=R, K=K)]
    for name, cx, cy in (("mask-top", 1, 0), ("mask-bottom", 1, 2), ("mask-left", 0, 1), ("mask-right", 2, 1), ("mask-center", 1, 1)):
        out.append('<g id="%s"><rect x="%d" y="%d" width="%d" height="%d" %s/></g>' % (name, cx * T, my + cy * T, T, T, K))
    hy = 8 * T
    tr = 'fill="#000" fill-opacity="0.001"'
    out += ['<rect id="hint-top-margin" x="0" y="%d" width="4" height="%d" %s/>' % (hy, M, tr),
            '<rect id="hint-bottom-margin" x="6" y="%d" width="4" height="%d" %s/>' % (hy, M, tr),
            '<rect id="hint-left-margin" x="12" y="%d" width="%d" height="4" %s/>' % (hy, M, tr),
            '<rect id="hint-right-margin" x="12" y="%d" width="%d" height="4" %s/>' % (hy + 6, M, tr)]
    # ombra: angoli radiali e lati lineari
    sy = hy + max(M, 10) + 12
    # i margini dell'ombra devono essere uguali alla dimensione dei suoi pezzi (S): se fossero
    # minori, KWin la farebbe entrare sotto il vetro, scurendo una cornice dentro il riquadro
    St, Sb, Sl = S, S, S
    out += ['<rect id="shadow-hint-top-margin" x="%d" y="%d" width="4" height="%d" %s/>' % (2 * S + 34, sy, St, tr),
            '<rect id="shadow-hint-bottom-margin" x="%d" y="%d" width="4" height="%d" %s/>' % (2 * S + 34, sy, Sb, tr),
            '<rect id="shadow-hint-left-margin" x="%d" y="%d" width="%d" height="4" %s/>' % (2 * S + 44, sy, Sl, tr),
            '<rect id="shadow-hint-right-margin" x="%d" y="%d" width="%d" height="4" %s/>' % (2 * S + 44, sy, Sl, tr)]
    stops = ('<stop offset="0" stop-color="#000" stop-opacity="%s"/><stop offset=".45" stop-color="#000" stop-opacity="%s"/>'
             '<stop offset="1" stop-color="#000" stop-opacity="0"/>' % (_g(shadow), _g(round(shadow * 0.37, 3))))
    cy0, cy1 = sy + S, sy + S + 1
    defs = ''.join([
        '<radialGradient id="gtl" cx="%d" cy="%d" r="%d" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (S, cy0, S, stops),
        '<radialGradient id="gtr" cx="%d" cy="%d" r="%d" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (S + 1, cy0, S, stops),
        '<radialGradient id="gbl" cx="%d" cy="%d" r="%d" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (S, cy1, S, stops),
        '<radialGradient id="gbr" cx="%d" cy="%d" r="%d" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (S + 1, cy1, S, stops),
        '<linearGradient id="gt" x1="0" y1="%d" x2="0" y2="%d" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (cy0, sy, stops),
        '<linearGradient id="gb" x1="0" y1="%d" x2="0" y2="%d" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (cy1, cy1 + S, stops),
        '<linearGradient id="gl" x1="%d" y1="0" x2="0" y2="0" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (S, stops),
        '<linearGradient id="gr" x1="%d" y1="0" x2="%d" y2="0" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (S + 1, 2 * S + 1, stops)])
    out += ['<rect id="shadow-topleft" x="0" y="%d" width="%d" height="%d" fill="url(#gtl)"/>' % (sy, S, S),
            '<rect id="shadow-top" x="%d" y="%d" width="1" height="%d" fill="url(#gt)"/>' % (S, sy, S),
            '<rect id="shadow-topright" x="%d" y="%d" width="%d" height="%d" fill="url(#gtr)"/>' % (S + 1, sy, S, S),
            '<rect id="shadow-left" x="0" y="%d" width="%d" height="1" fill="url(#gl)"/>' % (cy0, S),
            '<rect id="shadow-center" x="%d" y="%d" width="1" height="1" fill="#000" fill-opacity="0"/>' % (S, cy0),
            '<rect id="shadow-right" x="%d" y="%d" width="%d" height="1" fill="url(#gr)"/>' % (S + 1, cy0, S),
            '<rect id="shadow-bottomleft" x="0" y="%d" width="%d" height="%d" fill="url(#gbl)"/>' % (cy1, S, S),
            '<rect id="shadow-bottom" x="%d" y="%d" width="1" height="%d" fill="url(#gb)"/>' % (S, cy1, S),
            '<rect id="shadow-bottomright" x="%d" y="%d" width="%d" height="%d" fill="url(#gbr)"/>' % (S + 1, cy1, S, S)]
    w = max(3 * T, 2 * S + 60)
    h = cy1 + S
    body = '<g class="ColorScheme-Background" style="color:#1e1e2e">%s</g>' % "".join(out[:-9]) + "".join(out[-9:])
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n<defs>%s%s</defs>\n%s\n</svg>\n'
            % (w, h, w, h, STYLE, defs, body))


def _framegen():
    spec = importlib.util.spec_from_file_location("mg_framegen", FRAMEGEN)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def write_all(v, theme=THEME):
    write_atomic(theme + "/dialogs/background.svg", frame_svg(v["theme.dialogRadius"], v["theme.dialogOpacity"], v["theme.dialogBorder"], v["theme.shadow"]))
    write_atomic(theme + "/widgets/background.svg", frame_svg(v["theme.dialogRadius"], v["theme.widgetOpacity"], v["theme.dialogBorder"], v["theme.shadow"]))
    write_atomic(theme + "/widgets/tooltip.svg", frame_svg(min(v["theme.dialogRadius"], 12), v["theme.tooltipOpacity"], v["theme.dialogBorder"], v["theme.shadow"], S=16))
    if os.path.exists(FRAMEGEN):
        fg = _framegen()
        fg.THEME = theme + "/widgets"
        R = int(v["theme.fieldRadius"])
        fo = v["theme.fieldOpacity"]
        fg.write("lineedit.svg", "\n".join([
            fg.frame("base", R, ("#ffffff", fo), ("#ffffff", min(1, fo + 0.05)), 1, 0, 0),
            fg.frame("hover", R + 1, ("#ffffff", 0), ("#ffffff", 0.25), 1, 60, 0),
            fg.frame("focus", R + 1, ("#ffffff", 0), ("hl", 0.9), 2, 120, 0),
            fg.hints("base", max(R, 6), max(4, R // 2), max(R, 6), max(4, R // 2), 0, 60),
            fg.hints("hover", 1, 1, 1, 1, 0, 80), fg.hints("focus", 1, 1, 1, 1, 0, 100),
            '<rect id="hint-focus-over-base" x="300" y="300" width="2" height="2" fill="none"/>',
            '<rect id="hint-tile-center" x="310" y="300" width="2" height="2" fill="none"/>']))
        R = int(v["theme.selRadius"])
        so = v["theme.selOpacity"]
        fg.write("viewitem.svg", "\n".join([
            fg.frame("normal", R, ("#ffffff", 0), ("#ffffff", 0), 1, 0, 0),
            fg.frame("hover", R, ("#ffffff", 0.07), ("#ffffff", 0.06), 1, 50, 0),
            fg.frame("selected", R, ("hl", so), ("hl", min(1, so + 0.32)), 1, 100, 0),
            fg.frame("selected+hover", R, ("hl", min(1, so + 0.08)), ("hl", min(1, so + 0.42)), 1, 150, 0),
            '<rect id="hint-tile-center" x="300" y="300" width="2" height="2" fill="none"/>']))
        t = int(v["theme.sliderThickness"])
        for orient in ("horizontal", "vertical"):
            fg.write("bar_meter_%s.svg" % orient, "\n".join([
                fg.frame("bar-inactive", t, ("#ffffff", 0.14), ("#ffffff", 0.06), 1, 0, 0),
                fg.frame("bar-active", t, ("hl", 1.0), ("hl", 1.0), 1, 40, 0),
                '<rect id="hint-bar-size" x="300" y="300" width="%d" height="%d" fill="none"/>' % (2 * t, 2 * t)]))
    kwrite(theme + "/plasmarc", ["ContrastEffect"], "saturation", v["theme.contrast"])


def reload(runner=run):
    for f in glob.glob(H + "/.cache/plasma_theme_MochaGlass*") + glob.glob(H + "/.cache/plasma-svgelements*MochaGlass*"):
        try:
            os.remove(f)
        except OSError:
            pass
    runner("plasma-apply-desktoptheme", "breeze-dark", timeout=30)
    r = runner("plasma-apply-desktoptheme", "MochaGlass", timeout=30)
    return r is not None and r.returncode == 0


def apply(values, runner=run):
    if not os.path.isdir(THEME):
        return trad("saltato: tema MochaGlass non trovato")
    write_all(values)
    return "ok" if reload(runner) else trad("errore nel ricaricare il tema")
