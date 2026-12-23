#!/usr/bin/env python3
"""Mocha OS — i temi pronti (temi.json): sfondo, colore d'accento, forma delle icone e suoni, tutti insieme.

  temi.py elenco            i temi, uno per riga
  temi.py applica ID        applica un tema; la prima volta si ricorda com'era il desktop
  temi.py togli             torna a com'era prima dei temi
  temi.py aggiorna          porta lo sfondo al momento giusto, giorno o notte (lo chiama daycycle.py)
  temi.py stato             stato in JSON

Di notte lo sfondo e' la stessa immagine con altri colori (colorazioni.py). Se scegli uno sfondo a mano,
il tema non lo tocca piu': restano icone e suoni. Il modello dell'orologio non cambia mai.
"""
import contextlib
import fcntl
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import colorazioni  # noqa: E402

STATO = os.path.join(HOME, ".local/state/mochaglass-tema.json")
IMMAGINI = os.path.join(HOME, ".local/share/mochaglass-accent/span/tema")      # «span» resta fuori dall'archivio
PRIMA = os.path.join(HOME, ".local/share/mochaglass-accent/span/prima")
STUDIO = os.path.join(HOME, ".local/share/mochaglass-studio")
SUONI = os.path.join(HOME, ".local/share/mochaglass-tools/suoni.py")
MOMENTI = ("giorno", "notte")
VALORI = ("accent.mode", "icone.adatta", "icone.forma", "icone.raggio", "top.bgAlpha")      # quelli di Studio toccati dai temi


def temi():
    with open(os.path.join(HERE, "temi.json")) as fh:
        return json.load(fh)["temi"]


def leggi(path=None):
    try:
        with open(path or STATO) as fh:
            d = json.load(fh)
        return d if d.get("tema") else {}
    except (OSError, ValueError, AttributeError):
        return {}


def scrivi(st):
    os.makedirs(os.path.dirname(STATO), exist_ok=True)
    with open(STATO + ".tmp", "w") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    os.replace(STATO + ".tmp", STATO)


@contextlib.contextmanager
def uno_alla_volta():
    os.makedirs(os.path.dirname(STATO), exist_ok=True)
    with open(STATO + ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


# ------------------------------------------------------------------ scelte (senza toccare niente)
def momento(cfg, fase):
    """Con la giornata accesa vale l'ora; spenta, la scelta fra vetro chiaro e scuro."""
    if cfg.get("enabled"):
        return "notte" if fase == "notte" else "giorno"
    return "giorno" if cfg.get("glass") == "chiaro" else "notte"


def formati(schermi):
    """{schermo: formato}: monitor affiancati = un'immagine sola estesa, uno in piedi = verticale."""
    if len(schermi) > 1:
        w = max(s["x"] + s["w"] for s in schermi) - min(s["x"] for s in schermi)
        h = max(s["y"] + s["h"] for s in schermi) - min(s["y"] for s in schermi)
        if w >= 2 * h:
            return {s["id"]: "esteso" for s in schermi}
    return {s["id"]: "verticale" if s["h"] > s["w"] else "normale" for s in schermi}


def tema_suoni(timbro, notte=False):
    return "mochaglass" + ("" if timbro == "vetro" else "-" + timbro) + ("-notte" if notte else "")


def misure(schermi):
    return [[s["id"], s["x"], s["y"], s["w"], s["h"]] for s in schermi]


def opacita_barra(img):
    """Quanto deve essere scura la barra perche' il testo bianco si legga (4,5:1) nel punto piu' chiaro sotto di lei."""
    o = subprocess.run(["magick", img, "-gravity", "north", "-crop", "100%x5%+0+0", "+repage", "-resize", "64x1!",
                        "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
    luce = lambda c: sum(k * colorazioni._lin(v) for k, v in zip((.2126, .7152, .0722), c))
    px = max((tuple(v / 255 for v in o[i:i + 3]) for i in range(0, len(o) - 2, 3)), key=luce)
    for a in range(0, 80):
        if 1.05 / (luce([v * (1 - a / 100) + k * a / 100 for v, k in zip(px, (.024, .024, .039))]) + .05) >= 4.5:
            return round(a / 100 + (.04 if a else 0), 2)
    return .8


# ------------------------------------------------------------------ immagini
def _walls():
    if STUDIO not in sys.path:
        sys.path.append(STUDIO)
    import walls
    return walls


def _prepara(a):
    """Immagini di un momento: {schermo: file} e opacita' della barra."""
    t, m, schermi, cartella = a
    d = os.path.join(cartella, t["id"])
    fs, out = formati(schermi), {}
    if "esteso" in fs.values():
        img = colorazioni.crea(t["sfondo"], t["colore"], m, "esteso", uscita=d)
        pezzi = os.path.join(d, m)
        out = _walls().make_span(img, schermi, pezzi)
        # il nome cambia col momento: Plasma non confonde i due pezzi
    else:
        out = {s: colorazioni.crea(t["sfondo"], t["colore"], m, f, uscita=d) for s, f in fs.items()}
    return m, {str(k): v for k, v in out.items()}, max(opacita_barra(f) for f in set(out.values()))


def prepara(t, schermi, cartella=IMMAGINI):
    with ProcessPoolExecutor(2) as p:
        fatti = list(p.map(_prepara, [(t, m, schermi, cartella) for m in MOMENTI]))
    return {m: f for m, f, _ in fatti}, {m: b for m, _, b in fatti}


# ------------------------------------------------------------------ desktop
def _studio(*a):
    return subprocess.run([sys.executable, os.path.join(STUDIO, "mgstudio.py"), *a], capture_output=True, text=True, timeout=240)


def _valori():
    out = {}
    for k in VALORI:
        try:
            out[k] = json.loads(_studio("get", k).stdout)
        except ValueError:
            pass
    return out


def _imposta(v):
    if v:
        _studio("set", *[x for k, y in v.items() for x in (k, y if isinstance(y, str) else json.dumps(y))])


def _suono_attuale():
    r = subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "Sounds", "--key", "Theme"], capture_output=True, text=True)
    return r.stdout.strip()


def _suoni(nome):
    """Cambia il tema dei suoni (l'interruttore di KDE resta com'e'); la variante notturna la sceglie suoni.py."""
    if not nome or not any(os.path.isdir(os.path.join(d, "sounds", nome)) for d in (os.path.join(HOME, ".local/share"), "/usr/share")):
        return
    subprocess.run(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "Sounds", "--key", "Theme", nome])
    subprocess.run([sys.executable, SUONI, "auto"], capture_output=True)


