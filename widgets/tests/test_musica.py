"""App musicale del widget: scelta automatica e dove finisce un brano della ricerca (niente si apre davvero)."""
import json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
import musica_app as M


def app(did, nome, mime=""):
    return {"id": did, "name": nome, "exec": did, "wm": "", "mime": mime}


ELISA, SPOTIFY = app("org.kde.elisa", "Elisa"), app("com.spotify.Client", "Spotify")
DEEZER, FLOW = app("dev.aunetx.deezer", "Deezer", "x-scheme-handler/deezer;"), app("Flow Beta", "Flow Beta")


class Musica(unittest.TestCase):
    def con(self, apps, conf=None):
        d = tempfile.mkdtemp(); f = os.path.join(d, "c.json")
        if conf is not None:
            json.dump(conf, open(f, "w"))
        for p in (mock.patch.object(M, "CONF", f), mock.patch.object(M, "_entries", lambda: apps)):
            p.start(); self.addCleanup(p.stop)

    def test_automatica_senza_scelta(self):
        self.con([ELISA, SPOTIFY]); self.assertEqual(M._app()["name"], "Spotify")

    def test_solo_elisa(self):
        self.con([ELISA]); self.assertEqual(M.attuale(), {"id": "org.kde.elisa", "name": "Elisa", "dove": "YouTube Music nel browser"})

    def test_nessuna_resta_nessuna(self):
        self.con([ELISA], {"app": ""}); self.assertIsNone(M._app())

    def test_scelta_tolta_torna_automatica(self):
        self.con([DEEZER], {"app": "Flow Beta"}); self.assertEqual(M._app()["name"], "Deezer")

    def test_scelta_rispettata(self):
        self.con([FLOW, DEEZER], {"app": "dev.aunetx.deezer"}); self.assertEqual(M.attuale()["dove"], "Deezer")

    def test_deezer_apre_il_suo_brano(self):
        self.con([DEEZER])
        with mock.patch.object(M, "_deezer", lambda *a: "track/42"), mock.patch.object(M, "_apri") as ap, mock.patch.object(M, "_play_tra_poco"):
            self.assertEqual(M.suona("abc", "", "Albachiara", "Vasco Rossi")["come"], "deezer")
        self.assertEqual(ap.call_args[0][1], "deezer://www.deezer.com/track/42?autoplay=true")

    def test_spotify_apre_la_ricerca(self):
        self.con([SPOTIFY])
        with mock.patch.object(M, "_player", lambda a: None), mock.patch.object(M, "_apri") as ap:
            M.suona("abc", "", "Albachiara (Official Video)", "Vasco Rossi")
        self.assertEqual(ap.call_args[0][1], "spotify:search:Albachiara%20Vasco%20Rossi")

    def test_altre_app_youtube_music(self):
        self.con([ELISA])
        with mock.patch.object(M.subprocess, "Popen") as po:
            M.suona("abc", "PL1", "x", "y")
        self.assertEqual(po.call_args[0][0], ["xdg-open", "https://music.youtube.com/watch?v=abc&list=PL1"])


if __name__ == "__main__":
    unittest.main()
