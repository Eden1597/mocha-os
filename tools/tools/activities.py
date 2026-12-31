"""Attivita': Lavoro, Studio, Serata. Apre il suo gruppo di app e accende la sua modalita'.
Le attivita' si cambiano in ~/.config/mochaglass/attivita.json (app = nomi dei file .desktop)."""
import os
import subprocess
import sys

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import di_serie, trad, voce  # noqa: E402

FILE = os.path.join(core.CONF, "attivita.json")
DEFAULT = {
    "lavoro": {"nome": trad("Lavoro"), "icona": "folder-documents", "app": ["org.mozilla.firefox", "org.kde.dolphin",
               "org.kde.okular"], "modo": "concentrazione", "descrizione": trad("Browser, file e documenti · niente notifiche")},
    "studio": {"nome": trad("Studio"), "icona": "accessories-dictionary", "app": ["org.kde.okular", "org.mozilla.firefox"],
               "modo": "concentrazione", "descrizione": trad("Lettore PDF e browser · niente notifiche")},
    "serata": {"nome": trad("Serata"), "icona": "media-playback-start", "app": ["org.kde.elisa", "org.telegram.desktop"],
               "modo": "relax", "descrizione": trad("Musica e chat · luce calda e calma")},
}
MODES = os.path.join(core.HOME, ".local/share/mochaglass-modes/modes.py")


VECCHIO_LAVORO = ["org.mozilla.firefox", "org.kde.dolphin", "libreoffice-writer"]      # la scelta di serie di prima
# che cosa è un'app, in una parola: la mostra la scheda mentre si apre
TIPI = (("WebBrowser", trad("Browser")), ("FileManager", trad("File")), ("Email", trad("Posta")), ("InstantMessaging", "Chat"), ("Chat", "Chat"),
        ("WordProcessor", trad("Documenti")), ("Viewer", trad("Documenti")), ("Spreadsheet", trad("Fogli")), ("Presentation", trad("Presentazioni")),
        ("Calendar", trad("Calendario")), ("TerminalEmulator", trad("Terminale")), ("IDE", trad("Codice")), ("TextEditor", trad("Testi")),
        ("Music", trad("Musica")), ("Player", trad("Musica")), ("Graphics", trad("Immagini")), ("Game", trad("Giochi")))


def tipo(categorie, nome):
    c = set(categorie.split(";"))
    return next((t for k, t in TIPI if k in c), nome)


def scheda(app):
    """{icona, nome} di un'app installata, None se non c'è."""
    from tools import sessions
    f = app if "/" in app else sessions.desktop_path(app)
    if not f:
        return None
    try:
        testo = open(f, encoding="utf-8", errors="ignore").read().split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0]
    except OSError:
        return None
    c = dict(r.split("=", 1) for r in testo.splitlines() if "=" in r)
    return {"icona": c.get("Icon", "application-x-executable"), "nome": tipo(c.get("Categories", ""), voce(c, "Name", app))}


def load():
    data = core.load_json(FILE, None)
    if data and data.get("lavoro", {}).get("app") == VECCHIO_LAVORO:
        data["lavoro"]["app"] = DEFAULT["lavoro"]["app"]
        core.save_json(FILE, data)
    if data is None:
        os.makedirs(core.CONF, exist_ok=True)
        core.save_json(FILE, DEFAULT)
        data = DEFAULT
    for a in data.values():
        for k in ("nome", "descrizione"):
            if isinstance(a, dict) and k in a:
                a[k] = di_serie(a[k], ("Lavoro", "Studio", "Serata", "Browser, file e documenti · niente notifiche", "Lettore PDF e browser · niente notifiche",
                                       "Musica e chat · luce calda e calma"))
    return data


def start(key, avviso=True):
    from tools import sessions
    a = load().get(key)
    if not a:
        return False
    modo = a.get("modo") and subprocess.Popen([sys.executable, MODES, a["modo"]] + ([] if avviso else ["zitto"]),
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for app in a.get("app", []):                 # le app non aspettano la modalità
        subprocess.Popen(["kioclient", "exec", sessions.desktop_path(app) or app + ".desktop"] if "/" not in app
                         else [app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if avviso:
        core.osd(trad("Attività: ") + a.get("nome", key), a.get("icona", "preferences-activities"))
    if modo:
        try:
            modo.wait(30)
        except subprocess.TimeoutExpired:
            pass
    return True


def main(cmd, args):
    if args:
        return 0 if start(args[0].lower()) else 1
    from PySide6.QtCore import QObject, Slot

    class Api(QObject):
        @Slot(result="QVariantList")
        def items(self):
            return [dict(v, key=k) for k, v in load().items()]

        @Slot(str, result="QVariantList")
        def start(self, key):                    # la finestra intanto mostra le app che si aprono
            import threading
            threading.Thread(target=start, args=(key, False)).start()
            return [s for s in map(scheda, load().get(key, {}).get("app", [])) if s][:3]

    return core.run("Activities", Api(), layer=True)
