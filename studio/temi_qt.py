"""Oggetto QML `temi`: pagina Temi, forme delle icone e colorazioni degli sfondi (logica in mochaglass-accent/temi.py)."""
import json
import os
import re
import subprocess
import sys
import threading

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot

ACC = os.path.expanduser("~/.local/share/mochaglass-accent")
MOTORE = os.path.join(ACC, "temi.py")
SUONI = [os.path.expanduser("~/.local/share/sounds"), "/usr/share/sounds"]
NOMI_SUONI = {"vetro": "Vetro", "ceramica": "Ceramica", "gocce": "Gocce", "legno": "Legno", "onda": "Onda",
              "carillon": "Carillon", "geometrico": "Geometrico"}
if ACC not in sys.path:
    sys.path.append(ACC)
import colorazioni  # noqa: E402
import forme  # noqa: E402
import temi as motore  # noqa: E402

COLORI = motore.COLORI


def leggi_nome(path):
    """«Mocha OS - Lago all alba (esteso).png» -> ("Lago all alba", "esteso"); ("", "") se non e' un nostro sfondo."""
    m = re.fullmatch(r"Mocha OS - ([^()]+?)(?: \((esteso|verticale)\))?\.(?:png|jpg)", os.path.basename(path or ""))
    ok = m and os.path.dirname(os.path.abspath(path)) == colorazioni.ORIGINALI and m.group(1) in colorazioni.LUCI
    return (m.group(1), m.group(2) or "normale") if ok else ("", "")


def applica_coppia(mode, scelta):
    """In un processo a parte: temi.py usa piu' processi, che non devono ripartire dalla finestra di Studio."""
    r = subprocess.run([sys.executable, MOTORE, "sfondi", mode, json.dumps(scelta, ensure_ascii=False)],
                       capture_output=True, text=True, timeout=300)
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["temi.py non risponde"])[-1])
    return True


def tinta_esempio(colore):
    _, h, _ = colorazioni.COLORI[colore]
    return "" if h is None else "#%02x%02x%02x" % tuple(round(v * 255) for v in colorazioni.in_rgb(.76, .11, h))


