#!/usr/bin/env python3
"""Mocha OS: disegna il tema del menu di avvio (GRUB) e della schermata di caricamento (Plymouth).

Lavora solo in ~/.local/share/mochaglass-fixes/boot/build: non tocca il sistema.
L'installazione la fa boot-setup.sh (con sudo).
Uso:  python3 make-boot-theme.py [#accento]          (senza argomento usa l'accento attuale)
      python3 make-boot-theme.py #accento --menu    solo i due menu: per quando cambia la lingua
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
ACCENT_FILE = os.path.expanduser("~/.local/share/mochaglass-accent/current")

BASE, CRUST = "#1e1e2e", "#11111b"
TEXT, SUBTEXT, OVERLAY = "#cdd6f4", "#a6adc8", "#6c7086"
MAUVE, BLUE = "#cba6f7", "#89b4fa"
FONT = "/usr/share/fonts/rsms-inter-fonts/Inter-Regular.ttf"
FONT_LIGHT = "/usr/share/fonts/rsms-inter-fonts/Inter-Light.ttf"
FONT_BOLD = "/usr/share/fonts/rsms-inter-fonts/Inter-SemiBold.ttf"
W, H = 2560, 1440
# area del menu sullo schermo (frazioni): la usano sia lo sfondo (pannello di vetro) sia theme.txt
SPIN_FRAMES, SPIN_SIZE = 90, 168   # loop di 3 s a 30 fotogrammi al secondo
END_FRAMES = 102                     # animazione finale: 3,4 s
END_W = 640                          # il finale e' piu' largo: logo + "ocha" + capsula "OS"


def accent():
    if len(sys.argv) > 1:
        return sys.argv[1]
    try:
        with open(ACCENT_FILE) as fh:
            val = fh.read().strip()
        if len(val) == 7 and val.startswith("#"):
            return val
    except OSError:
        pass
    return MAUVE


def magick(*args):
    # GRUB legge bene solo i PNG a 32 bit: con tavolozza o 16 bit per canale i colori si rompono
    args = list(args)
    if str(args[-1]).endswith(".png"):
        args[-1:] = ["-depth", "8", "PNG32:" + str(args[-1])]
    subprocess.run(["magick", *map(str, args)], check=True)


# ------------------------------------------------------------------ GRUB
# Menu di avvio v2: logo Mocha OS (lo stesso della schermata di caricamento), pannello di vetro centrato,
# icone per ogni voce, conto alla rovescia con barra. Le voci Riavvia/Spegni/Firmware le aggiunge menu-avvio.sh.
MENU = dict(left=0.30, top=0.34, width=0.40, height=0.41)   # 7 voci intere: 3 kernel, ripristino, firmware, riavvia, spegni
ICON = 44


def grub_logo():
    """Ultimo fotogramma dell'animazione Plymouth: squircle con la M, «ocha» e la capsula «OS»."""
    f = os.path.join(BUILD, "plymouth", "mochaglass", "animation-%04d.png" % END_FRAMES)
    return f if os.path.exists(f) else None


def grub_background(out, acc):
    mx, my = int(W * MENU["left"]), int(H * MENU["top"])
    mw, mh = int(W * MENU["width"]), int(H * MENU["height"])
    args = ["-size", f"{W}x{H}", f"gradient:{BASE}-{CRUST}",
            "(", "-size", f"{W}x{H}", "xc:none", "-fill", acc,
            "-draw", f"circle {W*0.20:.0f},{H*0.28:.0f} {W*0.20+560:.0f},{H*0.28:.0f}",
            "-fill", MAUVE, "-draw", f"circle {W*0.82:.0f},{H*0.80:.0f} {W*0.82+480:.0f},{H*0.80:.0f}",
            "-fill", BLUE, "-draw", f"circle {W*0.74:.0f},{H*0.10:.0f} {W*0.74+300:.0f},{H*0.10:.0f}",
            "-channel", "A", "-evaluate", "multiply", "0.30", "+channel", "-blur", "0x170", ")",
            "-compose", "over", "-composite",
            # ombra morbida e pannello di vetro dietro le voci
            "(", "-size", f"{W}x{H}", "xc:none", "-fill", "rgba(0,0,0,0.35)",
            "-draw", f"roundrectangle {mx-28},{my-14} {mx+mw+28},{my+mh+46} 40,40", "-blur", "0x30", ")",
            "-compose", "over", "-composite",
            "(", "-size", f"{W}x{H}", "xc:none",
            "-fill", "rgba(255,255,255,0.06)", "-stroke", "rgba(255,255,255,0.14)", "-strokewidth", "2",
            "-draw", f"roundrectangle {mx-28},{my-28} {mx+mw+28},{my+mh+28} 36,36", ")",
            "-compose", "over", "-composite"]
    logo = grub_logo()
    if logo:
        args += ["(", logo, "-resize", "125%", ")", "-gravity", "north", "-geometry", f"+0+{my-340}",
                 "-compose", "over", "-composite"]
    magick(*args, "-depth", "8", "-quality", "92", out)         # niente parole nell'immagine: stanno in theme.txt, che si traduce


