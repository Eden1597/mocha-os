"""Detta ovunque: parli e il testo compare dove stai scrivendo, in qualunque app.

  mt.py detta            comincia ad ascoltare; di nuovo = ho finito, scrivi

Tutto sul PC, con il motore della dettatura di Mocha AI: l'audio non si salva e non esce dalla macchina.
Il testo si incolla come Frasi pronte e quello che avevi copiato torna negli appunti.
"""
import json
import os
import re
import signal
import subprocess
import sys
import threading

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import LINGUA, trad  # noqa: E402

TERMINALI = ("kitty", "konsole", "yakuake", "alacritty", "foot", "ghostty", "ptyxis", "wezterm", "xterm", "terminal")
PID = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mocha-detta.pid")
VOCE = os.path.join(core.HOME, ".local/share/mochaglass-ai/voce.py")
# solo dette da sole fra due pause o in coda: «vado a capo» resta com'è
PAROLE = {"it": ("a capo|nuova riga|vai a capo", "nuovo paragrafo"), "en": ("new line|newline", "new paragraph"),
          "es": ("nueva línea|salto de línea", "nuevo párrafo|punto y aparte"), "de": ("neue zeile", "neuer absatz"),
          "fr": ("à la ligne|nouvelle ligne", "nouveau paragraphe"), "pt_BR": ("nova linha", "novo parágrafo")}


def comando(parole):
    return re.compile(r"[\s,.;:]*(?:^|(?<=[,.;:]\s)|(?<=[,.;:]))(?:%s)\b[\s,.;:]*" % parole, re.I)


A_CAPO, PARAGRAFO = map(comando, PAROLE[LINGUA])


def sistema(t):
    """Il testo pronto da scrivere: spazi a posto e «a capo» che diventa un a capo vero."""
    t = " ".join(t.split())
    for r, con in ((PARAGRAFO, "\n\n"), (A_CAPO, "\n")):
        while True:
            m = r.search(t)
            if not m:
                break
            prima, dopo = t[:m.start()], t[m.end():]
            punto = re.match(r"\s*([.;:])", t[m.start():m.end()])
            t = prima + (punto.group(1) if punto and prima else "") + con + dopo[:1].upper() + dopo[1:]
    return t


def nel_terminale():
    """Davanti c'è un terminale? Lì Ctrl+V non incolla."""
    r = subprocess.run(["busctl", "--user", "--timeout=1", "call", "org.cristiano.MochaAuto", "/org/cristiano/MochaAuto",
                        "org.cristiano.MochaAuto", "InPrimoPiano"], capture_output=True, text=True)
    return any(t in r.stdout.lower() for t in TERMINALI)


def acceso():
    try:
        with open(PID) as fh:
            p = int(fh.read())
        with open("/proc/%d/cmdline" % p, "rb") as fh:
            return p if b"detta" in fh.read() else 0
    except (OSError, ValueError):
        return 0


def main(cmd, args):
    if acceso() and not os.environ.get("MT_SHOT"):
        subprocess.run([sys.executable, VOCE, "ferma"])      # secondo colpo: ho finito di parlare
        return 0
    from PySide6.QtCore import QObject, Signal, Slot
    from tools import snippets

    class Api(QObject):
        stato = Signal(str, str)          # ascolto | abbassato | trascrivo | scritto | copiato | vuoto | muto | manca | errore, dettaglio
        livello = Signal(float)

        def __init__(self):
            super().__init__()
            self.p, self.annullato = None, False

        @Slot()
        def parti(self):
            threading.Thread(target=self._gira, daemon=True).start()

        def _gira(self):
            try:
                self.p = subprocess.Popen([sys.executable, VOCE, "ascolta"], env=dict(os.environ, MOCHA_VOCE_PAUSA="2.2", MOCHA_VOCE_MASSIMO="180"), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
                testo = None
                for riga in self.p.stdout:
                    try:
                        d = json.loads(riga)
                    except ValueError:
                        continue
                    if "livello" in d:
                        self.livello.emit(float(d["livello"]))
                    elif "stato" in d:
                        self.stato.emit(d["stato"], "")
                    elif "errore" in d:
                        if not self.annullato:
                            e = str(d["errore"])
                            self.stato.emit("vuoto" if trad("Non ho sentito niente") in e else "muto" if trad("Il microfono non dà segnale") in e else
                                            "manca" if trad("Dettatura non pronta: ").strip() in e or trad("manca il modello della voce") in e else "errore", e)
                        return
                    elif "testo" in d:
                        testo = sistema(d["testo"])
                if self.annullato:
                    return
                if not testo:
                    self.stato.emit("vuoto", "")
                    return
                term = nel_terminale()                             # e lì un a capo eseguirebbe il comando
                self.stato.emit("scritto" if snippets.paste(testo.replace("\n", " ") if term else testo, avvisa=False, terminale=term) else "copiato", testo)
            except Exception as e:
                print("detta:", e, file=sys.stderr)
                self.stato.emit("errore", "")

        @Slot()
        def finito(self):
            subprocess.Popen([sys.executable, VOCE, "ferma"])

        @Slot()
        def annulla(self):
            self.annullato = True
            if self.p and self.p.poll() is None:
                os.killpg(self.p.pid, signal.SIGKILL)      # SIGTERM per voce.py vuol dire «ho finito»: trascriverebbe lo stesso

        @Slot()
        def microfoni(self):
            subprocess.Popen([sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-tools/mt.py"), "impostazioni", "kcm_pulseaudio"], start_new_session=True)

        @Slot()
        def attiva(self):
            subprocess.Popen([sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-tools/mt.py"), "impostazioni", "ai"], start_new_session=True)

    api = Api()
    if not os.environ.get("MT_SHOT"):
        with open(PID, "w") as fh:
            fh.write(str(os.getpid()))
        signal.signal(signal.SIGTERM, lambda *a: (api.annulla(), os._exit(0)))
    try:
        return core.run("Detta", api, layer=True)
    finally:
        api.annulla()
        try:
            os.remove(PID)
        except OSError:
            pass
