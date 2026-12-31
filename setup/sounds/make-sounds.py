#!/usr/bin/env python3
"""Mocha OS — tema di suoni di sistema, sintetizzato da zero (nessun campione scaricato).

Timbro "vetro": rintocchi con parziali non armoniche (come un bicchiere di cristallo), attacco
morbido, riverbero leggero. Tutto in Re pentatonico, cosi' i suoni sono una famiglia.
Uscita: ~/.local/share/sounds/mochaglass (tema freedesktop, eredita Ocean per cio' che manca).
Uso: python3 make-sounds.py [--attiva] [--notte]   (--notte: variante morbida in mochaglass-notte)
"""
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import wave
from multiprocessing import Pool
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import in_tutte  # noqa: E402

SR = 48000
OUT = os.path.expanduser("~/.local/share/sounds/mochaglass")
# parziali del vetro: (rapporto, ampiezza, rapidita' di smorzamento relativa)
GLASS = [(1.0, 1.0, 1.0), (2.0, 0.18, 1.6), (2.76, 0.42, 2.2), (5.40, 0.16, 3.4), (8.93, 0.06, 5.0)]
NOTE = {"A3": 57, "D4": 62, "E4": 64, "F#4": 66, "G#4": 68, "A4": 69, "B4": 71, "D5": 74, "E5": 76,
        "F#5": 78, "A5": 81, "B5": 83, "D6": 86, "E6": 88, "F#6": 90, "A6": 93}


def hz(n):
    return 440.0 * 2 ** ((NOTE[n] - 69) / 12)


def strike(buf, t, note, vel=1.0, decay=1.2, pan=0.0, bright=1.0):
    """Un rintocco di vetro su buf (lista di coppie L/R) al tempo t (s)."""
    f0 = hz(note)
    start = int(t * SR)
    n = min(len(buf) - start, int(SR * decay * 4))
    gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    parts = [(2 * math.pi * f0 * r / SR, a * (bright if i else 1.0), d / (decay * SR), random.random() * 6.28)
             for i, (r, a, d) in enumerate(GLASS) if f0 * r < 16000]
    att = int(0.004 * SR)
    for i in range(n):
        s = 0.0
        for w, a, k, ph in parts:
            s += a * math.exp(-k * i) * math.sin(w * i + ph)
        if i < att:
            s *= i / att
        s *= vel
        j = start + i
        buf[j][0] += s * gl
        buf[j][1] += s * gr


def air(buf, t, dur, vel=0.3, sweep=(6000, 1500)):
    """Fruscio filtrato (per cestino e scatto): rumore con passa-basso che scende."""
    start, n = int(t * SR), int(dur * SR)
    yl = yr = 0.0
    for i in range(min(n, len(buf) - start)):
        x = i / n
        fc = sweep[0] + (sweep[1] - sweep[0]) * x
        a = 1 - math.exp(-2 * math.pi * fc / SR)
        yl += a * (random.uniform(-1, 1) - yl)
        yr += a * (random.uniform(-1, 1) - yr)
        env = math.sin(math.pi * x) ** 2 * vel
        buf[start + i][0] += yl * env
        buf[start + i][1] += yr * env


def reverb(buf, mix=0.22):
    """Riverbero di Schroeder leggero, diverso a sinistra e a destra (spazio)."""
    out = []
    for ch, delays in ((0, (1557, 1617, 1491, 1422)), (1, (1601, 1559, 1513, 1447))):
        x = [b[ch] for b in buf]
        acc = [0.0] * len(x)
        for d in delays:
            line, fb, idx = [0.0] * d, 0.78, 0
            for i, v in enumerate(x):
                y = line[idx]
                line[idx] = v + y * fb
                idx = (idx + 1) % d
                acc[i] += y
        for d, g in ((225, 0.5), (341, 0.5)):
            line, idx = [0.0] * d, 0
            for i, v in enumerate(acc):
                y = line[idx]
                line[idx] = v + y * g
                acc[i] = y - g * v
                idx = (idx + 1) % d
        out.append([(1 - mix) * a + mix * 0.25 * b for a, b in zip(x, acc)])
    return list(zip(out[0], out[1]))


