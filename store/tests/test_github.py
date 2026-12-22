import io
import json
import os
import stat
import tarfile
import tempfile
import unittest
from unittest import mock

from mochastore.backends import fetch
from mochastore.backends import github as G


def A(name):
    return {"name": name, "browser_download_url": "https://example.org/" + name}


class Pick(unittest.TestCase):
    def test_rpm_prima_di_tutto(self):
        k, a = G.pick([A("app.AppImage"), A("app-1.0.aarch64.rpm"), A("app-1.0.x86_64.rpm"), A("app-1.0.src.rpm")])
        self.assertEqual((k, a["name"]), ("rpm", "app-1.0.x86_64.rpm"))

    def test_rpm_per_fedora_se_ce_ne_sono_piu(self):
        k, a = G.pick([A("app-1.0.el9.x86_64.rpm"), A("app-1.0.fc45.x86_64.rpm")])
        self.assertEqual(a["name"], "app-1.0.fc45.x86_64.rpm")

    def test_flatpak_poi_appimage(self):
        self.assertEqual(G.pick([A("x.AppImage"), A("x.flatpak")])[0], "flatpak")
        k, a = G.pick([A("x-arm64.AppImage"), A("x-x86_64.AppImage")])
        self.assertEqual((k, a["name"]), ("appimage", "x-x86_64.AppImage"))

    def test_archivio_linux_x86_64(self):
        k, a = G.pick([A("tool-aarch64-unknown-linux-gnu.tar.gz"), A("tool-x86_64-apple-darwin.tar.gz"),
                       A("tool-x86_64-unknown-linux-musl.tar.gz"), A("tool-x86_64-unknown-linux-gnu.tar.gz")])
        self.assertEqual((k, a["name"]), ("binary", "tool-x86_64-unknown-linux-gnu.tar.gz"))

    def test_niente_per_linux(self):
        self.assertEqual(G.pick([A("tool.dmg"), A("tool.exe"), A("tool_amd64.deb")]), (None, None))


class Search(unittest.TestCase):
    def test_parse(self):
        data = {"items": [{"full_name": "a/b", "name": "b", "description": "Strumento", "stargazers_count": 12,
                           "owner": {"avatar_url": "https://x/u/1?v=4"}, "html_url": "https://github.com/a/b"},
                          {"full_name": "non valido"}]}
        r = G.parse_search(data)
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]["repo"], r[0]["stars"], r[0]["avatar"]), ("a/b", 12, "https://x/u/1?v=4&s=64"))

    def test_query(self):
        self.assertIn("fork%3Afalse", G.search_path("btop"))


class BinaryInstall(unittest.TestCase):
    def test_installa_e_rimuove_comando(self):
        with tempfile.TemporaryDirectory() as d:
            arc = os.path.join(d, "tool-x86_64-unknown-linux-gnu.tar.gz")
            with tarfile.open(arc, "w:gz") as t:
                for n, data in (("tool-1.0/tool", b"\x7fELF fake"), ("tool-1.0/README.md", b"leggimi")):
                    info = tarfile.TarInfo(n); info.size = len(data); info.mode = 0o755
                    t.addfile(info, io.BytesIO(data))
            rel = {"tag_name": "v1.0", "assets": [{"name": os.path.basename(arc), "browser_download_url": "file://" + arc}]}
            env = {"MOCHASTORE_ALLOW_FILE": "1", "XDG_CACHE_HOME": os.path.join(d, "c")}
            with mock.patch.dict(os.environ, env), mock.patch.object(G, "latest_release", return_value=rel), \
                    mock.patch.object(G, "BIN_DIR", os.path.join(d, "bin")), mock.patch.object(G, "MANIFESTS", os.path.join(d, "m")):
                fetch.install_github("me/tool")
                exe = os.path.join(d, "bin", "tool")
                self.assertTrue(os.stat(exe).st_mode & stat.S_IXUSR)
                self.assertFalse(os.path.exists(os.path.join(d, "bin", "README.md")))
                self.assertEqual(json.load(open(G.manifest_path("me/tool")))["version"], "v1.0")
                fetch.remove_github("me/tool")
                self.assertFalse(os.path.exists(exe))
                self.assertFalse(G.installed("me/tool"))

    def test_progetto_senza_file(self):
        with mock.patch.object(G, "latest_release", return_value={"assets": [A("x.dmg")]}):
            with self.assertRaises(SystemExit) as e:
                fetch.install_github("me/mac")
            self.assertIn("non pubblica file pronti per Linux", str(e.exception))


if __name__ == "__main__":
    unittest.main()


class Platforms(unittest.TestCase):
    def test_dai_file(self):
        names = ["app-1.0-x86_64.AppImage", "app-setup-1.0.exe", "app-1.0.dmg", "app.apk", "SHA256SUMS.txt"]
        self.assertEqual(G.platforms([A(n) for n in names]), ["Linux", "Windows", "macOS", "Android"])

    def test_dagli_argomenti_se_non_ci_sono_file(self):
        self.assertEqual(G.platforms([], ["windows", "cli"]), ["Windows"])

    def test_solo_windows_non_installabile_senza_wine(self):
        with mock.patch.object(G, "windows_ready", return_value=False):
            info = G.info_from_release({"assets": [A("tool-setup-x64.exe")], "tag_name": "v1"})
        self.assertEqual((info["kind"], info["platforms"]), ("", ["Windows"]))

    def test_solo_windows_con_mocha_windows(self):
        with mock.patch.object(G, "windows_ready", return_value=True):
            info = G.info_from_release({"assets": [A("tool-win32.exe"), A("tool-setup-x64.exe"), A("tool.msi")], "tag_name": "v1"})
        self.assertEqual((info["kind"], info["file"]), ("windows", "tool.msi"))

    def test_linux_vince_su_windows(self):
        with mock.patch.object(G, "windows_ready", return_value=True):
            info = G.info_from_release({"assets": [A("tool.msi"), A("tool-x86_64.AppImage")]})
        self.assertEqual(info["kind"], "appimage")
