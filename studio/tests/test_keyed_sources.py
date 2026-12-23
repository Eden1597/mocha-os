import io, json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources  # noqa: E402


class Resp(io.BytesIO):
    def __init__(self, data, url=""):
        super().__init__(data if isinstance(data, bytes) else json.dumps(data).encode())
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


FLICKR = {"stat": "ok", "photos": {"page": 1, "pages": 5, "photo": [
    {"id": "1", "owner": "o", "title": "Lago", "ownername": "Ugo", "license": "4", "url_o": "https://live.staticflickr.com/1/1_o.jpg",
     "width_o": 6000, "height_o": 4000, "url_m": "https://live.staticflickr.com/1/1_m.jpg"},
    {"id": "2", "title": "Senza originale", "license": "4", "url_k": "https://live.staticflickr.com/2/2_k.jpg", "width_k": 2048,
     "height_k": 1365, "url_m": "https://live.staticflickr.com/2/2_m.jpg"}]}}
EUROPEANA = {"success": True, "totalResults": 30, "items": [
    {"id": "/1/a", "title": ["Veduta del lago"], "dcCreator": ["Pittore"], "rights": ["http://creativecommons.org/publicdomain/mark/1.0/"],
     "edmIsShownBy": ["https://museo.example/img/a.jpg"], "edmPreview": ["https://api.europeana.eu/thumbnail/v2/url.json?uri=x"],
     "guid": "https://www.europeana.eu/item/1/a"},
    {"id": "/1/b", "title": ["Niente immagine"], "edmPreview": ["https://api.europeana.eu/t"]}]}
SMITHSONIAN = {"response": {"rowCount": 40, "rows": [
    {"id": "s1", "title": "Aurora", "content": {"descriptiveNonRepeating": {
        "record_link": "https://collections.si.edu/s1", "metadata_usage": {"access": "CC0"},
        "online_media": {"media": [{"type": "Images", "idsId": "SI-123",
                                    "content": "https://ids.si.edu/ids/deliveryService?id=SI-123"}]}}}},
    {"id": "s2", "title": "Non libera", "content": {"descriptiveNonRepeating": {
        "metadata_usage": {"access": "Usage conditions apply"},
        "online_media": {"media": [{"type": "Images", "idsId": "X"}]}}}}]}}
REDDIT = {"data": {"after": "t3_x", "children": [
    {"data": {"id": "p1", "title": "Dolomiti all'alba [5120x2880]", "over_18": False, "url": "https://i.redd.it/p1.jpg",
              "permalink": "/r/EarthPorn/comments/p1/x/", "author": "anna", "subreddit": "EarthPorn",
              "preview": {"images": [{"source": {"url": "https://preview.redd.it/p1.jpg?s=1", "width": 5120, "height": 2880},
                                      "resolutions": [{"url": "https://preview.redd.it/p1.jpg?w=640", "width": 640, "height": 360}]}]}}},
    {"data": {"id": "p2", "title": "nsfw", "over_18": True, "url": "https://i.redd.it/p2.jpg"}},
    {"data": {"id": "p3", "title": "galleria", "over_18": False, "url": "https://www.reddit.com/gallery/p3"}}]}}


