"""Chiavetta USB: scheda con Apri, Importa foto (in Immagini/AAAA/AAAA-MM-GG) ed Espelli."""
import datetime
import os
import shutil
import subprocess
import threading
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import cartella, trad  # noqa: E402

PHOTO = {"jpg", "jpeg", "png", "heic", "heif", "webp", "dng", "cr2", "cr3", "nef", "arw", "raf", "orf", "rw2",
         "mp4", "mov", "m4v"}


def photo_files(root, limit=20000):
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("System Volume Information", "$RECYCLE.BIN")]
        for f in files:
            if f.rsplit(".", 1)[-1].lower() in PHOTO and not f.startswith("."):
                out.append(os.path.join(d, f))
                if len(out) >= limit:
                    return out
    return out


def taken(path):
    """Data di scatto (EXIF) oppure data del file."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            ex = im.getexif()
            raw = ex.get_ifd(0x8769).get(36867) or ex.get(306)
            if raw:
                return datetime.datetime.strptime(str(raw)[:19], "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return datetime.datetime.fromtimestamp(os.path.getmtime(path))


def plan_import(files, dest_root, date_of=taken):
    """[(sorgente, destinazione)] saltando i file gia' importati (stesso nome e dimensione)."""
    out = []
    for f in files:
        d = date_of(f)
        folder = os.path.join(dest_root, d.strftime("%Y"), d.strftime("%Y-%m-%d"))
        target = os.path.join(folder, os.path.basename(f))
        if os.path.exists(target) and os.path.getsize(target) == os.path.getsize(f):
            continue
        n = 2
        base, ext = os.path.splitext(target)
        while os.path.exists(target):
            target = "%s (%d)%s" % (base, n, ext)
            n += 1
        out.append((f, target))
    return out


def device_label(root):
    return os.path.basename(root.rstrip("/")) or trad("Chiavetta USB")


def espelli(root):
    """Chiude tutte le parti del disco e lo prepara allo stacco (UDisks, senza bisogno di gvfs). -> riuscito"""
    from gi.repository import Gio, GLib
    U = "org.freedesktop.UDisks2"
    nodo = subprocess.run(["findmnt", "-no", "SOURCE", "--mountpoint", root], capture_output=True, text=True, timeout=10).stdout.strip()
    if not nodo:
        return False
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

    def chiama(ogg, ifc, met, arg, attesa=120000):
        return bus.call_sync(U, ogg, ifc, met, arg, None, Gio.DBusCallFlags.NONE, attesa, None)
    vuoto = GLib.Variant("(a{sv})", ({},))
    try:
        tutti = chiama("/org/freedesktop/UDisks2", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None).unpack()[0]
        testo = lambda b: bytes(b).rstrip(b"\0").decode(errors="replace")
        mio = next(o for o, i in tutti.items() if testo(i.get(U + ".Block", {}).get("Device", [])) == os.path.realpath(nodo))
        disco = tutti[mio][U + ".Block"]["Drive"]
        for o, i in tutti.items():
            if i.get(U + ".Block", {}).get("Drive") == disco and i.get(U + ".Filesystem", {}).get("MountPoints"):
                chiama(o, U + ".Filesystem", "Unmount", vuoto)
    except (GLib.Error, StopIteration, KeyError):
        return False
    d = tutti.get(disco, {}).get(U + ".Drive", {})
    try:
        if d.get("Ejectable"):
            chiama(disco, U + ".Drive", "Eject", vuoto)
        elif d.get("CanPowerOff"):
            chiama(disco, U + ".Drive", "PowerOff", vuoto)
    except GLib.Error:
        pass                                                 # è già chiuso: si può staccare lo stesso
    return True


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot, Signal, Property
    import core
    root = args[0] if args else ""
    if not os.path.isdir(root):
        return 1
    pics = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip() or \
        cartella("PICTURES", trad("Immagini"))

    class Api(QObject):
        progress = Signal(int, int)
        done = Signal(str)

        def __init__(self):
            super().__init__()
            self._photos = None

        @Slot(result="QVariantMap")
        def info(self):
            st = shutil.disk_usage(root)
            return {"name": device_label(root), "root": root, "used": st.used, "total": st.total}

        @Slot(result=bool)
        def collegata(self):
            return os.path.ismount(root)

        @Slot(result=int)
        def photoCount(self):
            if self._photos is None:
                self._photos = photo_files(root)
            return len(self._photos)

        @Slot()
        def open(self):
            subprocess.Popen(["dolphin", root])

        @Slot()
        def importPhotos(self):
            def work():
                plan = plan_import(self._photos or photo_files(root), pics)
                for i, (src, dst) in enumerate(plan):
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    self.progress.emit(i + 1, len(plan))
                self.done.emit(trad("%d foto importate in %s") % (len(plan), os.path.basename(pics)) if plan
                               else trad("Tutte le foto erano già importate"))
            threading.Thread(target=work, daemon=True).start()

        @Slot(result=str)
        def eject(self):
            if espelli(root):
                core.notify(trad("Puoi scollegare la chiavetta"), device_label(root) + trad(" è stata espulsa in sicurezza."),
                            "media-eject")
                return ""
            return trad("Non riesco a espellerla: chiudi i file aperti e riprova.")

    return core.run("Usb", Api(), layer=True)
