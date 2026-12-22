"""Preset di colore con nome (stessa logica di qml/ColorPresets.js, usata dall'interfaccia)."""
NAMES = ["accento", "rosso", "pesca", "giallo", "verde", "salvia", "azzurro", "blu", "lilla", "rosa", "bianco"]
TINTS = {"rosso": "#f38ba8", "pesca": "#fab387", "giallo": "#f9e2af", "verde": "#a6e3a1", "salvia": "#a9c5a0",
         "azzurro": "#89dceb", "blu": "#89b4fa", "lilla": "#cba6f7", "rosa": "#f5c2e7", "bianco": "#cdd6f4"}
DARK_BASE = "#11111b"
DARK_MIX = 0.14


def _rgb(c):
    c = c.lstrip("#")[-6:]
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def luminance(c):
    r, g, b = (x / 255 for x in _rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def preset_color(name, current, dark, accent="#80d7f0"):
    """Colore del preset; dark = versione scura (per gli sfondi). L'alfa di current resta."""
    base = accent if name == "accento" else TINTS[name]
    rgb = _rgb(base)
    if dark:
        k = _rgb(DARK_BASE)
        rgb = [round(k[i] + (rgb[i] - k[i]) * DARK_MIX) for i in range(3)]
    hexrgb = "".join("%02x" % x for x in rgb)
    alpha = current[1:3] if len(current) == 9 else ""
    return "#" + alpha + hexrgb
