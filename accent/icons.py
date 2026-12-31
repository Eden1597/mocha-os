#!/usr/bin/env python3
"""Genera il tema icone MochaAccent: le cartelle del tema base ricolorate con l'accento.
Uso: icons.py "#rrggbb"
Tema base: nome scritto in ~/.local/share/mochaglass-accent/icon-base (default Colloid-Dark).
"""
import colorsys, configparser, os, re, shutil, sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
CFG = os.path.join(HOME, ".local/share/mochaglass-accent/icon-base")
BASE = open(CFG).read().strip() if os.path.exists(CFG) else "Colloid-Dark"
SRC = next(p for p in (os.path.join(HOME, ".local/share/icons", BASE), os.path.join("/usr/share/icons", BASE))
           if os.path.isdir(p))
DST = os.path.join(HOME, ".local/share/icons/MochaAccent")
# blu fissi delle cartelle (WhiteSur, Colloid)
BLUES = ["46a2d7", "008ea2", "60c0f0", "83d4fb", "3daee9"]

def hls(h):
    return colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))

def main(accent):
    ah, al, as_ = hls(accent.lstrip("#"))
    mapping = {}
    for b in BLUES:
        _, l, s = hls(b)
        # stessa luminosita dell'originale, tinta e saturazione dell'accento
        ns = max(0.35, min(0.9, as_ * (s / 0.72)))
        r, g, bb = colorsys.hls_to_rgb(ah, l, ns)
        mapping[b] = "%02x%02x%02x" % (round(r * 255), round(g * 255), round(bb * 255))
    pat = re.compile("#(" + "|".join(BLUES) + ")", re.I)

    idx = configparser.ConfigParser(interpolation=None, strict=False)
    idx.optionxform = str
    idx.read(os.path.join(SRC, "index.theme"))
    dirs = [d for d in idx["Icon Theme"]["Directories"].split(",")
            if d and not d.endswith("symbolic") and d.split("/")[0] in ("places", "mimes", "mimetypes")]

    tmp = DST + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    used = []
    for d in dirs:
        sd = os.path.join(SRC, d)
        if not os.path.isdir(sd) or d not in idx:
            continue
        od = os.path.join(tmp, d)
        os.makedirs(od)
        for f in os.listdir(sd):
            if not f.endswith(".svg"):
                continue
            if not d.startswith("places") and "directory" not in f:
                continue
            p = os.path.realpath(os.path.join(sd, f))
            if not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8", errors="ignore") as fh:
                svg = fh.read()
            # copiamo anche le icone senza blu: altrimenti la ricerca prenderebbe
            # la versione scalabile ricolorata al posto di quella piccola
            with open(os.path.join(od, f), "w", encoding="utf-8") as fh:
                fh.write(pat.sub(lambda m: "#" + mapping[m.group(1).lower()], svg))
        used.append(d)

    # icone extra disegnate da noi (es. Discover senza il logo dell'App Store)
    extra = os.path.join(HOME, ".local/share/mochaglass-accent/extra")
    for root, _, files in os.walk(extra):
        rel = os.path.relpath(root, extra)
        if not files or rel not in idx:
            continue
        os.makedirs(os.path.join(tmp, rel), exist_ok=True)
        for f in files:
            with open(os.path.realpath(os.path.join(root, f)), encoding="utf-8") as fh:
                svg = fh.read()
            with open(os.path.join(tmp, rel, f), "w", encoding="utf-8") as fh:
                fh.write(pat.sub(lambda m: "#" + mapping[m.group(1).lower()], svg))
        if rel not in used:
            used.append(rel)

    # KDE cerca un'icona prima in questo tema, anche per nome accorciato: "network-wireless" senza una
    # copia qui diventerebbe il globo "network" delle cartelle. Per ogni icona del tema base il cui nome
    # comincia con quello di un'icona copiata, si mette qui un collegamento all'originale.
    copied = {f[:-4] for d in used for f in os.listdir(os.path.join(tmp, d)) if f.endswith(".svg")}
    all_dirs = [d for d in idx["Icon Theme"]["Directories"].split(",") if d and d in idx]
    for d in all_dirs:
        sd = os.path.join(SRC, d)
        if not os.path.isdir(sd):
            continue
        for f in os.listdir(sd):
            stem = f[:-4]
            if not f.endswith(".svg") or stem in copied:
                continue
            parts = stem.split("-")
            if not any("-".join(parts[:i]) in copied for i in range(1, len(parts))):
                continue
            od = os.path.join(tmp, d)
            os.makedirs(od, exist_ok=True)
            dst = os.path.join(od, f)
            if not os.path.lexists(dst):
                os.symlink(os.path.realpath(os.path.join(sd, f)), dst)
            if d not in used:
                used.append(d)

    head = dict(idx["Icon Theme"])
    head.update({"Name": "MochaAccent", "Comment": BASE + trad(" con cartelle color accento"),
                 "Inherits": BASE + "," + head.get("Inherits", "hicolor"),
                 "Directories": ",".join(used)})
    head.pop("ScaledDirectories", None)
    out = "[Icon Theme]\n" + "".join("%s=%s\n" % kv for kv in head.items()) + "\n"
    for d in used:
        out += "[%s]\n" % d + "".join("%s=%s\n" % kv for kv in idx[d].items()) + "\n"
    with open(os.path.join(tmp, "index.theme"), "w") as fh:
        fh.write(out)
    shutil.rmtree(DST, ignore_errors=True)
    os.rename(tmp, DST)
    print(BASE, mapping)

