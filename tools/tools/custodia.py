"""Custodia: copie cifrate dei tuoi file su un disco esterno, e ritorno a un giorno passato (motore: restic).

  mt.py custodia               la finestra
  mt.py custodia versioni F    le versioni passate di un file
  mt.py custodia copia         fa una copia adesso, se il disco è collegato
  mt.py custodia auto          come sopra, ma solo se l'ultima ha più di 20 ore
  mt.py custodia stato         stato in JSON

Regole che non si toccano:
- un file ripreso non sovrascrive mai quello che c'è: arriva accanto, con un altro nome;
- la chiave passa a restic dallo standard input, mai dalla riga di comando;
- se la copia trova file che non può leggere lo dice, non finge che sia tutto a posto.
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import cartella_mocha, trad  # noqa: E402

CONF = os.path.join(core.CONF, "custodia.json")
ZITTA = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or core.CONF, "mocha-custodia-apre")
TIENI = ["--keep-last", "5", "--keep-daily", "14", "--keep-weekly", "8", "--keep-monthly", "12"]
ESCLUDI = ["node_modules", "__pycache__", ".cache", ".Trash-*", "*.part", "*.crdownload", "SteamLibrary", "steamapps"]
ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"               # senza I, O, 0, 1: si copia da un foglio
ERRORI = {10: trad("Sul disco non c'è una Custodia"), 11: trad("Un'altra copia è già in corso"), 12: trad("La chiave non apre questa Custodia"),
          130: trad("Interrotta")}


PIENO = trad("Il disco è pieno")


class Errore(Exception):
    pass


# ---------------------------------------------------------------- chiave
def nuova_chiave():
    """8 gruppi da 4 caratteri: 160 bit, leggibili da un foglio stampato."""
    return "-".join("".join(secrets.choice(ALFABETO) for _ in range(4)) for _ in range(8))


def pulisci_chiave(testo):
    """La chiave riscritta a mano: minuscole, spazi e trattini mancanti non contano."""
    t = "".join(c for c in testo.upper() if c.isalnum())
    return "-".join(t[i:i + 4] for i in range(0, len(t), 4))


def leggi_chiave(ident):
    try:
        r = subprocess.run(["secret-tool", "lookup", "app", "mocha-custodia", "id", ident], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def salva_chiave(ident, chiave):
    try:
        r = subprocess.run(["secret-tool", "store", "--label=Mocha OS: chiave di Custodia", "app", "mocha-custodia", "id", ident],
                           input=chiave, text=True, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and leggi_chiave(ident) == chiave      # si crede solo a quello che si rilegge


# ---------------------------------------------------------------- dischi
APRIBILI = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "exfat", "vfat", "ntfs"}
EFI = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"


def leggi_dischi(testo):
    """Uscita JSON di lsblk -> dischi esterni scrivibili. «dove» vuoto: collegato, ma non ancora aperto."""
    out = []

    def giro(n, esterno, modello, trasporto=None):
        trasporto = n.get("tran") or trasporto
        esterno = esterno or n.get("tran") == "usb" or bool(n.get("hotplug"))
        modello = (n.get("model") or "").strip() or modello
        punti = [p for p in (n.get("mountpoints") or []) if p and not p.startswith(("/boot", "[")) and p != "/"]
        chiuso = not any(n.get("mountpoints") or []) and trasporto == "usb" \
            and n.get("fstype") in APRIBILI and n.get("parttype") != EFI
        if esterno and (punti or chiuso) and n.get("uuid") and not n.get("ro"):
            out.append({"uuid": n["uuid"], "nome": n.get("label") or modello or trad("Disco esterno"), "dove": punti[0] if punti else "",
                        "nodo": n.get("path") or "", "libero": int(n.get("fsavail") or 0), "totale": int(n.get("fssize") or 0)})
        for f in n.get("children") or []:
            giro(f, esterno, modello, trasporto)

    try:
        for d in json.loads(testo).get("blockdevices", []):
            giro(d, False, "")
    except (ValueError, AttributeError, TypeError):
        return []
    return out


def dischi():
    try:
        r = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,PATH,LABEL,UUID,MODEL,TRAN,HOTPLUG,RO,FSTYPE,PARTTYPE,FSAVAIL,FSSIZE,MOUNTPOINTS"],
                           capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return []
    return leggi_dischi(r.stdout) if r.returncode == 0 else []


def _udisks(cosa, nodo):
    try:
        return subprocess.run(["udisksctl", cosa, "-b", nodo, "--no-user-interaction"], capture_output=True, text=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def apri_disco(d):
    """Un disco appena collegato può non essere ancora aperto: lo si apre qui. -> il disco, con «dove»"""
    if not d["dove"]:
        open(ZITTA, "w").close()                             # niente scheda «chiavetta»: il disco l'apre Custodia
        _udisks("mount", d["nodo"])
        d = next((x for x in dischi() if x["uuid"] == d["uuid"]), d)
        if not d["dove"]:
            raise Errore(trad("Non riesco ad aprire il disco «%s»") % d["nome"])
    return d


# ---------------------------------------------------------------- cosa si salva
def _xdg(nome, riserva):
    try:
        p = subprocess.run(["xdg-user-dir", nome], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        p = ""
    return p if p and os.path.realpath(p) != os.path.realpath(core.HOME) else os.path.join(core.HOME, riserva)


def cartelle_di_serie():
    lst = [_xdg("DOCUMENTS", trad("Documenti")), _xdg("PICTURES", trad("Immagini")), _xdg("DESKTOP", trad("Scrivania"))]
    lst += [os.path.join(core.HOME, ".config", x) for x in
            ("mochaglass", "kdeglobals", "kwinrc", "kglobalshortcutsrc", "plasma-org.kde.plasma.desktop-appletsrc", "plasmashellrc")]
    return [p for p in lst if os.path.exists(p)]


# ---------------------------------------------------------------- restic
class Deposito:
    def __init__(self, dove, chiave):
        self.dove, self.chiave, self.p = dove, chiave, None

    def _avvia(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("RESTIC_")}
        env["RESTIC_PROGRESS_FPS"] = "4"
        self.p = subprocess.Popen(["restic", "-r", self.dove, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, env=env)
        return self.p

    def _fai(self, *args, vanno=(0,)):
        p = self._avvia(*args)
        out, err = p.communicate((self.chiave + "\n").encode())
        if p.returncode not in vanno:
            raise Errore(frase(p.returncode, err.decode(errors="replace")))
        return out

    def esiste(self):
        return os.path.isfile(os.path.join(self.dove, "config"))

    def crea(self):
        if self.esiste():
            raise Errore(trad("Su questo disco c'è già una Custodia"))
        os.makedirs(self.dove, exist_ok=True)
        self._fai("init")

    def ferma(self):
        if self.p and self.p.poll() is None:
            self.p.terminate()

    def copia(self, cartelle, avanza=lambda f: None):
        """Salva le novità. -> {id, nuovi, cambiati, scritti, saltati}: «saltati» sono file che non si è riusciti a leggere."""
        cartelle = [c for c in cartelle if os.path.exists(c)]
        if not cartelle:
            raise Errore(trad("Le cartelle da salvare non ci sono più"))
        self._fai("unlock")                                  # toglie solo i blocchi rimasti da una copia interrotta
        args = ["backup", "--json", "--exclude-caches", "--tag", "mocha", "--group-by", "tags"]
        for e in ESCLUDI:
            args += ["--exclude", e]
        # la Custodia stessa non deve finire dentro la copia
        p = self._avvia(*args, "--exclude", self.dove, "--", *cartelle)
        errori = []
        t = threading.Thread(target=lambda: errori.append(p.stderr.read().decode(errors="replace")), daemon=True)
        t.start()
        try:
            p.stdin.write((self.chiave + "\n").encode())
            p.stdin.close()
        except BrokenPipeError:
            pass
        fine = {}
        for riga in p.stdout:
            try:
                m = json.loads(riga)
            except ValueError:
                continue
            if m.get("message_type") == "status":
                avanza(min(1.0, float(m.get("percent_done") or 0)))
            elif m.get("message_type") == "summary":
                fine = m
        p.wait()
        t.join(5)
        p.stdout.close()
        p.stderr.close()
        testo = "".join(errori)
        if p.returncode not in (0, 3) or not fine.get("snapshot_id"):
            raise Errore(frase(p.returncode, testo))
        return {"id": fine["snapshot_id"], "nuovi": fine.get("files_new", 0), "cambiati": fine.get("files_changed", 0),
                "scritti": fine.get("data_added_packed", fine.get("data_added", 0)),
                "saltati": testo.count('"message_type":"error"') if p.returncode == 3 else 0, "completa": p.returncode == 0}

    def sfoltisci(self):
        self._fai("forget", "--tag", "mocha", "--group-by", "tags", *TIENI, "--prune")

    def controlla(self):
        """Rilegge davvero un pezzo delle copie (il 5%), non solo l'indice."""
        try:
            self._fai("check", "--read-data-subset=5%")
        except Errore as e:
            raise Errore(trad("Alcune copie sul disco sono rovinate: usa un altro disco") if str(e) == trad("Copia non riuscita") else str(e))

    def giorni(self):
        """Le copie, dalla più recente: [{id, quando, cartelle}]."""
        lst = json.loads(self._fai("snapshots", "--json", "--tag", "mocha") or b"[]") or []
        return sorted(({"id": s["id"], "quando": s["time"], "cartelle": s.get("paths") or []} for s in lst),
                      key=lambda s: s["quando"], reverse=True)

    def dentro(self, ident, cartella):
        """Contenuto di una cartella in un certo giorno: prima le cartelle, poi i file."""
        out = []
        for riga in self._fai("ls", "--json", ident, cartella).splitlines():
            m = json.loads(riga)
            if m.get("struct_type") == "node" and os.path.dirname(m["path"]) == cartella.rstrip("/"):
                out.append({"nome": m["name"], "percorso": m["path"], "cartella": m["type"] == "dir",
                            "peso": m.get("size", 0), "quando": m.get("mtime", "")})
        return sorted(out, key=lambda x: (not x["cartella"], x["nome"].lower()))

    def versioni(self, percorso):
        """Le versioni diverse di un file, dalla più recente."""
        viste, out = set(), []
        for g in self.giorni():
            for riga in self._fai("ls", "--json", g["id"], percorso).splitlines():
                m = json.loads(riga)
                if m.get("struct_type") == "node" and m["path"] == percorso and m["type"] == "file":
                    k = (m.get("size", 0), m.get("mtime"))
                    if k not in viste:
                        viste.add(k)
                        out.append({"id": g["id"], "copia": g["quando"], "quando": m.get("mtime", ""), "peso": m.get("size", 0)})
        return out

    def riprendi(self, ident, percorso, verso=None):
        """Rimette un file o una cartella accanto all'originale, con un nome libero. -> percorso nuovo"""
        verso = verso or os.path.dirname(percorso)
        while not os.path.isdir(verso):                      # la cartella di allora non c'è più: si sale
            verso = os.path.dirname(verso)
        tipo = None
        for riga in self._fai("ls", "--json", ident, percorso).splitlines():
            m = json.loads(riga)
            if m.get("struct_type") == "node" and m["path"] == percorso:
                tipo = m["type"]
        if tipo not in ("file", "dir"):
            raise Errore(trad("In quel giorno non c'era"))
        dest = nome_libero(verso, os.path.basename(percorso))
        tmp = tempfile.mkdtemp(prefix=".custodia-", dir=verso)       # stesso disco: lo spostamento finale è istantaneo
        try:
            su, nome = os.path.split(percorso)
            self._fai("restore", f"{ident}:{su}", "--target", tmp, "--include", "/" + _letterale(nome))
            os.rename(os.path.join(tmp, nome), dest)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        return dest