def grub_selection(d, acc):
    """Evidenziazione 9-slice della voce scelta: vetro tinto con l'accento e bordo, angoli arrotondati."""
    big = os.path.join(d, "_sel.png")
    r, mid = 18, 4
    s = 2 * r + mid
    k = 4
    magick("-size", f"{s*k}x{s*k}", "xc:none",
           "-fill", "rgba(0,0,0,0)", "-draw", "point 0,0",
           "(", "-size", f"{s*k}x{s*k}", "xc:none", "-fill", acc,
           "-draw", f"roundrectangle 0,0 {s*k-1},{s*k-1} {r*k},{r*k}", "-channel", "A", "-evaluate", "multiply", "0.26", "+channel", ")",
           "-compose", "over", "-composite",
           "(", "-size", f"{s*k}x{s*k}", "xc:none", "-fill", "none", "-stroke", acc, "-strokewidth", str(2 * k),
           "-draw", f"roundrectangle {k},{k} {s*k-1-k},{s*k-1-k} {r*k-k},{r*k-k}", "-channel", "A", "-evaluate", "multiply", "0.75", "+channel", ")",
           "-compose", "over", "-composite", "-resize", f"{s}x{s}", big)
    parts = {"nw": (0, 0, r, r), "n": (r, 0, mid, r), "ne": (r + mid, 0, r, r),
             "w": (0, r, r, mid), "c": (r, r, mid, mid), "e": (r + mid, r, r, mid),
             "sw": (0, r + mid, r, r), "s": (r, r + mid, mid, r), "se": (r + mid, r + mid, r, r)}
    for name, (x, y, w, h) in parts.items():
        magick(big, "-crop", f"{w}x{h}+{x}+{y}", "+repage", os.path.join(d, f"select_{name}.png"))
        # le voci non scelte hanno la stessa cornice, ma invisibile: senza, GRUB sposta in basso solo quella scelta
        magick("-size", f"{w}x{h}", "xc:none", os.path.join(d, f"voce_{name}.png"))
    os.remove(big)


def grub_icons(d, acc):
    """Icone delle voci (classi GRUB): Mocha OS, ripristino, firmware, riavvia, spegni, Windows."""
    os.makedirs(os.path.join(d, "icons"), exist_ok=True)
    st = f'fill="none" stroke="{TEXT}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
    mocha = (f'<rect x="6" y="6" width="84" height="84" rx="26" fill="{acc}" fill-opacity="0.18" stroke="{acc}" stroke-width="6"/>'
             f'<path d="M30 68 V30 L48 52 L66 30 V68" fill="none" stroke="{TEXT}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    shapes = {
        "mocha": mocha,
        "recovery": f'<circle cx="48" cy="48" r="34" {st}/><circle cx="48" cy="48" r="14" {st}/>'
                    f'<path d="M24 24 L38 38 M72 24 L58 38 M24 72 L38 58 M72 72 L58 58" {st}/>',
        "efi": f'<rect x="24" y="24" width="48" height="48" rx="8" {st}/><rect x="38" y="38" width="20" height="20" rx="3" {st}/>'
               f'<path d="M36 14 V24 M48 14 V24 M60 14 V24 M36 72 V82 M48 72 V82 M60 72 V82 M14 36 H24 M14 48 H24 M14 60 H24 M72 36 H82 M72 48 H82 M72 60 H82" {st}/>',
        "restart": f'<path d="M74 48 A26 26 0 1 1 64 27" {st}/><path d="M66 14 L66 30 L50 30" {st}/>',
        "shutdown": f'<path d="M62 26 A28 28 0 1 1 34 26" {st}/><path d="M48 14 V46" {st}/>',
        "verifica": f'<circle cx="42" cy="42" r="26" {st}/><path d="M62 62 L80 80 M31 43 L39 51 L53 35" {st}/>',      # menu della chiavetta
        "lingua": f'<circle cx="48" cy="48" r="32" {st}/><ellipse cx="48" cy="48" rx="13" ry="32" {st}/><path d="M16 48 H80" {st}/>',      # menu della chiavetta
        "windows": f'<rect x="18" y="18" width="27" height="27" rx="4" {st}/><rect x="51" y="18" width="27" height="27" rx="4" {st}/>'
                   f'<rect x="18" y="51" width="27" height="27" rx="4" {st}/><rect x="51" y="51" width="27" height="27" rx="4" {st}/>',
    }
    alias = {"mocha": ["kernel", "fedora", "gnu-linux", "gnu", "os", "linux", "mochaos"],
             "recovery": ["recovery", "rescue"], "efi": ["efi", "uefi"], "restart": ["restart", "reboot"],
             "shutdown": ["shutdown", "halt"], "windows": ["windows", "windows10", "windows11"],
             "verifica": ["verifica"], "lingua": ["lingua"]}
    for key, body in shapes.items():
        svg = os.path.join(d, "_i.svg")
        with open(svg, "w") as fh:
            fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="384" height="384" viewBox="0 0 96 96">{body}</svg>')
        for name in alias[key]:
            magick("-background", "none", svg, "-resize", f"{ICON}x{ICON}", os.path.join(d, "icons", name + ".png"))
        os.remove(svg)


