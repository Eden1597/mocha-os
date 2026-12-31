"""Mocha AI e Mocha Lens: la finestra dell'assistente.

  mt.py chiedi [DOMANDA]          apre Mocha AI (con la domanda gia' inviata, se c'e')
  mt.py lens                      seleziona un pezzo di schermo e chiedi a Mocha AI cosa c'e'
  mt.py chiedi --appunti AZIONE   riassumi | traduci | correggi il testo copiato
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

from PySide6.QtCore import QObject, Property, QUrl, Signal, Slot

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import trad  # noqa: E402

AI_DIR = os.path.join(core.HOME, ".local/share/mochaglass-ai")
sys.path.insert(0, AI_DIR)
import ai  # noqa: E402
import azioni  # noqa: E402

CLIP_PROMPTS = {
    "riassumi": trad("Riassumi in poche frasi il testo che ho copiato negli appunti."),
    "traduci": trad("Traduci in italiano il testo che ho copiato negli appunti (se è già in italiano, traducilo in inglese). Dammi solo la traduzione."),
    "correggi": trad("Correggi errori di ortografia e grammatica nel testo che ho copiato negli appunti. Dammi solo il testo corretto."),
}
ESTRAI = trad("Trascrivi esattamente il testo di questa immagine, senza commenti.")
SERVE_IA = trad("Per questo serve un'IA collegata: le azioni pronte non leggono e non scrivono testi.")
SERVE_IA_FOTO = trad("Per questo serve un'IA collegata. Da solo posso copiare il testo dell'immagine.")
LENS_CHIPS = [[trad("Spiegami cosa c'è"), trad("Spiegami in breve cosa c'è in questa immagine.")],
              [trad("Traduci"), trad("Traduci in italiano il testo di questa immagine.")],
              [trad("Estrai il testo"), ESTRAI],
              [trad("Cos'è questo?"), trad("Cos'è l'oggetto o il posto principale in questa immagine? Rispondi in breve.")]]
HINTS = [[trad("Non disturbare per un'ora"), trad("Metti non disturbare per un'ora")],
         [trad("Perché il PC è lento?"), trad("Perché il PC è lento adesso?")],
         [trad("Ricordami domani alle 9…"), trad("Ricordami domani alle 9 di ")],
         [trad("Riassumi gli appunti"), CLIP_PROMPTS["riassumi"]],
         [trad("Concentrazione 50 min"), trad("Avvia una sessione di concentrazione di 50 minuti")],
         [trad("Abbassa la luminosità"), trad("Abbassa la luminosità al 40%")]]
CHIEDE_ELENCO = r"(?i)\s*(?:(?:che )?cosa (?:sai|puoi|so|posso) fare|(?:che|quali) azioni (?:ci sono|sai fare|conosci)|aiuto|(?:l')?elenco(?: delle azioni)?)\s*\??\s*"


class Api(QObject):
    scelta = Signal(str, str)          # domanda, opzioni in JSON [{testo, sotto, danger}]
    nonSo = Signal(str, str)           # che cosa dire, voci dell'elenco vicine in JSON [[etichetta, frase]]
    apriElenco = Signal()
    iaCambiata = Signal()
    allegatiCambiati = Signal()
    delta = Signal(str)
    risposta = Signal(str)             # quello che dice il PC da solo: testo semplice, non Markdown
    tool = Signal(str, bool, str)
    done = Signal(str)                 # "" = tutto bene, altrimenti l'errore in italiano
    voice = Signal(str, str)           # dettatura: ascolto | livello | trascrivo | testo | errore

    def __init__(self, first="", image=""):
        super().__init__()
        self.chat = ai.make_chat()
        self._first, self._image = first, image
        self._shown = image                     # l'anteprima resta anche dopo l'invio
        self._allegati, self._opzioni = [], {}
        self._numero = 0
        self._fallito = False
        self._ia = (self.ia, self.chi, ai.backend())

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
        return ("«" + m.group(1) + trad("»: di cosa parla?")) if m else ""

    @Property(str, constant=True)
    def image(self):
        return self._shown

    @Slot()
    def aggiorna(self):
        """La finestra è tornata davanti: nelle Impostazioni si può aver collegato o cambiato l'IA."""
        ora = (self.ia, self.chi, ai.backend())
        if ora != self._ia:
            self._ia = ora
            self.chat = ai.make_chat()
            self.iaCambiata.emit()

    @Property(bool, notify=iaCambiata)
    def ia(self):
        """C'è un'IA collegata? Senza, la finestra mostra subito le azioni pronte."""
        return ai.collegata(self.status)

    @Property(str, notify=iaCambiata)
    def chi(self):
        """L'IA collegata, col suo nome."""
        return ai.nome(self.status)

    @Slot()
    def nuova(self):
        """Si ricomincia da capo: conversazione, domande in sospeso e allegati."""
        self.chat = ai.make_chat()
        self._opzioni = {}
        self._allegati = []
        self._image = self._shown
        self.allegatiCambiati.emit()

    @Property("QVariantList", notify=iaCambiata)
    def chips(self):
        if self._image:
            return LENS_CHIPS if self.ia else [c for c in LENS_CHIPS if c[1] == ESTRAI]
        return HINTS if self.ia else [h for h in HINTS if h[1] not in CLIP_PROMPTS.values()]

    # ---- azioni pronte
    @Slot(str, result=str)
    def azioni(self, filtro):
        return json.dumps(azioni.elenco(filtro), ensure_ascii=False)

    @Slot(str, result=bool)
    def capisce(self, testo):
        """Il PC sa fare da solo questa frase?"""
        return bool(testo.strip()) and ai.comandi_pronti(testo)

    # ---- allegati: file trascinati nella finestra, o incollati
    @Property("QStringList", notify=allegatiCambiati)
    def allegati(self):
        return [os.path.basename(p.rstrip("/")) for p in self._allegati]

    @Slot("QVariantList")
    def allega(self, urls):
        for u in urls:
            p = u.toLocalFile() if isinstance(u, QUrl) else QUrl(str(u)).toLocalFile()
            if p and os.path.exists(p) and p not in self._allegati:
                self._allegati.append(p)
        self.allegatiCambiati.emit()

    @Slot(result=bool)
    def incollaFile(self):
        """Ctrl+V con dei file copiati in Dolphin: diventano allegati. False = si incolla il testo come sempre."""
        from PySide6.QtGui import QGuiApplication
        m = QGuiApplication.clipboard().mimeData()
        ff = [u for u in m.urls() if u.isLocalFile() and os.path.exists(u.toLocalFile())] if m and m.hasUrls() else []
        self.allega(ff)
        return bool(ff)

    @Slot(int)
    def togliAllegato(self, i):
        if 0 <= i < len(self._allegati):
            del self._allegati[i]
            self.allegatiCambiati.emit()

    def _chiedi(self, d):
        self._numero += 1
        self._opzioni[str(self._numero)] = [o["azione"] for o in d["opzioni"]]
        self.scelta.emit(d["domanda"], json.dumps({"id": str(self._numero), "righe": bool(d.get("righe")), "voci": [{k: o[k] for k in ("testo", "sotto", "danger")} for o in d["opzioni"]]}, ensure_ascii=False))

    @Slot(str, int)
    def scegli(self, ident, i):
        """La risposta a una domanda: si esegue quella voce, che può anche fare un'altra domanda."""
        voci = self._opzioni.pop(ident, [])
        if 0 <= i < len(voci):
            self._lavora(lambda: self.chat.esegui([voci[i]], on_text=self.delta.emit, on_detto=self.risposta.emit, on_tool=self._tool, on_ask=self._chiedi))

    def _tool(self, n, ok, o):
        self._fallito = self._fallito or not ok
        self.tool.emit(n, ok, str(o)[:200])

    def _rimetti(self, image, allegati):
        """La richiesta non è riuscita: immagine e file restano, così non vanno trascinati di nuovo."""
        self._image = self._image or image
        if allegati:
            self._allegati = allegati + [p for p in self._allegati if p not in allegati]
            self.allegatiCambiati.emit()

    def _lavora(self, cosa, testo="", image="", allegati=()):
        def work():
            self._fallito = False
            try:
                cosa()
                if self._fallito:
                    self._rimetti("", list(allegati))
                self.done.emit("")
            except ai.SenzaIA:
                self._rimetti(image, list(allegati))
                corto = testo if len(testo) <= 200 and testo not in CLIP_PROMPTS.values() else ""
                voci = [[trad("Estrai il testo"), ESTRAI]] if image else azioni.simili(corto) if corto else []
                self.nonSo.emit(SERVE_IA_FOTO if image else SERVE_IA if not corto else trad("Questa da solo non la so fare. Forse cercavi una di queste:") if voci
                                else trad("Questa da solo non la so fare. Prova con altre parole o guarda tutte le azioni."), json.dumps(voci, ensure_ascii=False))
                self.done.emit("")
            except Exception as e:
                self._rimetti(image, list(allegati))
                self.done.emit(str(e) if isinstance(e, azioni.NonRiuscito) else ai.friendly_error(e))
        threading.Thread(target=work, daemon=True).start()

    @Slot(str)
    def send(self, text):
        if re.fullmatch(CHIEDE_ELENCO, text):
            self.apriElenco.emit()
            self.done.emit("")
            return
        image, self._image = self._image, ""      # l'immagine va solo con la prima domanda
        allegati, self._allegati = self._allegati, []
        self.allegatiCambiati.emit()

        def cosa():
            if image and not self.ia:
                if text != ESTRAI:
                    raise ai.SenzaIA()
                import tools.island as island
                if not shutil.which("tesseract"):
                    raise azioni.NonRiuscito(trad("Per leggere il testo serve Tesseract. Lo trovi in Mocha Store."))
                t = island.leggi_testo(image)
                if not t:
                    raise azioni.NonRiuscito(trad("Qui non trovo testo da copiare."))
                self.copy(t)
                self.risposta.emit(trad("Testo copiato:\n\n") + t)
                return
            foto, domanda = image, text
            if allegati and self.ia and not ai.comandi_pronti(text):
                domanda, foto, saltati = con_allegati(text, allegati)      # all'IA serve il contenuto, non il percorso
                if saltati:
                    self.risposta.emit(trad("Non posso leggere %s: rispondo senza.") % ", ".join("«%s»" % os.path.basename(p.rstrip("/")) for p in saltati))
            self.chat.send(domanda, image=foto or None, on_text=self.delta.emit, on_detto=self.risposta.emit, on_tool=self._tool, on_ask=self._chiedi, allegati=allegati)
        self._lavora(cosa, "" if image else text, image, allegati)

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