def app_icons(accent, forma="", raggio=24):
    """Icone degli strumenti di Mocha OS: simbolo e bordo nel colore d'accento (in hicolor: valgono con ogni tema).
    Senza `forma` la tessera classica; con una forma di forme.py seguono le altre icone. Restituisce nome -> simbolo."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import forme
    from icone_strumenti import GLIFI
    a = "#" + accent.lstrip("#")
    tile = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            '<rect x="3" y="3" width="58" height="58" rx="16" fill="#1e1e2e"/>'
            '<rect x="3" y="3" width="58" height="58" rx="16" fill="%s" fill-opacity="0.18" stroke="%s" stroke-width="2.5"/>%s</svg>')
    simboli = {
        "mochaglass-ai": '<path d="M32 13 C33.6 25 39 30.4 51 32 C39 33.6 33.6 39 32 51 C30.4 39 25 33.6 13 32 C25 30.4 30.4 25 32 13 Z" fill="A"/>',
        "mochaglass-impostazioni": '<path d="M18 46 V19 h6.5 L32 33 L39.5 19 H46 V46 h-6.4 V30.5 L33.6 42 h-3.2 L24.4 30.5 V46 Z" fill="A"/>',
        **GLIFI}
    d = os.path.join(HOME, ".local/share/icons/hicolor/scalable/apps")
    os.makedirs(d, exist_ok=True)
    for name, sym in simboli.items():
        svg = forme.mocha_svg(sym, a, forma, raggio) if forma in forme.FORME else tile % (a, a, sym.replace('"A"', '"%s"' % a))
        p = os.path.join(d, name + ".svg")
        with open(p + ".tmp", "w") as fh:                 # si sostituisce il nome, non il file a cui porta un collegamento
            fh.write(svg)
        os.replace(p + ".tmp", p)
    return simboli


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import shapes
    with shapes.un_solo_giro():
        main(sys.argv[1])
        # icone delle app e degli strumenti nella forma scelta (Mocha Studio › Icone): il tema e' stato appena rifatto da zero
        try:
            avvio = shapes.generate(sys.argv[1])
            if avvio:                                     # accent.sh avvisa KDE appena finiamo: si aspetta che il dock copra le icone
                import time
                time.sleep(max(0, avvio + 0.25 - time.time()))
        except Exception as e:  # le tessere non devono mai bloccare il cambio d'accento
            print("forme delle icone non rifatte:", e, file=sys.stderr)
            app_icons(sys.argv[1])
