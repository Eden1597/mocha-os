#!/usr/bin/python3
"""Frasi dell'installatore che Calamares 3.3 lascia in inglese o traduce male. Riscrive calamares-mocha_it_IT.qm.

Con la traduzione ufficiale (calamares_it_IT.ts della stessa versione di Calamares) scrive anche
../../../lang/calamares_it_IT.qm: Calamares la preferisce alla propria, quindi lì le nostre frasi vincono.
  python3 calamares-mocha_it_IT.py ../../../lang/calamares_it_IT-3.3.14.ts
"""
import os
import struct
import sys
import xml.etree.ElementTree as ET

FRASI = {
    "Config": [("Keyboard model has been set to %1.", "Modello di tastiera: %1.", "@label, %1 is keyboard model, as in Apple Magic Keyboard"),
               ("Set timezone to %1.", "Fuso orario: %1.", "@action"),
               # avviso chiesto da Fedora a chi distribuisce un sistema derivato: deve stare in vista
               ("<h1>Welcome to the %1 installer</h1>", "<h1>Installa %1</h1><p>Basato su Fedora Linux, ma non fornito né assistito dal Progetto Fedora.<br/>"
                "Fedora originale: <a href=\"https://fedoraproject.org/\" style=\"color:#b4befe\">fedoraproject.org</a></p>", "")],
    "PartitionViewStep": [
        ("<strong>Erase</strong> disk <strong>%2</strong> (%3) and install %1", "<strong>Cancella</strong> il disco <strong>%2</strong> (%3) e installa %1", "@info"),
        ("<strong>Replace</strong> a partition on disk <strong>%2</strong> (%3) with %1", "<strong>Sostituisce</strong> una partizione del disco <strong>%2</strong> (%3) con %1", "@info"),
        ("<strong>Manual</strong> partitioning on disk <strong>%1</strong> (%2)", "Partizioni scelte <strong>a mano</strong> sul disco <strong>%1</strong> (%2)", "@info")],
    "CreatePartitionTableJob": [("Creating new <strong>%1</strong> partition table on <strong>%2</strong> (%3)…", "Nuova tabella <strong>%1</strong> su <strong>%2</strong> (%3)", "@status")],
    "CreatePartitionJob": [
        ("Create new <strong>%1MiB</strong> partition on <strong>%3</strong> (%2) with entries <em>%4</em>", "Nuova partizione da <strong>%1 MiB</strong> su <strong>%3</strong> (%2), tipo <em>%4</em>", "@info"),
        ("Create new %1MiB partition on %3 (%2) with entries %4", "Nuova partizione da %1 MiB su %3 (%2), tipo %4", "@title"),
        ("Create new %1MiB partition on %3 (%2)", "Nuova partizione da %1 MiB su %3 (%2)", "@title"),
        ("Create new %2MiB partition on %4 (%3) with file system %1", "Nuova partizione %1 da %2 MiB su %4 (%3)", "@title"),
        ("Create new <strong>%1MiB</strong> partition on <strong>%3</strong> (%2)", "Nuova partizione da <strong>%1 MiB</strong> su <strong>%3</strong> (%2)", "@info"),
        ("Create new <strong>%2MiB</strong> partition on <strong>%4</strong> (%3) with file system <strong>%1</strong>", "Nuova partizione <strong>%1</strong> da <strong>%2 MiB</strong> su <strong>%4</strong> (%3)", "@info")],
    "ChangeFilesystemLabelJob": [
        ("Set filesystem label <strong>%1</strong> to partition <strong>%2</strong>", "Etichetta <strong>%1</strong> alla partizione <strong>%2</strong>", "@info"),
        ("Setting filesystem label <strong>%1</strong> to partition <strong>%2</strong>…", "Etichetta <strong>%1</strong> alla partizione <strong>%2</strong>…", "@status")],
    "FormatPartitionJob": [
        ("Format partition %1 (file system: %2, size: %3 MiB) on %4", "Formatta la partizione %1 (%2, %3 MiB) su %4", "@title"),
        ("Format <strong>%3MiB</strong> partition <strong>%1</strong> with file system <strong>%2</strong>", "Formatta in <strong>%2</strong> la partizione <strong>%1</strong> da <strong>%3 MiB</strong>", "@info")],
    "ResizePartitionJob": [("Resize <strong>%2MiB</strong> partition <strong>%1</strong> to <strong>%3MiB</strong>", "Porta la partizione <strong>%1</strong> da <strong>%2 MiB</strong> a <strong>%3 MiB</strong>", "@info")],
    "FillGlobalStorageJob": [
        ("Install %1 on <strong>new</strong> %2 system partition", "Installa %1 su una <strong>nuova</strong> partizione %2", "@info"),
        ("Set up <strong>new</strong> %2 partition with mount point <strong>%1</strong> and features <em>%3</em>", "<strong>Nuova</strong> partizione %2 per <strong>%1</strong> (<em>%3</em>)", "@info"),
        ("Set up <strong>new</strong> %2 partition with mount point <strong>%1</strong>%3", "<strong>Nuova</strong> partizione %2 per <strong>%1</strong>%3", "@info"),
        ("Install %2 on %3 system partition <strong>%1</strong> with features <em>%4</em>", "Installa %2 sulla partizione %3 <strong>%1</strong> (<em>%4</em>)", "@info"),
        ("Install %2 on %3 system partition <strong>%1</strong>", "Installa %2 sulla partizione %3 <strong>%1</strong>", "@info"),
        ("Set up %3 partition <strong>%1</strong> with mount point <strong>%2</strong> and features <em>%4</em>", "Partizione %3 <strong>%1</strong> per <strong>%2</strong> (<em>%4</em>)", "@info"),
        ("Set up %3 partition <strong>%1</strong> with mount point <strong>%2</strong>%4…", "Partizione %3 <strong>%1</strong> per <strong>%2</strong>%4", "@info")],
    "SetPartFlagsJob": [
        ("Set flags on partition %1", "Contrassegni della partizione %1", "@title"),
        ("Set flags on %1MiB %2 partition", "Contrassegni della partizione %2 da %1 MiB", "@title"),
        ("Set flags on new partition", "Contrassegni della nuova partizione", "@title"),
        ("Set flags on partition <strong>%1</strong> to <strong>%2</strong>", "Partizione <strong>%1</strong>: contrassegno <strong>%2</strong>", "@info"),
        ("Set flags on %1MiB <strong>%2</strong> partition to <strong>%3</strong>", "Partizione <strong>%2</strong> da %1 MiB: contrassegno <strong>%3</strong>", "@info"),
        ("Set flags on new partition to <strong>%1</strong>", "Nuova partizione: contrassegno <strong>%1</strong>", "@info"),
        ("Setting flags <strong>%2</strong> on partition <strong>%1</strong>…", "Contrassegno <strong>%2</strong> alla partizione <strong>%1</strong>…", "@status"),
        ("Setting flags <strong>%3</strong> on %1MiB <strong>%2</strong> partition…", "Contrassegno <strong>%3</strong> alla partizione <strong>%2</strong> da %1 MiB…", "@status"),
        ("Setting flags <strong>%1</strong> on new partition…", "Contrassegno <strong>%1</strong> alla nuova partizione…", "@status")],
}