def _letterale(nome):
    """restic legge * ? [ come jolly: qui il nome è un nome."""
    return "".join("\\" + c if c in "\\*?[" else c for c in nome)


def sul_disco(dove):
    """La cartella delle copie sul disco esterno."""
    return cartella_mocha(dove, "Custodia Mocha")


def nome_libero(cartella, nome):
    if not os.path.lexists(os.path.join(cartella, nome)):
        return os.path.join(cartella, nome)
    base, est = os.path.splitext(nome)
    n = 1
    while True:
        p = os.path.join(cartella, f"{base} ({trad('ripreso')}{'' if n == 1 else ' ' + str(n)}){est}")
        if not os.path.lexists(p):
            return p
        n += 1


def frase(codice, testo):
    t = testo.lower()
    if "no space left" in t:
        return PIENO
    if "read-only file system" in t:
        return trad("Sul disco non si può scrivere")
    if "input/output error" in t or "no such device" in t:
        return trad("Il disco non risponde: forse è stato scollegato")
    return ERRORI.get(codice) or trad("Copia non riuscita")


# ---------------------------------------------------------------- insieme
def conf():
    c = core.load_json(CONF, {})
    return c if isinstance(c, dict) else {}


def collegato(c=None):
    """Il disco scelto, se è collegato adesso."""
    c = conf() if c is None else c
    return next((d for d in dischi() if d["uuid"] == c.get("disco")), None)


