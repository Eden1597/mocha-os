"""Prove di Dove eravamo e delle sessioni con nome."""
import datetime
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import sessions as S  # noqa: E402
from tools import timeline as T  # noqa: E402


class Timeline(unittest.TestCase):
    def test_posti_di(self):
        f = lambda app, x: {"app": app, "x": x}
        g = [{"t": 0, "w": [f("a", 1), f("b", 1)]}, {"t": 50, "w": [f("a", 2)]}, {"t": 200, "w": [f("a", 9)]}]
        self.assertEqual(T.posti_di(g, 40, 100, ["a", "b", "c"]), [f("a", 2), f("b", 1)])
        self.assertEqual(T.posti_di([], 0, 100, ["a"]), [])

    def test_righe_e_tipo(self):
        from tools import activities, preparo
        self.assertEqual(len(preparo.righe({})), 0)
        self.assertEqual(activities.tipo("Qt;Niente;", "Pippo"), "Pippo")
        self.assertEqual(activities.tipo("Network;WebBrowser;", "Firefox"), "Browser")

    def test_clean_segments(self):
        t = [["a", 0, 30], ["b", 30, 400], ["b", 500, 900], ["a", 900, 2000], ["c", 2000, 2010]]
        self.assertEqual(T.clean_segments(t), [["b", 30, 900], ["a", 900, 2000]])

    def test_hours_span(self):
        D = datetime.datetime
        self.assertEqual(T.hours_span([]), (8, 20))
        self.assertEqual(T.hours_span([D(2026, 1, 1, 9), D(2026, 1, 1, 10)]), (3, 11))
        self.assertEqual(T.hours_span([D(2026, 1, 1, 8), D(2026, 1, 1, 21, 30)]), (8, 22))

    def test_moment(self):
        data = {"segments": [{"app": "a", "name": "A", "icon": "x", "start": 0, "end": 1000},
                             {"app": "b", "name": "B", "icon": "y", "start": 1000, "end": 4000}],
                "files": [{"path": "/f", "t": 3500}, {"path": "/g", "t": 9000}]}
        m = T.moment(data, 0, 3600)
        self.assertEqual([a["app"] for a in m["apps"]], ["b", "a"])
        self.assertEqual([f["path"] for f in m["files"]], ["/f"])


class Sessions(unittest.TestCase):
    def test_slug_and_launch(self):
        self.assertEqual(S.slug("Lavoro sul Progetto!"), "lavoro-sul-progetto")
        self.assertEqual(S.slug("Città  è"), "citta-e")
        specs = [{"app": "a"}, {"app": "a"}, {"app": "b"}, {"app": "org.kde.plasmashell"}]
        self.assertEqual(S.to_launch(specs, {"b"}), ["a"])

    def test_xbel(self):
        text = """<?xml version="1.0"?><xbel xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks">
<bookmark href="file:///tmp/Mia%20Relazione.odt" added="2026-12-13T09:00:00Z" modified="2026-12-13T10:00:00Z" visited="2026-12-13T09:30:00Z">
<info><metadata><bookmark:applications><bookmark:application name="LibreOffice" exec="x" modified="2026-12-13T10:00:00Z" count="1"/>
</bookmark:applications></metadata></info></bookmark>
<bookmark href="https://example.com" added="2026-12-13T09:00:00Z"/></xbel>"""
        r = S.xbel_files(text)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0][0], "/tmp/Mia Relazione.odt")
        self.assertEqual(r[0][2], "LibreOffice")
        self.assertEqual(r[0][1], int(datetime.datetime(2026, 12, 13, 10, tzinfo=datetime.timezone.utc).timestamp()))

    def test_recent_files_missing_sources(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(S.recent_files(0, db=os.path.join(d, "no.db"), xbel=os.path.join(d, "no.xbel")), [])


if __name__ == "__main__":
    unittest.main()
