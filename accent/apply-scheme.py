#!/usr/bin/env python3
"""Applica l'accento a Catppuccin Mocha OS in modo che TUTTO Plasma lo veda subito.
Uso: apply-scheme.py "#rrggbb"

Plasma (pannello, calendario, menu) ricarica i colori solo se cambia il NOME dello schema, quindi
si alterna fra due copie: CatppuccinMochaGlassAlt e ...Alt2. La copia di destinazione contiene GIA'
i colori con l'accento (presi da kdeglobals dopo averlo applicato): nessun istante coi colori di
base (lavanda), che le app come Dolphin catturavano per le cartelle. Lo schema originale, quello
che modifica Mocha Studio, non viene mai riscritto. Con altri schemi applica solo l'accento."""
import os, re, subprocess, sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
BASE = "CatppuccinMochaGlass"
COPIES = (BASE + "Alt", BASE + "Alt2")
SUFFIX = " (accento)"


def run(*cmd):
    try:
        return subprocess.run(list(cmd), capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def parse(text):
    """{sezione: {chiave: valore}} (solo lettura)."""
    out, sec = {}, None
    for line in text.split("\n"):
        m = re.match(r"^\[(.+)\]\s*$", line)
        if m:
            sec = m.group(1); out.setdefault(sec, {})
        elif sec is not None and "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[sec][k.strip()] = v.strip()
    return out


def rewrite(text, values=None, name=None):
    """Testo dello schema con i colori di `values` (solo chiavi gia' presenti) e il nome cambiato."""
    out, sec = [], None
    for line in text.split("\n"):
        m = re.match(r"^\[(.+)\]\s*$", line)
        if m:
            sec = m.group(1)
        elif sec is not None and "=" in line:
            k = line.split("=", 1)[0].strip()
            if name is not None and sec == "General" and k == "Name":
                line = "Name=" + name
            elif values and (sec.startswith("Colors:") or sec == "WM") and k in values.get(sec, {}):
                line = "%s=%s" % (k, values[sec][k])
        out.append(line)
    return "\n".join(out)


def write(path, text):
    with open(path + ".tmp", "w") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)


def apply(acc, scheme_dir=None, kdeglobals=None, runner=run):
    scheme_dir = scheme_dir or os.path.join(HOME, ".local/share/color-schemes")
    kdeglobals = kdeglobals or os.path.join(HOME, ".config/kdeglobals")
    base_file = os.path.join(scheme_dir, BASE + ".colors")
    cur = (runner("kreadconfig6", "--group", "General", "--key", "ColorScheme") or "").strip()
    if cur not in (BASE,) + COPIES or not os.path.exists(base_file):
        runner("plasma-apply-colorscheme", "--accent-color", acc)
        return cur
    base = open(base_file).read()
    name = parse(base).get("General", {}).get("Name", trad("Catppuccin Mocha OS")) + SUFFIX
    # 1. accento sullo schema attivo, partendo dai colori di base attuali
    if cur in COPIES:
        write(os.path.join(scheme_dir, cur + ".colors"), rewrite(base, name=name))
    runner("plasma-apply-colorscheme", "--accent-color", acc)
    # 2. l'altra copia con i colori gia' accentati, poi il cambio di nome
    nxt = COPIES[1] if cur == COPIES[0] else COPIES[0]
    values = parse(open(kdeglobals).read())
    write(os.path.join(scheme_dir, nxt + ".colors"), rewrite(base, values=values, name=name))
    runner("plasma-apply-colorscheme", nxt)
    return nxt


if __name__ == "__main__":
    a = sys.argv[1]
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", a):
        sys.exit(trad("colore non valido: ") + a)
    print(apply(a))
