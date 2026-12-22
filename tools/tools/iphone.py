"""Foto dell'iPhone col cavo: importa solo le nuove, in Immagini/iPhone/ANNO/MESE.

  mt.py foto-iphone            la scheda (compare da sola quando colleghi l'iPhone)

Dall'iPhone si legge soltanto: niente viene scritto o cancellato sul telefono. Una foto conta come importata
solo quando la copia è completa, e resta «già importata» anche se poi sul PC la sposti o la cancelli.
"""
import ctypes as C
import datetime
import hashlib
import os
import shutil
import subprocess
import threading

import core

FOTO = {"heic", "heif", "jpg", "jpeg", "png", "dng", "gif", "webp", "mov", "mp4", "m4v"}
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
STATO = os.path.join(core.STATE, "iphone-importate.json")
PEZZO = 1 << 20


class Attesa(Exception):
    """Il telefono c'è ma non si lascia ancora leggere: la frase dice cosa fare."""


class Staccato(Exception):
    pass


# ---------------------------------------------------------------- lettura dal cavo (libimobiledevice)
class Cavo:
    """La cartella DCIM dell'iPhone, in sola lettura."""
    def __init__(self):
        try:
            self.l = C.CDLL("libimobiledevice-1.0.so.6")
        except OSError:
            raise Staccato("Manca la libreria per leggere l'iPhone")
        self.l.afc_file_read.argtypes = [C.c_void_p, C.c_uint64, C.c_char_p, C.c_uint32, C.POINTER(C.c_uint32)]
        self.l.afc_file_close.argtypes = [C.c_void_p, C.c_uint64]
        self.l.afc_file_open.argtypes = [C.c_void_p, C.c_char_p, C.c_int, C.POINTER(C.c_uint64)]
        for f in ("afc_read_directory", "afc_get_file_info"):
            getattr(self.l, f).argtypes = [C.c_void_p, C.c_char_p, C.POINTER(C.POINTER(C.c_char_p))]
        self.l.afc_dictionary_free.argtypes = [C.POINTER(C.c_char_p)]
        for f in ("afc_client_free", "idevice_free", "lockdownd_client_free"):
            getattr(self.l, f).argtypes = [C.c_void_p]
        self.l.idevice_get_udid.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
        self.l.lockdownd_get_device_name.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
        self.l.lockdownd_client_new_with_handshake.argtypes = [C.c_void_p, C.POINTER(C.c_void_p), C.c_char_p]
        self.l.afc_client_start_service.argtypes = [C.c_void_p, C.POINTER(C.c_void_p), C.c_char_p]
        self.dev, self.afc = C.c_void_p(), C.c_void_p()
        if self.l.idevice_new_with_options(C.byref(self.dev), None, 2) != 0:            # 2 = solo col cavo
            raise Staccato("Collega l'iPhone col cavo")
        lock = C.c_void_p()
        e = self.l.lockdownd_client_new_with_handshake(self.dev, C.byref(lock), b"mocha")
        if e != 0:
            self.chiudi()
            raise Attesa({-17: "Sblocca l'iPhone", -18: "Sull'iPhone hai scelto di non autorizzare: scollega e ricollega il cavo",
                          -19: "Sull'iPhone tocca «Autorizza» e scrivi il codice"}.get(e, "Sblocca l'iPhone e tocca «Autorizza»"))
        s = C.c_char_p()
        self.nome = s.value.decode(errors="replace") if self.l.lockdownd_get_device_name(lock, C.byref(s)) == 0 and s.value else "iPhone"
        self.l.lockdownd_client_free(lock)
        u = C.c_char_p()
        self.l.idevice_get_udid(self.dev, C.byref(u))
        self.ident = hashlib.sha256(u.value or b"").hexdigest()[:16]                    # mai il numero vero del telefono
        if self.l.afc_client_start_service(self.dev, C.byref(self.afc), b"mocha") != 0:
            self.chiudi()
            raise Attesa("Sblocca l'iPhone")

    def _lista(self, fn, p):
        r = C.POINTER(C.c_char_p)()
        if getattr(self.l, fn)(self.afc, p.encode(), C.byref(r)) != 0 or not r:
            return None
        out, i = [], 0
        while r[i]:
            out.append(r[i].decode(errors="surrogateescape"))
            i += 1
        self.l.afc_dictionary_free(r)
        return out

    def elenco(self):
        """[{p, peso, quando}] di foto e video."""
        out = []
        cartelle = self._lista("afc_read_directory", "/DCIM")
        if cartelle is None:
            raise Attesa("Sblocca l'iPhone")
        for c in cartelle:
            if c.startswith("."):
                continue
            for f in self._lista("afc_read_directory", "/DCIM/" + c) or []:
                if f.startswith(".") or f.rsplit(".", 1)[-1].lower() not in FOTO:
                    continue
                p = "/DCIM/%s/%s" % (c, f)
                i = self._lista("afc_get_file_info", p) or []
                d = dict(zip(i[::2], i[1::2]))
                if d.get("st_ifmt") == "S_IFREG":
                    out.append({"p": p, "peso": int(d.get("st_size", 0)), "quando": int(d.get("st_birthtime") or d.get("st_mtime") or 0) / 1e9})
        return out

    def leggi(self, p):
        """I pezzi del file. Se il cavo si stacca: Staccato."""
        h = C.c_uint64()
        if self.l.afc_file_open(self.afc, p.encode(errors="surrogateescape"), 1, C.byref(h)) != 0:
            raise Staccato("Non riesco a leggere dall'iPhone")
        buf, n = C.create_string_buffer(PEZZO), C.c_uint32()
        try:
            while True:
                if self.l.afc_file_read(self.afc, h, buf, PEZZO, C.byref(n)) != 0:
                    raise Staccato("L'iPhone si è scollegato")
                if n.value == 0:
                    return
                yield buf.raw[:n.value]
        finally:
            self.l.afc_file_close(self.afc, h)

    def chiudi(self):
        if self.afc:
            self.l.afc_client_free(self.afc)
            self.afc = C.c_void_p()
        if self.dev:
            self.l.idevice_free(self.dev)
            self.dev = C.c_void_p()