def grub_fonts(d):
    for path, size, name, fam in ((FONT, 30, "inter-30", "Inter"), (FONT_BOLD, 30, "inter-bold-30", "Inter SemiBold"),
                                  (FONT, 20, "inter-20", "Inter"), (FONT, 24, "inter-24", "Inter")):
        subprocess.run(["grub2-mkfont", "-n", fam, "-s", str(size), "-o", os.path.join(d, name + ".pf2"), path],
                       check=True, stdout=subprocess.DEVNULL)


def grub_theme_txt(acc):
    pct = lambda v: "%d%%" % round(v * 100)
    bar_top = MENU["top"] + MENU["height"] + 0.055
    return f"""# Mocha OS — menu di avvio (generato da make-boot-theme.py)
title-text: ""
desktop-image: "sfondo.png"
desktop-image-scale-method: "stretch"
desktop-color: "{BASE}"
terminal-font: "Inter Regular 20"
terminal-box: "terminal_box_*.png"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"

+ boot_menu {{
    left = {pct(MENU['left'])}
    top = {pct(MENU['top'])}
    width = {pct(MENU['width'])}
    height = {pct(MENU['height'])}
    item_font = "Inter Regular 30"
    selected_item_font = "Inter SemiBold Regular 30"
    item_color = "{SUBTEXT}"
    selected_item_color = "{TEXT}"
    item_height = 44
    item_padding = 18
    item_spacing = 34
    icon_width = {ICON}
    icon_height = {ICON}
    item_icon_space = 22
    item_pixmap_style = "voce_*.png"
    selected_item_pixmap_style = "select_*.png"
    scrollbar = true
    scrollbar_width = 8
    scrollbar_slice = "center"
    scrollbar_frame = "scorri_fondo_*.png"
    scrollbar_thumb = "scorri_*.png"
}}

+ progress_bar {{
    id = "__timeout__"
    left = 44%
    top = {pct(bar_top)}
    width = 12%
    height = 6
    show_text = false
    bg_color = "#313244"
    fg_color = "{acc}"
    border_color = "#313244"
}}

+ label {{
    id = "__timeout__"
    left = 0
    top = {pct(bar_top + 0.034)}
    width = 100%
    align = "center"
    font = "Inter Regular 24"
    color = "{SUBTEXT}"
    text = "Si avvia da solo tra %d s"
}}

+ label {{
    left = 0
    top = 27%
    width = 100%
    align = "center"
    font = "Inter Regular 24"
    color = "{SUBTEXT}"
    text = "Scegli cosa avviare"
}}

+ label {{
    left = 0
    top = 93%
    width = 100%
    align = "center"
    font = "Inter Regular 20"
    color = "{OVERLAY}"
    text = "↑ ↓  scegli    ·    Invio  avvia    ·    E  modifica    ·    C  console"
}}
"""


def grub_scrollbar(d, acc):
    """Barra di scorrimento: compare da sola solo se le voci non ci stanno tutte."""
    for nome, col in (("scorri_fondo", "rgba(255,255,255,0.10)"), ("scorri", acc)):
        for parte in ("n", "c", "s"):
            magick("-size", "8x4", "xc:none", "-fill", col, "-draw", "rectangle 0,0 7,3",
                   os.path.join(d, f"{nome}_{parte}.png"))


def grub_terminal_box(d):
    """Console (tasto e/c): nera e a tutto schermo. GRUB la disegna anche mentre carica Linux: più piccola, sembrava un riquadro nero sul menu."""
    for name, (w, h) in {"nw": (8, 8), "n": (4, 8), "ne": (8, 8), "w": (8, 4), "c": (4, 4),
                         "e": (8, 4), "sw": (8, 8), "s": (4, 8), "se": (8, 8)}.items():
        magick("-size", f"{w}x{h}", "xc:black", "PNG24:" + os.path.join(d, f"terminal_box_{name}.png"))


