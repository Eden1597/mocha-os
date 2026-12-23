import hashlib, io, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kdestore  # noqa: E402

PNG = b"\x89PNG-grande"
XML = """<?xml version="1.0"?><ocs><meta><status>ok</status><totalitems>30</totalitems><itemsperpage>10</itemsperpage></meta><data>
<content details="full"><id>111</id><name>Monti &amp; lago</name><score>72</score><detailpage>https://store.kde.org/p/111</detailpage>
<previewpic1>https://images.pling.com/cache/770x540-4/img/a.png</previewpic1>
<downloadlink1>https://files06.pling.com/api/files/download/j/small</downloadlink1><downloadname1>small.png</downloadname1><downloadsize1>10</downloadsize1><downloadtags1>data##mimetype=image/png</downloadtags1>
<downloadlink2>https://files06.pling.com/api/files/download/j/big</downloadlink2><downloadname2>big wall.png</downloadname2><downloadsize2>2800</downloadsize2><downloadtags2>data##mimetype=image/png</downloadtags2><downloadmd5sum2>%s</downloadmd5sum2>
<downloadlink3>https://files06.pling.com/api/files/download/j/pack</downloadlink3><downloadname3>pack.tar.gz</downloadname3><downloadsize3>90000</downloadsize3><downloadtags3>data##mimetype=application/gzip</downloadtags3>
</content>
<content><id>222</id><name>Solo archivio</name><previewpic1>https://images.pling.com/x.png</previewpic1>
<downloadlink1>https://files06.pling.com/api/files/download/j/z</downloadlink1><downloadname1>a.zip</downloadname1><downloadtags1>data##mimetype=application/zip</downloadtags1></content>
<content><id>333</id><name>Altrove</name><previewpic1>https://evil.example/x.png</previewpic1>
<downloadlink1>https://evil.example/x.png</downloadlink1><downloadname1>x.png</downloadname1><downloadtags1>data##mimetype=image/png</downloadtags1></content>
</data></ocs>""" % hashlib.md5(PNG).hexdigest()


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


class KdeStoreTest(unittest.TestCase):
    def test_build_url(self):
        u = urlparse(kdestore.build_url("  lago  monti ", sort="toplist", page=3))
        self.assertEqual(u.netloc, "api.kde-look.org")
        q = parse_qs(u.query)
        self.assertEqual(q["search"], ["lago monti"])
        self.assertEqual(q["sortmode"], ["high"])
        self.assertEqual(q["page"], ["2"])                 # OCS conta da 0
        self.assertIn("298", q["categories"][0].split("x"))
        self.assertEqual(parse_qs(urlparse(kdestore.build_url("", sort="date_added")).query)["sortmode"], ["new"])

    def test_parse_picks_biggest_image_and_skips_others(self):
        items, meta = kdestore.parse(XML)
        self.assertEqual([i["id"] for i in items], ["111"])
        i = items[0]
        self.assertEqual(i["path"], "kdestore:111")
        self.assertEqual(i["name"], "Monti & lago")
        self.assertTrue(i["fullUrl"].endswith("/big"))
        self.assertEqual(i["fileName"], "big wall.png")
        self.assertEqual(i["size"], 2800 * 1024)
        self.assertEqual(i["source"], "KDE Store")
        self.assertEqual(meta, {"page": 1, "last": 3, "total": 30})
        self.assertEqual(kdestore.parse("<rotto"), ([], {"page": 1, "last": 1, "total": 0}))

    def test_download_checks_md5_and_names_file(self):
        item = kdestore.parse(XML)[0][0]
        d = tempfile.mkdtemp()
        p = kdestore.download(item, d, opener=lambda req, timeout=0: Resp(PNG, "https://files06.pling.com/x"),
                              refresh=lambda i: i)
        self.assertEqual(os.path.basename(p), "kdestore-111-big-wall.png")
        self.assertEqual(open(p, "rb").read(), PNG)
        with self.assertRaises(ValueError):
            kdestore.download(item, tempfile.mkdtemp(), refresh=lambda i: i,
                              opener=lambda req, timeout=0: Resp(b"corrotto", "https://files06.pling.com/x"))

    def test_download_accepts_store_cdn(self):
        item = kdestore.parse(XML)[0][0]
        p = kdestore.download(item, tempfile.mkdtemp(), refresh=lambda i: i, opener=lambda req, timeout=0:
                              Resp(PNG, "https://ocs-dl.fra1.cdn.digitaloceanspaces.com/data/files/1/x.png?sig=1"))
        self.assertTrue(os.path.exists(p))
        with self.assertRaises(ValueError):
            kdestore.download(item, tempfile.mkdtemp(), refresh=lambda i: i, opener=lambda req, timeout=0:
                              Resp(PNG, "https://evil.digitaloceanspaces.com/x.png"))

    def test_download_refuses_redirect_elsewhere(self):
        item = kdestore.parse(XML)[0][0]
        with self.assertRaises(ValueError):
            kdestore.download(item, tempfile.mkdtemp(), refresh=lambda i: i,
                              opener=lambda req, timeout=0: Resp(PNG, "https://evil.example/x.png"))


if __name__ == "__main__":
    unittest.main()
