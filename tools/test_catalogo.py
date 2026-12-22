"""Prove del catalogo di Mocha TV (TMDB): ricerca e «dove guardarlo», senza rete."""
import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