# ------------------------------------------------------------------ rEFInd (menu a icone, si usa anche col mouse)
# rEFInd scrive solo in inglese: le sue scritte sono spente e le nostre stanno dentro le immagini, nella lingua dell'accesso.
CODICI = ("it", "en", "es", "de", "fr", "pt")
PAROLE = {
    "scegli": ("Scegli cosa avviare", "Choose what to start", "Elige qué iniciar",
               "Wähle, was gestartet wird", "Choisissez quoi démarrer", "Escolha o que iniciar"),
    "attesa": ("Se non tocchi nulla, tra pochi secondi parte Mocha OS", "If you don't touch anything, Mocha OS starts in a few seconds",
               "Si no tocas nada, Mocha OS se inicia en unos segundos", "Wenn du nichts tust, startet Mocha OS in wenigen Sekunden",
               "Si vous ne touchez à rien, Mocha OS démarre dans quelques secondes", "Se você não tocar em nada, o Mocha OS inicia em alguns segundos"),
    "tasti": ("Clic, oppure ← →  scegli    ·    ↓  altre azioni    ·    Invio  avvia", "Click, or ← →  choose    ·    ↓  more actions    ·    Enter  start",
              "Clic, o ← →  elegir    ·    ↓  más acciones    ·    Intro  iniciar", "Klick oder ← →  wählen    ·    ↓  weitere Aktionen    ·    Enter  starten",
              "Clic, ou ← →  choisir    ·    ↓  autres actions    ·    Entrée  démarrer", "Clique, ou ← →  escolher    ·    ↓  mais ações    ·    Enter  iniciar"),
    "versioni": ("Altre versioni", "Other versions", "Otras versiones", "Andere Versionen", "Autres versions", "Outras versões"),
    "riavvia": ("Riavvia", "Restart", "Reiniciar", "Neu starten", "Redémarrer", "Reiniciar"),
    "spegni": ("Spegni", "Shut down", "Apagar", "Herunterfahren", "Éteindre", "Desligar"),
}


def parola(nome):
    """La lingua è quella della schermata di accesso (la scrive mochaos-login-sync), altrimenti quella del sistema."""
    voci = {}
    for f in ("/etc/locale.conf", "/usr/share/mochaos/greeter-qml/lingua.env"):
        try:
            with open(f, encoding="utf-8") as fh:
                voci.update(r.strip().split("=", 1) for r in fh if "=" in r and not r.startswith("#"))
        except OSError:
            pass
    codice = (voci.get("LANGUAGE") or voci.get("LANG") or "it").strip("\"'")[:2]
    return PAROLE[nome][CODICI.index(codice if codice in CODICI else "en")]


GRANDE, PICCOLA = 288, 192


def _icona(out, lato, disegno, nome, corpo, testo):
    """Icona quadrata con il disegno in alto e il nome sotto."""
    svg = out + ".svg"
    with open(svg, "w") as fh:
        fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="768" height="768" viewBox="0 0 96 96">{disegno}</svg>')
    alto = round(lato * 0.17)
    magick("-size", f"{lato}x{lato}", "xc:none",
           "(", "-background", "none", svg, "-resize", f"{corpo}x{corpo}", ")", "-gravity", "north", "-geometry", f"+0+{alto}", "-composite",
           "-font", FONT_BOLD if lato == GRANDE else FONT, "-pointsize", testo, "-fill", TEXT, "-gravity", "south",
           "-annotate", f"+0+{round(lato * 0.11)}", nome, out)
    os.remove(svg)


def _cornice(out, lato, r, acc):
    """Riquadro della scelta: vetro tinto con l'accento, come nel menu di GRUB."""
    k = 3
    n = lato * k
    magick("-size", f"{n}x{n}", "xc:none",
           "(", "-size", f"{n}x{n}", "xc:none", "-fill", acc, "-draw", f"roundrectangle {2*k},{2*k} {n-2*k},{n-2*k} {r*k},{r*k}",
           "-channel", "A", "-evaluate", "multiply", "0.26", "+channel", ")", "-compose", "over", "-composite",
           "(", "-size", f"{n}x{n}", "xc:none", "-fill", "none", "-stroke", acc, "-strokewidth", str(2 * k),
           "-draw", f"roundrectangle {2*k},{2*k} {n-2*k},{n-2*k} {r*k},{r*k}", "-channel", "A", "-evaluate", "multiply", "0.75", "+channel", ")",
           "-compose", "over", "-composite", "-resize", f"{lato}x{lato}", out)


