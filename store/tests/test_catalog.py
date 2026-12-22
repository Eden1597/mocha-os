import unittest
from mochastore import catalog as C


def comp(cid, name, origin, bundle="package", pkg=None, ref=None, cats=("AudioVideo",),
         summary="", kind="desktop-application", version="1.0"):
    return dict(id=cid, name=name, summary=summary or name + " app", description="<p>d</p>",
                icon="", categories=list(cats), screenshots=[], origin=origin, bundle=bundle,
                pkgname=pkg, ref=ref, developer="", license="", kind=kind, version=version)


VLC_FH = comp("org.videolan.VLC", "VLC", "flatpak", "flatpak", ref="app/org.videolan.VLC/x86_64/stable")
VLC_FED = comp("org.videolan.vlc", "VLC", "fedora", pkg="vlc")
KRITA = comp("org.kde.krita", "Krita", "fedora", pkg="krita", cats=("Graphics",))


class CatalogTest(unittest.TestCase):
    def test_normalize_id(self):
        self.assertEqual(C.normalize_id("org.videolan.VLC"), "org.videolan.vlc")
        self.assertEqual(C.normalize_id("firefox.desktop"), "firefox")

    def test_merge_same_app_two_sources(self):
        apps = C.merge([VLC_FH, VLC_FED, KRITA])
        self.assertEqual(len(apps), 2)
        self.assertEqual({o.source for o in apps["org.videolan.vlc"].offers}, {"flathub", "fedora"})

    def test_merge_empty(self):
        self.assertEqual(C.merge([]), {})

    def test_source_of(self):
        self.assertEqual(C.source_of("rpmfusion-free", "package"), "rpmfusion")
        self.assertEqual(C.source_of("rpmfusion-nonfree-steam", "package"), "rpmfusion")
        self.assertEqual(C.source_of("terra", "package"), "terra")
        self.assertEqual(C.source_of("flathub", "flatpak"), "flathub")
        self.assertEqual(C.source_of("flatpak", "flatpak"), "flathub")
        self.assertEqual(C.source_of("fedora", "package"), "fedora")

    def test_recommended(self):
        apps = C.merge([VLC_FH, VLC_FED])
        vlc = apps["org.videolan.vlc"]
        self.assertEqual(C.recommended(vlc).source, "flathub")
        for o in vlc.offers:
            o.installed = o.source == "fedora"
        self.assertEqual(C.recommended(vlc).source, "fedora")
        cli = C.merge([comp("htop", "htop", "fedora", pkg="htop", kind="console-application")])["htop"]
        self.assertEqual(C.recommended(cli).source, "fedora")

    def test_search(self):
        apps = C.merge([VLC_FH, VLC_FED, KRITA,
                        comp("x.player", "Player", "fedora", pkg="p", summary="like vlc")])
        self.assertEqual(C.search(apps, ""), [])
        self.assertEqual(C.search(apps, "   "), [])
        self.assertEqual([a.name for a in C.search(apps, "vlc")], ["VLC", "Player"])
        self.assertEqual(C.search(apps, "[(*"), [])

    def test_search_limit(self):
        many = [comp("a%d" % i, "App%d" % i, "fedora", pkg="a%d" % i) for i in range(500)]
        self.assertEqual(len(C.search(C.merge(many), "a")), 200)


class ReviewFixesCatalogTest(unittest.TestCase):
    def test_merge_by_alias(self):
        a = comp("pidgin", "Pidgin", "fedora", pkg="pidgin")
        a["aliases"] = ["pidgin.desktop"]
        b = comp("im.pidgin.Pidgin", "Pidgin", "flatpak", "flatpak", ref="app/im.pidgin.Pidgin/x86_64/stable")
        b["aliases"] = ["pidgin.desktop", "im.pidgin.Pidgin.desktop"]
        apps = C.merge([a, b])
        self.assertEqual(len(apps), 1)
        self.assertEqual({o.source for o in list(apps.values())[0].offers}, {"fedora", "flathub"})

    def test_merge_legacy_short_id(self):
        a = comp("pidgin.desktop", "Pidgin", "fedora", pkg="pidgin")
        b = comp("im.pidgin.Pidgin", "Pidgin", "flatpak", "flatpak", ref="app/im.pidgin.Pidgin/x86_64/stable")
        apps = C.merge([a, b])
        self.assertEqual(len(apps), 1)
        c = comp("pidgin", "Pidgin Tools", "fedora", pkg="pt")
        self.assertEqual(len(C.merge([c, b])), 2)   # nomi diversi: app diverse

    def test_no_merge_on_name_only(self):
        a = comp("x.hearts", "Hearts", "fedora", pkg="hearts")
        b = comp("y.hearts", "Hearts", "flatpak", "flatpak", ref="app/y.hearts/x86_64/stable")
        self.assertEqual(len(C.merge([a, b])), 2)

    def test_flathub_count(self):
        self.assertEqual(C.flathub_count(C.merge([VLC_FED, KRITA])), 0)
        self.assertEqual(C.flathub_count(C.merge([VLC_FH, VLC_FED])), 1)

if __name__ == "__main__":
    unittest.main()
