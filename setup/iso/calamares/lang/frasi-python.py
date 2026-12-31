#!/usr/bin/python3
"""Le righe sotto la barra dell'installazione: riscrive nei file .mo di Calamares solo le nostre frasi, in ogni lingua.
Qui c'è l'italiano, in testi.py le altre; per l'inglese il file non c'è e si crea.

  python3 frasi-python.py /usr/share/locale
"""
import gettext
import os
import struct
import sys

sys.dont_write_bytecode = True
import testi  # noqa: E402

FRASI = {
    "Unpacking image {}/{}, file {}/{}": "Copio Mocha OS: file {2} di {3}",
    "Starting to unpack {}": "Preparo la copia di Mocha OS",
    "Filling up filesystems.": "Copio Mocha OS",
    "Mounting partitions.": "Apro il disco",
    "Configuring locales.": "Imposto la lingua",
    "Writing fstab.": "Annoto i dischi",
    "Saving network configuration.": "Tengo la rete che stai usando",
    "Setting hardware clock.": "Regolo l'orologio",
}


VUOTO = struct.pack("<7I", 0x950412de, 0, 0, 28, 28, 0, 0)


def riscrivi(mo, frasi):
    if os.path.exists(mo):
        with open(mo, "rb") as f:                   # si lavora sul file grezzo: così le frasi al plurale restano come sono
            d = f.read()
    else:
        d = VUOTO
    ordine = "<" if d[:4] == b"\xde\x12\x04\x95" else ">"
    quante, o_k, o_v = struct.unpack(ordine + "3I", d[8:20])

    def pezzo(o, i):
        lungo, dove = struct.unpack_from(ordine + "2I", d, o + 8 * i)
        return d[dove:dove + lungo]
    cat = {pezzo(o_k, i): pezzo(o_v, i) for i in range(quante)}
    trovate = [k for k in frasi if k.encode() in cat or d is VUOTO]
    cat.setdefault(b"", b"Content-Type: text/plain; charset=UTF-8\n")
    cat.update({k.encode(): frasi[k].encode() for k in trovate})
    voci = sorted(cat.items())
    n, testa = len(voci), 28
    chiavi = b"".join(k + b"\0" for k, _ in voci)
    pos_k, pos_v, idx_k, idx_v = testa + 16 * n, testa + 16 * n + len(chiavi), b"", b""
    for k, v in voci:
        idx_k += struct.pack("<II", len(k), pos_k)
        idx_v += struct.pack("<II", len(v), pos_v)
        pos_k += len(k) + 1
        pos_v += len(v) + 1
    dati = struct.pack("<7I", 0x950412de, 0, n, testa, testa + 8 * n, 0, 0) + idx_k + idx_v + chiavi + b"".join(v + b"\0" for _, v in voci)
    os.makedirs(os.path.dirname(mo), exist_ok=True)
    with open(mo + ".nuovo", "wb") as f:
        f.write(dati)
    with open(mo + ".nuovo", "rb") as f:            # riletto prima di sostituire: un file rotto fermerebbe l'installatore
        assert gettext.GNUTranslations(f).gettext("Unpacking image {}/{}, file {}/{}").format(1, 1, 2, 3)
    os.chmod(mo + ".nuovo", 0o644)
    os.replace(mo + ".nuovo", mo)
    print("%s: %d frasi riscritte; non trovate: %s" % (mo, len(trovate), ", ".join(sorted(set(frasi) - set(trovate))) or "nessuna"))


def main(cartella):
    male = 0
    for lingua in ("it_IT",) + testi.LINGUE:
        frasi = FRASI if lingua == "it_IT" else {k: v[testi.LINGUE.index(lingua)] for k, v in testi.RIGHE.items()}
        try:
            riscrivi(os.path.join(cartella, lingua, "LC_MESSAGES/calamares-python.mo"), frasi)
        except (OSError, ValueError, struct.error, AssertionError) as e:      # le altre lingue vanno avanti
            print(lingua, "resta com'era:", repr(e))
            male = 1
    return male


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