def refind_background(out, acc):
    args = ["-size", f"{W}x{H}", f"gradient:{BASE}-{CRUST}",
            "(", "-size", f"{W}x{H}", "xc:none", "-fill", acc,
            "-draw", f"circle {W*0.20:.0f},{H*0.28:.0f} {W*0.20+560:.0f},{H*0.28:.0f}",
            "-fill", MAUVE, "-draw", f"circle {W*0.82:.0f},{H*0.80:.0f} {W*0.82+480:.0f},{H*0.80:.0f}",
            "-fill", BLUE, "-draw", f"circle {W*0.74:.0f},{H*0.10:.0f} {W*0.74+300:.0f},{H*0.10:.0f}",
            "-channel", "A", "-evaluate", "multiply", "0.30", "+channel", "-blur", "0x170", ")",
            "-compose", "over", "-composite"]
    logo = grub_logo()
    if logo:
        args += ["(", logo, "-resize", "125%", ")", "-gravity", "north", "-geometry", "+0+150", "-compose", "over", "-composite"]
    args += ["-font", FONT, "-pointsize", "30", "-fill", SUBTEXT, "-gravity", "north", "-annotate", "+0+398", parola("scegli"),
             "-pointsize", "24", "-gravity", "south", "-annotate", "+0+120", parola("attesa"),
             "-fill", OVERLAY, "-annotate", "+0+64", parola("tasti")]
    magick(*args, "-depth", "8", out)


