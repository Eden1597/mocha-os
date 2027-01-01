import importlib.util, json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

CODE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(CODE, name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


W = load("weather")
C = load("covercolor")

SAMPLE = {
    "current": {"time": "2026-12-12T21:00", "temperature_2m": 9.6, "apparent_temperature": 7.1,
                "weather_code": 3, "is_day": 0, "wind_speed_10m": 11.2, "relative_humidity_2m": 81},
    "hourly": {"time": ["2026-12-12T%02d:00" % h for h in range(24)] + ["2026-12-13T%02d:00" % h for h in range(24)],
               "temperature_2m": [float(h) for h in range(48)], "weather_code": [0] * 20 + [61] * 28},
    "daily": {"time": ["2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15"],
              "weather_code": [3, 61, 0, 71], "temperature_2m_max": [12.4, 10.0, 13.6, 6.0],
              "temperature_2m_min": [5.0, 6.2, 4.4, -1.5]},
}


class WeatherTest(unittest.TestCase):
    def test_summary(self):
        s = W.summarize(SAMPLE)
        self.assertEqual(s["temp"], 10)
        self.assertEqual(s["feels"], 7)
        self.assertEqual(s["text"], "Nuvoloso")
        self.assertEqual(s["icon"], "weather-overcast")
        self.assertEqual(s["humidity"], 81)
        self.assertEqual([h["h"] for h in s["hours"]], ["22", "23", "00", "01", "02", "03", "04", "05", "06", "07", "08", "09"])
        self.assertEqual(s["hours"][0]["icon"], "weather-showers")
        self.assertEqual([d["name"] for d in s["days"]], ["Oggi", "Dom", "Lun", "Mar"])
        self.assertEqual(s["days"][3], {"name": "Mar", "max": 6, "min": -2, "icon": "weather-snow"})

    def test_night_icons(self):
        self.assertEqual(W.icon(0, day=False), "weather-clear-night")
        self.assertEqual(W.icon(2, day=False), "weather-few-clouds-night")
        self.assertEqual(W.icon(95), "weather-storm")
        self.assertEqual(W.icon(61), "weather-showers")
        self.assertEqual(W.icon(999), "weather-severe-alert")

    def test_cache(self):
        p = os.path.join(tempfile.mkdtemp(), "w.json")
        calls = []
        fetch = lambda lat, lon, units="celsius": calls.append(1) or SAMPLE
        a = W.get(41.9, 12.5, cache=p, fetch=fetch, now=1000)
        b = W.get(41.9, 12.5, cache=p, fetch=fetch, now=1000 + 600)
        self.assertEqual(len(calls), 1); self.assertEqual(a, b)
        W.get(41.9, 12.5, cache=p, fetch=fetch, now=1000 + 3600)
        self.assertEqual(len(calls), 2)

    def in_lingua(self, l):
        """weather.py come parte quando la lingua scelta è l (i moduli si caricano da capo, poi torna tutto com'era)."""
        prima, lang = sys.modules.pop("lingua", None), {k: os.environ.pop(k, None) for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")}
        os.environ["LANG"] = l
        try:
            return load("weather")
        finally:
            sys.modules.pop("lingua", None)
            if prima:
                sys.modules["lingua"] = prima
            for k, v in lang.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v

    def test_cambio_lingua(self):
        p = os.path.join(tempfile.mkdtemp(), "w.json")
        W.get(41.9, 12.5, cache=p, fetch=lambda *a: SAMPLE, now=1000)
        def boom(*a): raise OSError("rete")
        D = self.in_lingua("de_DE.UTF-8")
        s = D.get(41.9, 12.5, cache=p, fetch=boom, now=1060)               # cache fresca: niente rete
        self.assertEqual(s["text"], "Bewölkt")
        self.assertEqual([g["name"] for g in s["days"]][:2], ["Heute", "So"])
        c = json.load(open(p))                                              # l'isola legge il file da sé
        self.assertEqual((c["lingua"], c["at"], c["data"]["text"]), ("de", 1000, "Bewölkt"))
        E = self.in_lingua("en_US.UTF-8")
        v = E.get(41.9, 12.5, cache=p, fetch=boom, now=1000 + 86400)        # senza rete, previsioni di ieri
        self.assertEqual((v["text"], v["days"][0]["name"], v["days"][1]["name"]), ("Cloudy", "Today", "Mon"))
        # un file di prima, senza lingua: si rilegge
        json.dump({"v": 2, "at": 1000, "pos": [41.9, 12.5], "data": {"text": "Sereno", "days": [{"name": "Oggi"}]}}, open(p, "w"))
        self.assertEqual(E.get(41.9, 12.5, cache=p, fetch=lambda *a: SAMPLE, now=1001)["text"], "Cloudy")

    def test_nome_del_posto(self):
        E = self.in_lingua("en_US.UTF-8")
        citta = lambda u: {"results": [{"name": "Rome", "latitude": 34.2, "longitude": -85.1}, {"name": "Rome", "latitude": 41.89, "longitude": 12.51}]}
        w = {"name": "Roma", "lat": 41.89, "lon": 12.51, "query": "Roma, Lazio, Italia|41.89|12.51"}
        E.nome_tradotto(w, citta); self.assertEqual((w["name"], w["lingua"]), ("Rome", "en"))
        a = {"name": "Roma", "lat": 41.89, "lon": 12.51, "at": 1}
        def boom(u): raise OSError("rete")
        E.nome_tradotto(a, boom); self.assertEqual(a["name"], "Roma"); self.assertNotIn("lingua", a)
        E.nome_tradotto(a, lambda u: {"address": {"city": "Rome"}}); self.assertEqual(a["name"], "Rome")
        q = {"name": "Qui", "lat": 1, "lon": 2, "at": 1}
        E.nome_tradotto(q, boom); self.assertEqual((q["name"], q["lingua"]), ("Here", "en"))

    def test_offline_keeps_last(self):
        p = os.path.join(tempfile.mkdtemp(), "w.json")
        W.get(41.9, 12.5, cache=p, fetch=lambda *a: SAMPLE, now=0)
        def boom(*a): raise OSError("rete")
        s = W.get(41.9, 12.5, cache=p, fetch=boom, now=99999)
        self.assertEqual(s["temp"], 10); self.assertTrue(s["stale"])
        self.assertEqual(W.get(1, 1, cache=p + "x", fetch=boom, now=0), {"error": "Meteo non raggiungibile"})

    def test_place_and_mood(self):
        self.assertEqual(W.place("Europe/Rome"), "Roma")
        self.assertEqual(W.place("America/New_York"), "New York")
        self.assertEqual(W.mood(0, True), "clear-day")
        self.assertEqual(W.mood(0, False), "clear-night")
        self.assertEqual(W.mood(3, True), "cloudy-day")
        self.assertEqual(W.mood(63, False), "rain")
        self.assertEqual(W.mood(73, True), "snow")
        self.assertEqual(W.mood(95, True), "storm")
        self.assertEqual(W.mood(45, True), "fog")
        self.assertEqual(W.summarize(SAMPLE)["mood"], "cloudy-night")
        self.assertEqual(W.summarize(SAMPLE)["icon"], "weather-overcast")


class CoverColorTest(unittest.TestCase):
    def test_pick_vivid(self):
        # tra i colori principali sceglie il piu' vivace, non il grigio dominante
        hist = [(5000, (40, 40, 40)), (1200, (230, 120, 40)), (800, (250, 250, 250))]
        self.assertEqual(C.pick(hist), "#e67828")

    def test_pick_all_grey(self):
        self.assertEqual(C.pick([(10, (90, 90, 90))]), "")

    def test_local_path(self):
        self.assertEqual(C.local("file:///tmp/a%20b.jpg"), "/tmp/a b.jpg")
        self.assertIsNone(C.local("data:abc"))


class WeatherSettingsTest(unittest.TestCase):
    def test_geocode_parses_first_result(self):
        seen = []
        def fake(url):
            seen.append(url)
            return {"results": [{"name": "Milano", "latitude": 45.46, "longitude": 9.19, "admin1": "Lombardia"}]}
        self.assertEqual(W.geocode("Milano", fetch_json=fake), {"name": "Milano", "lat": 45.46, "lon": 9.19})
        self.assertIn("name=Milano", seen[0])
        self.assertIn("language=it", seen[0])
        self.assertIsNone(W.geocode("Xyzzy", fetch_json=lambda u: {}))
        self.assertIn("name=San%20Ges%C3%B9", W.geocode_url("San Gesù"))

    def test_location_prefers_configured_city(self):
        cfg = {"where": {"name": "Milano", "lat": 45.46, "lon": 9.19}}
        self.assertEqual(W.location(cfg, lambda: (41.9, 12.5), "Europe/Rome"), (45.46, 9.19, "Milano"))
        self.assertEqual(W.location({}, lambda: (41.9, 12.5), "Europe/Rome"), (41.9, 12.5, "Roma"))

    def test_units_in_url_and_cache(self):
        self.assertIn("temperature_unit=fahrenheit", W.forecast_url(1, 2, "fahrenheit"))
        self.assertNotIn("temperature_unit", W.forecast_url(1, 2, "celsius"))
        import tempfile
        cache = os.path.join(tempfile.mkdtemp(), "w.json")
        calls = []
        def fake(lat, lon, units="celsius"):
            calls.append(units)
            return SAMPLE
        W.get(1, 2, cache=cache, fetch=fake, now=1000, units="celsius")
        W.get(1, 2, cache=cache, fetch=fake, now=1001, units="fahrenheit")
        self.assertEqual(calls, ["celsius", "fahrenheit"])


class LocationModesTest(unittest.TestCase):
    RESULTS = {"results": [
        {"name": "San Giorgio", "latitude": 41.1, "longitude": 16.6, "admin1": "Puglia", "country": "Italia"},
        {"name": "San Giorgio", "latitude": 45.3, "longitude": 11.9, "admin1": "Veneto", "country": "Italia"}]}

    def test_search_gives_labels_with_region(self):
        r = W.search("San Giorgio", fetch_json=lambda u: self.RESULTS)
        self.assertEqual([x["label"] for x in r], ["San Giorgio, Puglia, Italia", "San Giorgio, Veneto, Italia"])
        self.assertEqual(r[1]["value"], "San Giorgio, Veneto, Italia|45.3|11.9")

    def test_parse_value(self):
        self.assertEqual(W.parse_place("Milano, Lombardia, Italia|45.46|9.19"), {"name": "Milano", "lat": 45.46, "lon": 9.19})
        self.assertIsNone(W.parse_place("Milano"))

    def test_location_auto_uses_fresh_fix_else_city(self):
        cfg = {"mode": "auto", "where": {"name": "Milano", "lat": 45.46, "lon": 9.19},
               "auto": {"name": "Bari", "lat": 41.12, "lon": 16.87, "at": 1000}}
        self.assertEqual(W.location(cfg, lambda: (0, 0), "Europe/Rome", now=1000 + 60), (41.12, 16.87, "Bari"))
        # posizione automatica vecchia e GeoClue che non risponde: si usa la citta' scelta
        self.assertEqual(W.location(cfg, lambda: (0, 0), "Europe/Rome", now=1000 + 99999, locate=lambda: None),
                         (45.46, 9.19, "Milano"))

    def test_reverse_name(self):
        j = {"address": {"city": "Bari", "state": "Puglia"}}
        self.assertEqual(W.reverse_name(j), "Bari")
        self.assertEqual(W.reverse_name({"address": {"village": "Montalbano"}}), "Montalbano")
        self.assertIsNone(W.reverse_name({}))


class SenzaRete(unittest.TestCase):
    def test_previsioni_di_ieri_rimesse_in_pari(self):
        import datetime as dt
        ieri, oggi = dt.datetime(2026, 12, 24, 20, 0).timestamp(), dt.datetime(2026, 12, 25, 6, 0).timestamp()
        d = {"days": [{"name": "Oggi", "max": 1}, {"name": "Ven", "max": 2}, {"name": "Sab", "max": 3}], "hours": [{"h": "%02d" % (h % 24)} for h in range(21, 33)]}
        v = W.invecchia(d, ieri, oggi)
        self.assertEqual([(g["name"], g["max"]) for g in v["days"]], [("Oggi", 2), ("Sab", 3)])
        self.assertEqual(v["hours"][0]["h"], "07")
        self.assertEqual(d["days"][1]["name"], "Ven")            # l'originale non cambia
        self.assertIsNone(W.invecchia(d, ieri, oggi + 5 * 86400))

    def test_senza_strada_non_cerca_la_posizione(self):
        def mai():
            raise AssertionError("non deve cercare")
        cfg = {"mode": "auto", "auto": {"lat": 1.0, "lon": 2.0, "name": "Qui", "at": 0}}
        self.assertEqual(W.location(cfg, lambda: (0, 0), "Europe/Rome", now=9e8, locate=mai, rete=lambda: False), (1.0, 2.0, "Qui"))


if __name__ == "__main__":
    unittest.main()