def _giornata():
    import daycycle
    cfg = daycycle.load(daycycle.CONF, daycycle.DEFAULT)
    return daycycle, cfg, daycycle.now_info(cfg)["effective"]


def _barra(prima):
    """Vetro del momento, mai meno coprente di quanto serve a leggere la barra sullo sfondo del tema."""
    dc, cfg, fase = _giornata()
    if cfg.get("enabled"):
        dc.set_glass(dc.glass_for(cfg, fase))             # tiene conto da solo di vetro_minimo()
    elif "top.bgAlpha" in prima:
        _imposta({"top.bgAlpha": max(prima["top.bgAlpha"], vetro_minimo())})


def vetro_minimo():
    """Per daycycle.set_glass: opacita' minima della barra in alto col tema di adesso (0 = nessun tema)."""
    st = leggi()
    return 0 if not st or st.get("libero") else st.get("barra", {}).get(st.get("momento"), 0)


def _copia_sfondi(attuali):
    """I pezzi degli sfondi estesi si copiano: walls.py butta quelli vecchi."""
    span, out = _walls().SPAN_DIR, {}
    for k, f in attuali.items():
        if f.startswith(span + os.sep) and os.path.isfile(f):
            os.makedirs(PRIMA, exist_ok=True)
            d = os.path.join(PRIMA, os.path.basename(f))
            if f != d:                                    # dopo «togli» lo sfondo in uso e' gia' la copia
                shutil.copy2(f, d)
            f = d
        out[k] = f
    for n in os.listdir(PRIMA) if os.path.isdir(PRIMA) else []:
        if os.path.join(PRIMA, n) not in out.values():
            os.remove(os.path.join(PRIMA, n))
    return out


def _ricorda(attuali):
    """Com'e' il desktop prima del primo tema."""
    return {"sfondi": _copia_sfondi(attuali), "valori": _valori(), "suoni": _suono_attuale(), "rotazione": _walls().rotation()["enabled"]}