def con_allegati(testo, percorsi):
    """-> (domanda col contenuto dei file, prima immagine, file che non si leggono: cartelle, altre immagini, archivi)."""
    foto, pezzi, saltati = "", [], []
    for p in percorsi:
        if p.lower().endswith(IMAGE_EXT) and not foto:
            foto = p
            continue
        t = file_text(p) if os.path.isfile(p) and not p.lower().endswith(IMAGE_EXT) else ""
        if not t.strip() or "\0" in t[:4000]:
            saltati.append(p)
            continue
        pezzi.append("<file nome=\"%s\">\n%s\n</file>" % (os.path.basename(p), t[:MAX_CHARS // max(1, len(percorsi))]))
    return "\n\n".join([testo] + pezzi), foto, saltati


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
        return trad("Descrivimi questa immagine («%s») in poche frasi.") % name, path
    text = file_text(path)
    if not text.strip():
        return "", ""
    return (trad("Questo è il contenuto del file «%s». Dimmi in breve di cosa parla e i punti importanti; "
            "poi resto a disposizione per altre domande.\n\n<file>\n%s\n</file>") % (name, text)), ""


def main(cmd, args):
    image, first = "", ""
    if args and args[0] == "--file" and len(args) > 1:
        first, image = file_prompt(args[1])
        if not first:
            subprocess.run(["notify-send", "-a", "Mocha AI", "-i", "mochaglass-ai", "Mocha AI",
                            trad("Non riesco a leggere il testo di «%s».") % os.path.basename(args[1])])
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
