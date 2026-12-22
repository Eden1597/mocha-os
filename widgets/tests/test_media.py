import importlib.util, os, unittest

CODE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code")
spec = importlib.util.spec_from_file_location("media", os.path.join(CODE, "media.py"))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)


class KindTest(unittest.TestCase):
    def test_youtube_art_is_video(self):
        k = M.kind({"identity": "flow", "art": "https://i3.ytimg.com/vi/jetR92HJ2KU/hqdefault.jpg", "url": ""})
        self.assertEqual(k, {"kind": "video", "source": "youtube", "id": "jetR92HJ2KU"})

    def test_youtube_watch_url(self):
        k = M.kind({"identity": "Firefox", "art": "", "url": "https://www.youtube.com/watch?v=abcDEF12345&t=3"})
        self.assertEqual(k["id"], "abcDEF12345")
        k = M.kind({"identity": "Firefox", "art": "", "url": "https://youtu.be/abcDEF12345"})
        self.assertEqual(k["id"], "abcDEF12345")

    def test_youtube_music_is_audio(self):
        k = M.kind({"identity": "Chromium", "art": "https://lh3.googleusercontent.com/x", "url": "https://music.youtube.com/watch?v=abcDEF12345"})
        self.assertEqual(k["kind"], "audio")

    def test_local_video_file(self):
        k = M.kind({"identity": "Haruna", "art": "", "url": "file:///home/x/Video/Film%20bello.mkv"})
        self.assertEqual(k, {"kind": "video", "source": "file", "path": "/home/x/Video/Film bello.mkv"})

    def test_video_player_without_url(self):
        self.assertEqual(M.kind({"identity": "VLC media player", "art": "", "url": ""})["kind"], "video")
        self.assertEqual(M.kind({"identity": "VLC media player", "art": "", "url": ""})["source"], "app")

    def test_music(self):
        self.assertEqual(M.kind({"identity": "Spotify", "art": "https://i.scdn.co/image/x", "url": ""}), {"kind": "audio"})
        self.assertEqual(M.kind({"identity": "Elisa", "art": "", "url": "file:///m/song.flac"}), {"kind": "audio"})


class NowTest(unittest.TestCase):
    def test_now_matches_title(self):
        found = [{"service": "org.mpris.MediaPlayer2.a", "identity": "Spotify", "title": "X", "art": "", "url": ""},
                 {"service": "org.mpris.MediaPlayer2.b", "identity": "flow", "title": "Y",
                  "art": "https://i3.ytimg.com/vi/jetR92HJ2KU/hqdefault.jpg", "url": ""}]
        self.assertEqual(M.now("Y", found), {"kind": "video", "source": "youtube", "id": "jetR92HJ2KU",
                                             "service": "org.mpris.MediaPlayer2.b"})
        self.assertEqual(M.now("Z", found), {"kind": "audio"})


class SongOrVideoTest(unittest.TestCase):
    FOUND = [{"service": "org.mpris.MediaPlayer2.flow", "identity": "flow", "title": "All I Want for Christmas Is You",
              "artist": "Mariah Carey", "length": 242.9,
              "art": "https://i.ytimg.com/vi/aAkMkVFwAoo/hq720.jpg?sqp=x", "url": ""}]

    def test_youtube_song_with_lyrics_is_audio_with_video_option(self):
        r = M.now("All I Want for Christmas Is You", self.FOUND, find=lambda a, t, d: {"duration": 241, "lines": [1]})
        self.assertEqual(r["kind"], "audio")
        self.assertEqual(r["video"], {"source": "youtube", "id": "aAkMkVFwAoo"})
        self.assertEqual(r["service"], "org.mpris.MediaPlayer2.flow")

    def test_youtube_without_matching_lyrics_stays_video(self):
        self.assertEqual(M.now("All I Want for Christmas Is You", self.FOUND, find=lambda a, t, d: {"lines": []})["kind"], "video")
        far = lambda a, t, d: {"duration": 400, "lines": [1]}     # testo di un'altra versione: durata troppo diversa
        self.assertEqual(M.now("All I Want for Christmas Is You", self.FOUND, find=far)["kind"], "video")


class LyricsTest(unittest.TestCase):
    def test_clean_title(self):
        self.assertEqual(M.clean("Coldplay - Yellow (Official Video)", "Coldplay VEVO"), ("Coldplay", "Yellow"))
        self.assertEqual(M.clean("Yellow [Remastered 2011]", "Coldplay"), ("Coldplay", "Yellow"))
        self.assertEqual(M.clean("Blinding Lights (Lyrics) ft. Someone", "The Weeknd - Topic"), ("The Weeknd", "Blinding Lights"))

    def test_parse_lrc(self):
        lines = M.parse_lrc("[00:01.50] Ciao\n[00:03.00]Mondo\n[00:03.00]\n[ar: x]\n[01:02.1]Fine")
        self.assertEqual(lines, [{"t": 1500, "text": "Ciao"}, {"t": 3000, "text": "Mondo"}, {"t": 3000, "text": ""},
                                 {"t": 62100, "text": "Fine"}])

    def test_pick_prefers_synced_and_close_duration(self):
        res = [{"duration": 300, "syncedLyrics": None, "plainLyrics": "a"},
               {"duration": 201, "syncedLyrics": "[00:01.00]x", "plainLyrics": "x"},
               {"duration": 260, "syncedLyrics": "[00:01.00]y", "plainLyrics": "y"}]
        self.assertEqual(M.pick(res, 200)["syncedLyrics"], "[00:01.00]x")
        self.assertIsNone(M.pick([], 200))

    def test_lyrics_result_shapes(self):
        synced = M.lyrics_from({"syncedLyrics": "[00:01.00]x", "plainLyrics": "x"})
        self.assertEqual(synced, {"synced": True, "lines": [{"t": 1000, "text": "x"}]})
        plain = M.lyrics_from({"syncedLyrics": None, "plainLyrics": "a\nb"})
        self.assertEqual(plain, {"synced": False, "lines": [{"t": -1, "text": "a"}, {"t": -1, "text": "b"}]})
        self.assertEqual(M.lyrics_from(None), {"synced": False, "lines": []})


if __name__ == "__main__":
    unittest.main()
