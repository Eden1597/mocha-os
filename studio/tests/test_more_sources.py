import io, json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources  # noqa: E402

CLEVELAND = {"info": {"total": 40}, "data": [
    {"id": 1, "title": "Vale of Kashmir", "url": "https://clevelandart.org/art/1", "creators": [{"description": "A. Bierstadt"}],
     "images": {"web": {"url": "https://openaccess-cdn.clevelandart.org/1/1_web.jpg", "width": "893", "height": "500"},
                "print": {"url": "https://openaccess-cdn.clevelandart.org/1/1_print.jpg", "width": "3400", "height": "1857"}}},
    {"id": 2, "title": "Senza print", "images": {"web": {"url": "https://openaccess-cdn.clevelandart.org/2/2_web.jpg"}}}]}
MET_OBJ = {"objectID": 10181, "title": "Landscape", "artistDisplayName": "R. Blakelock", "isPublicDomain": True,
           "primaryImage": "https://images.metmuseum.org/CRDImages/ad/original/ap29.35.jpg",
           "primaryImageSmall": "https://images.metmuseum.org/CRDImages/ad/web-large/ap29.35.jpg",
           "objectURL": "https://www.metmuseum.org/art/collection/search/10181"}
BING = {"images": [
    {"title": "Life along the water's edge", "copyright": "Mangrove Canal, Sanibel Island, Florida (© Getty)",
     "urlbase": "/th?id=OHR.Mangrove_EN-US123", "copyrightlink": "https://www.bing.com/search?q=x"},
    {"title": "Giganti a rischio", "copyright": "Montagne dell'Himalaya, India", "urlbase": "/th?id=OHR.Chopta_IT-IT1"}]}
UNSPLASH = {"total": 100, "total_pages": 9, "results": [
    {"id": "abc", "width": 6000, "height": 4000, "description": "lake", "alt_description": "blue lake",
     "urls": {"full": "https://images.unsplash.com/photo-1?fm=jpg&q=85", "small": "https://images.unsplash.com/photo-1?w=400"},
     "links": {"html": "https://unsplash.com/photos/abc", "download_location": "https://api.unsplash.com/photos/abc/download"},
     "user": {"name": "Ana"}}]}
PEXELS = {"total_results": 50, "next_page": "x", "photos": [
    {"id": 7, "width": 5000, "height": 3000, "url": "https://www.pexels.com/photo/7/", "alt": "Mountain",
     "photographer": "Bo", "src": {"original": "https://images.pexels.com/photos/7/a.jpeg", "medium": "https://images.pexels.com/photos/7/a.jpeg?h=350"}}]}


class MoreSourcesTest(unittest.TestCase):
    def test_cleveland(self):
        q = parse_qs(urlparse(sources.cleveland_url("lake", 2)).query)
        self.assertEqual((q["q"], q["type"], q["cc0"], q["skip"]), (["lake"], ["Painting"], ["1"], [str(sources.PER_SOURCE)]))
        items, more = sources.cleveland_parse(json.dumps(CLEVELAND), 1)
        self.assertEqual(len(items), 1)
        i = items[0]
        self.assertEqual((i["w"], i["h"], i["source"]), (3400, 1857, "Cleveland Museum"))
        self.assertTrue(i["fullUrl"].endswith("_print.jpg"))
        self.assertIn("A. Bierstadt", i["credit"])
        self.assertTrue(more)

    def test_met_object(self):
        i = sources.met_item(MET_OBJ)
        self.assertEqual(i["fullUrl"], MET_OBJ["primaryImage"])
        self.assertEqual(i["thumbUrl"], MET_OBJ["primaryImageSmall"])
        self.assertEqual(i["source"], "Met Museum")
        self.assertIsNone(sources.met_item(dict(MET_OBJ, isPublicDomain=False)))
        self.assertIsNone(sources.met_item(dict(MET_OBJ, primaryImage="")))

    def test_bing_matches_words_in_any_language(self):
        items = sources.bing_match(BING["images"], "mangrove florida")
        self.assertEqual(len(items), 1)
        i = items[0]
        self.assertEqual(i["fullUrl"], "https://www.bing.com/th?id=OHR.Mangrove_EN-US123_UHD.jpg")
        self.assertEqual((i["w"], i["h"]), (3840, 2160))
        self.assertEqual(len(sources.bing_match(BING["images"], "himalaya")), 1)
        self.assertEqual(sources.bing_match(BING["images"], "deserto"), [])

    def test_unsplash_and_pexels(self):
        items, more = sources.unsplash_parse(json.dumps(UNSPLASH), 1)
        i = items[0]
        self.assertEqual((i["w"], i["h"], i["source"]), (6000, 4000, "Unsplash"))
        self.assertIn("Ana", i["credit"])
        self.assertEqual(i["trackUrl"], "https://api.unsplash.com/photos/abc/download")
        self.assertTrue(more)
        items, more = sources.pexels_parse(json.dumps(PEXELS))
        self.assertEqual((items[0]["w"], items[0]["fullUrl"]), (5000, "https://images.pexels.com/photos/7/a.jpeg"))
        self.assertTrue(more)

    def test_keys_enable_sources(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "keys.json")
        self.assertNotIn("unsplash", sources.active({}, keys_path=p))
        sources.save_keys({"unsplash": " abc ", "pexels": ""}, p)
        self.assertEqual(oct(os.stat(p).st_mode & 0o777), "0o600")
        a = sources.active({}, keys_path=p)
        self.assertIn("unsplash", a)
        self.assertNotIn("pexels", a)
        self.assertEqual(sources.load_keys(p)["unsplash"], {"key": "abc"})

    def test_thumb_hosts(self):
        for src, u in (("Cleveland Museum", "https://openaccess-cdn.clevelandart.org/1/1_web.jpg"),
                       ("Met Museum", "https://images.metmuseum.org/x.jpg"),
                       ("Bing", "https://www.bing.com/th?id=OHR.X_400x240.jpg"),
                       ("Unsplash", "https://images.unsplash.com/photo-1"),
                       ("Pexels", "https://images.pexels.com/photos/7/a.jpeg")):
            self.assertTrue(sources.thumb_ok({"source": src, "thumbUrl": u}), src)
        self.assertFalse(sources.thumb_ok({"source": "Pexels", "thumbUrl": "https://evil.example/a.jpg"}))


if __name__ == "__main__":
    unittest.main()
