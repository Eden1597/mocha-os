"""Mocha AI e Mocha Lens: la finestra dell'assistente.

  mt.py chiedi [DOMANDA]          apre Mocha AI (con la domanda gia' inviata, se c'e')
  mt.py lens                      seleziona un pezzo di schermo e chiedi a Mocha AI cosa c'e'
  mt.py chiedi --appunti AZIONE   riassumi | traduci | correggi il testo copiato
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading

from PySide6.QtCore import QObject, Property, Signal, Slot

import core

AI_DIR = os.path.join(core.HOME, ".local/share/mochaglass-ai")
sys.path.insert(0, AI_DIR)
import ai  # noqa: E402

CLIP_PROMPTS = {
    "riassumi": "Riassumi in poche frasi il testo che ho copiato negli appunti.",
    "traduci": "Traduci in italiano il testo che ho copiato negli appunti (se è già in italiano, traducilo in inglese). Dammi solo la traduzione.",
    "correggi": "Correggi errori di ortografia e grammatica nel testo che ho copiato negli appunti. Dammi solo il testo corretto.",
}
LENS_CHIPS = [["Spiegami cosa c'è", "Spiegami in breve cosa c'è in questa immagine."],
              ["Traduci", "Traduci in italiano il testo di questa immagine."],
              ["Estrai il testo", "Trascrivi esattamente il testo di questa immagine, senza commenti."],
              ["Cos'è questo?", "Cos'è l'oggetto o il posto principale in questa immagine? Rispondi in breve."]]
HINTS = [["Non disturbare per un'ora", "Metti non disturbare"],
         ["Perché il PC è lento?", "Perché il PC è lento adesso?"],
         ["Ricordami domani alle 9…", "Ricordami domani alle 9 di "],
         ["Riassumi gli appunti", CLIP_PROMPTS["riassumi"]],
         ["Concentrazione 50 min", "Avvia una sessione di concentrazione di 50 minuti"],
         ["Abbassa la luminosità", "Abbassa la luminosità al 40%"]]


class Api(QObject):
    delta = Signal(str)
    tool = Signal(str, bool, str)
    done = Signal(str)                 # "" = tutto bene, altrimenti l'errore in italiano
    voice = Signal(str, str)           # dettatura: ascolto | livello | trascrivo | testo | errore

    def __init__(self, first="", image=""):
        super().__init__()
        self.chat = ai.make_chat()
        self._first, self._image = first, image
        self._shown = image                     # l'anteprima resta anche dopo l'invio

    @Property("QVariant", constant=True)
    def status(self):
        return ai.status()

    @Property(str, constant=True)
    def first(self):
        return self._first

    @Property(str, constant=True)
    def firstLabel(self):
        """Cosa mostrare nella chat al posto di un documento intero."""
        m = re.match(r"Questo è il contenuto del file «(.+?)»", self._first)
        return ("📄 " + m.group(1) + " — di cosa parla?") if m else ""

    @Property(str, constant=True)
    def image(self):
        return self._shown

    @Property("QVariantList", constant=True)
    def chips(self):
        return LENS_CHIPS if self._image else HINTS

    @Slot(str)
    def send(self, text):
        image, self._image = self._image, ""      # l'immagine va solo con la prima domanda

        def work():
            try:
                ai.controlla_internet()
                self.chat.send(text, image=image or None, on_text=self.delta.emit,
                               on_tool=lambda n, ok, o: self.tool.emit(n, ok, str(o)[:200]))
                self.done.emit("")
            except Exception as e:
                self.done.emit(ai.friendly_error(e))
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def dictate(self):
        """Dettatura: voce.py ascolta (registra finché parli, poi trascrive sul PC)."""
        def work():
            try:
                p = subprocess.Popen([sys.executable, os.path.join(AI_DIR, "voce.py"), "ascolta"],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                for line in p.stdout:
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    for k in ("stato", "livello", "testo", "errore"):
                        if k in d:
                            kind = d[k] if k == "stato" else k
                            self.voice.emit(kind, str(d[k]) if k != "stato" else "")
                p.wait()
            except Exception as e:
                self.voice.emit("errore", str(e))
            self.voice.emit("fine", "")
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def stopDictation(self):
        subprocess.run([sys.executable, os.path.join(AI_DIR, "voce.py"), "ferma"])

    @Slot(str)
    def sound(self, name):
        import suoni
        suoni.play(name)

    @Slot(str)
    def copy(self, text):
        subprocess.run(["wl-copy"], input=text, text=True)

    @Slot()
    def settings(self):
        subprocess.Popen(["setsid", "-f", sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-tools/mt.py"),
                          "impostazioni", "ai"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def lens_capture():
    """Selezione di un rettangolo con Spectacle; restituisce il PNG (o "" se annullata)."""
    out = os.path.join(tempfile.gettempdir(), "mocha-lens-%d.png" % os.getpid())
    subprocess.run(["spectacle", "--region", "--background", "--nonotify", "--output", out],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out if os.path.exists(out) and os.path.getsize(out) > 0 else ""


IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
MAX_CHARS = 60000


def file_text(path):
    """Testo di un documento (PDF, testo, Office) per Mocha AI; "" se non si riesce."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=30).stdout[:MAX_CHARS]
        if ext in (".docx", ".doc", ".odt", ".rtf", ".pptx", ".odp", ".xlsx", ".ods"):
            out = tempfile.mkdtemp(prefix="mocha-ai-")
            target = "csv" if ext in (".xlsx", ".ods") else "txt:Text"
            subprocess.run(["soffice", "--headless", "--convert-to", target, "--outdir", out, path],
                           capture_output=True, timeout=90)
            for f in os.listdir(out):
                with open(os.path.join(out, f), errors="ignore") as fh:
                    return fh.read()[:MAX_CHARS]
            return ""
        with open(path, errors="ignore") as fh:
            return fh.read(MAX_CHARS)
    except (OSError, subprocess.SubprocessError):
        return ""


def file_prompt(path):
    """-> (domanda, immagine)."""
    name = os.path.basename(path)
    if path.lower().endswith(IMAGE_EXT):
        return "Descrivimi questa immagine («%s») in poche frasi." % name, path
    text = file_text(path)
    if not text.strip():
        return "", ""
    return ("Questo è il contenuto del file «%s». Dimmi in breve di cosa parla e i punti importanti; "
            "poi resto a disposizione per altre domande.\n\n<file>\n%s\n</file>" % (name, text)), ""


def main(cmd, args):
    image, first = "", ""
    if args and args[0] == "--file" and len(args) > 1:
        first, image = file_prompt(args[1])
        if not first:
            subprocess.run(["notify-send", "-a", "Mocha AI", "-i", "mochaglass-ai", "Mocha AI",
                            "Non riesco a leggere il testo di «%s»." % os.path.basename(args[1])])
            return 1
        return core.run("Ai", Api(first, image))
    if cmd == "lens":
        image = lens_capture()
        if not image:
            return 0
        import suoni
        suoni.play("mocha-lens")
    elif args and args[0] == "--appunti":
        first = CLIP_PROMPTS.get(args[1] if len(args) > 1 else "", CLIP_PROMPTS["riassumi"])
    else:
        first = " ".join(args)
    try:
        return core.run("Ai", Api(first, image))
    finally:
        if image and os.path.exists(image):
            os.remove(image)
