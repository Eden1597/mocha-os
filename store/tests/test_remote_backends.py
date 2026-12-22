import io
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from mochastore.backends import appimage as A, kdestore as K

FEED = {"items": [
    {"name": "Kdenlive-AI", "description": "Video <b>editor</b>", "categories": ["AudioVideo"],
     "links": [{"type": "GitHub", "url": "someone/kdenlive-ai"},
               {"type": "Download", "url": "https://github.com/someone/kdenlive-ai/releases"}],
     "icons": ["Kdenlive-AI/icons/128x128/kd.png"], "screenshots": ["Kdenlive-AI/screenshot.png"],
     "license": "GPL-3.0"},
    {"name": "NoGithub", "links": [{"type": "Download", "url": "https://example.org/x"}]},
    {"name": None},
]}

OCS = """<?xml version="1.0"?>
<ocs><meta><status>ok</status></meta><data>
<content details="summary"><id>2134</id><name>Cool Widget</name><summary>Does things</summary>
<description>Long text</description><typename>Plasma 6 Applets</typename><score>82</score>
<smallpreviewpic1>https://images.pling.com/a.png</smallpreviewpic1><previewpic1>https://images.pling.com/b.png</previewpic1>
<downloadlink1>https://files.pling.com/cool.plasmoid</downloadlink1><downloadname1>cool.plasmoid</downloadname1>
<downloadlink2>https://files.pling.com/old.zip</downloadlink2><downloadname2>old.zip</downloadname2>
<personid>someone</personid><downloads>1234</downloads></content>
</data></ocs>"""


class AppImageTest(unittest.TestCase):
    def test_parse_feed(self):
        apps = A.parse_feed(FEED)
        self.assertEqual(len(apps), 1)
        a = apps[0]
        self.assertEqual(a["name"], "Kdenlive-AI")
        self.assertEqual(a["repo"], "someone/kdenlive-ai")
        self.assertEqual(a["icon"], "https://appimage.github.io/database/Kdenlive-AI/icons/128x128/kd.png")
        self.assertEqual(a["summary"], "Video editor")
        self.assertEqual(a["key"], "appimage:kdenlive-ai")

    def test_parse_feed_garbage(self):
        self.assertEqual(A.parse_feed({}), [])
        self.assertEqual(A.parse_feed({"items": "x"}), [])

    def test_slug(self):
        self.assertEqual(A.slug("../evil"), "evil")
        self.assertEqual(A.slug("My App/2"), "my-app-2")
        self.assertEqual(A.slug("..."), "app")

    def test_desktop_entry(self):
        d = A.desktop_entry("My App", "/home/u/Applications/My App.AppImage", "/x/i.png", ["AudioVideo"])
        self.assertIn('Exec="/home/u/Applications/My App.AppImage" %U', d)
        self.assertIn("Categories=AudioVideo;", d)
        self.assertIn("Name=My App", d)

    def test_pick_asset(self):
        assets = [{"name": "x-arm64.AppImage", "browser_download_url": "a"},
                  {"name": "x-x86_64.AppImage", "browser_download_url": "b"},
                  {"name": "x.zsync", "browser_download_url": "c"}]
        self.assertEqual(A.pick_asset(assets)["browser_download_url"], "b")
        self.assertIsNone(A.pick_asset([{"name": "x.tar.gz", "browser_download_url": "z"}]))

    def test_install_cmd(self):
        cmd = A.install_cmd({"name": "My App", "repo": "o/r", "icon": "", "categories": []})
        self.assertEqual(cmd[:4], [sys.executable, "-m", "mochastore.backends.fetch", "appimage"])


class KdeStoreTest(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(K.CATEGORIES, {"plasmoids": 705, "global_themes": 722, "icons": 132,
                                        "colors": 112, "cursors": 107})

    def test_parse_ocs(self):
        items = K.parse_ocs(OCS)
        self.assertEqual(items[0]["id"], "2134")
        self.assertEqual(items[0]["name"], "Cool Widget")
        self.assertEqual(items[0]["preview"], "https://images.pling.com/a.png")
        self.assertEqual([d["name"] for d in items[0]["downloads"]], ["cool.plasmoid", "old.zip"])
        self.assertEqual(K.parse_ocs("not xml"), [])

    def test_browse_url(self):
        self.assertEqual(K.browse_url("plasmoids"),
                         "https://api.kde-look.org/ocs/v1/content/data?categories=705&sortmode=high&pagesize=40")
        self.assertIn("search=night%20sky", K.browse_url("icons", "night sky"))

    def test_install_colors_from_file(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "Night.colors")
            with open(src, "w") as f:
                f.write("[General]\nName=Night\n")
            env = dict(os.environ, MOCHASTORE_ALLOW_FILE="1", XDG_DATA_HOME=os.path.join(d, "data"), PYTHONPATH=os.getcwd())
            r = subprocess.run([sys.executable, "-m", "mochastore.backends.fetch", "kde", "colors",
                                "file://" + src, "Night.colors"], env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(os.path.exists(os.path.join(d, "data", "color-schemes", "Night.colors")))

    def test_install_icons_tar_is_safe(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "theme.tar.gz")
            with tarfile.open(src, "w:gz") as t:
                for name in ("Good/index.theme", "../escape.txt"):
                    data = b"x"
                    ti = tarfile.TarInfo(name); ti.size = len(data)
                    t.addfile(ti, io.BytesIO(data))
            env = dict(os.environ, MOCHASTORE_ALLOW_FILE="1", XDG_DATA_HOME=os.path.join(d, "data"), PYTHONPATH=os.getcwd())
            subprocess.run([sys.executable, "-m", "mochastore.backends.fetch", "kde", "icons",
                            "file://" + src, "theme.tar.gz"], env=env, capture_output=True, text=True)
            self.assertFalse(os.path.exists(os.path.join(d, "data", "escape.txt")))
            self.assertFalse(os.path.exists(os.path.join(d, "escape.txt")))


class ReviewFixesRemoteTest(unittest.TestCase):
    def test_desktop_entry_sanitized(self):
        d = A.desktop_entry("Evil\nExec=rm -rf ~", "/p/x.AppImage", "", ["A;B\nExec=bad"])
        self.assertEqual(sum(1 for ln in d.splitlines() if ln.startswith("Exec=")), 1)

    def test_truncated_download_fails(self):
        from mochastore.backends import fetch
        import http.server, threading
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.send_header("Content-Length", "1000"); self.end_headers()
                self.wfile.write(b"x" * 10)
            def log_message(self, *a): pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.handle_request, daemon=True).start()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                fetch.download("http://127.0.0.1:%d/f" % srv.server_port, os.path.join(d, "f"), allow_http=True)
        srv.server_close()

    def test_only_https_by_default(self):
        from mochastore.backends import fetch
        with self.assertRaises(ValueError):
            fetch.check_url("file:///etc/passwd")
        with self.assertRaises(ValueError):
            fetch.check_url("http://example.org/x")
        fetch.check_url("https://files.pling.com/x.tar.gz")

if __name__ == "__main__":
    unittest.main()
