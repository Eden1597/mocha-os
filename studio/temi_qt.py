"""Oggetto QML `temi`: pagina Temi, forme delle icone e colorazioni degli sfondi (logica in mochaglass-accent/temi.py)."""
import json
import os
import re
import subprocess
import sys
import threading

from PySide6.QtCore import QObject, Property, QTimer, QUrl, Signal, Slot
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

ACC = os.path.expanduser("~/.local/share/mochaglass-accent")
MOTORE = os.path.join(ACC, "temi.py")
SUONI = [os.path.expanduser("~/.local/share/sounds"), "/usr/share/sounds"]
NOMI_SUONI = {"vetro": trad("Vetro"), "ceramica": trad("Ceramica"), "gocce": trad("Gocce"), "legno": trad("Legno"), "onda": trad("Onda"),
              "carillon": trad("Carillon"), "geometrico": trad("Geometrico")}
if ACC not in sys.path:
    sys.path.append(ACC)
import colorazioni  # noqa: E402
import forme  # noqa: E402
import temi as motore  # noqa: E402
import temi_miei  # noqa: E402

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
    bozzaCambiata = Signal()                              # noqa: N815 (nome QML)
    provaCambiata = Signal()                              # noqa: N815
    nostriCambiati = Signal()                             # noqa: N815
    salvato = Signal()                                    # la bozza e' diventata un tema: l'editor si chiude
    _prova_pronta = Signal(int, "QVariant")
    _foto_pronta = Signal(int, str, "QVariant")
    _salvataggio = Signal(bool, str, bool)
    _eliminato = Signal(bool, str)
    _nostri_pronti = Signal("QVariant")

    def __init__(self, studio=None, sfondi=None):
        super().__init__()
        self._studio, self._sfondi = studio, sfondi
        self._foto, self._icone, self._app = {}, "", []
        self._rotti = set()                               # temi tuoi con una foto che non si apre piu'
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
        # editor dei temi tuoi
        self._bozza, self._partenza, self._prova = {}, {}, {}
        self._giro, self._gira, self._apro, self._salvo, self._avviso, self._guasto = 0, False, False, False, "", False
        self._seduta = 0                                  # cambia quando si apre o si chiude l'editor: una foto in arrivo per prima non vale piu'
        self._nostri = [dict(id=n, nome=temi_miei.nome_sfondo(n), foto="") for n in sorted(colorazioni.LUCI, key=temi_miei.nome_sfondo)]
        self._prova_pronta.connect(self._mostra_prova)
        self._foto_pronta.connect(self._metti_foto)
        self._salvataggio.connect(self._dopo_salvataggio)
        self._eliminato.connect(self._dopo_eliminazione)
        self._nostri_pronti.connect(self._mostra_nostri)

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
            return trad("Miniatura non riuscita. Premi «Riprova» in basso.")
        return trad("Preparo la miniatura…")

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
            self._foto[d["tema"], d["momento"]] = "file://" + d["file"] if d["file"] else ""
            (self._rotti.discard if d["file"] else self._rotti.add)(d["tema"])
        self.cambiato.emit()

    @Property("QVariantList", notify=cambiato)
    def elenco(self):
        return [dict(id=t["id"], nome=t["nome"], frase=t["frase"], accenti=t["accento"], forma=t["forma"],
                     formaNome=forme.FORME[t["forma"]][0], suoni=t["suoni"], suoniNome=NOMI_SUONI[t["suoni"]],
                     mio=bool(t.get("mio")), rotto=t["id"] in self._rotti, giorno=self._foto.get((t["id"], "giorno"), ""), notte=self._foto.get((t["id"], "notte"), ""))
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
        self._messaggio = trad("Preparo…") if su else trad("Rimetto tutto com'era…")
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
        self._messaggio = riga + "." if ok else trad("Il tema non è cambiato (%s). Riprova tra poco.") % riga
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
        return [dict(id=k, nome=trad(v[0]), tinta=tinta_esempio(k)) for k, v in colorazioni.COLORI.items()]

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

    # ------------------------------------------------------------------ l'editor dei temi tuoi (temi_miei.py)
    @Property("QVariantMap", notify=bozzaCambiata)
    def bozza(self):
        """Il tema che si sta facendo; vuoto = editor chiuso."""
        return self._bozza

    @Property(bool, notify=bozzaCambiata)
    def modificata(self):
        return self._bozza != self._partenza

    @Property(str, notify=bozzaCambiata)
    def avviso(self):
        return self._avviso

    @Property(bool, notify=bozzaCambiata)
    def guasto(self):
        """L'avviso dice che qualcosa non e' riuscito."""
        return self._guasto

    @Property("QVariantMap", notify=provaCambiata)
    def prova(self):
        """Com'e' la bozza: {giorno, notte: immagini, accento: [giorno, notte]}."""
        return self._prova

    @Property(bool, notify=provaCambiata)
    def provaInCorso(self):                               # noqa: N802
        return self._gira or self._apro

    @Property(bool, notify=bozzaCambiata)
    def salvo(self):
        return self._salvo

    @Property("QVariantList", notify=nostriCambiati)
    def nostri(self):
        """I nostri sfondi che sanno passare dal giorno alla notte."""
        return self._nostri

    @Property("QVariantList", constant=True)
    def suoni(self):
        return [dict(id=k, nome=v) for k, v in NOMI_SUONI.items()]

    def _apri(self, b):
        self._stato = motore.leggi()
        self._seduta += 1
        self._bozza, self._partenza, self._prova = b, dict(b), {}
        self._avviso, self._guasto, self._salvo, self._apro = "", False, False, False
        self.bozzaCambiata.emit()
        self._rifai()
        if any(not x["foto"] for x in self._nostri):
            def lavoro():
                import walls
                self._nostri_pronti.emit({x["id"]: walls.gallery_thumb(colorazioni.sorgente(x["id"])) for x in self._nostri})
            threading.Thread(target=lavoro, daemon=True).start()

    def _mostra_nostri(self, d):
        self._nostri = [dict(x, foto="file://" + d[x["id"]] if d.get(x["id"]) else "") for x in self._nostri]
        self.nostriCambiati.emit()

    @staticmethod
    def _campi(t):
        return {k: t.get(k, "") for k in ("sfondo", "colore", "foto", "altra", "momento", "fisso", "forma", "suoni")}

    @Slot()
    def nuovo(self):
        """Si parte dal tema in uso, o da Mocha: cambiare una cosa sola deve bastare."""
        tutti = motore.temi()
        t = next((x for x in tutti if x["id"] == self.attivo), None) or motore.pronti()[0]
        nomi, nome, n = {x["nome"].casefold() for x in tutti}, trad("Il mio tema"), 2
        while nome.casefold() in nomi:
            nome, n = trad("Il mio tema %d") % n, n + 1
        self._apri(dict(self._campi(t), id="", nome=nome))

    @Slot(str)
    def modifica(self, ident):
        t = next((x for x in temi_miei.tutti() if x["id"] == ident), None)
        if t:
            self._apri(dict(self._campi(t), id=ident, nome=t["nome"]))

    @Slot()
    def chiudi(self):
        self._giro += 1
        self._seduta += 1
        self._apro = False
        self._bozza, self._partenza, self._prova, self._avviso = {}, {}, {}, ""
        self.bozzaCambiata.emit()
        self.provaCambiata.emit()

    def _cambia_bozza(self, **v):
        if not self._bozza or self._salvo:
            return
        prima = self._bozza
        self._bozza = dict(prima, **v)
        if self._bozza == prima:
            return
        self._avviso, self._guasto = "", False
        self.bozzaCambiata.emit()
        if any(self._bozza[k] != prima[k] for k in ("sfondo", "colore", "foto", "altra", "momento", "fisso")):
            self._rifai()

    @Slot(str, str)
    def imposta(self, campo, valore):
        if campo in ("nome", "colore", "fisso", "forma", "suoni"):
            self._cambia_bozza(**{campo: valore})

    @Slot(str)
    def usaSfondo(self, nome):                            # noqa: N802
        self._cambia_bozza(sfondo=nome, foto="", altra="", momento="")

    @Slot()
    def scambia(self):
        """La foto di giorno passa alla notte, e viceversa."""
        if self._bozza.get("foto"):
            self._cambia_bozza(momento="notte" if self._bozza["momento"] == "giorno" else "giorno")

    @Slot()
    def ricava(self):
        """Via la seconda foto: l'altro momento torna a venire dalla prima."""
        self._cambia_bozza(altra="")

    @Slot(QUrl, str)
    def usaFoto(self, url, quale):                        # noqa: N802
        """`quale`: «foto» (tutto lo sfondo) o «altra» (solo il momento ricavato)."""
        if self._apro or self._salvo or not url.isLocalFile():
            return
        self._apro, seduta = True, self._seduta
        self._avviso, self._guasto = "", False
        self.bozzaCambiata.emit()
        self.provaCambiata.emit()

        def lavoro():
            ok, d = self._comando("foto", url.toLocalFile())
            self._foto_pronta.emit(seduta, quale, json.loads(d) if ok else d)
        threading.Thread(target=lavoro, daemon=True).start()

    def _metti_foto(self, seduta, quale, d):
        if seduta != self._seduta:
            return
        self._apro = False
        if quale == "altra" and not self._bozza["foto"]:  # intanto e' stato scelto uno sfondo nostro
            return self.provaCambiata.emit()
        if isinstance(d, str):
            self._avviso, self._guasto = d[:1].upper() + d[1:] + ".", True
            self.bozzaCambiata.emit()
            return self.provaCambiata.emit()
        if quale == "altra":
            self._cambia_bozza(altra=d["file"])
        else:
            self._cambia_bozza(foto=d["file"], altra="", momento=d["momento"], sfondo="", colore="originale")
        if d["avviso"]:
            self._avviso = d["avviso"]
            self.bozzaCambiata.emit()

    @staticmethod
    def _comando(*a):
        """temi.py in un processo a parte. -> (riuscito, ultima riga o perche' no)"""
        try:
            r = subprocess.run([sys.executable, MOTORE, *a], capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.SubprocessError):
            return False, trad("qualcosa si è fermato: riprova")
        righe = (r.stdout if r.returncode == 0 else r.stderr).strip().splitlines()
        riga = righe[-1] if righe else ""
        if r.returncode:                                  # solo le frasi scritte per chi legge, mai un errore di Python
            riga = riga[len(trad("Non riesco: ")):] if riga.startswith(trad("Non riesco: ")) else trad("qualcosa non ha funzionato: riprova")
        return r.returncode == 0, riga

    def _rifai(self):
        """L'anteprima della bozza, una alla volta: se intanto cambia ancora, si rifa' solo l'ultima."""
        self._giro += 1
        if not self._gira:
            self._lancia_prova()
        self.provaCambiata.emit()

    def _lancia_prova(self):
        self._gira, giro, testo = True, self._giro, json.dumps(self._bozza)

        def lavoro():
            ok, d = self._comando("bozza", testo)
            self._prova_pronta.emit(giro, json.loads(d) if ok else d)
        threading.Thread(target=lavoro, daemon=True).start()

    def _mostra_prova(self, giro, d):
        self._gira = False
        if self._bozza and giro != self._giro:
            self._lancia_prova()
        elif self._bozza and isinstance(d, str):
            self._avviso, self._guasto = trad("L'anteprima non è riuscita (%s).") % d, True
            self.bozzaCambiata.emit()
        elif self._bozza:
            self._prova = dict(giorno="file://" + d["giorno"], notte="file://" + d["notte"], accento=d["accento"])
        self.provaCambiata.emit()

    @Slot(bool)
    def salva(self, applica):
        if not self._bozza or self._salvo or self._busy or self._apro:
            return
        self._salvo, self._avviso, self._guasto = True, "", False
        self.bozzaCambiata.emit()
        testo = json.dumps(self._bozza)

        def lavoro():
            ok, riga = self._comando("salva", testo)
            self._salvataggio.emit(ok, riga, applica)
        threading.Thread(target=lavoro, daemon=True).start()

    def _dopo_salvataggio(self, ok, riga, applica):
        self._salvo = False
        if not ok:
            self._avviso, self._guasto = trad("Non ho salvato: ") + riga + ".", True
            return self.bozzaCambiata.emit()
        nome = " ".join(self._bozza["nome"].split())
        for m in ("giorno", "notte"):                     # la miniatura c'e' gia': la scheda non resta vuota
            if self._prova:
                self._foto[riga, m] = self._prova[m]
        self.chiudi()
        self.salvato.emit()
        if applica:
            self._lancia(riga, "applica", riga)
        else:
            self._di(trad("Tema «%s» salvato.") % nome)
        self._rinfresca()

    def _rinfresca(self):
        """L'elenco e' cambiato: si rifanno le miniature che mancano (le altre sono in cache)."""
        self._pronte = False
        self.prepara()

    def _di(self, testo, errore=False):
        self._messaggio, self._errore = testo, errore
        if errore:
            self._zitto.stop()
        else:
            self._zitto.start()
        self.cambiato.emit()

    @Slot()
    def elimina(self):
        ident, nome = self._bozza.get("id"), self._partenza.get("nome", "")
        if not ident or self._salvo or self._busy:
            return
        self._salvo = True
        self.bozzaCambiata.emit()

        def lavoro():
            ok, riga = self._comando("elimina", ident)
            self._eliminato.emit(ok, nome if ok else riga)
        threading.Thread(target=lavoro, daemon=True).start()

    def _dopo_eliminazione(self, ok, riga):
        self._salvo = False
        if not ok:
            self._avviso, self._guasto = trad("Non l'ho eliminato: ") + riga + ".", True
            return self.bozzaCambiata.emit()
        self.chiudi()
        self.salvato.emit()
        self._di(trad("Tema «%s» eliminato.") % riga)
