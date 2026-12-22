"""Prove dei sottotitoli: tagli delle frasi, frasi inventate, e il giro completo con un motore finto."""
import array
import io
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import sottotitoli as S  # noqa: E402


def voce(sec, amp=4000):
    return array.array("h", [int(amp * math.sin(i / 9)) for i in range(int(S.RATE * sec))])


def zitto(sec):
    return array.array("h", bytes(int(S.RATE * sec) * 2))


class Finto:
    def __init__(self, l="it"):
        self.l, self.lingue, self.durate = l, [], []

    def lingua(self, l):
        self.lingue.append(l)

    def scrivi(self, pcm):
        self.durate.append(len(pcm) / S.RATE)
        return "frase %d" % len(self.durate), self.l


class Prove(unittest.TestCase):
    def gira(self, *pezzi, m=None):
        m, out = m or Finto(), []
        S.ascolta(m, lambda t, c: out.append((t, c)), lambda: False, io.BytesIO(b"".join(p.tobytes() for p in pezzi)))
        return m, out

    def test_frasi(self):
        _m, out = self.gira(voce(2), zitto(1), voce(2), zitto(1))
        self.assertEqual(sum(c for _t, c in out), 2)

    def test_silenzio_e_rumori_corti(self):
        m, out = self.gira(zitto(5), voce(0.25), zitto(2))
        self.assertEqual((m.durate, out), ([], []))

    def test_parlato_senza_pause(self):
        m, out = self.gira(voce(20), zitto(1))
        self.assertEqual(sum(c for _t, c in out), 3)
        self.assertLessEqual(max(m.durate), S.LUNGA + S.PASSO)

    def test_lingua_stabile(self):
        m, _o = self.gira(*[x for _ in range(4) for x in (voce(1.25), zitto(0.75))])
        self.assertEqual(m.lingue, ["auto", "it"])

    def test_inventate(self):
        for t in ("Sottotitoli creati dalla comunità Amara.org", "[Musica]", "♪♪♪", "Grazie per la visione!", "no " * 12):
            self.assertEqual(S.pulito(t), "", t)
        self.assertEqual(S.pulito(" Grazie a tutti,  buonasera. "), "Grazie a tutti, buonasera.")


if __name__ == "__main__":
    unittest.main()
