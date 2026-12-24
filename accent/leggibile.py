"""leggibile.py #rrggbb -> lo stesso colore, schiarito quanto basta perché scritte e pulsanti si leggano sul vetro scuro."""
import colorsys
import re
import sys

FONDI = ("#11111b", "#1e1e2e")      # scritta scura sul pulsante pieno, scritta colorata sulla finestra
MINIMO = 4.5


def luce(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrasto(a, b):
    a, b = sorted((luce(a), luce(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def leggibile(h):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", h):
        return h
    t, l, s = colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    while min(contrasto(h, f) for f in FONDI) < MINIMO and l < 1:
        l = min(1.0, l + 0.01)
        h = "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(t, l, s))
    return h


if __name__ == "__main__":
    print(leggibile(sys.argv[1] if len(sys.argv) > 1 else ""))
