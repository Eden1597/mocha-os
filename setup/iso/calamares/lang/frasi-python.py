#!/usr/bin/python3
"""Le righe sotto la barra dell'installazione: riscrive nel file .mo di Calamares solo le frasi qui sotto.

  python3 frasi-python.py /usr/share/locale/it_IT/LC_MESSAGES/calamares-python.mo
"""
import gettext
import os
import struct
import sys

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


def main(mo):
    with open(mo, "rb") as f:                       # si lavora sul file grezzo: così le frasi al plurale restano come sono
        d = f.read()
    ordine = "<" if d[:4] == b"\xde\x12\x04\x95" else ">"
    quante, o_k, o_v = struct.unpack(ordine + "3I", d[8:20])

    def pezzo(o, i):
        lungo, dove = struct.unpack_from(ordine + "2I", d, o + 8 * i)
        return d[dove:dove + lungo]
    cat = {pezzo(o_k, i): pezzo(o_v, i) for i in range(quante)}
    trovate = [k for k in FRASI if k.encode() in cat]
    cat.update({k.encode(): FRASI[k].encode() for k in trovate})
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
    with open(mo + ".nuovo", "wb") as f:
        f.write(dati)
    with open(mo + ".nuovo", "rb") as f:            # riletto prima di sostituire: un file rotto fermerebbe l'installatore
        assert gettext.GNUTranslations(f).gettext("Unpacking image {}/{}, file {}/{}").format(1, 1, 2, 3)
    os.chmod(mo + ".nuovo", 0o644)
    os.replace(mo + ".nuovo", mo)
    print("%d frasi riscritte; non trovate: %s" % (len(trovate), ", ".join(sorted(set(FRASI) - set(trovate))) or "nessuna"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