# ---------------------------------------------------------------- cosa è nuovo, dove va
def firma(f):
    return "%s|%d|%d" % (f["p"], f["peso"], int(f["quando"]))


def nuove(elenco, fatte):
    return sorted((f for f in elenco if firma(f) not in fatte), key=lambda f: f["quando"])


def cartella(radice, quando):
    d = datetime.datetime.fromtimestamp(quando) if quando > 0 else datetime.datetime.now()
    return os.path.join(radice, "iPhone", str(d.year), "%02d %s" % (d.month, MESI[d.month - 1]))


def destinazione(dove, nome, peso):
    """(percorso, c'è già): IMG_0001 torna uguale dopo 9999 foto, quindi stesso nome non vuol dire stessa foto."""
    base, est = os.path.splitext(os.path.basename(nome))
    n, p = 1, os.path.join(dove, base + est)
    while os.path.lexists(p):
        if os.path.isfile(p) and os.path.getsize(p) == peso:
            return p, True
        n += 1
        p = os.path.join(dove, "%s (%d)%s" % (base, n, est))
    return p, False


def memoria(ident):
    d = core.load_json(STATO, {})
    return set(d.get(ident, [])) if isinstance(d, dict) else set()


def ricorda(ident, fatte):
    d = core.load_json(STATO, {})
    d = d if isinstance(d, dict) else {}
    d[ident] = sorted(fatte)
    os.makedirs(os.path.dirname(STATO), exist_ok=True)
    core.save_json(STATO, d)


def importa(fonte, lista, radice, avanza=lambda i, n: None, fermo=lambda: False):
    """Copia le foto della lista. -> percorsi arrivati. Ogni foto finita si ricorda subito: se il cavo si stacca si riprende da lì."""
    serve = sum(f["peso"] for f in lista)
    os.makedirs(radice, exist_ok=True)
    if shutil.disk_usage(radice).free < serve + 500_000_000:
        raise OSError("Non c'è abbastanza spazio sul PC")
    fatte, out = memoria(fonte.ident), []
    try:
        for i, f in enumerate(lista):
            if fermo():
                break
            dove = cartella(radice, f["quando"])
            os.makedirs(dove, exist_ok=True)
            dest, gia = destinazione(dove, f["p"], f["peso"])
            if not gia:
                tmp = dest + ".part"
                try:
                    with open(tmp, "wb") as fh:
                        for pezzo in fonte.leggi(f["p"]):
                            fh.write(pezzo)
                    if os.path.getsize(tmp) != f["peso"]:
                        raise Staccato("L'iPhone si è scollegato")
                    if f["quando"] > 0:
                        os.utime(tmp, (f["quando"], f["quando"]))
                    os.rename(tmp, dest)
                finally:
                    if os.path.exists(tmp):
                        os.remove(tmp)
                out.append(dest)
            fatte.add(firma(f))
            if i % 25 == 24:
                ricorda(fonte.ident, fatte)
            avanza(i + 1, len(lista))
    finally:
        ricorda(fonte.ident, fatte)
    return out


