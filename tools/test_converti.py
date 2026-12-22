"""Prove vere della conversione dei file dell'isola: file piccoli creati al momento, in una cartella temporanea."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import island as I  # noqa: E402


def tipo(f):
    return subprocess.run(["file", "-b", "--mime-type", f], capture_output=True, text=True).stdout.strip()


class Converti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory()
        d = cls.d = cls.t.name
        run = lambda *c: subprocess.run(c, check=True, capture_output=True)
        run("magick", "-size", "1600x1000", "plasma:red-blue", d + "/foto grande.png")
        run("magick", "-size", "60x60", "xc:none", "-fill", "red", "-draw", "circle 30,30 30,5", d + "/icona.png")
        open(d + "/logo.svg", "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10"><rect width="20" height="10" fill="blue"/></svg>')
        run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=2:s=641x361", "-f", "lavfi", "-i", "sine=d=2",
            "-c:v", "libvpx-vp9", "-deadline", "realtime", "-c:a", "libopus", d + "/clip.webm")
        open(d + "/nota.txt", "w").write("Prova della conversione, perché no.\n")

    @classmethod
    def tearDownClass(cls):
        cls.t.cleanup()

    def c(self, f, ext, **k):
        return I.convert_file(os.path.join(self.d, f), ext, **k)

    def test_immagini(self):
        for ext, m in (("jpg", "image/jpeg"), ("webp", "image/webp"), ("pdf", "application/pdf")):
            self.assertEqual(tipo(self.c("foto grande.png", ext)), m)
        o = self.c("foto grande.png", "leggero")
        self.assertTrue(o.endswith("foto grande leggero.jpg") and os.path.getsize(o) < os.path.getsize(self.d + "/foto grande.png") / 3, o)
        with self.assertRaisesRegex(RuntimeError, "già leggero"):
            I.convert_file(o, "leggero")
        self.assertEqual(tipo(self.c("logo.svg", "png")), "image/png")

    def test_pdf(self):
        u = I.pdf_unico([self.d + "/icona.png", self.d + "/foto grande.png"])
        self.assertEqual(os.path.basename(u), "Immagini.pdf")
        pag = self.c("Immagini.pdf", "png")
        self.assertEqual(len(os.listdir(pag)), 2)
        with self.assertRaisesRegex(RuntimeError, "immagini"):
            self.c("Immagini.pdf", "txt")

    def test_video(self):
        visti = []
        m = self.c("clip.webm", "mp4", passo=visti.append)
        s = I._sonda(m)
        self.assertEqual((s["video"], s["audio"]), ("h264", "aac"))
        self.assertTrue(all(0 <= x < 1 for x in visti))
        self.assertEqual(tipo(self.c("clip.webm", "mp3")), "audio/mpeg")
        self.assertEqual(tipo(self.c("clip.webm", "gif")), "image/gif")

    def test_annulla(self):
        prima = set(os.listdir(self.d))
        with self.assertRaises(I.Annullata):
            self.c("clip.webm", "mp4", lavoro={"stop": True})
        self.assertEqual(set(os.listdir(self.d)), prima)

    def test_documento(self):
        o = self.c("nota.txt", "pdf")
        self.assertEqual(tipo(o), "application/pdf")
        self.assertIn("perché", open(I.convert_file(o, "txt")).read())

    def test_schede(self):
        a = lambda *f: [x["id"][5:] for x in I.classify_files([os.path.join(self.d, y) for y in f])["actions"]]
        self.assertEqual(a("foto grande.png"), ["jpg", "webp", "pdf", "leggero"])
        self.assertEqual(a("foto grande.png", "icona.png"), ["jpg", "webp", "unico", "leggero"])
        self.assertEqual(a("clip.webm"), ["mp4", "leggero", "gif", "mp3"])
        self.assertIsNone(I.classify_files([self.d + "/nota.txt", self.d + "/icona.png"]))


if __name__ == "__main__":
    unittest.main()