def copia_ora(avanza=lambda f: None):
    c = conf()
    if not c.get("disco"):
        raise Errore(trad("Custodia non è ancora accesa"))
    d = collegato(c)
    if not d:
        raise Errore(trad("Collega il disco «%s»") % c.get("nome", trad("della Custodia")))
    d = apri_disco(d)
    chiave = leggi_chiave(c["disco"])
    if not chiave:
        raise Errore(trad("Nel portafoglio non c'è la chiave: riscrivila dal foglio di recupero"))
    dep = Deposito(sul_disco(d["dove"]), chiave)
    cartelle = c.get("cartelle") or cartelle_di_serie()
    try:
        r = dep.copia(cartelle, avanza)
    except Errore as e:
        if str(e) != PIENO:
            raise
        try:
            dep.sfoltisci()
            dep._fai("prune")                                # i resti delle copie interrotte: «forget» da solo non li toglie
            r = dep.copia(cartelle, avanza)
        except Errore:
            raise Errore(trad("Il disco è pieno: libera spazio o usane uno più grande"))
    c = conf()
    c.update(ultima=int(time.time()), completa=r["completa"], saltati=r["saltati"])
    core.save_json(CONF, c)
    dep.sfoltisci()
    if time.time() - c.get("controllata", 0) > 30 * 86400:   # una volta al mese si rilegge davvero un pezzo delle copie
        dep.controlla()
        c = conf()
        c["controllata"] = int(time.time())
        core.save_json(CONF, c)
    return r