def render(name, length, events, peak_db=-6.0, wet=0.22):
    random.seed(name)
    buf = [[0.0, 0.0] for _ in range(int(length * SR))]
    for ev in events:
        if ev[0] == "air":
            air(buf, *ev[1:])
        else:
            strike(buf, *ev)
    data = reverb(buf, wet) if wet else [tuple(b) for b in buf]
    peak = max(max(abs(l), abs(r)) for l, r in data) or 1.0
    g = 10 ** (peak_db / 20) / peak
    fade = int(0.03 * SR)
    frames = bytearray()
    for i, (l, r) in enumerate(data):
        k = g * (min(1.0, (len(data) - i) / fade))
        frames += struct.pack("<hh", int(max(-1, min(1, l * k)) * 32767), int(max(-1, min(1, r * k)) * 32767))
    return bytes(frames)


def arp(notes, step=0.09, vel=0.8, decay=1.0, pans=None, t0=0.0):
    pans = pans or [(-0.4 + 0.8 * i / max(1, len(notes) - 1)) for i in range(len(notes))]
    return [(t0 + i * step, n, vel, decay, pans[i]) for i, n in enumerate(notes)]


# nome evento -> (durata s, eventi, picco dB)   eventi: (t, nota, vel, smorzamento, pan[, brillantezza])
SOUNDS = {
    "desktop-login": (3.4, arp(["D4", "A4", "D5", "F#5", "A5", "D6"], 0.16, 0.8, 1.6), -5),
    "desktop-logout": (2.8, arp(["A5", "F#5", "D5", "A4", "D4"], 0.15, 0.75, 1.4), -6),
    "service-login": (1.6, arp(["D5", "A5"], 0.12, 0.7, 0.9), -9),
    "service-logout": (1.6, arp(["A5", "D5"], 0.12, 0.7, 0.9), -9),
    "theme-demo": (3.4, arp(["D4", "A4", "D5", "F#5", "A5", "D6"], 0.16, 0.8, 1.6), -5),

    "message-new-instant": (1.4, arp(["A5", "D6"], 0.09, 0.75, 0.7), -8),
    "message-highlight": (1.4, arp(["A5", "D6", "F#6"], 0.08, 0.75, 0.7), -8),
    "message-attention": (1.4, [(0, "D6", 0.7, 0.4, 0.2), (0.16, "D6", 0.8, 0.7, -0.2)], -8),
    "message-new-email": (1.6, arp(["A5", "B5", "D6"], 0.1, 0.7, 0.8), -9),
    "message-sent-instant": (0.9, [(0, "E6", 0.6, 0.35, 0.3)], -13),
    "message-contact-in": (1.2, arp(["D5", "A5"], 0.07, 0.6, 0.6), -11),
    "message-contact-out": (1.2, arp(["A5", "D5"], 0.07, 0.6, 0.6), -11),

    "dialog-information": (1.3, [(0, "F#5", 0.7, 0.8, 0.0)], -10),
    "dialog-question": (1.4, arp(["A5", "B5"], 0.13, 0.7, 0.8), -10),
    "dialog-warning": (1.5, arp(["D5", "A4"], 0.14, 0.8, 0.9), -8),
    "dialog-warning-auth": (1.5, arp(["E5", "A5"], 0.12, 0.75, 0.9), -9),
    "dialog-error": (1.6, [(0, "D4", 0.8, 1.0, -0.2), (0, "G#4", 0.6, 1.0, 0.2), (0.13, "D4", 0.6, 1.0, 0.0)], -7),
    "dialog-error-serious": (2.0, [(0, "A3", 0.8, 1.0, -0.2), (0, "D4", 0.7, 1.0, 0.0), (0, "G#4", 0.5, 1.0, 0.2),
                                   (0.28, "A3", 0.8, 1.0, -0.2), (0.28, "G#4", 0.5, 1.0, 0.2)], -6),
    "dialog-error-critical": (2.4, [(t, n, 0.8, 1.0, p) for t in (0, 0.26, 0.52)
                                    for n, p in (("A3", -0.2), ("D4", 0.0), ("G#4", 0.2))], -5),

    "bell": (0.6, [(0, "D6", 0.6, 0.18, 0.0, 0.6)], -16),
    "bell-window-system": (0.5, [(0, "A5", 0.6, 0.14, 0.0, 0.5)], -18),
    "audio-volume-change": (0.45, [(0, "A5", 0.6, 0.12, 0.0, 0.5)], -15),
    "button-pressed": (0.3, [(0, "D6", 0.5, 0.06, 0.0, 0.4)], -18),
    "button-pressed-modifier": (0.3, [(0, "A5", 0.5, 0.06, 0.0, 0.4)], -18),

    "device-added": (1.3, arp(["D5", "A5"], 0.08, 0.75, 0.7), -9),
    "device-removed": (1.3, arp(["A5", "D5"], 0.08, 0.75, 0.7), -9),
    "media-insert-request": (1.3, arp(["D5", "E5"], 0.1, 0.7, 0.8), -10),
    "power-plug": (1.2, arp(["D5", "F#5", "A5"], 0.06, 0.7, 0.6), -10),
    "power-unplug": (1.2, arp(["A5", "F#5", "D5"], 0.06, 0.7, 0.6), -10),
    "battery-full": (1.8, arp(["D5", "F#5", "A5", "D6"], 0.1, 0.7, 0.9), -9),
    "battery-low": (1.6, [(0, "A4", 0.8, 0.7, -0.1), (0.25, "A4", 0.8, 0.9, 0.1)], -8),
    "battery-caution": (2.0, [(0, "A4", 0.8, 0.6, -0.2), (0.22, "A4", 0.8, 0.6, 0.0), (0.44, "D4", 0.9, 1.0, 0.2)], -6),

    "completion-success": (1.8, arp(["D5", "F#5", "A5"], 0.07, 0.8, 1.0), -8),
    "outcome-success": (1.8, arp(["D5", "F#5", "A5"], 0.07, 0.8, 1.0), -8),
    "complete-media-burn": (1.8, arp(["D5", "F#5", "A5", "D6"], 0.08, 0.8, 1.0), -8),
    "completion-fail": (1.6, arp(["B4", "F#4"], 0.15, 0.8, 0.9), -8),
    "outcome-failure": (1.6, arp(["B4", "F#4"], 0.15, 0.8, 0.9), -8),
    "complete-media-error": (1.6, arp(["B4", "F#4"], 0.15, 0.8, 0.9), -8),
    "completion-partial": (1.4, arp(["D5", "E5"], 0.1, 0.7, 0.8), -10),
    "completion-rotation": (1.0, arp(["D6", "A5", "F#5"], 0.05, 0.5, 0.3), -14),
    "game-over-winner": (2.6, arp(["D5", "F#5", "A5", "D6", "F#6", "A6"], 0.1, 0.8, 1.2), -6),
    "game-over-loser": (2.2, arp(["A5", "F#5", "D5", "A4", "F#4"], 0.16, 0.75, 1.0), -7),

    "trash-empty": (1.4, [("air", 0.0, 0.45, 0.35, (7000, 1200))] + arp(["D6", "A5", "D5"], 0.07, 0.45, 0.4, t0=0.12), -10),
    "camera-shutter": (0.7, [("air", 0.0, 0.05, 0.9, (9000, 4000)), ("air", 0.09, 0.06, 0.7, (7000, 2500)),
                             (0.02, "E6", 0.25, 0.1, 0.0, 0.3)], -11),

    "alarm-clock-elapsed": (4.6, [ev for k in range(3) for ev in arp(["D5", "A5", "F#5", "A5"], 0.14, 0.8, 0.6, t0=k * 1.4)], -5),
    # ---- Suoni Mocha 2: gli eventi di Mocha OS (ogni modalità ha il suo accordo) ----
    "mocha-mode-concentrazione": (2.0, arp(["D5", "A5", "E6"], 0.16, 0.6, 1.4), -11),
    "mocha-mode-gioco": (1.6, arp(["D5", "F#5", "A5", "D6"], 0.05, 0.8, 0.8), -9),
    "mocha-mode-presentazione": (1.4, arp(["A5", "D6"], 0.1, 0.6, 0.8), -12),
    "mocha-mode-relax": (2.6, arp(["A4", "D5", "F#5", "A5"], 0.22, 0.55, 1.8), -12),
    "mocha-mode-off": (1.4, arp(["A5", "F#5", "D5"], 0.1, 0.5, 0.8), -13),
    "mocha-focus-start": (2.2, arp(["D5", "A5", "D6"], 0.18, 0.6, 1.4), -10),
    "mocha-focus-end": (3.4, arp(["D5", "F#5", "A5", "D6", "F#6"], 0.14, 0.75, 1.6), -7),
    "mocha-ai-done": (1.0, [(0, "F#6", 0.45, 0.5, 0.2, 0.6), (0.07, "A6", 0.35, 0.5, -0.2, 0.6)], -16),
    "mocha-ai-start": (0.8, [(0, "D6", 0.4, 0.3, 0.0, 0.5)], -18),
    "mocha-lens": (1.0, [("air", 0.0, 0.08, 0.5, (8000, 3000))] + arp(["A5", "E6"], 0.06, 0.5, 0.5, t0=0.05), -13),
    "mocha-reminder": (2.4, arp(["A5", "D6", "A5", "F#6"], 0.16, 0.75, 0.9), -7),
    "mocha-island-open": (0.6, [(0, "A5", 0.4, 0.2, 0.0, 0.5)], -19),
    "phone-incoming-call": (4.2, [ev for k in range(2) for ev in arp(["A5", "D6", "B5", "D6", "A5"], 0.12, 0.8, 0.7, t0=k * 1.9)], -5),
}


