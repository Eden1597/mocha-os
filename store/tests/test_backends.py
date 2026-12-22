import unittest
from mochastore.catalog import Offer
from mochastore.backends import flatpak as F, rpm as R

PKCON = """Recupero aggiornamenti in corso
Transazione:	Ottenimento aggiornamenti
Stato:	Completato
Disponibile  udisks2-btrfs-2.12.0-1.fc45.x86_64 (updates)
Sicurezza    unbound-libs-1.26.3-1.fc45.x86_64 (updates)
Miglioramento xdg-desktop-portal-kde-6.8.4-2.fc45.noarch (updates)
"""
FLATPAK = "org.telegram.desktop\t6.3.1\tflathub\norg.kde.Platform\t\tflathub\n"
REPOQUERY = "darkly\t0.5.21\tcopr:copr.fedorainfracloud.org:deltacopy:darkly\tA modern style for qt\n"


class FlatpakTest(unittest.TestCase):
    off = Offer("flathub", "app/org.videolan.VLC/x86_64/stable")

    def test_cmds(self):
        self.assertEqual(F.install_cmd(self.off), ["flatpak", "install", "--system", "-y",
                         "--noninteractive", "flathub", "app/org.videolan.VLC/x86_64/stable"])
        self.assertEqual(F.remove_cmd(self.off), ["flatpak", "uninstall", "--system", "-y",
                         "--noninteractive", "app/org.videolan.VLC/x86_64/stable"])
        self.assertEqual(F.update_all_cmd(), ["flatpak", "update", "--system", "-y", "--noninteractive"])
        self.assertEqual(F.run_cmd(self.off), ["flatpak", "run", "org.videolan.VLC"])

    def test_parse_updates(self):
        self.assertEqual(F.parse_updates(FLATPAK), [
            dict(name="org.telegram.desktop", source="flathub", from_v="", to_v="6.3.1"),
            dict(name="org.kde.Platform", source="flathub", from_v="", to_v="")])
        self.assertEqual(F.parse_updates(""), [])


class RpmTest(unittest.TestCase):
    off = Offer("fedora", "vlc")

    def test_cmds(self):
        self.assertEqual(R.install_cmd(self.off), ["pkcon", "-y", "--plain", "install", "vlc"])
        self.assertEqual(R.remove_cmd(self.off), ["pkcon", "-y", "--plain", "remove", "vlc"])
        self.assertEqual(R.update_all_cmd(), ["pkcon", "-y", "--plain", "update"])

    def test_bad_package_name(self):
        with self.assertRaises(ValueError):
            R.install_cmd(Offer("fedora", "-rf"))
        with self.assertRaises(ValueError):
            R.install_cmd(Offer("fedora", "a b"))

    def test_parse_updates(self):
        ups = R.parse_updates(PKCON)
        self.assertEqual(len(ups), 3)
        self.assertEqual(ups[0], dict(name="udisks2-btrfs", source="updates", from_v="",
                                      to_v="2.12.0-1.fc45"))
        self.assertEqual(ups[2]["name"], "xdg-desktop-portal-kde")

    def test_copr_search(self):
        cmd = R.search_copr_cmd("dark", ["copr:copr.fedorainfracloud.org:deltacopy:darkly"])
        self.assertEqual(cmd[:4], ["dnf5", "repoquery", "--quiet", "--qf"])
        self.assertIn("--repo", cmd)
        self.assertEqual(cmd[-1], "*dark*")
        self.assertIsNone(R.search_copr_cmd("dark", []))
        self.assertIsNone(R.search_copr_cmd("a*b", ["x"]))
        self.assertEqual(R.parse_repoquery(REPOQUERY), [dict(
            name="darkly", version="0.5.21", repo="deltacopy/darkly", summary="A modern style for qt")])


class ReviewFixesRpmTest(unittest.TestCase):
    def test_multiword_type(self):
        ups = R.parse_updates("Correzione bug\tfirefox-133.0-1.fc45.x86_64 (updates)\n"
                              "Bug fix  curl-8.21.0-13.fc45.x86_64 (updates)\n")
        self.assertEqual([u["name"] for u in ups], ["firefox", "curl"])

    def test_list_updates_runs_in_c_locale(self):
        self.assertEqual(R.list_updates_env()["LC_ALL"], "C")

if __name__ == "__main__":
    unittest.main()
