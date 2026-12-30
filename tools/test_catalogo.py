"""Prove del catalogo di Mocha TV (TMDB): ricerca e «dove guardarlo», senza rete."""
import json
import os
import sys
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import catalogo as C  # noqa: E402


class Catalogo(unittest.TestCase):
    def test_key_shape(self):
        self.assertTrue(C.valid_shape("0123456789abcdef0123456789ABCDEF"))
        self.assertTrue(C.valid_shape("eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJ4In0.abc_DEF-123"))
        self.assertFalse(C.valid_shape("ciao"))
        self.assertFalse(C.valid_shape("0123456789abcdef0123456789abcde"))

    def test_results_keep_only_films_and_series(self):
        data = {"results": [
            {"media_type": "person", "id": 1, "name": "Attore"},
            {"media_type": "movie", "id": 2, "title": "Film", "release_date": "2021-05-01", "overview": " Trama ",
             "vote_average": 7.456, "poster_path": "/a.jpg"},
            {"media_type": "tv", "id": 3, "name": "Serie", "first_air_date": "2019-01-01"},
            {"media_type": "movie", "id": 4, "title": ""},
        ]}
        r = C.parse_results(data)
        self.assertEqual([x["id"] for x in r], [2, 3])
        self.assertEqual(r[0]["year"], "2021")
        self.assertEqual(r[0]["tipo"], "Film")
        self.assertEqual(r[0]["trama"], "Trama")
        self.assertEqual(r[0]["voto"], 7.5)
        self.assertEqual(r[1]["tipo"], "Serie TV")

    def test_providers(self):
        data = {"results": {"IT": {"link": "https://www.themoviedb.org/movie/2/watch?locale=IT",
            "flatrate": [{"provider_name": "Disney Plus", "display_priority": 2},
                         {"provider_name": "Netflix", "display_priority": 1}],
            "free": [{"provider_name": "Rai Play"}],
            "rent": [{"provider_name": "Apple TV"}, {"provider_name": "Netflix"}],
            "buy": [{"provider_name": "Amazon Video"}]}, "US": {"flatrate": [{"provider_name": "Hulu"}]}}}
        p = C.parse_providers(data, "Il film")
        self.assertEqual([x["name"] for x in p], ["Netflix", "Disney+", "RaiPlay", "Apple TV", "Prime Video"])
        self.assertEqual(p[0]["url"], "https://www.netflix.com/search?q=Il%20film")
        self.assertEqual(p[0]["tipo"], "Abbonamento")
        self.assertEqual(p[1]["appunti"], "Il film")                 # Disney+: niente ricerca diretta
        self.assertEqual(p[2]["tipo"], "Gratis")
        self.assertFalse(p[3]["noto"])                               # servizio sconosciuto: pagina TMDB
        self.assertIn("themoviedb.org", p[3]["url"])
        self.assertEqual(C.parse_providers({"results": {}}, "x"), [])

    def test_own_platform_matches_provider(self):
        data = {"results": {"IT": {"flatrate": [{"provider_name": "Crunchyroll Amazon Channel"}]}}}
        mie = [{"id": "https://crunchyroll.com/", "name": "Crunchyroll"}]
        p = C.parse_providers(data, "One Piece", mie=mie)
        self.assertEqual(p[0]["name"], "Crunchyroll")
        self.assertEqual(p[0]["url"], "https://crunchyroll.com/")
        self.assertEqual(p[0]["appunti"], "One Piece")
        self.assertTrue(p[0]["noto"])

    def test_image_path_is_checked(self):
        self.assertEqual(C._image("/../../etc/passwd", "w342"), "")
        self.assertEqual(C._image("", "w342"), "")

    def _pagina(self, *voci):
        import html
        import urllib.parse
        return "".join('<a href="https://click.justwatch.com/a?cx=1&amp;r=%s" title="%s" target="_blank">'
                       % (html.escape(urllib.parse.quote(u, safe="")), t) for t, u in voci)

    def test_vie_dirette(self):
        v = C.parse_vie(self._pagina(
            ("Guarda Iron Man su Disney Plus", "https://disneyplus.bn5x.net/c/1/2/3?u=https%3A%2F%2Fwww.disneyplus.com%2Fit-it%2Fbrowse%2Fentity-0c52"),
            ("Guarda Dark su Netflix", "https://www.netflix.com/title/80100172"),
            ("Guarda X su HBO Max", "https://www.hbomax.com/it/en/show/9a4a3645-74e0-4e4d-9f35-31464b402357/s1/e1-a/c8b6375a-061d-4c29-89fc-775ff6ac5105"),
            ("Noleggia X su Timvision", "https://www.timvision.it/h/TVOD1?autoplay=true"),
            ("Guarda X su Sky Go", "https://skygo.sky.it/"),
            ("Guarda X su Rotto", "https://[1/x"), ("Guarda X su Male", "http://male.example/x"), ("Guarda X su Peggio", "javascript:alert(1)"), ("Guarda X su Casa", "https://192.168.1.1/x")))
        self.assertEqual(v[("guarda", "disney plus")][0], "https://www.disneyplus.com/it-it/browse/entity-0c52")
        self.assertEqual(v[("guarda", "netflix")], ("https://www.netflix.com/watch/80100172", "80100172"))
        self.assertEqual(v[("guarda", "hbo max")][0], "https://play.hbomax.com/show/9a4a3645-74e0-4e4d-9f35-31464b402357")
        self.assertEqual(v[("noleggia", "timvision")][0], "https://www.timvision.it/h/TVOD1")       # un noleggio non parte mai da solo
        self.assertEqual(len(v), 4)

    def test_vie_nuovo_formato(self):
        """Dal 12/2026 TMDB scrive il testo in aria-label: il servizio si legge dal dato di JustWatch."""
        import base64
        import urllib.parse

        def a(prov, tipo, url, testo=""):
            cx = base64.urlsafe_b64encode(json.dumps({"data": [{"data": {"provider": prov, "monetizationType": tipo}}]}).encode()).decode().rstrip("=")
            return '<a class="relative" href="https://click.justwatch.com/a?cx=%s&r=%s&uct_country=it" aria-label="%s" rel="noopener">' % (
                cx, urllib.parse.quote(url, safe=""), testo)
        p = (a("Netflix", "flatrate", "https://www.netflix.com/title/81040344", "Guarda Squid Game su Netflix")
             + a("Rai Play", "ads", "https://www.raiplay.it/programmi/x") + a("Amazon Video", "rent", "https://app.primevideo.com/detail?gti=z", "Noleggia X su Amazon Video")
             + a("Furbo", "flatrate", "https://furbo.example/x", "Noleggia X su Furbo") + a("Cinema", "cinema", "https://c.example/x", "Guarda X su Cinema"))
        v = C.parse_vie(p, serie=True)
        self.assertEqual(v[("guarda", "netflix")], ("https://www.netflix.com/title/81040344", "81040344"))      # la serie: dalla sua pagina
        self.assertEqual(C.parse_vie(p)[("guarda", "netflix")][0], "https://www.netflix.com/watch/81040344")
        self.assertIn(("guarda", "rai play"), v)                # basta il dato, anche senza scritta
        self.assertIn(("noleggia", "amazon video"), v)
        self.assertIn(("noleggia", "furbo"), v)                 # in disaccordo vince quello a pagamento
        self.assertEqual(len(v), 4)

    def test_indirizzo_rotto(self):
        v = C.parse_vie('<a href="https://[x">' + self._pagina(("Guarda Dark su Netflix", "https://www.netflix.com/title/80100172")))
        self.assertEqual(len(v), 1)

    def test_codici_di_riserva(self):
        r = lambda p, v: {"p": {"value": "http://www.wikidata.org/prop/direct/" + p}, "v": {"value": v}}
        e = "entity-0c520152-b81f-4c20-9310-003debd1947"
        v = C.parse_codici({"results": {"bindings": [r("P1874", "70080038"), r("P13902", e + "e"), r("P13902", e + "f"), r("P8298", "../x")]}})
        self.assertEqual(v, {("guarda", "netflix"): ("https://www.netflix.com/title/70080038", "70080038")})    # doppi e strani: via

    def test_noleggi_non_partono(self):
        data = {"results": {"IT": {"link": "https://t/", "flatrate": [{"provider_name": "Disney Plus"}, {"provider_name": "Netflix"}],
                                   "rent": [{"provider_name": "Amazon Video"}], "buy": [{"provider_name": "Apple TV Store"}]}}}
        d = {("guarda", "disney plus"): ("https://www.disneyplus.com/it-it/browse/entity-1", "entity-1"),
             ("guarda", "netflix"): ("https://www.truffa.example/watch/1", "1"),
             ("noleggia", "amazon video"): ("https://app.primevideo.com/detail?gti=a", "a"),
             ("acquista", "apple tv store"): ("https://tv.apple.com/it/movie/x/umc.1", "umc.1")}
        p = {x["name"]: x for x in C.parse_providers(data, "Iron Man", dirette=d)}
        self.assertTrue(p["Disney+"]["parte"])
        self.assertEqual(p["Disney+"]["ripiego"], "https://www.disneyplus.com")
        self.assertNotIn("parte", p["Netflix"])                 # un altro sito non prende il posto di Netflix
        self.assertFalse(p["Prime Video"]["parte"])
        self.assertFalse(p["Apple TV Store"]["parte"])

    def test_pulsante_giusto(self):
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtQml import QJSEngine
        self.app = QGuiApplication.instance() or QGuiApplication([])
        e = QJSEngine()
        e.evaluate("var window = {}")
        r = e.evaluate(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml/tvavvia.js")).read())
        self.assertFalse(r.isError(), r.toString())
        f = lambda t: e.evaluate("window.__mochaAvvia.buono(%s,['iron man'])" % json.dumps(t)).toBool()
        for t in ("Riproduci", "RIPRODUCI", "Guarda ora", "Play", "Riprendi", "Resume", "Continua a guardare", "Riproduci Iron Man", "Play S1 E1",
                  "Riprendi Stagione 2 Episodio 3", "Episodio 1\nGuarda ora", "Guarda il film", "Riproduci con pubblicità", "Riprendi la visione", "Riprendi S2:E3", "Continua a guardare S1 E4", "Riprendi 23 min rimanenti"):
            self.assertTrue(f(t), t)
        for t in ("", "Guarda il trailer", "Watch Anywhere", "Subscribe Watch with HBO Max Start your subscription", "Noleggia", "Guarda a 3,99 €",
                  "Guarda ora 3.99 €", "Acquista", "Abbonati ora", "Prova gratis", "Riproduci dall'inizio", "Riproduci Iron Man 3 The Avengers", "Guarda con Prime",
                  "Watch Party", "Guarda Episodio 1 con Prime", "Watch S1 E1 with MGM+", "Guarda episodio 1 EUR 1,99", "Riproduci Iron Man 2", "Guarda Episodio 1 a noleggio", "Ways to Watch", "More to Watch", "Accedi"):
            self.assertFalse(f(t), t)
        d = lambda a, b: e.evaluate("window.__mochaAvvia.daPremere(%s,%s,['iron man'])" % (json.dumps(a), json.dumps(b))).toBool()
        self.assertTrue(d("Riproduci", "Riproduci Iron Man"))
        self.assertTrue(d("Riprendi S1:E3", "Riprendi stagione 1 episodio 3 Il ritorno"))
        self.assertTrue(d("", "Riproduci"))
        for a, b in (("Riproduci", "Riproduci Thor"), ("Guarda ora", "Guarda ora con Prime"), ("Riproduci", "Guarda episodio 1 con MGM+"), ("Thor", "Riproduci")):
            self.assertFalse(d(a, b), b)
        self.assertTrue(e.evaluate("window.__mochaAvvia.iscrizione('/signup/planform')").toBool())
        for u in ("/login", "/it-it/select-profile", "/ap/signin", "/ProfilesGate"):
            self.assertTrue(e.evaluate("window.__mochaAvvia.accesso('%s')" % u).toBool(), u)
        for u in ("/it-it/browse/entity-1", "/watch/80100172", "/movie/profilo-basso", "/film/accesso-negato"):
            self.assertFalse(e.evaluate("window.__mochaAvvia.accesso('%s')" % u).toBool(), u)
        for u in ("/", "/it-it", "/it-it/home", "/browse", "/watch/home"):
            self.assertTrue(e.evaluate("window.__mochaAvvia.casa('%s')" % u).toBool(), u)
        self.assertFalse(e.evaluate("window.__mochaAvvia.casa('/it-it/browse/entity-1')").toBool())


if __name__ == "__main__":
    unittest.main()