def applica(ident, dillo=print):
    t = next((x for x in temi() if x["id"] == ident), None)
    if not t:
        raise ValueError("tema sconosciuto: " + ident)
    w = _walls()
    with uno_alla_volta():
        st = leggi()
        schermi = w.screens()
        if not schermi:
            raise RuntimeError("Plasma non dice quali schermi ci sono")
        dillo("Preparo lo sfondo di giorno e di notte…")
        sfondi, barra = prepara(t, schermi)
        attuali = {str(s["id"]): s["image"] for s in schermi}
        prima = st.get("prima") or _ricorda(attuali)
        if st and cambiato_a_mano(st, attuali):           # sfondo scelto a mano dopo il tema: e' a quello che si deve poter tornare
            prima = dict(prima, sfondi=_copia_sfondi(attuali))
        dc, cfg, fase = _giornata()
        m = momento(cfg, fase)
        scrivi({"tema": ident, "momento": m, "sfondi": sfondi, "barra": barra, "schermi": misure(schermi), "prima": prima})
        dillo("Applico il tema «%s»…" % t["nome"])
        w.apply("per", sfondi[m], schermi)
        _suoni(tema_suoni(t["suoni"]))
        _imposta({"icone.adatta": "tutte", "icone.forma": t["forma"], "accent.mode": "auto"})
        _barra(prima.get("valori", {}))
        for d in os.listdir(IMMAGINI):                    # restano solo le immagini del tema in uso
            if d != ident:
                shutil.rmtree(os.path.join(IMMAGINI, d), ignore_errors=True)
    dillo("Tema «%s» applicato" % t["nome"])


def togli(dillo=print):
    w = _walls()
    with uno_alla_volta():
        st = leggi()
        if not st:
            dillo("Nessun tema da togliere")
            return False
        p, schermi = st["prima"], w.screens()
        attuali = {str(s["id"]): s["image"] for s in schermi}
        if not cambiato_a_mano(st, attuali):              # uno sfondo scelto dopo il tema resta
            assegna = {k: f for k, f in p.get("sfondi", {}).items() if f and os.path.exists(f)}
            if assegna:
                w.apply("per", assegna, schermi)
        if p.get("rotazione"):
            w.set_rotation(True)
        os.remove(STATO)
        _suoni(p.get("suoni", ""))
        v = dict(p.get("valori", {}))
        dc, cfg, fase = _giornata()
        if cfg.get("enabled"):
            v.pop("top.bgAlpha", None)
        _imposta(v)
        if cfg.get("enabled"):
            dc.set_glass(dc.glass_for(cfg, fase))
    dillo("Tutto come prima del tema")
    return True


def cambiato_a_mano(st, attuali):
    """Lo sfondo di uno schermo non e' piu' quello messo dal tema."""
    if st.get("libero"):
        return True
    suoi = {f for m in st["sfondi"].values() for f in m.values()}
    return any(f and f not in suoi for k, f in attuali.items() if k in st["sfondi"][st["momento"]])


def aggiorna(fase=None):
    """Giorno o notte? Se serve cambia lo sfondo. Con lo stesso momento e gli stessi schermi non fa niente."""
    if not leggi():
        return False
    with uno_alla_volta():
        st = leggi()
        if not st or st.get("libero"):
            return False
        _, cfg, ora = _giornata()
        m, w = momento(cfg, fase or ora), _walls()
        schermi = w.screens()
        if not schermi or (m == st["momento"] and misure(schermi) == st["schermi"]):
            return False
        if cambiato_a_mano(st, {str(s["id"]): s["image"] for s in schermi}):
            scrivi(dict(st, libero=True))
            return False
        if misure(schermi) != st["schermi"]:              # monitor aggiunto, tolto o spostato
            t = next((x for x in temi() if x["id"] == st["tema"]), None)
            if not t:
                return False
            sfondi, barra = prepara(t, schermi)
            st.update(sfondi=sfondi, barra=barra, schermi=misure(schermi))
        st["momento"] = m
        scrivi(st)
        w.apply("per", st["sfondi"][m], schermi)
        if not cfg.get("enabled"):
            _barra(st["prima"].get("valori", {}))
        return True


def main(a):
    cmd = a[0] if a else ""
    try:
        if cmd == "elenco":
            for t in temi():
                print("%-10s %-10s %s" % (t["id"], t["nome"], t["frase"]))
        elif cmd == "applica" and len(a) > 1:
            applica(a[1], lambda m: print(m, flush=True))
        elif cmd == "togli":
            togli()
        elif cmd == "aggiorna":
            aggiorna()
        elif cmd == "stato":
            print(json.dumps(leggi(), ensure_ascii=False, indent=1))
        else:
            print(__doc__)
            return 2
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
        print("Non riesco: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
