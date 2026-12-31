#!/usr/bin/env python3
"""Mocha OS — un timbro per ogni tema, sintetizzato da zero (nessun campione scaricato).

Melodie, durate ed eventi sono quelli di make-sounds.py: cambia lo strumento, non il significato.
Il volume di ogni suono e' pareggiato su quello del tema «vetro», cosi' cambiare tema non alza la voce.

  suoni_temi.py TIMBRO CARTELLA [EVENTO...]   es. suoni_temi.py legno /tmp/prova desktop-login
  suoni_temi.py installa [TIMBRO...]          temi completi in ~/.local/share/sounds, con la variante per la notte
"""
import importlib.util
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import wave
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

_qui = os.path.dirname(os.path.abspath(__file__))
_argv, sys.argv = sys.argv, sys.argv[:1]                 # make-sounds legge le opzioni quando si carica
_s = importlib.util.spec_from_file_location("make_sounds", os.path.join(_qui, "make-sounds.py"))
base = importlib.util.module_from_spec(_s)
_s.loader.exec_module(base)
sys.argv = _argv
SR = base.SR

# parziali: (rapporto, ampiezza, rapidita' di smorzamento); toni: semitoni rispetto al vetro
# attacco in secondi; scivola: (rapporto iniziale, secondi); colpo: rumore del tocco; eco: riverbero
TIMBRI = {
    "ceramica":  dict(nome=trad("Ceramica"), parziali=[(1, 1, 1), (3.0, .28, 2.6), (4.7, .20, 4), (7.9, .07, 7)], toni=-5,
                      durata=.55, attacco=.002, colpo=.10, eco=.14),
    "gocce":     dict(nome=trad("Gocce"), parziali=[(1, 1, 1), (2.0, .10, 2)], toni=0, durata=.50, attacco=.003,
                      scivola=(.62, .035), eco=.34),
    "legno":     dict(nome=trad("Legno"), parziali=[(1, 1, 1), (3.93, .30, 4.5), (9.2, .08, 9)], toni=-12, durata=.62,
                      attacco=.002, colpo=.16, eco=.16),
    "onda":      dict(nome=trad("Onda"), parziali=[(1, 1, 1), (1.004, .7, 1), (2.0, .28, 1.2), (3.0, .10, 1.4)], toni=-7,
                      durata=1.25, attacco=.060, eco=.36),
    "carillon":  dict(nome=trad("Carillon"), parziali=[(1, 1, 1), (2.0, .35, 1.4), (3.01, .22, 2), (6.2, .12, 4)], toni=5,
                      durata=.85, attacco=.002, eco=.24),
    "geometrico": dict(nome=trad("Geometrico"), parziali=[(1, 1, 1), (3, .11, 1), (5, .04, 1), (7, .02, 1)], toni=0,
                       durata=.34, attacco=.004, eco=.08),
}


def nota(buf, T, t, note, vel=1.0, decay=1.2, pan=0.0, bright=1.0):
    f0 = base.hz(note) * 2 ** (T["toni"] / 12)
    decay = max(0.05, decay * T["durata"])
    start = int(t * SR)
    n = min(len(buf) - start, int(SR * decay * 4.5))
    gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    parti = [(2 * math.pi * f0 * r / SR, a * (bright if i else 1), d / (decay * SR), random.random() * 6.28)
             for i, (r, a, d) in enumerate(T["parziali"]) if f0 * r < 15000]
    att = max(1, int(T["attacco"] * SR))
    da, ts = T.get("scivola", (1, 0))
    fase = 0.0
    colpo, y = T.get("colpo", 0) * bright, 0.0
    for i in range(n):
        fase += 1 if not ts else 1 + (da - 1) * math.exp(-i / (ts * SR))
        s = sum(a * math.exp(-k * i) * math.sin(w * fase + ph) for w, a, k, ph in parti)
        if colpo and i < SR * .03:                       # il tocco del legno o della tazza
            y += .35 * (random.uniform(-1, 1) - y)
            s += y * colpo * 6 * math.exp(-i / (SR * .005))
        if i < att:
            s *= .5 - .5 * math.cos(math.pi * i / att)
        s *= vel
        buf[start + i][0] += s * gl
        buf[start + i][1] += s * gr