def legge_heic():
    """Questo PC sa aprire le HEIC? Senza il codec libero (libheif-freeworld) no."""
    r = subprocess.run(["magick", "-list", "format"], capture_output=True, text=True)
    return any(x.split()[:1] and x.split()[0].rstrip("*") == "HEIC" and " r" in x for x in r.stdout.splitlines())


def main(cmd, args):
    from PySide6.QtCore import QObject, Signal, Slot
    radice = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip() or os.path.join(core.HOME, "Immagini")

    class Api(QObject):
        stato = Signal("QVariantMap")
        avanza = Signal(int, int)
        finito = Signal(str, bool)

        def __init__(self):
            super().__init__()
            self.fonte, self.lista, self.stop, self.ultima = None, [], False, radice

        @Slot(result=bool)
        def daSola(self):
            return args[:1] == ["auto"]

        @Slot()
        def cerca(self):
            def giro():
                import time
                fine = time.monotonic() + 150
                while time.monotonic() < fine and not self.stop:
                    try:
                        self.fonte = Cavo()
                        tutte = self.fonte.elenco()
                        self.lista = nuove(tutte, memoria(self.fonte.ident))
                        self.stato.emit({"pronto": True, "nome": self.fonte.nome, "nuove": len(self.lista), "tutte": len(tutte),
                                         "peso": sum(f["peso"] for f in self.lista), "prima": len(tutte) == len(self.lista)})
                        return
                    except Attesa as e:
                        if self.fonte:
                            self.fonte.chiudi()
                            self.fonte = None
                        self.stato.emit({"pronto": False, "frase": str(e), "via": False})
                    except Staccato as e:
                        self.stato.emit({"pronto": False, "frase": str(e), "via": True})
                    time.sleep(2)
                self.stato.emit({"pronto": False, "frase": "", "via": True, "basta": True})
            threading.Thread(target=giro, daemon=True).start()

        @Slot(bool)
        def importaFoto(self, tutte):
            """tutte=False: solo quelle dell'ultimo mese; le più vecchie si segnano come già viste solo se si chiede."""
            lst = self.lista
            if not tutte:
                import time
                lst = [f for f in lst if f["quando"] > time.time() - 31 * 86400]

            def lavora():
                try:
                    out = importa(self.fonte, lst, radice, self.avanza.emit, lambda: self.stop)
                    if out:
                        self.ultima = os.path.dirname(out[-1])
                    self.finito.emit("%d foto e video importati" % len(out) if len(out) != 1 else "1 importata", True) if out else \
                        self.finito.emit("Le avevi già tutte", True)
                except (Staccato, OSError) as e:
                    self.finito.emit(str(e) if isinstance(e, Staccato) or not e.errno else "Non riesco a scrivere in Immagini", False)
            threading.Thread(target=lavora, daemon=True).start()

        @Slot()
        def apri(self):
            subprocess.Popen(["dolphin", self.ultima], start_new_session=True)

        @Slot()
        def ferma(self):
            self.stop = True

    if not os.environ.get("MT_SHOT") and args[:1] == ["auto"]:
        # una scheda sola, anche se il sistema annuncia il telefono più volte
        import fcntl
        main.blocco = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mochaglass-iphone-foto.lock"), "w")
        try:
            fcntl.flock(main.blocco, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0
    if os.environ.get("MT_SHOT") and args[:1] == ["demo"]:
        Api.cerca = Slot()(lambda self: self.stato.emit({"pronto": True, "nome": "iPhone", "nuove": 38, "tutte": 900, "peso": 214_000_000, "prima": len(args) > 1}))
    return core.run("Iphone", Api(), layer=True)
