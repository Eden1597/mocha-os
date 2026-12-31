#!/usr/bin/env python3
"""Mocha OS — i temi pronti (temi.json): sfondo, colore d'accento, forma delle icone e suoni, tutti insieme.

  temi.py elenco            i temi, uno per riga
  temi.py applica ID        applica un tema; la prima volta si ricorda com'era il desktop
  temi.py togli             torna a com'era prima dei temi
  temi.py aggiorna          porta lo sfondo al momento giusto, giorno o notte (lo chiama daycycle.py)
  temi.py scorta            prepara in anticipo gli sfondi di tutti i temi (Mocha Studio, in sottofondo)
  temi.py stato             stato in JSON
  temi.py sfondi per|same|span JSON   sfondi scelti a mano che di giorno e di notte cambiano colori (vedi coppia)
  temi.py scelto            dopo uno sfondo messo a mano: ferma giorno e notte, rimette il vetro della barra
  temi.py foto FILE         prepara una foto per un tema tuo (JSON)
  temi.py bozza JSON        com'e' un tema tuo non ancora salvato: miniature e accento (JSON, una riga ciascuno)
  temi.py salva JSON        salva un tema tuo (temi_miei.py) e ne scrive l'ID
  temi.py elimina ID        elimina un tema tuo, se non e' in uso
  temi.py pulisci           toglie le colorazioni provate e non in uso
  temi.py anteprime         prepara miniature e icone di prova per Mocha Studio, e le elenca (JSON, una riga ciascuna)

Di notte lo sfondo e' la stessa immagine con altri colori (colorazioni.py). Se scegli uno sfondo a mano,
il tema non lo tocca piu': restano icone e suoni. Il modello dell'orologio non cambia mai.
"""
import contextlib
import fcntl
import json
import os
import re
import select
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import colorazioni  # noqa: E402
import temi_miei  # noqa: E402

STATO = os.path.join(HOME, ".local/state/mochaglass-tema.json")
COPPIA = os.path.join(HOME, ".local/state/mochaglass-coppia.json")             # sfondi scelti a mano che seguono giorno e notte
COLORI = os.path.join(HOME, ".local/share/mochaglass-accent/span/colori")      # le loro colorazioni
IMMAGINI = os.path.join(HOME, ".local/share/mochaglass-accent/span/tema")      # «span» resta fuori dall'archivio
PRIMA = os.path.join(HOME, ".local/share/mochaglass-accent/span/prima")
STUDIO = os.path.join(HOME, ".local/share/mochaglass-studio")
SUONI = os.path.join(HOME, ".local/share/mochaglass-tools/suoni.py")
MOMENTI = ("giorno", "notte")
VALORI = ("accent.mode", "accent.color", "icone.adatta", "icone.forma", "icone.raggio", "top.bgAlpha")      # quelli di Studio toccati dai temi


def pronti():
    with open(os.path.join(HERE, "temi.json")) as fh:
        return [dict(t, nome=trad(t["nome"]), frase=trad(t["frase"])) for t in json.load(fh)["temi"]]


def temi():
    """Quelli fatti da te (temi_miei.py), poi quelli pronti."""
    return temi_miei.tutti() + pronti()


def leggi(path=None):
    try:
        with open(path or STATO) as fh:
            d = json.load(fh)
        return d if d.get("tema") else {}
    except (OSError, ValueError, AttributeError):
        return {}


def scrivi(st, path=None):
    path = path or STATO
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def leggi_coppia():
    try:
        with open(COPPIA) as fh:
            d = json.load(fh)
        return d if d.get("scelta") else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _butta_coppia():
    with contextlib.suppress(FileNotFoundError):
        os.remove(COPPIA)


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
    d = os.path.join(cartella, t["id"], *([temi_miei.revisione(t)] if t.get("mio") else []))
    fs, out = temi_miei.formati(t, formati(schermi)), {}
    if "esteso" in fs.values():
        img = temi_miei.crea(t, m, "esteso", uscita=d)
        pezzi = os.path.join(d, m)
        out = _walls().make_span(img, schermi, pezzi)
        # il nome cambia col momento: Plasma non confonde i due pezzi
    else:
        out = {s: temi_miei.crea(t, m, f, uscita=d) for s, f in fs.items()}
    return m, {str(k): v for k, v in out.items()}, max(opacita_barra(f) for f in set(out.values()))


