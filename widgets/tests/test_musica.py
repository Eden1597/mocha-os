"""App musicale del widget: scelta automatica e dove finisce un brano della ricerca (niente si apre davvero)."""
import json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
import musica_app as M, musica_ricerca as R, musica_spotify as S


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

    def spotify(self, uris, parte, player=None, args=("abc", "RDAMVMabc", "Albachiara (Official Video)", "Vasco Rossi"), cosa="brano"):
        self.con([SPOTIFY])
        with mock.patch.object(M, "_player", lambda a: player), mock.patch.object(M, "_apri") as ap, mock.patch.object(M, "_kwin") as kw, \
             mock.patch.object(M, "_call") as call, mock.patch.object(M, "_parte", side_effect=parte), \
             mock.patch.object(R, "brani", lambda l: [{"v": "v", "titolo": "Primo", "artista": "Tizio"}]), \
             mock.patch.object(S, cosa, return_value=uris) as cerca:
            r = M.suona(*args)
        return r, ap, kw, call, cerca

    def test_spotify_chiuso_suona_nascosto(self):
        r, ap, kw, _, cerca = self.spotify(["spotify:track:1"], [True])
        self.assertEqual((r["come"], ap.call_args[0][1]), ("spotify", "spotify:track:1"))
        self.assertEqual(cerca.call_args[0], ("Albachiara", "Vasco Rossi"))
        self.assertEqual(kw.call_count, 1); self.assertIn("minimized = true", kw.call_args[0][0])

    def test_spotify_aperto_usa_il_lettore(self):
        r, ap, _, call, _ = self.spotify(["spotify:track:1"], [True], player="lettore")
        self.assertEqual(call.call_args[0], ("lettore", "OpenUri", "spotify:track:1")); ap.assert_not_called()

    def test_spotify_versione_che_non_parte_passa_alla_seconda(self):
        r = self.spotify(["spotify:track:1", "spotify:track:2"], [False, True], player="lettore")[0]
        self.assertEqual(r["uri"], "spotify:track:2")

    def test_spotify_non_trovato_mostra_la_ricerca(self):
        r, ap, kw, _, _ = self.spotify([], [])
        self.assertEqual((r["come"], ap.call_args[0][1]), ("ricerca", "spotify:search:Albachiara%20Vasco%20Rossi"))
        self.assertIn("minimized = false", kw.call_args[0][0])

    def test_spotify_album_artista_playlist(self):
        r = self.spotify(["spotify:album:1"], [True], args=("", "OLAK5", "Bollicine", "Vasco Rossi"), cosa="album")
        self.assertEqual(r[4].call_args[0], ("Bollicine", "Vasco Rossi", [("Tizio", "Primo")]))
        r = self.spotify(["spotify:artist:1"], [True], args=("", "RDAOx", "Vasco Rossi", "Radio dell'artista"), cosa="artista")
        self.assertEqual(r[4].call_args[0], ("Vasco Rossi",))
        r = self.spotify(["spotify:track:1"], [True], args=("", "PL1", "Estate", "Caio"))
        self.assertEqual(r[4].call_args[0], ("Primo", "Tizio"))

    def test_finestra_riconosciuta_con_tutti_i_nomi(self):
        a = {"id": "com.spotify.Client", "name": "Spotify", "wm": "spotify", "exec": "/usr/bin/flatpak run com.spotify.Client"}
        self.assertEqual(json.loads(M._classi(a)), ["com.spotify.client", "spotify"])

    def test_spotify_fonti_in_ordine(self):
        with mock.patch.object(S, "_listenbrainz", lambda c: [[] for _ in c]), mock.patch.object(S, "_artista", lambda n: "A" if n == "Lady Gaga" else ""), \
             mock.patch.object(S, "_piu_ascoltati", lambda a: [("spotify:track:9", "Die With A Smile"), ("spotify:track:8", "Judas")]):
            self.assertEqual(S.brano("Die With a Smile", "Lady Gaga e Bruno Mars"), ["spotify:track:9"])
        with mock.patch.object(S, "_get", side_effect=OSError):              # senza rete: niente, ma nessun errore
            self.assertEqual(S.brano("x", "y"), [])

    def test_altre_app_youtube_music(self):
        self.con([ELISA])
        with mock.patch.object(M.subprocess, "Popen") as po:
            M.suona("abc", "PL1", "x", "y")
        self.assertEqual(po.call_args[0][0], ["xdg-open", "https://music.youtube.com/watch?v=abc&list=PL1"])


if __name__ == "__main__":
    unittest.main()