def forza(dati, finestra=int(SR * .12)):
    """Il momento piu' forte (media quadratica su 120 ms): si avvicina a quanto lo sentiamo forte."""
    passo, migliore = finestra // 2, 1e-9
    for i in range(0, max(1, len(dati) - finestra), passo):
        pezzo = dati[i:i + finestra]
        migliore = max(migliore, math.sqrt(sum(l * l + r * r for l, r in pezzo) / (2 * len(pezzo))))
    return migliore


def riferimento(evento):
    """Quanto e' forte lo stesso evento nel tema «vetro», gia' installato."""
    f = os.path.join(base.OUT.replace("-notte", ""), "stereo", evento + ".oga")
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    v = struct.unpack("<%dh" % (len(pcm) // 2), pcm)
    return forza([(v[i] / 32768, v[i + 1] / 32768) for i in range(0, len(v) - 1, 2)])


def crea(timbro, evento, cartella):
    T = TIMBRI[timbro]
    lung, eventi, _ = base.SOUNDS[evento]
    random.seed(timbro + evento)
    buf = [[0.0, 0.0] for _ in range(int(lung * SR))]
    for ev in eventi:
        base.air(buf, *ev[1:]) if ev[0] == "air" else nota(buf, T, *ev)
    dati = base.reverb(buf, T["eco"]) if lung > 0.6 else [tuple(b) for b in buf]
    picco = max(max(abs(l), abs(r)) for l, r in dati) or 1.0
    g = min(riferimento(evento) / forza(dati), 10 ** (-3 / 20) / picco)     # mai oltre -3 dB
    fine = int(.03 * SR)
    pcm = bytearray()
    for i, (l, r) in enumerate(dati):
        k = g * min(1.0, (len(dati) - i) / fine) * 32767
        pcm += struct.pack("<hh", int(l * k), int(r * k))
    fd, tmp = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(bytes(pcm))
    out = os.path.join(cartella, evento + ".oga")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", "6", out], check=True)
    os.remove(tmp)
    return out


def notte(a):
    """La stessa nota di sera: meno brillante e un po' piu' piano, come nel tema «vetro (notte)»."""
    da, verso = a
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", da, "-af", "lowpass=f=2600:p=1,volume=-2.5dB",
                    "-c:a", "libvorbis", "-q:a", "6", verso], check=True)


def _crea(a):
    return crea(*a)


def installa(timbri, radice=os.path.expanduser("~/.local/share/sounds")):
    with base.Pool(min(8, os.cpu_count() or 2)) as pool:
        lavori = []
        for t in timbri:
            for coda in ("", "-notte"):
                d = os.path.join(radice, "mochaglass-%s%s" % (t, coda))
                os.makedirs(os.path.join(d, "stereo"), exist_ok=True)
                with open(os.path.join(d, "index.theme"), "w") as fh:
                    fh.write(base.INDEX.replace("Name=Mocha OS", "Name=Mocha OS: %s%s" % (TIMBRI[t]["nome"], " (notte)" if coda else ""))
                             .replace("Suoni di vetro in Re pentatonico, sintetizzati", trad("Timbro «%s», sintetizzato") % TIMBRI[t]["nome"]))
            lavori += [(t, e, os.path.join(radice, "mochaglass-" + t, "stereo")) for e in base.SOUNDS]
        lavori.sort(key=lambda x: -base.SOUNDS[x[1]][0])
        fatti = pool.map(_crea, lavori, chunksize=1)
        pool.map(notte, [(f, f.replace("/stereo/", "-notte/stereo/")) for f in fatti], chunksize=4)
    print(len(fatti), "suoni, piu' le varianti per la notte, in", radice)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["installa"] and all(t in TIMBRI for t in a[1:]):
        installa(a[1:] or list(TIMBRI))
        sys.exit(0)
    if len(a) < 2 or a[0] not in TIMBRI:
        sys.exit(__doc__ + trad("\nTimbri: ") + ", ".join(TIMBRI))
    os.makedirs(a[1], exist_ok=True)
    with base.Pool(min(6, os.cpu_count() or 2)) as pool:
        fatti = pool.map(_crea, [(a[0], e, a[1]) for e in (a[2:] or sorted(base.SOUNDS))])
    print(len(fatti), "suoni in", a[1])