class KeyedSourcesTest(unittest.TestCase):
    def test_keys_multi_field_and_legacy(self):
        p = os.path.join(tempfile.mkdtemp(), "k.json")
        with open(p, "w") as fh:
            json.dump({"unsplash": "vecchia"}, fh)                      # formato precedente: una stringa
        self.assertEqual(sources.load_keys(p), {"unsplash": {"key": "vecchia"}})
        sources.save_keys({"reddit": {"id": " a ", "secret": "b", "user": ""}, "pexels": {"key": ""}}, p)
        k = sources.load_keys(p)
        self.assertEqual(k, {"reddit": {"id": "a", "secret": "b"}})
        self.assertEqual(oct(os.stat(p).st_mode & 0o777), "0o600")
        a = sources.active({}, keys_path=p)
        self.assertIn("reddit", a)
        self.assertNotIn("flickr", a)
        self.assertIn("rijks", a)                                       # gratuita, senza chiave
        sources.save_keys({"reddit": {"id": "a"}}, p)                   # manca il segreto: non attiva
        self.assertNotIn("reddit", sources.active({}, keys_path=p))

    def test_key_info_lists_every_keyed_source(self):
        ids = [s["id"] for s in sources.KEY_INFO]
        self.assertEqual(set(ids), sources.KEYED)
        for s in sources.KEY_INFO:
            self.assertTrue(s["url"].startswith("https://"))
            self.assertTrue(s["fields"])

    def test_flickr(self):
        q = parse_qs(urlparse(sources.flickr_url("lago", "K", 2)).query)
        self.assertEqual((q["api_key"], q["text"], q["safe_search"], q["page"]), (["K"], ["lago"], ["1"], ["2"]))
        self.assertIn("url_o", q["extras"][0])
        self.assertTrue(set(q["license"][0].split(",")) <= {"1", "2", "3", "4", "5", "6", "7", "9", "10"})
        items, more = sources.flickr_parse(json.dumps(FLICKR))
        self.assertEqual([(i["w"], i["h"]) for i in items], [(6000, 4000), (2048, 1365)])
        self.assertEqual(items[0]["source"], "Flickr")
        self.assertIn("Ugo", items[0]["credit"])
        self.assertTrue(more)

    def test_europeana(self):
        q = parse_qs(urlparse(sources.europeana_url("lago", "K", 1)).query)
        self.assertEqual((q["wskey"], q["reusability"]), (["K"], ["open"]))
        self.assertIn("TYPE:IMAGE", q["qf"])
        items, more = sources.europeana_parse(json.dumps(EUROPEANA), 1)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["fullUrl"], "https://museo.example/img/a.jpg")
        self.assertEqual(items[0]["w"], 0)                             # da misurare
        self.assertTrue(more)

    def test_smithsonian(self):
        items, more = sources.smithsonian_parse(json.dumps(SMITHSONIAN), 1)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["fullUrl"], "https://ids.si.edu/ids/deliveryService?id=SI-123")
        self.assertEqual(items[0]["thumbUrl"], "https://ids.si.edu/ids/deliveryService?id=SI-123&max=500")
        self.assertTrue(more)

    def test_reddit(self):
        items, after = sources.reddit_parse(json.dumps(REDDIT))
        self.assertEqual(len(items), 1)
        i = items[0]
        self.assertEqual((i["w"], i["h"], i["source"]), (5120, 2880, "Reddit"))
        self.assertEqual(i["fullUrl"], "https://i.redd.it/p1.jpg")
        self.assertEqual(i["thumbUrl"], "https://preview.redd.it/p1.jpg?w=640")
        self.assertEqual(i["name"], "Dolomiti all'alba")
        self.assertIn("u/anna", i["credit"])
        self.assertEqual(after, "t3_x")

    def test_reddit_token_uses_app_credentials_only(self):
        seen = {}

        def opener(req, timeout=0):
            seen["auth"] = req.get_header("Authorization")
            seen["body"] = req.data
            return Resp({"access_token": "T", "expires_in": 3600})
        sources._REDDIT_TOKEN.clear()
        tok = sources.reddit_token({"id": "a", "secret": "b"}, opener)
        self.assertEqual(tok, "T")
        self.assertTrue(seen["auth"].startswith("Basic "))
        self.assertEqual(seen["body"], b"grant_type=client_credentials")   # mai la password dell'utente

    def test_rijks_chain(self):
        pages = {
            "https://data.rijksmuseum.nl/search/collection?": {"orderedItems": [{"id": "https://id.rijksmuseum.nl/1"}],
                                                              "next": {"id": "https://data.rijksmuseum.nl/search/collection?pageToken=z"}},
            "https://id.rijksmuseum.nl/1": {"identified_by": [{"type": "Name", "content": "Paesaggio"}],
                                            "shows": [{"id": "https://id.rijksmuseum.nl/2"}]},
            "https://id.rijksmuseum.nl/2": {"digitally_shown_by": [{"id": "https://id.rijksmuseum.nl/3"}]},
            "https://id.rijksmuseum.nl/3": {"access_point": [{"id": "https://iiif.micr.io/AbC/full/max/0/default.jpg"}]},
            "https://iiif.micr.io/AbC/info.json": {"width": 8000, "height": 5000}}

        def opener(req, timeout=0):
            u = req.full_url
            key = next(k for k in pages if u.startswith(k))
            return Resp(pages[key], u)
        items, nxt = sources.rijks_search("paesaggio", None, opener)
        self.assertEqual(len(items), 1)
        i = items[0]
        self.assertEqual((i["w"], i["h"], i["name"], i["source"]), (8000, 5000, "Paesaggio", "Rijksmuseum"))
        self.assertEqual(i["fullUrl"], "https://iiif.micr.io/AbC/full/max/0/default.jpg")
        self.assertEqual(i["thumbUrl"], "https://iiif.micr.io/AbC/full/!500,500/0/default.jpg")
        self.assertIn("pageToken=z", nxt)


if __name__ == "__main__":
    unittest.main()