class TemiBackend(QObject):
    cambiato = Signal()
    colorato = Signal(str, str, str, str)                 # sfondo originale, colore, momento, file («» se non riesce)
    _riga = Signal(str)
    _fine = Signal(bool, str)
    _foto_fine = Signal(bool)

    def __init__(self, studio=None, sfondi=None):
        super().__init__()
        self._studio, self._sfondi = studio, sfondi
        self._foto, self._icone, self._app = {}, "", []
        self._pronte = False                              # True mentre arrivano, e quando ci sono
        self._foto_fallite = False
        self._busy, self._su, self._messaggio, self._errore = False, "", "", False
        self._stato = motore.leggi()
        self._riga.connect(self._leggi_riga)
        self._fine.connect(self._finito)
        self._foto_fine.connect(self._anteprime_finite)
        if sfondi:
            sfondi.screensChanged.connect(self.cambiato)  # sfondo scelto a mano: il tema non e' piu' «In uso»
        self._zitto = QTimer(self, singleShot=True, interval=5000)
        self._zitto.timeout.connect(self._basta)

    # ---- anteprime: si preparano la prima volta che si apre la pagina
    @Slot()
    def prepara(self):
        self._stato = motore.leggi()
        self.cambiato.emit()
        if self._pronte:
            return
        self._pronte, self._foto_fallite = True, False
        self.cambiato.emit()
        threading.Thread(target=self._anteprime, daemon=True).start()

    def _anteprime(self):
        try:
            p = subprocess.Popen(["nice", sys.executable, MOTORE, "anteprime"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            for r in p.stdout:
                self._riga.emit(r)
            self._foto_fine.emit(p.wait() == 0)
        except OSError:
            self._foto_fine.emit(False)

    def _anteprime_finite(self, ok):
        self._pronte, self._foto_fallite = ok, not ok
        if ok:                                            # con calma, gli sfondi veri: applicare un tema sara' svelto
            subprocess.Popen(["nice", "-n", "19", sys.executable, MOTORE, "scorta"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        self.cambiato.emit()

    @Property(str, notify=cambiato)
    def attesa(self):
        """Che cosa dire al posto delle miniature che mancano."""
        if self._foto_fallite:
            return "Miniatura non riuscita. Premi «Riprova» in basso."
        return "Preparo la miniatura…"

    @Property(bool, notify=cambiato)
    def fallite(self):
        return self._foto_fallite

    def _leggi_riga(self, r):
        try:
            d = json.loads(r)
        except ValueError:
            return
        if "icone" in d:
            self._icone, self._app = d["icone"], d["app"]
        else:
            self._foto[d["tema"], d["momento"]] = "file://" + d["file"]
        self.cambiato.emit()

    @Property("QVariantList", notify=cambiato)
    def elenco(self):
        return [dict(id=t["id"], nome=t["nome"], frase=t["frase"], accenti=t["accento"], forma=t["forma"],
                     formaNome=forme.FORME[t["forma"]][0], suoni=t["suoni"], suoniNome=NOMI_SUONI[t["suoni"]],
                     giorno=self._foto.get((t["id"], "giorno"), ""), notte=self._foto.get((t["id"], "notte"), ""))
                for t in motore.temi()]

    @Property(str, notify=cambiato)
    def attivo(self):
        """Il tema in uso; «» se dopo lo sfondo e' stato scelto a mano, cosi' lo si puo' riapplicare."""
        st = self._stato
        attuali = {str(s["id"]): s["image"] for s in (self._sfondi.screens if self._sfondi else [])}
        return "" if not st or motore.cambiato_a_mano(st, attuali) else st["tema"]

    @Property(bool, notify=cambiato)
    def tornabile(self):
        return bool(self._stato)

    @Property(str, notify=cambiato)
    def momento(self):
        return self._stato.get("momento", "")

    @Property(bool, notify=cambiato)
    def busy(self):
        return self._busy

    @Property(str, notify=cambiato)
    def inCorso(self):                                    # noqa: N802 (nome QML): id del tema che si sta applicando
        return self._su

    @Property(str, notify=cambiato)
    def messaggio(self):
        return self._messaggio

    @Property(bool, notify=cambiato)
    def errore(self):
        return self._errore

    # ---- applicare e tornare indietro
    @Slot(str)
    def applica(self, ident):
        self._lancia(ident, "applica", ident)

    @Slot()
    def togli(self):
        self._lancia("", "togli")

    def _lancia(self, su, *args):
        if self._busy:
            return
        self._busy, self._su, self._errore = True, su, False
        self._zitto.stop()
        self._messaggio = "Preparo…" if su else "Rimetto tutto com'era…"
        self.cambiato.emit()

        def lavoro():
            try:
                r = subprocess.run([sys.executable, MOTORE, *args], capture_output=True, text=True, timeout=400)
                righe = (r.stdout if r.returncode == 0 else r.stderr).strip().splitlines()
                self._fine.emit(r.returncode == 0, righe[-1] if righe else "")
            except (OSError, subprocess.SubprocessError) as e:
                self._fine.emit(False, str(e))
        threading.Thread(target=lavoro, daemon=True).start()

    def _finito(self, ok, riga):
        self._busy, self._su, self._errore = False, "", not ok
        self._stato = motore.leggi()
        if ok:
            self._zitto.start()
        self._messaggio = riga + "." if ok else "Il tema non è cambiato (%s). Riprova tra poco." % riga
        if self._studio:
            self._studio.ricarica(list(motore.VALORI))    # valori cambiati dal motore, fuori da questa finestra
        if self._sfondi:
            self._sfondi.refresh()
        self.cambiato.emit()

    def _basta(self):
        self._messaggio = ""
        self.cambiato.emit()

    @Slot(str)
    def suona(self, timbro):
        """Un assaggio dei suoni del tema: messaggio e promemoria."""
        t = motore.tema_suoni(timbro)
        for d in SUONI:
            f = os.path.join(d, t, "stereo", "mocha-reminder.oga")
            if os.path.exists(f):
                subprocess.Popen(["pw-play", "--media-role", "Notification", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 start_new_session=True)
                return

    # ---- forme
    @Property("QVariantList", constant=True)
    def forme(self):
        return [dict(id=k, nome=v[0]) for k, v in forme.FORME.items()]

    @Slot(str, float, result="QVariantList")
    def raggi(self, forma, raggio):
        return forme.raggi(forma if forma in forme.FORME else "squircle", raggio)[::3]

    @Property("QVariantList", notify=cambiato)
    def appProva(self):                                   # noqa: N802
        return self._app

    @Slot(str, str, result=str)
    def tessera(self, forma, app):
        return "file://%s/%s/%s.png" % (self._icone, forma if forma in forme.FORME else "squircle", app) if self._icone else ""

    # ---- colorazioni degli sfondi
    @Property("QVariantList", constant=True)
    def colori(self):
        return [dict(id=k, nome=v[0], tinta=tinta_esempio(k)) for k, v in colorazioni.COLORI.items()]

    @Slot(str, result=str)
    def momentoDi(self, path):                            # noqa: N802
        """Il momento dell'immagine originale; «» se quello sfondo non ha altre colorazioni."""
        return colorazioni.momento_originale(leggi_nome(path)[0])

    @Slot(result=str)
    def adesso(self):
        """«giorno» o «notte»: quello che i temi userebbero in questo momento."""
        _, cfg, fase = motore._giornata()
        return motore.momento(cfg, fase)

    @Slot(str, str, str)
    def colora(self, path, colore, momento):
        nome, formato = leggi_nome(path)
        if not nome:
            return
        vero = momento or self.adesso()

        def lavoro():
            try:
                r = subprocess.run([sys.executable, os.path.join(ACC, "colorazioni.py"), "crea", nome, colore, vero, formato, COLORI],
                                   capture_output=True, text=True, timeout=120)
                f = r.stdout.strip()
            except (OSError, subprocess.SubprocessError):
                f = ""
            self.colorato.emit(path, colore, momento, f if os.path.isfile(f) else "")
        threading.Thread(target=lavoro, daemon=True).start()