def segnala(ev):
    """Racconta all'isola a che punto è la copia (segnale sul bus della sessione)."""
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.emit_signal(None, "/org/mochaos/Custodia", "org.mochaos.Custodia", "Copia", GLib.Variant("(s)", (json.dumps(ev),)))
        bus.flush_sync(None)
    except Exception as e:
        print("custodia: isola:", type(e).__name__, file=sys.stderr)


class Blocco:
    """Una copia alla volta, chiunque la chieda (finestra, disco collegato, orario)."""
    def __enter__(self):
        import fcntl
        d = os.environ.get("XDG_RUNTIME_DIR") or core.CONF
        self.f = open(os.path.join(d, "mochaglass-custodia.lock"), "w")
        try:
            fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.f.close()
            raise Errore(trad("Un'altra copia è già in corso"))

    def __exit__(self, *_a):
        self.f.close()


def copia_e_racconta(avanza=lambda f: None, richiudi=""):
    ultimo = [0.0]

    def passo(f):
        avanza(f)
        if time.monotonic() - ultimo[0] > 0.8:
            ultimo[0] = time.monotonic()
            segnala({"fase": "corre", "p": round(f, 2)})
    with Blocco():
        segnala({"fase": "corre", "p": 0.0})
        try:
            r = copia_ora(passo)
        except Errore as e:
            segnala({"fase": "errore", "testo": str(e)})
            if richiudi:
                _udisks("unmount", richiudi)
            raise
        segnala(dict(r, fase="fatta", staccabile=bool(richiudi) and _udisks("unmount", richiudi)))
        return r


def serve_copia(c, adesso=None):
    """Una al giorno: abbastanza per non perdere lavoro, poco per non disturbare."""
    t = adesso or time.time()
    return bool(c.get("disco")) and t - c.get("ultima", 0) > 20 * 3600


def copia_da_sola():
    """Al collegamento del disco e, se resta sempre attaccato, una volta al giorno. Il disco aperto da qui si richiude."""
    d = collegato()
    if not d:
        return 0
    aperto = not d["dove"]
    c = conf()
    c["provata"] = int(time.time())
    core.save_json(CONF, c)
    apri_disco(d)
    copia_e_racconta(richiudi=d["nodo"] if aperto else "")
    return 0


def scheda(ev):
    """La copia finita, come scheda dell'isola."""
    from tools import island
    base = {"kind": "custodia", "color": "", "sempre": True, "durata": 7000, "icon": "mochaglass-custodia", "detail": "", "actions": []}
    apri = [{"id": "custodia-apri", "label": trad("Apri Custodia")}]
    if ev["fase"] == "errore":
        return dict(base, label=trad("Copia non riuscita"), sub=ev["testo"], actions=apri, durata=12000)
    if ev["fase"] == "fatta":
        n = ev["nuovi"] + ev["cambiati"]
        if not ev["completa"]:
            return dict(base, label=trad("Copia fatta, ma non tutta"), sub=trad("Alcuni file non si possono leggere"), actions=apri, durata=12000)
        return dict(base, label=trad("Copia fatta. Puoi staccare il disco") if ev.get("staccabile") else trad("Copia fatta"),
                    sub=(trad("%d file  ·  %s") % (n, island.peso(ev["scritti"]))) if n else trad("Niente di nuovo da salvare"))
    return None


