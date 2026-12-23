import io, json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import online  # noqa: E402

SAMPLE = {"meta": {"current_page": 1, "last_page": 3, "total": 70},
          "data": [{"id": "49vjwx", "url": "https://wallhaven.cc/w/49vjwx", "purity": "sfw", "dimension_x": 3840,
                    "dimension_y": 2160, "resolution": "3840x2160", "file_size": 4561502, "file_type": "image/png",
                    "colors": ["#424153"], "path": "https://w.wallhaven.cc/full/49/wallhaven-49vjwx.png",
                    "thumbs": {"large": "https://th.wallhaven.cc/lg/49/49vjwx.jpg", "small": "https://th.wallhaven.cc/small/49/49vjwx.jpg"}},
                   {"id": "nsfw01", "purity": "sketchy", "dimension_x": 1, "dimension_y": 1, "resolution": "1x1",
                    "path": "https://w.wallhaven.cc/full/ns/x.jpg", "thumbs": {"large": "https://th.wallhaven.cc/lg/ns/x.jpg"}},
                   {"id": "evil01", "purity": "sfw", "dimension_x": 1, "dimension_y": 1, "resolution": "1x1",
                    "path": "https://evil.example/x.jpg", "thumbs": {"large": "https://th.wallhaven.cc/lg/ev/x.jpg"}}]}


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class OnlineTest(unittest.TestCase):
    def test_build_url_filters(self):
        u = online.build_url("zelda  forest", min_res="2560x1440", ratio="16x9", cats="110", sort="toplist",
                             color="663399", page=2)
        p = urlparse(u)
        self.assertEqual(p.netloc, "wallhaven.cc")
        q = parse_qs(p.query)
        self.assertEqual(q["q"], ["zelda forest"])
        self.assertEqual(q["purity"], ["100"])          # solo adatti a tutti, sempre
        self.assertEqual(q["atleast"], ["2560x1440"])
        self.assertEqual(q["ratios"], ["16x9"])
        self.assertEqual(q["categories"], ["110"])
        self.assertEqual(q["sorting"], ["toplist"])
        self.assertEqual(q["colors"], ["663399"])
        self.assertEqual(q["page"], ["2"])

    def test_build_url_defaults_and_bad_values(self):
        q = parse_qs(urlparse(online.build_url("", ratio="tutte", color="ff00ff", sort="boh", cats="000")).query)
        self.assertNotIn("ratios", q)
        self.assertNotIn("colors", q)                   # colore non nella tavolozza di Wallhaven
        self.assertEqual(q["sorting"], ["relevance"])
        self.assertEqual(q["categories"], ["111"])
        self.assertEqual(q["purity"], ["100"])

    def test_parse_keeps_only_safe_wallhaven_items(self):
        items, meta = online.parse(json.dumps(SAMPLE))
        self.assertEqual([i["id"] for i in items], ["49vjwx"])
        i = items[0]
        self.assertEqual(i["res"], "3840×2160")
        self.assertEqual(i["thumbUrl"], "https://th.wallhaven.cc/lg/49/49vjwx.jpg")
        self.assertEqual(i["path"], "wallhaven:49vjwx")
        self.assertEqual(meta, {"page": 1, "last": 3, "total": 70})
        self.assertEqual(online.parse("rotto"), ([], {"page": 1, "last": 1, "total": 0}))

    def test_fetch_thumb_cached(self):
        d = tempfile.mkdtemp()
        calls = []

        def opener(req, timeout=0):
            calls.append(req.full_url)
            return Resp(b"\xff\xd8jpeg")
        url = "https://th.wallhaven.cc/lg/49/49vjwx.jpg"
        a = online.fetch_thumb(url, cache=d, opener=opener)
        b = online.fetch_thumb(url, cache=d, opener=opener)
        self.assertEqual(a, b)
        self.assertEqual(len(calls), 1)
        self.assertEqual(open(a, "rb").read(), b"\xff\xd8jpeg")
        self.assertEqual(online.fetch_thumb("https://evil.example/x.jpg", cache=d, opener=opener), "")

    def test_download_to_folder(self):
        d = tempfile.mkdtemp()
        item = online.parse(json.dumps(SAMPLE))[0][0]
        got = []

        def opener(req, timeout=0):
            got.append(req.full_url)
            return Resp(b"\x89PNGdata")
        p = online.download(item, d, opener=opener)
        self.assertEqual(p, os.path.join(d, "wallhaven-49vjwx.png"))
        self.assertEqual(open(p, "rb").read(), b"\x89PNGdata")
        self.assertEqual(online.download(item, d, opener=opener), p)   # gia' scaricato: non riscarica
        self.assertEqual(len(got), 1)
        self.assertEqual([f for f in os.listdir(d) if f.endswith(".part")], [])

    def test_download_refuses_other_hosts(self):
        bad = {"id": "x", "fullUrl": "https://evil.example/x.png"}
        with self.assertRaises(ValueError):
            online.download(bad, tempfile.mkdtemp(), opener=lambda *a, **k: Resp(b""))


if __name__ == "__main__":
    unittest.main()
