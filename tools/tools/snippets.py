"""Frasi pronte: frasi e dati che scrivi spesso, richiamati con un codice (";mail", ";data", ";firma"...).

Meta+Alt+T apre il selettore: scrivi il codice (o parte del testo), Invio e il testo finisce nell'app in cui
stavi scrivendo (incollato con ydotool; senza ydotool resta negli appunti, pronto per Ctrl+V).
Anche da Hover: scrivi ";mail". I testi stanno in ~/.config/mochaglass/testi.json.
    mt.py testo | testo inserisci <codice> | testo aggiungi <codice> <testo> | testo elimina <codice>
"""
import datetime
import os
import pwd
import shutil
import subprocess
import time

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import di_serie, scrivi_data, trad  # noqa: E402

FILE = os.path.join(core.CONF, "testi.json")


# i codici di partenza nella lingua dell'utente: «;oggi» in italiano, «;today» in inglese
CODICI = dict(zip("data oggi ora nome firma mail tel iban ind".split(), trad("data oggi ora nome firma mail tel iban ind").split()))


def full_name():
    return pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()


def defaults():
    n = full_name()
    return [
        {"code": ";" + CODICI["data"], "text": "{%s}" % CODICI["data"], "note": trad("La data di oggi (gg/mm/aaaa)")},
        {"code": ";" + CODICI["oggi"], "text": "{%s}" % CODICI["oggi"], "note": trad("La data per esteso (es. sabato 13 dicembre)")},
        {"code": ";" + CODICI["ora"], "text": "{%s}" % CODICI["ora"], "note": trad("L'ora adesso")},
        {"code": ";" + CODICI["nome"], "text": n, "note": trad("Il tuo nome")},
        {"code": ";" + CODICI["firma"], "text": trad("Cordiali saluti,\n") + n, "note": trad("Chiusura delle email")},
        {"code": ";" + CODICI["mail"], "text": "", "note": trad("Il tuo indirizzo email: scrivilo con Modifica")},
        {"code": ";" + CODICI["tel"], "text": "", "note": trad("Il tuo numero di telefono: scrivilo con Modifica")},
        {"code": ";" + CODICI["iban"], "text": "", "note": trad("Il tuo IBAN: scrivilo con Modifica")},
        {"code": ";" + CODICI["ind"], "text": "", "note": trad("Il tuo indirizzo di casa: scrivilo con Modifica")},
    ]


# ------------------------------------------------------------------ logica (testata)
def expand(text, now=None):
    now = now or datetime.datetime.now()
    for k, v in (("data", now.strftime(trad("%d/%m/%Y"))), ("oggi", scrivi_data(now, True, True)), ("ora", now.strftime("%H:%M"))):
        text = text.replace("{%s}" % k, v).replace("{%s}" % CODICI[k], v)
    return text


def search(items, q):
    """Per codice (anche senza ';'), poi per testo o nota. I testi vuoti restano in fondo."""
    q = q.strip().lower().lstrip(";")
    if not q:
        return sorted(items, key=lambda i: (not i["text"], i["code"]))
    exact, start, inside = [], [], []
    for i in items:
        code = i["code"].lower().lstrip(";")
        if code == q:
            exact.append(i)
        elif code.startswith(q):
            start.append(i)
        elif q in i["text"].lower() or (len(q) >= 4 and q in i.get("note", "").lower().replace(trad("Modifica").lower(), "")):
            inside.append(i)
    return exact + start + inside


# ------------------------------------------------------------------ dati
def load():
    data = core.load_json(FILE, None)
    if data is None:
        data = defaults()
        os.makedirs(core.CONF, exist_ok=True)
        core.save_json(FILE, data)
    for i in data:                       # salvate quando il PC parlava un'altra lingua
        i["note"] = di_serie(i.get("note", ""), ("La data di oggi (gg/mm/aaaa)", "La data per esteso (es. sabato 13 dicembre)", "L'ora adesso", "Il tuo nome", "Chiusura delle email",
                                                    "Il tuo indirizzo email: scrivilo con Modifica", "Il tuo numero di telefono: scrivilo con Modifica", "Il tuo IBAN: scrivilo con Modifica",
                                                    "Il tuo indirizzo di casa: scrivilo con Modifica"))
    return data