def prepara(t, schermi, cartella=IMMAGINI):
    with ProcessPoolExecutor(2) as p:
        fatti = list(p.map(_prepara, [(t, m, schermi, cartella) for m in MOMENTI]))
    return {m: f for m, f, _ in fatti}, {m: b for m, _, b in fatti}


# ------------------------------------------------------------------ desktop
def _studio(*a, env=None):
    return subprocess.run([sys.executable, os.path.join(STUDIO, "mgstudio.py"), *a], capture_output=True, text=True, timeout=240, env=env)


def _valori(quali=VALORI):
    """I valori applicati davvero: una bozza di Studio mai applicata non e' «com'era»."""
    out = {}
    try:
        with open(os.path.join(HOME, ".config/mochaglass/studio/current.json")) as fh:
            d = json.load(fh)
        applicati, bozza = d["applied"], d.get("values", {})
    except (OSError, ValueError, KeyError):
        applicati = bozza = None
    for k in quali:
        try:
            if applicati is None or applicati.get(k) == bozza.get(k):
                out[k] = json.loads(_studio("get", k).stdout)
            else:
                out[k] = applicati[k] if k in applicati else json.loads(_studio("get", k, "--default").stdout)
        except ValueError:
            pass
    return out


def _imposta(v, env=None):
    if v:
        _studio("set", *[x for k, y in v.items() for x in (k, y if isinstance(y, str) else json.dumps(y))], env=env)


def _zitto(f, *a):
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        f(*a)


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


def _vetro(prima):
    """Vetro del momento, mai meno coprente di quanto serve a leggere la barra sullo sfondo del tema."""
    dc, cfg, fase = _giornata()
    if cfg.get("enabled"):
        return dc.vetro_valori(dc.glass_for(cfg, fase))   # tiene conto da solo di vetro_minimo()
    return {"top.bgAlpha": max(prima["top.bgAlpha"], vetro_minimo())} if "top.bgAlpha" in prima else {}


def _barra(prima):
    dc, cfg, fase = _giornata()
    if cfg.get("enabled"):
        dc.set_glass(dc.glass_for(cfg, fase))
    else:
        _imposta(_vetro(prima))


def vetro_minimo():
    """Per daycycle.set_glass: opacita' minima della barra in alto con gli sfondi di adesso (0 = nessun tema)."""
    st = leggi()
    if not st or st.get("libero"):
        st = leggi_coppia()
    return st.get("barra", {}).get(st.get("momento"), 0)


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


def _ritrova(f):
    """La copia di uno sfondo di prima; se manca, il pezzo da cui era stata fatta."""
    altra = os.path.join(_walls().SPAN_DIR, os.path.basename(f))
    return f if os.path.exists(f) or not f.startswith(PRIMA + os.sep) or not os.path.exists(altra) else altra


def _ricorda(attuali):
    """Com'e' il desktop prima del primo tema."""
    return {"sfondi": _copia_sfondi(attuali), "valori": _valori(), "suoni": _suono_attuale(), "rotazione": _walls().rotation()["enabled"]}