def impronta(testo):
    """La funzione con cui QTranslator cerca le frasi (elfHash)."""
    h = 0
    for b in testo:
        h = ((h << 4) + b) & 0xffffffff
        g = h & 0xf0000000
        if g:
            h ^= g >> 24
        h &= ~g & 0xffffffff
    return h or 1


def campo(tipo, dati):
    return struct.pack(">BI", tipo, len(dati)) + dati


def ufficiali(ts):
    """Frasi della traduzione ufficiale: {(contesto, inglese, nota): [forme tradotte]}."""
    out = {}
    for ctx in ET.parse(ts).getroot().iter("context"):
        nome = ctx.findtext("name") or ""
        for m in ctx.iter("message"):
            t = m.find("translation")
            if t is None or t.get("type") in ("unfinished", "vanished", "obsolete"):
                continue
            forme = [f.text or "" for f in t.iter("numerusform")] if m.get("numerus") == "yes" else [t.text or ""]
            if any(forme):
                out[(nome, m.findtext("source") or "", m.findtext("comment") or "")] = forme
    return out


def scrivi_qm(percorso, frasi):
    """frasi: {(contesto, inglese, nota): [forme]}; per l'italiano la forma 0 vale per 1, la 1 per gli altri numeri."""
    messaggi, indice = b"", []
    for (contesto, en, nota), forme in frasi.items():
        en, nota = en.encode(), nota.encode()
        indice.append((impronta(en + nota), len(messaggi)))
        messaggi += b"".join(campo(3, f.encode("utf-16-be")) for f in forme)
        messaggi += campo(8, nota) + campo(6, en) + campo(7, contesto.encode()) + b"\x01"
    tavola = b"".join(struct.pack(">II", *x) for x in sorted(indice))
    qm = (bytes.fromhex("3cb86418caef9c95cd211cbf60a1bddd") + campo(0xa7, b"it_IT") + campo(0x88, b"\x01\x01")
          + campo(0x42, tavola) + campo(0x69, messaggi))
    with open(percorso, "wb") as f:
        f.write(qm)


def main():
    nostre = {(c, en, nota): [it] for c, fr in FRASI.items() for en, it, nota in fr}
    qui = os.path.dirname(os.path.abspath(__file__))
    scrivi_qm(os.path.join(qui, "calamares-mocha_it_IT.qm"), nostre)
    if len(sys.argv) > 1:
        tutte = ufficiali(sys.argv[1])
        tutte.update(nostre)
        lang = os.path.normpath(os.path.join(qui, "../../../lang"))
        os.makedirs(lang, exist_ok=True)
        scrivi_qm(os.path.join(lang, "calamares_it_IT.qm"), tutte)
        print("%d frasi ufficiali, %d nostre" % (len(tutte) - len(nostre), len(nostre)))


if __name__ == "__main__":
    main()