def foglio(chiave, nome):
    """Il foglio di recupero in PDF, in memoria (/run): si stampa e sparisce allo spegnimento."""
    from PySide6.QtCore import QMarginsF, QRectF, Qt
    from PySide6.QtGui import QFont, QPageLayout, QPageSize, QPainter, QPdfWriter
    p = os.path.join(os.environ.get("XDG_RUNTIME_DIR", tempfile.gettempdir()), trad("Foglio di recupero Custodia") + ".pdf")
    if os.path.lexists(p):
        os.remove(p)
    os.close(os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    w = QPdfWriter(p)
    w.setTitle(trad("Custodia: foglio di recupero"))
    w.setResolution(150)
    w.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(20, 20, 20, 20), QPageLayout.Millimeter))
    q = QPainter(w)
    y, largo = 0, w.width()
    g = chiave.split("-")
    for testo, punti, tipo, peso, dopo in (
            (trad("Custodia: foglio di recupero"), 22, "Inter", QFont.Bold, 40),
            (trad("Disco: %s  ·  %s") % (nome, time.strftime(trad("%d/%m/%Y"))), 12, "Inter", QFont.Normal, 60),
            ("-".join(g[:4]) + "-\n" + "-".join(g[4:]), 22, "JetBrains Mono", QFont.Bold, 60),
            (trad("Questa chiave apre le tue copie. Senza, i file salvati non si leggono più: non può recuperarla nessuno. "
             "Tieni il foglio lontano dal disco."), 12, "Inter", QFont.Normal, 30),
            (trad("Su un altro PC con Mocha OS: collega il disco, apri Custodia e scrivi la chiave.\n"
             "Su un PC qualsiasi: programma restic, cartella «%s» del disco.") % os.path.basename(sul_disco((collegato(conf()) or {}).get("dove") or "")), 12, "Inter", QFont.Normal, 0)):
        q.setFont(QFont(tipo, punti, peso))
        r = q.drawText(QRectF(0, y, largo, 2000), Qt.TextWordWrap, testo)
        y += r.height() + dopo
    q.end()
    return p


