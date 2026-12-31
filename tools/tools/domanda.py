"""Una domanda con risposta breve, al posto di kdialog: scegliere da poche voci o scrivere una riga.

    mt.py domanda --titolo «Converti immagini» --testo «In quale formato?» --icona image-x-generic png=PNG jpg=JPG
    mt.py domanda --titolo «Firma» --testo «Su quale pagina?» --azione Continua --scrivi 3

La risposta esce su stdout. Esc o «Annulla»: niente risposta e uscita 1. Se la scheda non si apre: 3.
"""
import sys
import os
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


def leggi(args):
    """Argomenti -> dizionario per la scheda. None se non c'è niente da chiedere."""
    d = {"titolo": "", "testo": "", "icona": "dialog-question", "azione": trad("Continua"), "adesso": "", "scrivi": None, "voci": []}
    i = 0
    while i < len(args):
        a = args[i]
        if a.startswith("--") and a[2:] in d and a != "--voci" and i + 1 < len(args):
            d[a[2:]] = args[i + 1]
            i += 2
            continue
        v, _, t = a.partition("=")
        d["voci"].append({"v": v, "t": t or v})
        i += 1
    if d["scrivi"] is None and not d["voci"]:
        return None
    d["campo"] = d["scrivi"] is not None
    d["scrivi"] = d["scrivi"] or ""
    return d


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    import core
    d = leggi(args)
    if not d:
        return 2
    esito, vista = [], []

    class Api(QObject):
        @Slot(str)
        def risposta(self, v):
            esito.append(v)

        @Slot()
        def aperta(self):
            vista.append(1)

    try:
        core.run("Domanda", Api(), props={"d": d})
    except (Exception, SystemExit) as e:          # core.run esce così se il disegno non si carica
        print(e, file=sys.stderr)
    if not esito:
        return 1 if vista else 3
    print(esito[0])
    sys.stdout.flush()
    return 0