def build_refind(acc):
    d = os.path.join(BUILD, "refind")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, "icone"))
    refind_background(os.path.join(d, "sfondo.png"), acc)
    _cornice(os.path.join(d, "scelta-grande.png"), GRANDE * 9 // 8, 40, acc)
    _cornice(os.path.join(d, "scelta-piccola.png"), PICCOLA * 4 // 3, 32, acc)
    st = f'fill="none" stroke="{TEXT}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
    grandi = {
        "mocha": ("Mocha OS", f'<rect x="6" y="6" width="84" height="84" rx="26" fill="{acc}" fill-opacity="0.18" stroke="{acc}" stroke-width="5"/>'
                  f'<path d="M30 68 V30 L48 52 L66 30 V68" fill="none" stroke="{TEXT}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'),
        "versioni": (parola("versioni"), f'<path d="M48 14 L84 32 L48 50 L12 32 Z" {st}/><path d="M12 48 L48 66 L84 48" {st}/><path d="M12 64 L48 82 L84 64" {st}/>'),
        "windows": ("Windows", f'<rect x="14" y="14" width="31" height="31" rx="4" {st}/><rect x="51" y="14" width="31" height="31" rx="4" {st}/>'
                    f'<rect x="14" y="51" width="31" height="31" rx="4" {st}/><rect x="51" y="51" width="31" height="31" rx="4" {st}/>'),
    }
    piccole = {   # nomi fissi: li cerca rEFInd
        "func_firmware": ("Firmware", f'<rect x="24" y="24" width="48" height="48" rx="8" {st}/><rect x="38" y="38" width="20" height="20" rx="3" {st}/>'
                          f'<path d="M36 12 V24 M48 12 V24 M60 12 V24 M36 72 V84 M48 72 V84 M60 72 V84 M12 36 H24 M12 48 H24 M12 60 H24 M72 36 H84 M72 48 H84 M72 60 H84" {st}/>'),
        "func_reset": (parola("riavvia"), f'<path d="M74 48 A26 26 0 1 1 64 27" {st}/><path d="M66 14 L66 30 L50 30" {st}/>'),
        "func_shutdown": (parola("spegni"), f'<path d="M62 26 A28 28 0 1 1 34 26" {st}/><path d="M48 14 V46" {st}/>'),
    }
    for f, (nome, dis) in grandi.items():
        _icona(os.path.join(d, "icone", f + ".png"), GRANDE, dis, nome, 136, 30)
    for f, (nome, dis) in piccole.items():
        _icona(os.path.join(d, "icone", f + ".png"), PICCOLA, dis, nome, 72, 24)
    # puntatore del mouse: nome fisso, lo cerca rEFInd
    svg = os.path.join(d, "p.svg")
    with open(svg, "w") as fh:
        fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="384" height="384" viewBox="0 0 48 48"><path d="M4 3 L4 37 L13 29 L19 43 L26 40 L20 27 L32 26 Z" fill="{TEXT}" stroke="{CRUST}" stroke-width="3" stroke-linejoin="round"/></svg>')
    magick("-background", "none", svg, "-resize", "48x48", os.path.join(d, "icone", "mouse.png"))
    os.remove(svg)
    return d


def build_grub(acc):
    d = os.path.join(BUILD, "grub", "mochaglass")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    grub_background(os.path.join(d, "sfondo.png"), acc)
    grub_selection(d, acc)
    grub_icons(d, acc)
    grub_scrollbar(d, acc)
    grub_terminal_box(d)
    grub_fonts(d)
    with open(os.path.join(d, "theme.txt"), "w") as fh:
        fh.write(grub_theme_txt(acc))
    return d


# ------------------------------------------------------------------ Plymouth
# "Goccia": l'anello passa da cerchio a squircle e ritorno mentre un arco lo percorre.
# Alla fine dell'avvio l'arco chiude la forma, che si ferma squircle, e dentro si disegna la M.
def _rgb(col):
    col = col.lstrip("#")
    return tuple(int(col[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _shape_point(n, a, R, c):
    import math
    co, si = math.cos(a), math.sin(a)
    return (c + R * math.copysign(abs(co) ** (2 / n), co), c + R * math.copysign(abs(si) ** (2 / n), si))


def _shape_path(ctx, n, a0, a1, R, c, steps=160):
    k = max(2, int(steps * abs(a1 - a0) / 6.2832))
    for j in range(k + 1):
        x, y = _shape_point(n, a0 + (a1 - a0) * j / k, R, c)
        ctx.line_to(x, y) if j else ctx.move_to(x, y)


def _m_path(ctx, c, h, frac):
    """La M di Mocha OS: un tratto unico con angoli arrotondati, disegnato fino alla frazione frac."""
    import math
    w = h * 0.92
    pts = [(-w / 2, h / 2), (-w / 2, -h / 2), (0, h * 0.16), (w / 2, -h / 2), (w / 2, h / 2)]
    pts = [(c + x, c + y) for x, y in pts]
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(4)]
    left = sum(segs) * frac
    ctx.move_to(*pts[0])
    for i, L in enumerate(segs):
        if left <= 0:
            break
        t = min(1.0, left / L)
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ctx.line_to(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        left -= L


def _frame(path, acc, n, head, length, m_frac=0.0, m_alpha=0.0, track=0.10):
    import cairo
    S = SPIN_SIZE
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    ctx = cairo.Context(surf)
    c, R, sw = S / 2, S / 2 - 12, 7.5
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(sw)
    ctx.set_source_rgba(1, 1, 1, track)
    _shape_path(ctx, n, 0, 6.2832, R, c)
    ctx.close_path()
    ctx.stroke()
    ctx.set_source_rgb(*_rgb(acc))
    if length >= 6.28:
        _shape_path(ctx, n, 0, 6.2832, R, c)
        ctx.close_path()
    else:
        _shape_path(ctx, n, head - length, head, R, c)
    ctx.stroke()
    if m_frac > 0:
        r, g, b = _rgb(TEXT)
        ctx.set_source_rgba(r, g, b, m_alpha)
        ctx.set_line_width(sw * 1.7)
        _m_path(ctx, c, R * 0.86, m_frac)
        ctx.stroke()
    surf.write_to_png(path)


def spinner_frames(d, acc):
    import math
    for i in range(SPIN_FRAMES):
        t = i / SPIN_FRAMES                      # un giro dell'arco e un respiro della forma per loop
        n = 2 + 2.2 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
        head = 2 * math.pi * t - math.pi / 2 + 1.8
        _frame(os.path.join(d, "throbber-%04d.png" % (i + 1)), acc, n, head, 1.8)


def _back(x, k=1.9):
    """Ritorno elastico (rimbalzo) alla fine: supera 1 e ci torna."""
    x = max(0.0, min(1.0, x)) - 1
    return 1 + (k + 1) * x ** 3 + k * x ** 2


def _end_frame(path, acc, t):
    """Finale "Penna": la Goccia si chiude in squircle, dentro sale la M, il logo scivola a sinistra,
    un puntino d'accento scrive "ocha" e poi salta a destra, gonfiandosi nella capsula "OS"."""
    import cairo, math
    S, W = SPIN_SIZE, END_W
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, S)
    ctx = cairo.Context(surf)
    ctx.select_font_face("Comfortaa", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)          # niente aloni colorati (antialias da LCD)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    ctx.set_font_options(fo)
    R, sw, cy = S / 2 - 12, 7.5, S / 2
    seg = lambda a, b: _ease((t - a) / (b - a))
    # misure della composizione finale (centrata): logo, "ocha", capsula "OS"
    ctx.set_font_size(64)
    ocha = ctx.text_extents("ocha")
    ctx.set_font_size(30)
    os_ext = ctx.text_extents("OS")
    cap_w, cap_h = os_ext.x_advance + 44, 54
    gap1, gap2 = 22, 16
    total = 2 * R + sw + gap1 + ocha.x_advance + gap2 + cap_w
    logo_final = W / 2 - total / 2 + R + sw / 2
    cx = W / 2 + (logo_final - W / 2) * seg(1.10, 1.55)
    # 1. la forma si chiude e si ferma squircle
    c = seg(0.0, 0.6)
    n = 2 + 2.2 * c
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(sw)
    if c < 1:
        ctx.set_source_rgba(1, 1, 1, 0.10 * (1 - c))
        ctx.save(); ctx.translate(cx - S / 2, 0); _shape_path(ctx, n, 0, 6.2832, R, S / 2); ctx.close_path(); ctx.restore()
        ctx.stroke()
    ctx.set_source_rgb(*_rgb(acc))
    length = 1.8 + (2 * math.pi - 1.8) * c
    head = -math.pi / 2 + 1.8 + 1.2 * c
    ctx.save(); ctx.translate(cx - S / 2, 0)
    if c >= 0.999:
        _shape_path(ctx, n, 0, 6.2832, R, S / 2); ctx.close_path()
    else:
        _shape_path(ctx, n, head - length, head, R, S / 2)
    ctx.restore()
    ctx.stroke()
    # 2. la M piena sale dal basso dentro il logo
    m = seg(0.40, 1.10)
    if m > 0:
        ctx.save()
        ctx.rectangle(cx - R, cy + R * 0.62 - R * 1.6 * m, 2 * R, R * 2)
        ctx.clip()
        ctx.set_font_size(92 * (0.9 + 0.1 * m))
        e = ctx.text_extents("M")
        ctx.move_to(cx - e.x_bearing - e.width / 2, cy - e.y_bearing - e.height / 2)
        ctx.set_source_rgba(*_rgb(TEXT), min(1.0, m * 1.6))
        ctx.show_text("M")
        ctx.restore()
    # 3. il puntino scrive "ocha"
    tx = logo_final + R + sw / 2 + gap1
    base = cy + 24
    w = seg(1.45, 2.45)
    dot_r = 5.5
    if w > 0:
        ctx.save()
        ctx.rectangle(tx - 6, 0, ocha.x_advance * w + 6, S)
        ctx.clip()
        ctx.set_font_size(64)
        ctx.move_to(tx, base)
        ctx.set_source_rgb(*_rgb(TEXT))
        ctx.show_text("ocha")
        ctx.restore()
    # 4. salto del puntino verso destra e capsula "OS" che si gonfia con un rimbalzo
    capx = tx + ocha.x_advance + gap2 + cap_w / 2
    hop = seg(2.45, 2.85)
    grow = (t - 2.80) / 0.55
    if 1.45 <= t and grow <= 0:
        if hop <= 0:
            px, py = tx + ocha.x_advance * w, base + 14
        else:
            x0, y0 = tx + ocha.x_advance, base + 14
            px = x0 + (capx - x0) * hop
            py = y0 + (cy - y0) * hop - 46 * math.sin(math.pi * hop)
        ctx.arc(px, py, dot_r, 0, 2 * math.pi)
        ctx.set_source_rgb(*_rgb(acc))
        ctx.fill()
    if grow > 0:
        g = _back(grow)
        cw = 2 * dot_r + (cap_w - 2 * dot_r) * g
        ch = 2 * dot_r + (cap_h - 2 * dot_r) * min(1.08, g)
        r = min(ch / 2, cw / 2)
        x0, y0 = capx - cw / 2, cy - ch / 2
        ctx.new_sub_path()
        ctx.arc(x0 + cw - r, y0 + r, r, -math.pi / 2, 0)
        ctx.arc(x0 + cw - r, y0 + ch - r, r, 0, math.pi / 2)
        ctx.arc(x0 + r, y0 + ch - r, r, math.pi / 2, math.pi)
        ctx.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi)
        ctx.close_path()
        ctx.set_source_rgb(*_rgb(acc))
        ctx.fill()
        a = _ease((t - 3.05) / 0.30)
        if a > 0:
            ctx.set_font_size(30)
            ctx.move_to(capx - os_ext.x_bearing - os_ext.width / 2, cy - os_ext.y_bearing - os_ext.height / 2)
            ctx.set_source_rgba(*_rgb(BASE), a)
            ctx.show_text("OS")
    surf.write_to_png(path)


def end_frames(d, acc):
    for i in range(END_FRAMES):
        _end_frame(os.path.join(d, "animation-%04d.png" % (i + 1)), acc, i / 30)


def plymouth_extras(d, acc):
    # campo password (dischi cifrati) e pallini: vetro con bordo
    magick("-size", "1440x176", "xc:none", "-fill", "rgba(255,255,255,0.07)",
           "-stroke", "rgba(255,255,255,0.22)", "-strokewidth", "4",
           "-draw", "roundrectangle 2,2 1437,173 60,60", "-resize", "360x44", os.path.join(d, "entry.png"))
    magick("-size", "64x64", "xc:none", "-fill", acc, "-draw", "circle 32,32 32,10",
           "-resize", "16x16", os.path.join(d, "bullet.png"))
    # lucchetto disegnato con forme semplici
    magick("-size", "160x200", "xc:none", "-fill", "none", "-stroke", TEXT, "-strokewidth", "14",
           "-draw", "arc 38,10 122,110 180,360", "-draw", "line 38,60 38,92", "-draw", "line 122,60 122,92",
           "-stroke", "none", "-fill", TEXT, "-draw", "roundrectangle 16,88 144,190 18,18",
           "-fill", BASE, "-draw", "circle 80,132 80,120", "-draw", "rectangle 75,132 85,160",
           "-resize", "32x40", os.path.join(d, "lock.png"))
    # barra degli aggiornamenti: fondo e parte piena
    for name, fill in (("barra-fondo", "rgba(255,255,255,0.10)"), ("barra", acc)):
        magick("-size", "1440x32", "xc:none", "-fill", fill, "-draw", "roundrectangle 0,0 1439,31 16,16",
               "-resize", "360x8", os.path.join(d, name + ".png"))


def plymouth_script():
    """Lo script del tema (mochaglass.script) con i colori della tavolozza al posto dei segnaposto."""
    with open(os.path.join(HERE, "mochaglass.script"), encoding="utf-8") as fh:
        src = fh.read()
    for name, col in (("BASE", BASE), ("CRUST", CRUST), ("SUBTEXT", SUBTEXT), ("TEXT", TEXT)):
        src = src.replace("@%s@" % name, ", ".join("%.4f" % v for v in _rgb(col)))
    return src


def plymouth_conf():
    return """[Plymouth Theme]
Name=Mocha OS
Description=Schermata di caricamento Mocha OS: vetro Catppuccin con il colore d'accento degli sfondi.
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/mochaglass
ScriptFile=/usr/share/plymouth/themes/mochaglass/mochaglass.script
"""


def build_plymouth(acc):
    d = os.path.join(BUILD, "plymouth", "mochaglass")
    os.makedirs(d, exist_ok=True)
    spinner_frames(d, acc)
    end_frames(d, acc)
    plymouth_extras(d, acc)
    with open(os.path.join(d, "mochaglass.plymouth"), "w") as fh:
        fh.write(plymouth_conf())
    with open(os.path.join(d, "mochaglass.script"), "w", encoding="utf-8") as fh:
        fh.write(plymouth_script())
    return d


def preview(acc):
    """Anteprima della schermata di caricamento (per controllarla senza riavviare)."""
    d = os.path.join(BUILD, "plymouth", "mochaglass")
    out = os.path.join(BUILD, "preview-plymouth.png")
    magick("-size", "1280x720", f"gradient:{BASE}-{CRUST}",
           os.path.join(d, "animation-%04d.png" % END_FRAMES), "-gravity", "center", "-composite", out)
    return out


def solo_menu(acc):
    """Sfondo di GRUB e immagini di rEFInd; dell'animazione serve soltanto l'ultimo fotogramma, che è il logo."""
    logo = os.path.join(BUILD, "plymouth", "mochaglass", "animation-%04d.png" % END_FRAMES)
    os.makedirs(os.path.dirname(logo), exist_ok=True)
    _end_frame(logo, acc, (END_FRAMES - 1) / 30)
    d = os.path.join(BUILD, "grub", "mochaglass")
    os.makedirs(d, exist_ok=True)
    grub_background(os.path.join(d, "sfondo.png"), acc)
    build_refind(acc)


def main():
    acc = accent()
    if "--menu" in sys.argv[2:]:
        return solo_menu(acc)
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    print("accento:", acc)
    print("Plymouth:", build_plymouth(acc))   # prima Plymouth: il menu usa il suo logo
    print("GRUB:", build_grub(acc))
    print("rEFInd:", build_refind(acc))
    print("anteprima:", preview(acc))
    with open(os.path.join(BUILD, "accent"), "w") as fh:
        fh.write(acc + "\n")


if __name__ == "__main__":
    main()