# ---------------------------------------------------------------- finestra
def finestra(percorso=""):
    from PySide6.QtCore import QObject, Signal, Slot

    class Api(QObject):
        stato = Signal("QVariantMap")
        avanza = Signal(float)
        esito = Signal(str, bool)
        chiave = Signal(str)                                 # appena creata: da mostrare una volta e stampare
        giorni = Signal("QVariantList")
        dentro = Signal(str, "QVariantList")
        versioni = Signal("QVariantList")

        def __init__(self):
            super().__init__()
            self._chiave = self._nome = ""
            self._occupato = threading.Lock()

        def _in_fondo(self, fn, zitto=False):
            def giro():
                with self._occupato:
                    try:
                        fn()
                    except Errore as e:
                        self.esito.emit(str(e), False)
                    except Exception as e:
                        print("custodia:", type(e).__name__, e, file=sys.stderr, flush=True)
                        self.esito.emit(trad("Qualcosa non è andato"), False)
            threading.Thread(target=giro, daemon=True).start()

        def _dep(self):
            c = conf()
            d = collegato(c)
            if not d:
                raise Errore(trad("Collega il disco «%s»") % c.get("nome", trad("della Custodia")))
            d = apri_disco(d)
            k = leggi_chiave(c["disco"])
            if not k:
                raise Errore(trad("Nel portafoglio non c'è la chiave: spegni Custodia e riaccendila col foglio di recupero"))
            return Deposito(sul_disco(d["dove"]), k)

        def _stato(self):
            c = conf()
            lst = dischi()
            for d in lst:
                d["custodia"] = bool(d["dove"]) and os.path.isfile(os.path.join(sul_disco(d["dove"]), "config"))
                d["spazio"] = "" if not d["dove"] else trad("%d GB liberi") % (d["libero"] // 10**9) if d["libero"] >= 10**9 else trad("%d MB liberi") % (d["libero"] // 10**6)
            self.stato.emit({"accesa": bool(c.get("disco")), "nome": c.get("nome", ""), "ultima": c.get("ultima", 0) * 1000,
                             "completa": c.get("completa", True), "collegato": any(d["uuid"] == c.get("disco") for d in lst), "dischi": lst,
                             "cartelle": [os.path.basename(x) for x in (c.get("cartelle") or cartelle_di_serie()) if "/.config/" not in x]})

        @Slot(result=str)
        def percorso(self):
            return percorso

        @Slot()
        def leggi(self):
            threading.Thread(target=self._stato, daemon=True).start()

        @Slot(str, str)
        def accendi(self, uuid, chiave):
            """chiave vuota = Custodia nuova; altrimenti si riapre quella che è già sul disco."""
            def fai():
                d = next((x for x in dischi() if x["uuid"] == uuid), None)
                if not d:
                    raise Errore(trad("Il disco non c'è più"))
                d = apri_disco(d)
                k = pulisci_chiave(chiave) if chiave else nuova_chiave()
                dep = Deposito(sul_disco(d["dove"]), k)
                if chiave:
                    dep.giorni()                             # la chiave giusta apre, quella sbagliata lo dice qui
                elif dep.esiste():
                    self._stato()                            # adesso il disco è aperto: l'elenco mostra «Riapri»
                    raise Errore(trad("Su questo disco c'è già una Custodia: serve la sua chiave"))
                if not salva_chiave(uuid, k):                # prima la chiave al sicuro, poi il deposito
                    raise Errore(trad("Il portafoglio non ha salvato la chiave: sbloccalo e riprova"))
                if not chiave:
                    try:
                        dep.crea()
                    except OSError:
                        raise Errore(trad("Sul disco non si può scrivere"))
                core.save_json(CONF, {"disco": uuid, "nome": d["nome"], "cartelle": cartelle_di_serie(), "ultima": 0})
                self._chiave, self._nome = k, d["nome"]
                if not chiave:
                    self.chiave.emit(k)
                self._stato()
            self._in_fondo(fai)

        @Slot()
        def spegni(self):
            """Smette di copiare. Le copie sul disco e la chiave nel portafoglio restano."""
            if os.path.exists(CONF):
                os.remove(CONF)
            self.leggi()

        @Slot()
        def stampa(self):
            if self._chiave:
                subprocess.Popen(["xdg-open", foglio(self._chiave, self._nome)], start_new_session=True)

        @Slot()
        def rivediChiave(self):
            def fai():
                c = conf()
                self._chiave, self._nome = leggi_chiave(c.get("disco", "")), c.get("nome", "")
                if not self._chiave:
                    raise Errore(trad("Nel portafoglio non c'è la chiave"))
                self.chiave.emit(self._chiave)
            self._in_fondo(fai)

        @Slot()
        def copia(self):
            def fai():
                try:
                    r = copia_e_racconta(self.avanza.emit)
                finally:
                    self.avanza.emit(-1.0)
                self.esito.emit(trad("Copia fatta") if r["completa"] else trad("Copia fatta, ma alcuni file non si possono leggere"), r["completa"])
                self._stato()
                self.giorni.emit(self._dep().giorni())
            self._in_fondo(fai)

        @Slot()
        def leggiGiorni(self):
            self._in_fondo(lambda: self.giorni.emit(self._dep().giorni()))

        @Slot(str, str)
        def apri(self, ident, cartella):
            self._in_fondo(lambda: self.dentro.emit(cartella, self._dep().dentro(ident, cartella)))

        @Slot(str)
        def leggiVersioni(self, p):
            self._in_fondo(lambda: self.versioni.emit(self._dep().versioni(p)))

        @Slot(str, str)
        def riprendi(self, ident, p):
            def fai():
                nuovo = self._dep().riprendi(ident, p)
                self.esito.emit(trad("Ripreso: ") + os.path.basename(nuovo), True)
                subprocess.Popen(["dolphin", "--select", nuovo], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self._in_fondo(fai)

    return core.run("Custodia", Api())


def main(cmd, args):
    cosa = args[0] if args else ""
    if cosa in ("copia", "auto"):
        if cosa == "auto" and not serve_copia(conf()):
            return 0
        try:
            if cosa == "auto":
                return copia_da_sola()
            print(json.dumps(copia_e_racconta(), ensure_ascii=False))
        except Errore as e:
            print(e, file=sys.stderr)
            return 1
        return 0
    if cosa == "stato":
        c = conf()
        print(json.dumps({"accesa": bool(c.get("disco")), "collegato": bool(collegato(c)), "ultima": c.get("ultima", 0)}, ensure_ascii=False))
        return 0
    return finestra(os.path.abspath(args[1]) if cosa == "versioni" and len(args) > 1 else "")
