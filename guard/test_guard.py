import importlib.util
import os
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("guard", os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.py"))
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)


class Guard(unittest.TestCase):
    def test_qmldir_drops_prefer(self):
        self.assertEqual(G.osd_qmldir("module x\nprefer :/qt/x/\nOsd 1.0 Osd.qml\n"), "module x\nOsd 1.0 Osd.qml\n")

    def test_osd_relinks_new_system_files(self):
        with tempfile.TemporaryDirectory() as d:
            sysd, loc = os.path.join(d, "sys"), os.path.join(d, "loc")
            os.makedirs(sysd); os.makedirs(loc)
            open(os.path.join(sysd, "qmldir"), "w").write("module x\nprefer :/a/\nplugin nuovo\n")
            open(os.path.join(sysd, "libnuovo.so"), "w").write("")
            open(os.path.join(sysd, "Osd.qml"), "w").write("sistema")
            open(os.path.join(loc, "Osd.qml"), "w").write("nostro")
            open(os.path.join(loc, "qmldir"), "w").write("module x\n")
            os.symlink(os.path.join(sysd, "vecchio.so"), os.path.join(loc, "vecchio.so"))   # rotto
            fixed = []
            G.osd_check(False, fixed, [], loc, sysd)
            self.assertEqual(open(os.path.join(loc, "qmldir")).read(), "module x\nplugin nuovo\n")
            self.assertTrue(os.path.islink(os.path.join(loc, "libnuovo.so")))
            self.assertEqual(open(os.path.join(loc, "Osd.qml")).read(), "nostro")      # il nostro resta
            self.assertFalse(os.path.lexists(os.path.join(loc, "vecchio.so")))
            self.assertTrue(fixed)
            fixed = []
            G.osd_check(False, fixed, [], loc, sysd)
            self.assertEqual(fixed, [])                                                  # gia' a posto

    def test_steam_hook_restored_after_steam_update(self):
        with tempfile.TemporaryDirectory() as d:
            lib = os.path.join(d, "boot.so"); open(lib, "w").close()
            hook = os.path.join(d, "ubuntu12_32/libXtst.so.6"); os.makedirs(os.path.dirname(hook))
            open(hook, "w").write("libreria vera di Steam")
            fixed = []
            G.steam_hook(False, fixed, [], hook, lib)
            self.assertEqual(os.readlink(hook), lib)
            self.assertTrue(os.path.exists(hook + ".steam-originale"))
            fixed = []
            G.steam_hook(False, fixed, [], hook, lib)
            self.assertEqual(fixed, [])


class Portale(unittest.TestCase):
    def test_solo_se_manca(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            env = {"XDG_DATA_HOME": t + "/dati", "XDG_CONFIG_HOME": t + "/conf"}
            with mock.patch.dict(os.environ, env), mock.patch.object(G, "run", return_value=(0, "")) as run, \
                    mock.patch.object(G, "STATE", t + "/stato.json"):
                f = []
                G.portale(False, f)
                self.assertEqual((f, run.call_count), ([], 1))             # PC nuovo: si mette e non si racconta
                with open(t + "/stato.json", "w") as fh:
                    fh.write('{"versioni": {"kwin": "1"}}')
                G.portale(False, f)
                self.assertEqual((len(f), run.call_count), (1, 2))
                for p in ("dati/xdg-desktop-portal/portals/mocha.portal", "conf/xdg-desktop-portal/kde-portals.conf"):
                    os.makedirs(os.path.dirname(os.path.join(t, p)))
                    open(os.path.join(t, p), "w").close()
                G.portale(False, f)
                self.assertEqual(len(f), 1)
                os.remove(os.path.join(t, "dati/xdg-desktop-portal/portals/mocha.portal"))
                os.makedirs(t + "/conf/mochaglass")
                open(t + "/conf/mochaglass/portale-kde", "w").close()        # ha scelto quelle di KDE
                G.portale(False, f)
                self.assertEqual(len(f), 1)


class Scorciatoie(unittest.TestCase):
    def test_solo_quelle_perse(self):
        with tempfile.TemporaryDirectory() as t:
            with open(t + "/plasma-org.kde.plasma.desktop-appletsrc", "w") as f:
                for n, w, tasto in ((4, "mochahover", ""), (5, "mochamenu", "Alt+F1"), (6, "mgkeys", "")):
                    f.write("[Containments][2][Applets][%d]\nimmutability=1\nplugin=org.cristiano.%s\n\n" % (n, w))
                    if tasto:
                        f.write("[Containments][2][Applets][%d][Shortcuts]\nglobal=%s\n\n" % (n, tasto))
            with open(t + "/kglobalshortcutsrc", "w") as f:
                f.write("[plasmashell]\nactivate widget 4=Alt+Space,none,Hover\nactivate widget 5=Alt+F1,none,Menu\n"
                        "activate widget 6=none,none,Scorciatoie\n")          # la 6 l'ha tolta la persona
            self.assertEqual(G.scorciatoie(True, t), {"4": "Alt+Space"})


if __name__ == "__main__":
    unittest.main()