# ------------------------------------------------------------------ il passaggio: prima si prepara, poi cambia tutto insieme
class Scena:
    """Copertina del cambio (mochaglass-tools, cambio.py). Se manca o si rompe il tema si applica lo stesso, a vista."""

    def __init__(self, testo):
        self.p, self.coperta = None, False
        try:
            self.p = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(SUONI), "mt.py"), "cambio", testo], text=True,
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1)
        except OSError:
            pass

    def _di(self, riga, attesa=0.0, voluta=""):
        """Manda un comando; con `attesa` aspetta la risposta `voluta` per quei secondi al massimo."""
        if not self.p:
            return False
        try:
            self.p.stdin.write(riga + "\n")
            self.p.stdin.flush()
        except OSError:
            return False
        fine = time.time() + attesa
        while time.time() < fine:
            if select.select([self.p.stdout], [], [], max(0, fine - time.time()))[0]:
                x = self.p.stdout.readline().strip()
                if x == voluta:
                    return True
                if not x or x in ("scoperto", "finito"):  # uscita, o foto non riuscita
                    return False
        return False

    def di(self, testo):
        self._di("di " + testo)

    def copri(self):
        self.coperta = self._di("copri", 6, "coperto")
        return self.coperta

    def svela(self, colore=""):
        self._di("svela " + colore, 6, "finito")

    def close(self):
        if self.p:
            with contextlib.suppress(OSError):
                self.p.stdin.close()                      # la copertina si apre da sola quando non ci siamo piu'
            try:
                self.p.wait(6)
            except subprocess.TimeoutExpired:
                self.p.kill()
            self.p.stdout.close()


