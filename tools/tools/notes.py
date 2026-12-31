"""Note veloci: "nota comprare il latte" (Hover o mt.py nota …) e la finestra/widget con le spunte.

  mt.py nota <testo>          aggiunge una nota (OSD di conferma)
  mt.py note                  finestra delle note
  mt.py note spunta <id>      segna fatta / da fare
  mt.py note togli <id>       elimina
  mt.py note pulisci          elimina quelle fatte
"""
import os
import time
import uuid

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

FILE = os.path.join(core.HOME, ".local/share/mochaglass-notes/note.json")


def load():
    return core.load_json(FILE, [])


def save(notes):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    core.save_json(FILE, notes)


def add(notes, text):
    text = " ".join(text.split())
    if not text:
        return notes
    return [{"id": uuid.uuid4().hex[:8], "text": text, "done": False, "ts": int(time.time())}] + notes


def toggle(notes, nid):
    return [dict(n, done=not n["done"]) if n["id"] == nid else n for n in notes]


def remove(notes, nid):
    return [n for n in notes if n["id"] != nid]


def clean(notes):
    return [n for n in notes if not n["done"]]


def main(cmd, args):
    if cmd == "nota":
        if args:
            save(add(load(), " ".join(args)))
            core.osd(trad("Nota salvata"), "knotes")
            return 0
        cmd = "note"
    if args[:1] == ["spunta"] and len(args) > 1:
        save(toggle(load(), args[1]))
        return 0
    if args[:1] == ["togli"] and len(args) > 1:
        save(remove(load(), args[1]))
        return 0
    if args[:1] == ["pulisci"]:
        save(clean(load()))
        return 0
    if args[:1] == ["aggiungi"]:
        save(add(load(), " ".join(args[1:])))
        return 0

    from PySide6.QtCore import QObject, Slot

    class Api(QObject):
        @Slot(result="QVariantList")
        def notes(self):
            return load()

        @Slot(str)
        def add(self, text):
            save(add(load(), text))

        @Slot(str)
        def toggle(self, nid):
            save(toggle(load(), nid))

        @Slot(str)
        def remove(self, nid):
            save(remove(load(), nid))

        @Slot()
        def clean(self):
            save(clean(load()))

    return core.run("Notes", Api())