NIGHT = "--notte" in sys.argv
if NIGHT:                                   # stesso tema, piu' morbido e scuro per la sera
    OUT = OUT + "-notte"


def soften(events):
    """Variante notte: meno brillante, un filo piu' piano e piu' lungo."""
    out = []
    for ev in events:
        if ev[0] == "air":
            out.append(ev[:3] + (ev[3] * 0.6,) + ev[4:])
            continue
        t, note, vel, decay, pan = ev[:5]
        bright = ev[5] if len(ev) > 5 else 1.0
        out.append((t, note, vel * 0.85, decay * 1.25, pan, bright * 0.45))
    return out


def build(item):
    name, (length, events, peak) = item
    if NIGHT:
        events, peak, length = soften(events), peak - 4, length * 1.15
    wet = 0.0 if length <= 0.6 else 0.22          # i tocchi brevissimi restano asciutti e discreti
    pcm = render(name, length, events, peak, wet)
    fd, tmp = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm)
    out = os.path.join(OUT, "stereo", name + ".oga")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", "6", out], check=True)
    os.remove(tmp)
    return name


INDEX = """[Sound Theme]
Name=Mocha OS
Comment=Suoni di vetro in Re pentatonico, sintetizzati per Mocha OS
Inherits=ocean,freedesktop
Directories=stereo

[stereo]
OutputProfile=stereo
"""