def _scalda(valori):
    """Tessere delle icone nella forma in arrivo, in un processo a parte. None se non servono."""
    if valori.get("icone.adatta") != "tutte":
        return None
    return subprocess.Popen([sys.executable, os.path.join(HERE, "shapes.py"), "scalda", valori["icone.forma"], str(valori.get("icone.raggio", 24))],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _aspetta(p, secondi=60):
    if p:
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(secondi)


def _colore_attuale():
    try:
        with open(os.path.join(HERE, "current")) as fh:
            return fh.read().strip()
    except OSError:
        return ""


@contextlib.contextmanager
def _accento_libero(attesa=60):
    """Il lucchetto di accent.sh: si aspetta che il cambio di prima abbia finito, e intanto non ne parte un altro."""
    with open(os.path.join(HERE, ".lucchetto"), "w") as fh:
        fine = time.time() + attesa
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() > fine:                    # bloccato da qualcos'altro: si va avanti lo stesso
                    break
                time.sleep(.1)
        yield fh


def _colore_in_arrivo(sfondi):
    """Il colore d'accento che verra' da questi sfondi, prima di metterli ("" se non si sa)."""
    try:
        r = subprocess.run(["bash", os.path.join(HERE, "accent.sh"), "colore", *sfondi.values()], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if re.fullmatch(r"#[0-9a-fA-F]{6}", r.stdout.strip()) else ""


def _cambia(scena, sfondi, schermi, salva, valori, suoni, lucchetto, colore="", icone=None):
    """Tutto quello che si vede, dietro la copertina. `sfondi` puo' essere vuoto. Alza un errore solo se Plasma rifiuta gli sfondi.
    salva(): lo stato nuovo, scritto un attimo prima degli sfondi (se il PC si spegne durante l'attesa vale ancora il vecchio).
    valori(): quelli per Studio, calcolati sullo stato nuovo. icone: _scalda() ancora al lavoro, si aspetta dietro la copertina."""
    w = _walls()
    scena.copri()
    with tempfile.TemporaryDirectory(prefix="mocha-scena-") as d:
        fatto, inizio = os.path.join(d, "fatto"), time.time()
        if colore:                                        # i widget lo rileggono ogni 2 secondi: prima lo trovano, prima si finisce
            with open(os.path.join(HERE, "current.tema"), "w") as fh:
                fh.write(colore + "\n")
            os.replace(os.path.join(HERE, "current.tema"), os.path.join(HERE, "current"))
        salva()
        if sfondi:
            w.apply("per", sfondi, schermi)
        amb = dict(os.environ, MOCHA_SCENA=fatto)
        voci = threading.Thread(target=_zitto, args=(_suoni, suoni))        # i suoni non fanno aspettare il resto
        voci.start()
        # prima forma e modo dell'accento, che servono ad accent.sh; il vetro (Plasma ricarica il suo tema) va insieme al resto
        tutti = {}
        with contextlib.suppress(OSError, subprocess.SubprocessError):      # gli sfondi sono cambiati: il resto non annulla il tema
            tutti = valori()
            _imposta({k: v for k, v in tutti.items() if k.startswith(("icone.", "accent."))}, amb)
        vetro = threading.Thread(target=_zitto, args=(_imposta, {k: v for k, v in tutti.items() if not k.startswith(("icone.", "accent."))}, amb))
        vetro.start()
        _aspetta(icone, 15)
        # accento, schema dei colori, icone e cursore: accent.sh, che prende il lucchetto come numero 9
        a = subprocess.Popen(["bash", "-c", 'exec 9<&"$1"; exec bash "$2" --force', "accento", str(lucchetto.fileno()), os.path.join(HERE, "accent.sh")],
                             env=amb, pass_fds=(lucchetto.fileno(),), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        via = time.time()
        while not os.path.exists(fatto) and a.poll() is None and time.time() - via < 15:
            time.sleep(.05)
        vetro.join(15)
        # i widget rileggono l'accento ogni 2 secondi, lo sfondo finisce il suo passaggio, Plasma ridisegna le icone
        try:
            scritto = inizio if colore and _colore_attuale() == colore else os.path.getmtime(os.path.join(HERE, "current"))
        except OSError:
            scritto = inizio
        time.sleep(min(2.5, max(0, scritto + 2.2 - time.time(), inizio + 1.7 - time.time())))
        for _ in range(2):                                # risponde solo quando ha finito il resto
            with contextlib.suppress(Exception):
                w.plasma("print(1)")
            time.sleep(.15)
        scena.svela(_colore_attuale())


def applica(ident, dillo=print):
    t = next((x for x in temi() if x["id"] == ident), None)
    if not t:
        raise ValueError(trad("tema sconosciuto: ") + ident)
    w = _walls()
    with uno_alla_volta(), contextlib.closing(Scena(trad("Preparo il tema «%s»…") % t["nome"])) as scena, _accento_libero() as lucchetto:
        st = leggi()
        schermi = w.screens()
        if not schermi:
            raise RuntimeError(trad("Plasma non dice quali schermi ci sono"))
        dillo(trad("Preparo lo sfondo di giorno e di notte…"))
        nuovi = {"icone.adatta": "tutte", "icone.forma": t["forma"], "accent.mode": "auto"}
        if t.get("fisso"):                                # un tema tuo con un accento scelto, non preso dallo sfondo
            nuovi.update({"accent.mode": "fixed", "accent.color": t["fisso"]})
        icone = _scalda(nuovi)
        sfondi, barra = prepara(t, schermi)
        colore = temi_miei.leggibile(t["fisso"]) if t.get("fisso") else _colore_in_arrivo(sfondi[momento(*_giornata()[1:])])
        attuali = {str(s["id"]): s["image"] for s in schermi}
        prima = st.get("prima") or _ricorda(attuali)
        if "accent.color" not in prima.get("valori", {}):  # ricordato prima che i temi potessero cambiarlo
            prima = dict(prima, valori={**prima.get("valori", {}), **_valori(["accent.color"])})
        if st and cambiato_a_mano(st, attuali):           # sfondo scelto a mano dopo il tema: e' a quello che si deve poter tornare
            prima = dict(prima, sfondi=_copia_sfondi(attuali), coppia={})
        c = leggi_coppia()
        if c:
            prima = dict(prima, coppia={} if cambiato_a_mano(c, attuali) else c)
        dc, cfg, fase = _giornata()
        m = momento(cfg, fase)
        nuovo = {"tema": ident, "momento": m, "sfondi": sfondi, "barra": barra, "schermi": misure(schermi), "prima": prima}
        dillo(trad("Applico il tema «%s»…") % t["nome"])
        try:
            _cambia(scena, sfondi[m], schermi, lambda: scrivi(nuovo), lambda: {**nuovi, **_vetro(prima.get("valori", {}))}, tema_suoni(t["suoni"]), lucchetto, colore, icone)
        except Exception:                                 # Plasma non risponde: resta valido quello che c'era
            if st:
                scrivi(st)
            else:
                with contextlib.suppress(FileNotFoundError):
                    os.remove(STATO)
            raise
        _butta_coppia()
        if t.get("mio"):
            _vecchie(ident)
    dillo(trad("Tema «%s» applicato") % t["nome"])


def togli(dillo=print):
    w = _walls()
    with uno_alla_volta():
        st = leggi()
    if not st:
        dillo(trad("Nessun tema da togliere"))
        return False
    with uno_alla_volta(), contextlib.closing(Scena(trad("Rimetto tutto com'era…"))) as scena, _accento_libero() as lucchetto:
        p, schermi, assegna = st["prima"], w.screens(), {}
        attuali = {str(s["id"]): s["image"] for s in schermi}
        if not cambiato_a_mano(st, attuali):              # uno sfondo scelto dopo il tema resta
            c = p.get("coppia") or {}
            assegna = {k: f for k, f in (c["sfondi"][c["momento"]] if c else p.get("sfondi", {})).items() if f}
            assegna = {k: _ritrova(f) for k, f in assegna.items()}
            persi = [k for k, f in assegna.items() if not os.path.exists(f)]
            assegna = {k: f for k, f in assegna.items() if k not in persi}
        else:
            c, persi = {}, []
        v = {"icone.forma": "squircle", **p.get("valori", {})}
        icone = _scalda(v)

        def salva():
            os.remove(STATO)
            if c:
                scrivi(c, COPPIA)

        def valori():
            dc, cfg, fase = _giornata()
            return {**v, **dc.vetro_valori(dc.glass_for(cfg, fase))} if cfg.get("enabled") else v
        try:
            _cambia(scena, assegna, schermi, salva, valori, p.get("suoni", ""), lucchetto, icone=icone)
        except Exception:                                 # Plasma non risponde: il tema c'e' ancora, si puo' riprovare
            scrivi(st)
            if c:
                _butta_coppia()
            raise
        if p.get("rotazione"):
            w.set_rotation(True)
    dillo(trad("Tutto come prima, tranne lo sfondo: l'immagine di prima non c'è più") if persi else trad("Tutto come prima del tema"))
    return True


def cambiato_a_mano(st, attuali):
    """Lo sfondo di uno schermo non e' piu' quello messo dal tema."""
    if st.get("libero"):
        return True
    suoi = {f for m in st["sfondi"].values() for f in m.values()}
    return any(f and f not in suoi for k, f in attuali.items() if k in st["sfondi"][st["momento"]])


def _prepara_coppia(a):
    m, mode, scelta, schermi = a
    w = _walls()
    f = {k: colorazioni.crea(v["nome"], v["colore"], m, v["formato"], uscita=COLORI) if isinstance(v, dict)
         else w.resolve(v) or v for k, v in scelta.items()}      # un pacchetto di KDE e' una cartella
    if mode == "span":
        out = w.make_span(f["all"], schermi, os.path.join(COLORI, m))
    else:
        out = w.plan(mode, f, schermi)
    out = {str(k): v for k, v in out.items()}
    return m, out, max(opacita_barra(x) for x in set(out.values())), list(f.values())


def _coppia(mode, scelta, schermi):
    with ProcessPoolExecutor(2) as p:
        fatti = list(p.map(_prepara_coppia, [(m, mode, scelta, schermi) for m in MOMENTI]))
    return {"mode": mode, "scelta": scelta, "sfondi": {m: s for m, s, _, _ in fatti}, "barra": {m: b for m, _, b, _ in fatti},
            "schermi": misure(schermi), "file": sorted({f for x in fatti for f in x[3]})}


def coppia(mode, scelta):
    """Sfondi scelti a mano nelle nostre colorazioni: stessa immagine di giorno e di notte.
    scelta: {"all" o id schermo: {nome, colore, formato}, oppure il file di uno sfondo che resta sempre uguale}."""
    w = _walls()
    with uno_alla_volta():
        schermi = w.screens()
        if not schermi:
            raise RuntimeError(trad("Plasma non dice quali schermi ci sono"))
        if mode == "per":                                 # gli schermi non toccati tengono il loro sfondo, e la loro coppia
            vecchia = leggi_coppia()
            tieni = vecchia.get("scelta", {}) if vecchia.get("mode") == "per" else {}
            for s in schermi:
                k = str(s["id"])
                if k not in scelta and k in tieni and not cambiato_a_mano(vecchia, {k: s["image"]}):
                    scelta = {**scelta, k: tieni[k]}
        c = _coppia(mode, scelta, schermi)
        _, cfg, fase = _giornata()
        c["momento"] = momento(cfg, fase)
        w.apply("per", c["sfondi"][c["momento"]], schermi)
        scrivi(c, COPPIA)
        st = leggi()
        if st and not st.get("libero"):
            scrivi(dict(st, libero=True))                 # il tema tiene icone e suoni, lo sfondo no
        _barra(st.get("prima", {}).get("valori", {}))
    return c


def scelto_a_mano():
    """Studio ha appena messo sfondi qualsiasi: niente piu' giorno e notte, e la barra torna al suo vetro."""
    with uno_alla_volta():
        st, c = leggi(), leggi_coppia()
        if not st and not c:
            return
        attuali = {str(s["id"]): s["image"] for s in _walls().screens()}
        if c and cambiato_a_mano(c, attuali):
            _butta_coppia()
        if st and not st.get("libero") and cambiato_a_mano(st, attuali):
            scrivi(dict(st, libero=True))
        _barra(st.get("prima", {}).get("valori", {}))


def pulisci_colori():
    """Toglie le colorazioni provate in Studio e non piu' in uso."""
    if not os.path.isdir(COLORI):
        return
    usati = json.dumps([leggi(), leggi_coppia(), [s["image"] for s in _walls().screens()]], ensure_ascii=False)
    for d, _, ff in os.walk(COLORI):
        for f in ff:
            if json.dumps(os.path.join(d, f), ensure_ascii=False) not in usati:
                os.remove(os.path.join(d, f))


def _aggiorna_coppia(fase):
    c = leggi_coppia()
    if not c or (leggi() and not leggi().get("libero")):
        return False
    _, cfg, ora = _giornata()
    m, w = momento(cfg, fase or ora), _walls()
    schermi = w.screens()
    if not schermi or (m == c["momento"] and misure(schermi) == c["schermi"]):
        return False
    if cambiato_a_mano(c, {str(s["id"]): s["image"] for s in schermi}):
        _butta_coppia()
        return False
    if misure(schermi) != c["schermi"]:
        c = _coppia(c["mode"], c["scelta"], schermi)
    c["momento"] = m
    scrivi(c, COPPIA)
    w.apply("per", c["sfondi"][m], schermi)
    return True


def aggiorna(fase=None):
    """Giorno o notte? Se serve cambia lo sfondo. Con lo stesso momento e gli stessi schermi non fa niente."""
    if not leggi():
        if not leggi_coppia():
            return False
        with uno_alla_volta():
            return _aggiorna_coppia(fase)
    with uno_alla_volta():
        st = leggi()
        if not st or st.get("libero"):
            return _aggiorna_coppia(fase)
        _, cfg, ora = _giornata()
        m, w = momento(cfg, fase or ora), _walls()
        schermi = w.screens()
        intere = all(os.path.isfile(f) for x in st["sfondi"].values() for f in x.values())
        if not schermi or (m == st["momento"] and misure(schermi) == st["schermi"] and intere):
            return False
        if cambiato_a_mano(st, {str(s["id"]): s["image"] for s in schermi}):
            scrivi(dict(st, libero=True))
            return _aggiorna_coppia(fase)
        if misure(schermi) != st["schermi"] or not intere:      # monitor aggiunto, tolto o spostato, o immagini sparite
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


# ------------------------------------------------------------------ anteprime per Mocha Studio
ANTEPRIME = os.path.join(HOME, ".cache/mochaglass-accent/temi")
ESEMPI = ("org.mozilla.firefox", "org.kde.dolphin", "org.telegram.desktop", "steam", "kitty", "org.kde.elisa", "org.kde.kate",
          "org.kde.okular", "org.kde.gwenview", "org.kde.discover", "org.kde.kcalc")      # le prime cinque che ci sono


def _miniatura(a):
    t, m = a
    try:
        f = temi_miei.crea(t, m, uscita=ANTEPRIME, misura=temi_miei.MISURA)
    except (OSError, ValueError, subprocess.SubprocessError):
        f = ""                                            # una foto rovinata: le altre miniature si fanno lo stesso
    return {"tema": t["id"], "momento": m, "file": f}


def icone_di_prova():
    """Cinque app installate e lo Store, come tessere intere in ogni forma: ANTEPRIME/icone/FORMA/ID.png."""
    import forme
    import icone_strumenti
    import shapes
    d = os.path.join(ANTEPRIME, "icone")
    ids = {}
    shapes.app_icons(ids)
    nomi = {i: icona for icona, s in ids.items() for i in s}
    scelte = [i for i in ESEMPI if i in nomi][:5]
    acc = shapes.accent()
    segno = json.dumps([scelte, acc, os.path.getmtime(forme.__file__)])
    try:
        with open(os.path.join(d, "segno")) as fh:
            if fh.read() == segno:
                return d, scelte + ["mochaglass-store"]
    except OSError:
        pass
    app = shapes.qt()  # noqa: F841
    base = shapes.base_theme()
    src = {i: shapes.immagine(nomi[i], base) for i in scelte}
    for f in forme.FORME:
        os.makedirs(os.path.join(d, f), exist_ok=True)
        for i in scelte:
            img = forme.tessera(src[i], f, 160, 24, False) if src[i] is not None else None
            if img is not None:
                img.save(os.path.join(d, f, i + ".png"))
        shapes.mocha_piena(forme.mocha_svg(icone_strumenti.GLIFI["mochaglass-store"], acc, f, 24, piena=True)) \
            .save(os.path.join(d, f, "mochaglass-store.png"))
    with open(os.path.join(d, "segno"), "w") as fh:
        fh.write(segno)
    return d, scelte + ["mochaglass-store"]


def scorta():
    """Gli sfondi di tutti i temi, uno alla volta: poi applicarne uno e' questione di un attimo."""
    w = _walls()
    for t in temi():
        _dopo_il_cambio()
        with contextlib.suppress(OSError, ValueError, subprocess.SubprocessError):      # una foto rovinata non ferma gli altri
            if not t.get("mio") or temi_miei.esiste(t["id"]):
                prepara(t, w.screens())
    _orfane()
    for f in sorted({t["forma"] for t in temi()}):        # e le icone nella loro forma: la prima volta sono 3 secondi
        _dopo_il_cambio()
        subprocess.run([sys.executable, os.path.join(HERE, "shapes.py"), "scalda", f, "24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _dopo_il_cambio():
    """La scorta puo' aspettare: finche' un tema si sta applicando non gli toglie processore e disco."""
    with uno_alla_volta():
        pass


def _in_uso(cartella):
    """Qualche schermo mostra un'immagine che sta li' dentro."""
    return any(s["image"].startswith(cartella + os.sep) for s in _walls().screens())


def _orfane():
    """Le immagini dei temi eliminati mentre si preparavano."""
    for n in os.listdir(IMMAGINI) if os.path.isdir(IMMAGINI) else []:
        d = os.path.join(IMMAGINI, n)
        if temi_miei.ID.fullmatch(n) and not temi_miei.esiste(n) and not _in_uso(d):
            shutil.rmtree(d, ignore_errors=True)


def bozza(d):
    """Quello che l'editor di Mocha Studio mostra mentre si sceglie."""
    t = temi_miei.controlla(d)
    uscita = temi_miei.BOZZE if t["foto"] else ANTEPRIME
    with ThreadPoolExecutor(2) as p:                      # il lavoro lungo e' la tabella dei colori: un processo ciascuno
        fatti = list(p.map(lambda m: subprocess.run([sys.executable, os.path.abspath(__file__), "_una", json.dumps(t), m, uscita],
                                                    capture_output=True, text=True, timeout=120), MOMENTI))
    file = [r.stdout.strip() for r in fatti]
    if not all(map(os.path.isfile, file)):
        raise RuntimeError(trad("una delle immagini non si apre"))
    print(json.dumps(dict(zip(MOMENTI, file), accento=temi_miei.accento(t, *file)), ensure_ascii=False), flush=True)


def salva(d):
    return temi_miei.salva(d, {t["id"]: t["nome"] for t in temi()}, ANTEPRIME)


def elimina(ident):
    with uno_alla_volta():
        if _in_uso(os.path.join(IMMAGINI, ident or "-")):  # anche su un monitor solo
            raise ValueError(trad("il suo sfondo è ancora su uno schermo: applica prima un altro tema"))
        temi_miei.elimina(ident, ANTEPRIME)
        shutil.rmtree(os.path.join(IMMAGINI, ident), ignore_errors=True)


def _vecchie(ident):
    """Le immagini di un tema tuo com'era prima di una modifica, se il desktop non le usa piu'."""
    t = next((x for x in temi_miei.tutti() if x["id"] == ident), None)
    d, usati = os.path.join(IMMAGINI, ident), json.dumps(leggi(), ensure_ascii=False)
    for n in os.listdir(d) if t and os.path.isdir(d) else []:
        if n != temi_miei.revisione(t) and json.dumps(os.path.join(d, n), ensure_ascii=False)[1:-1] not in usati:
            shutil.rmtree(os.path.join(d, n), ignore_errors=True)


def anteprime():
    d, nomi = icone_di_prova()
    print(json.dumps({"icone": d, "app": nomi}), flush=True)
    with ProcessPoolExecutor(4) as p:
        for x in p.map(_miniatura, [(t, m) for m in MOMENTI for t in temi()]):
            print(json.dumps(x, ensure_ascii=False), flush=True)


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
        elif cmd == "sfondi" and len(a) > 2:
            coppia(a[1], json.loads(a[2]))
        elif cmd == "scelto":
            scelto_a_mano()
        elif cmd == "pulisci":
            pulisci_colori()
        elif cmd == "anteprime":
            anteprime()
        elif cmd == "scorta":
            scorta()
        elif cmd == "foto" and len(a) > 1:
            print(json.dumps(temi_miei.importa(a[1]), ensure_ascii=False))
        elif cmd == "bozza" and len(a) > 1:
            bozza(json.loads(a[1]))
        elif cmd == "_una" and len(a) > 3:
            print(temi_miei.crea(json.loads(a[1]), a[2], uscita=a[3], misura=temi_miei.MISURA))
        elif cmd == "salva" and len(a) > 1:
            print(salva(json.loads(a[1])))
        elif cmd == "elimina" and len(a) > 1:
            elimina(a[1])
        elif cmd == "stato":
            print(json.dumps(leggi(), ensure_ascii=False, indent=1))
        else:
            print(__doc__)
            return 2
    except (OSError, subprocess.SubprocessError) as e:    # il perche' tecnico resta per chi legge i registri
        print(trad("%s\nNon riesco: i file non si leggono o non si scrivono, controlla lo spazio libero") % e, file=sys.stderr)
        return 1
    except (ValueError, RuntimeError) as e:
        print(trad("Non riesco: %s") % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