def upsert(code, text, note=""):
    code = code.strip()
    if not code.startswith(";"):
        code = ";" + code
    items = [i for i in load() if i["code"] != code]
    items.append({"code": code, "text": text, "note": note})
    core.save_json(FILE, sorted(items, key=lambda i: i["code"]))


def remove(code):
    core.save_json(FILE, [i for i in load() if i["code"] != code])


def tipo_da_rimettere(tipi):
    """Il tipo degli appunti che conserva di più: i file restano file, un'immagine resta immagine."""
    for t in ("text/uri-list", "image/png"):
        if t in tipi:
            return t
    return next((t for t in tipi if t.startswith("image/")), "") if not any(t.startswith("text/") for t in tipi) else ""


def _appunti_di_prima():
    """Ricorda gli appunti e dà la funzione che li rimette. Le password restano segnate come tali (niente cronologia)."""
    tipi = subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=3).stdout.split()
    tipo = tipo_da_rimettere(tipi)
    old = subprocess.run(["wl-paste", "-n"] + (["--type", tipo] if tipo else []), capture_output=True, timeout=3).stdout if tipi else b""
    cmd = ["wl-copy"] + (["--type", tipo] if tipo else []) + (["--sensitive"] if "x-kde-passwordManagerHint" in tipi else [])
    return lambda: old and subprocess.run(cmd, input=old, timeout=3)


def ctrl_v(terminale=False):
    """Preme Ctrl+V nella finestra attiva (Ctrl+Maiusc+V nei terminali); False se ydotool non c'è."""
    sock = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), ".ydotool_socket")
    if not (shutil.which("ydotool") and os.path.exists(sock)):
        return False
    subprocess.run(["ydotool", "key"] + (["29:1", "42:1", "47:1", "47:0", "42:0", "29:0"] if terminale else ["29:1", "47:1", "47:0", "29:0"]), env=dict(os.environ, YDOTOOL_SOCKET=sock),
                   capture_output=True, timeout=5)
    return True


def paste(text, avvisa=True, terminale=False):
    """Mette il testo negli appunti e lo incolla nella finestra attiva; poi rimette gli appunti di prima."""
    rimetti = _appunti_di_prima()
    subprocess.run(["wl-copy"], input=text.encode(), timeout=3)
    time.sleep(0.25)                 # il tempo che la finestra di prima torni attiva
    if ctrl_v(terminale):
        time.sleep(0.6)
        rimetti()
        return True
    if avvisa:
        core.osd(trad("Testo negli appunti: incollalo con Ctrl+V"), "edit-paste")
    return False


def insert(code):
    for i in load():
        if i["code"] == code or i["code"].lstrip(";") == code.lstrip(";"):
            if not i["text"]:
                core.notify(trad("La frase ") + i["code"] + trad(" è vuota"), trad("Apri Frasi pronte con Windows + Alt + T e scrivilo con Modifica."),
                            icon="edit-paste")
                return False
            return paste(expand(i["text"]))
    return False


def main(cmd, args):
    if args and args[0] == "inserisci":
        return 0 if insert(" ".join(args[1:])) else 1
    if args and args[0] == "aggiungi" and len(args) >= 3:
        upsert(args[1], " ".join(args[2:]))
        return 0
    if args and args[0] == "elimina" and len(args) >= 2:
        remove(args[1])
        return 0
    from PySide6.QtCore import QObject, Slot

    chosen = []

    class Api(QObject):
        @Slot(str, result="QVariantList")
        def search(self, q):
            return [dict(i, preview=expand(i["text"]).replace("\n", " ⏎ ")) for i in search(load(), q)]

        @Slot(str)
        def choose(self, code):
            chosen.append(code)

        @Slot(str, str, str)
        def save(self, code, text, note):
            upsert(code, text, note)

        @Slot(str)
        def remove(self, code):
            remove(code)

    rc = core.run("Snippets", Api(), layer=True)
    if chosen:                       # dopo la chiusura: la finestra di prima e' di nuovo attiva
        insert(chosen[0])
    return rc
