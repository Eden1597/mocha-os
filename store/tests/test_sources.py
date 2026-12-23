import os
import unittest
from mochastore import sources as S

HERE = os.path.dirname(__file__)


def fixture(name):
    with open(os.path.join(HERE, name)) as f:
        return f.read()


class SourcesTest(unittest.TestCase):
    def setUp(self):
        self.repos = S.parse_repolist(fixture("fixture_repolist.txt"))
        self.remotes = S.parse_remotes(fixture("fixture_remotes.txt"))

    def test_parse(self):
        self.assertIn("fedora", self.repos)
        self.assertIn("rpmfusion-nonfree-steam", self.repos)
        self.assertNotIn("repo", self.repos)
        self.assertEqual(self.remotes, {"fedora", "flathub"})

    def test_detect(self):
        src = {s.key: s for s in S.detect(self.repos, self.remotes, {})}
        self.assertTrue(src["fedora"].enabled)
        self.assertTrue(src["flathub"].enabled)
        self.assertFalse(src["rpmfusion"].enabled)   # solo nvidia/steam, non il repo completo
        self.assertFalse(src["terra"].enabled)
        self.assertFalse(src["appimage"].enabled)
        self.assertFalse(src["terra"].official)
        self.assertTrue(src["rpmfusion"].enable_cmd[0] == "pkexec")

    def test_detect_appimage_setting(self):
        src = {s.key: s for s in S.detect(self.repos, self.remotes, {"appimage": True})}
        self.assertTrue(src["appimage"].enabled)

    def test_copr_list(self):
        self.assertEqual(S.copr_list(self.repos), [
            "deltacopy/darkly", "duxlabs/dms", "duxlabs/dux-repo", "lionheartp/Hyprland",
            "peridot-augustus/plasma-panel-colorizer", "ruojiner/lavanda-kde-theme"])

    def test_copr_enable_cmd(self):
        self.assertEqual(S.copr_enable_cmd("a/b"), ["pkexec", "dnf5", "-y", "copr", "enable", "a/b"])
        for bad in ("a b;rm", "a", "../x/y", "a/b c", "-a/b"):
            with self.assertRaises(ValueError):
                S.copr_enable_cmd(bad)

    def test_enable_cmds_exact(self):
        cmd = S.rpmfusion_enable_cmd("45")
        self.assertEqual(cmd[:3], ["pkexec", "sh", "-c"])
        self.assertIn("https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-45.noarch.rpm", cmd[3])
        self.assertIn("https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-45.noarch.rpm", cmd[3])
        self.assertIn("rpmfusion-free-appstream-data rpmfusion-nonfree-appstream-data", cmd[3])
        self.assertEqual(S.TERRA_ENABLE, [
            "pkexec", "dnf5", "-y", "install", "--nogpgcheck", "--repofrompath",
            "terra,https://repos.fyralabs.com/terra$releasever", "terra-release"])
        with self.assertRaises(ValueError):
            S.rpmfusion_enable_cmd("45; rm -rf /")

    def test_disable_does_not_remove_packages(self):
        src = {s.key: s for s in S.detect(self.repos, self.remotes, {})}
        for key in ("rpmfusion", "terra"):
            self.assertNotIn("remove", src[key].disable_cmd)
            self.assertIn("setopt", src[key].disable_cmd)

class ReviewFixesSourcesTest(unittest.TestCase):
    def test_rpmfusion_reenable_and_updates_repos(self):
        src = {s.key: s for s in S.detect(set(), set(), {})}
        dis = " ".join(src["rpmfusion"].disable_cmd)
        for r in ("rpmfusion-free", "rpmfusion-free-updates", "rpmfusion-nonfree", "rpmfusion-nonfree-updates"):
            self.assertIn(r + ".enabled=0", dis)
        en = src["rpmfusion"].enable_cmd[-1]
        self.assertIn("rpm -q rpmfusion-free-release rpmfusion-nonfree-release", en)
        self.assertIn("rpmfusion-free-updates.enabled=1", en)
        ten = src["terra"].enable_cmd[-1]
        self.assertIn("rpm -q terra-release", ten)
        self.assertIn("terra.enabled=1", ten)
        self.assertTrue(ten.endswith("&& dnf5 config-manager setopt 'terra.excludepkgs=darkly*'"))

if __name__ == "__main__":
    unittest.main()
