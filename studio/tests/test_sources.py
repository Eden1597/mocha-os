import io, json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources  # noqa: E402

JPG = b"\xff\xd8\xff\xe0" + b"0" * 100


class Resp(io.BytesIO):
    def __init__(self, data, url=""):
        super().__init__(data)
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


COMMONS = {"continue": {"gsroffset": 24}, "query": {"pages": {
    "1": {"title": "File:Everest, Himalayas.jpg", "index": 2, "imageinfo": [{
        "url": "https://upload.wikimedia.org/wikipedia/commons/9/90/Everest%2C_Himalayas.jpg?utm_source=x",
        "thumburl": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/90/E.jpg/500px-E.jpg", "width": 4032,
        "height": 2688, "size": 8357266, "mime": "image/jpeg", "descriptionurl": "https://commons.wikimedia.org/wiki/File:E.jpg"}]},
    "2": {"title": "File:Map.svg", "index": 1, "imageinfo": [{"url": "https://upload.wikimedia.org/m.svg", "thumburl":
          "https://thumb.wikimedia.org/m.png", "width": 5000, "height": 3000, "mime": "image/svg+xml"}]}}}}

NASA = {"collection": {"metadata": {"total_hits": 318}, "links": [{"rel": "next"}], "items": [
    {"href": "https://images-assets.nasa.gov/image/PIA14417/collection.json",
     "data": [{"nasa_id": "PIA14417", "title": "Dumbbell Nebula", "media_type": "image"}],
     "links": [{"href": "https://images-assets.nasa.gov/image/PIA14417/PIA14417~medium.jpg", "rel": "preview"}]}]}}


class SourcesTest(unittest.TestCase):
    def test_commons_query_and_parse(self):
        u = sources.commons_url("mountains", {"minRes": "2560x1440"}, 0)
        q = parse_qs(urlparse(u).query)
        self.assertIn("filew:>2559", q["gsrsearch"][0])
        self.assertIn("fileh:>1439", q["gsrsearch"][0])
        self.assertIn("filetype:bitmap", q["gsrsearch"][0])
        self.assertIn("incategory:Quality_images", q["gsrsearch"][0])
        items, nxt = sources.commons_parse(json.dumps(COMMONS))
        self.assertEqual([i["name"] for i in items], ["Everest, Himalayas"])      # solo immagini raster
        self.assertEqual(items[0]["fullUrl"], "https://upload.wikimedia.org/wikipedia/commons/9/90/Everest%2C_Himalayas.jpg")
        self.assertEqual(nxt, 24)

    def test_nasa_parse(self):
        items, more = sources.nasa_parse(json.dumps(NASA))
        self.assertEqual(items[0]["id"], "PIA14417")
        self.assertEqual(items[0]["thumbUrl"], "https://images-assets.nasa.gov/image/PIA14417/PIA14417~medium.jpg")
        self.assertEqual(items[0]["res"], "")
        self.assertTrue(more)

    def test_keep_filters_known_sizes_only(self):
        f = {"minRes": "2560x1440", "ratio": "16x9"}
        self.assertTrue(sources.keep({"w": 6000, "h": 4000}, f))
        self.assertFalse(sources.keep({"w": 1920, "h": 1080}, f))
        self.assertFalse(sources.keep({"w": 3000, "h": 3000}, f))               # quadrata: non da monitor
        self.assertFalse(sources.keep({"w": 0, "h": 0}, f))                     # sconosciuta: scartata
        self.assertTrue(sources.keep({"w": 0, "h": 0}, {}))                     # ...salvo "qualsiasi"
        self.assertFalse(sources.keep({"w": 5120, "h": 2880}, {"ratio": "32x9"}))
        self.assertTrue(sources.keep({"w": 7680, "h": 2160}, {"ratio": "32x9"}))

    def test_which_sources(self):
        nokeys = os.path.join(tempfile.mkdtemp(), "none.json")
        base = ["wallhaven", "commons", "kde", "rijks", "bing", "cleveland", "met", "nasa"]
        self.assertEqual(sources.active({}, keys_path=nokeys), base)
        self.assertEqual(sources.active({"color": "663399"}, keys_path=nokeys), ["wallhaven"])
        self.assertEqual(sources.active({"cats": "010"}, keys_path=nokeys), ["wallhaven"])
        self.assertEqual(sources.active({"cats": "100"}, keys_path=nokeys), base)

    def test_measure_reads_real_size(self):
        import subprocess
        d = tempfile.mkdtemp()
        img = os.path.join(d, "x.jpg")
        subprocess.run(["magick", "-size", "3000x1500", "xc:teal", img], check=True)
        data = open(img, "rb").read()
        seen = []

        def opener(req, timeout=0):
            seen.append(req.get_header("Range"))
            return Resp(data[:sources.PROBE_BYTES], req.full_url)
        items = sources.measure([{"fullUrl": "https://files06.pling.com/a"}, {"fullUrl": "https://x/\nrotto"}], opener)
        self.assertEqual((items[0]["w"], items[0]["h"], items[0]["res"]), (3000, 1500, "3000×1500"))
        self.assertNotIn("w", items[1])
        self.assertTrue(all(r and r.startswith("bytes=0-") for r in seen))
        nasa = sources.measure([{"fullUrl": "https://images-assets.nasa.gov/c.json"}], opener,
                               resolve=lambda it: "https://images-assets.nasa.gov/x~orig.jpg")
        self.assertEqual(nasa[0]["imageUrl"], "https://images-assets.nasa.gov/x~orig.jpg")

    def test_interleave_and_dedupe(self):
        a = [{"path": "a1", "fullUrl": "https://x/1.jpg"}, {"path": "a2", "fullUrl": "https://x/2.jpg"}]
        b = [{"path": "b1", "fullUrl": "https://x/1.jpg?utm=1"}, {"path": "b2", "fullUrl": "https://x/3.jpg"}]
        out = sources.interleave([a, b], seen=set())
        self.assertEqual([i["path"] for i in out], ["a1", "a2", "b2"])

    def test_fetch_image_checks_type_and_writes(self):
        d = tempfile.mkdtemp()
        p = sources.fetch_image("https://upload.wikimedia.org/a.jpg", d, "commons-Everest",
                                opener=lambda req, timeout=0: Resp(JPG, "https://upload.wikimedia.org/a.jpg"))
        self.assertEqual(os.path.basename(p), "commons-Everest.jpg")
        with self.assertRaises(ValueError):
            sources.fetch_image("https://upload.wikimedia.org/b.jpg", d, "x",
                                opener=lambda req, timeout=0: Resp(b"<html>", "https://upload.wikimedia.org/b.jpg"))
        with self.assertRaises(ValueError):
            sources.fetch_image("http://insicuro/a.jpg", d, "y", opener=lambda req, timeout=0: Resp(JPG))

    def test_credit_file(self):
        d = tempfile.mkdtemp()
        sources.add_credit(d, "commons-E.jpg", "Everest — autore X — CC BY-SA — https://commons.wikimedia.org/wiki/File:E.jpg")
        sources.add_credit(d, "commons-E.jpg", "Everest — autore X — CC BY-SA — https://commons.wikimedia.org/wiki/File:E.jpg")
        with open(os.path.join(d, "CREDITI.txt")) as fh:
            txt = fh.read()
        self.assertEqual(txt.count("commons-E.jpg"), 1)


if __name__ == "__main__":
    unittest.main()