def in_lingue(testo):
    """Il nome e la descrizione del tema in tutte le lingue: li mostrano le Impostazioni."""
    return re.sub(r"^(Name|Comment)=(.*)$", lambda m: "\n".join("%s%s=%s" % (m[1], "[%s]" % l if l else "", v) for l, v in in_tutte(m[2]).items()), testo, flags=re.M)


def main():
    os.makedirs(os.path.join(OUT, "stereo"), exist_ok=True)
    with open(os.path.join(OUT, "index.theme"), "w") as fh:
        fh.write(in_lingue(INDEX.replace("Name=Mocha OS", "Name=Mocha OS (notte)") if NIGHT else INDEX))
    with Pool(min(8, os.cpu_count() or 2)) as pool:
        done = pool.map(build, sorted(SOUNDS.items(), key=lambda kv: -kv[1][0]))
    print(len(done), "suoni in", OUT)
    if "--attiva" in sys.argv:
        subprocess.run(["kwriteconfig6", "--file", "kdeglobals", "--group", "Sounds", "--key", "Theme", "mochaglass"], check=True)
        subprocess.run(["kwriteconfig6", "--file", "kdeglobals", "--group", "Sounds", "--key", "Enable", "true"], check=True)
        print("tema attivato")


if __name__ == "__main__":
    main()
