"""Prove di Driver e del modulo hw (senza rete, senza dnf: dispositivi finti)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hw  # noqa: E402
from tools import driver as d  # noqa: E402


def dev(bus, ident, categoria="Altro", classe="", chip="", driver=None, nome="x"):
    drv = driver or []
    return {"bus": bus, "id": ident, "categoria": categoria, "classe": classe, "chip": chip,
            "driver": drv, "funziona": bool(drv), "nome": nome}


class Nomi(unittest.TestCase):
    def test_nomi_schede(self):
        self.assertEqual(hw.pulisci_nome("c6:00.0 VGA compatible controller: Advanced Micro Devices, Inc. [AMD/ATI] HawkPoint1 "
                                         "[Radeon 760M / 780M Graphics] (rev c5)"), "AMD Radeon 760M / 780M Graphics")
        self.assertEqual(hw.pulisci_nome("01:00.0 VGA compatible controller: NVIDIA Corporation AD104 [GeForce RTX 4070] (rev a1)"),
                         "NVIDIA GeForce RTX 4070")
        self.assertEqual(hw.pulisci_nome("00:02.0 VGA compatible controller: Intel Corporation UHD Graphics 620 (rev 07)"),
                         "Intel UHD Graphics 620")


class Regole(unittest.TestCase):
    def ids(self, x):
        return [r["id"] for r in d.regole_per(x)]

    def test_nvidia_recente(self):
        self.assertEqual(self.ids(dev("pci", "10de:2786", "Scheda video", "0300", "AD104", ["nouveau"])), ["nvidia", "codec"])

    def test_nvidia_pascal_usa_ramo_580(self):
        self.assertEqual(self.ids(dev("pci", "10de:1b80", "Scheda video", "0300", "GP104", ["nouveau"])), ["nvidia-580", "codec"])

    def test_nvidia_kepler_usa_ramo_470(self):
        self.assertEqual(self.ids(dev("pci", "10de:1180", "Scheda video", "0300", "GK104", [])), ["nvidia-470", "codec"])

    def test_audio_nvidia_non_chiede_driver_video(self):
        self.assertEqual(self.ids(dev("pci", "10de:22bb", "Audio", "0403", "", ["snd_hda_intel"])), [])

    def test_broadcom_solo_se_senza_driver(self):
        self.assertEqual(self.ids(dev("pci", "14e4:43a0", "Wi-Fi", "0280")), ["broadcom-wl"])
        self.assertEqual(self.ids(dev("pci", "14e4:43a0", "Wi-Fi", "0280", driver=["brcmfmac"])), [])

    def test_controller(self):
        self.assertIn("steam-devices", self.ids(dev("usb", "2dc8:3106", "Controller", driver=["xpad"])))
        self.assertIn("xone", self.ids(dev("usb", "045e:02fe", "Altro")))
        self.assertEqual(self.ids(dev("usb", "046d:c52b", "Tastiere e mouse", driver=["logitech-djreceiver"])), ["solaar"])

    def test_scheda_amd_e_intel(self):
        self.assertEqual(self.ids(dev("pci", "1002:1900", "Scheda video", "0300", "", ["amdgpu"])), ["video-amd", "codec"])
        self.assertEqual(self.ids(dev("pci", "8086:46a6", "Scheda video", "0300", "", ["i915"])), ["video-intel", "codec"])


class Ricerca(unittest.TestCase):
    def test_parole_generiche_tolte(self):
        _, p = d._parole("8BitDo Ultimate controller wireless v2")
        self.assertEqual(p, ["8bitdo"])

    def test_tipo_da_repo(self):
        self.assertEqual(d.tipo_da_repo("fedora"), "ufficiale")
        self.assertEqual(d.tipo_da_repo("updates"), "ufficiale")
        self.assertEqual(d.tipo_da_repo("rpmfusion-nonfree-updates"), "rpmfusion")
        self.assertEqual(d.tipo_da_repo("terra"), "comunita")
        self.assertEqual(d.tipo_da_repo("copr:copr.fedorainfracloud.org:a:b"), "comunita")


class Installazione(unittest.TestCase):
    def regola(self, i):
        return d.proposta([r for r in d.REGOLE if r["id"] == i][0], {}, set(), set())

    def test_nvidia_attiva_rpmfusion_e_firma_prima_del_modulo(self):
        c = d.comando_installa(self.regola("nvidia"), "12345678")
        self.assertIn("rpmfusion-nonfree-release", c)
        self.assertIn("dnf install -y 'akmod-nvidia'", c)
        self.assertLess(c.index("mokutil --import"), c.index("akmods --force"))
        self.assertIn("--generate-hash='12345678'", c)

    def test_amd_scambia_mesa(self):
        c = d.comando_installa(self.regola("video-amd"))
        self.assertIn("dnf swap -y 'mesa-va-drivers' 'mesa-va-drivers-freeworld'", c)

    def test_video_tutto_insieme(self):
        r = {x["id"]: x for x in d.REGOLE}
        amd = {"bus": "pci", "id": "1002:744c", "classe": "0300", "categoria": "Scheda video", "funziona": True, "driver": ["amdgpu"]}
        self.assertEqual([x["id"] for x in d.regole_per(amd)], ["video-amd", "codec"])
        self.assertNotIn("codec", [x["id"] for x in d.regole_per(dict(amd, bus="usb", classe=""))])
        voci = d.video_mancanti([{"consigli": [d.proposta(r[k], {}, set(), set()) for k in ("video-amd", "codec")]}])
        self.assertEqual([v["id"] for v in voci], ["codec", "video-amd"])
        c = d.comando_installa_tutti(voci)
        self.assertIn("'libavcodec-freeworld'", c)
        self.assertIn("'mesa-va-drivers-freeworld'", c)
        self.assertEqual(d.video_mancanti([{"consigli": [d.proposta(r["codec"], {}, set(r["codec"]["pacchetti"]), set())]}]), [])

    def test_primo_avvio_senza_rete(self):
        from unittest import mock
        r = [x for x in d.REGOLE if x["id"] == "codec"][0]
        v = d.proposta(r, {}, set(), {"rpmfusion-free"})
        self.assertTrue(v["disponibile"])
        self.assertEqual(v["attivaFonte"], "")
        self.assertFalse(d.proposta(r, {"altro": "fedora"}, set(), {"rpmfusion-free"})["disponibile"])
        with tempfile.TemporaryDirectory() as t, mock.patch.object(d, "CACHE", t + "/c.json"), mock.patch.object(d, "_esegui", lambda *a, **k: ""):
            self.assertEqual(d._cache_pacchetti(["x"]), {})
            self.assertFalse(os.path.exists(t + "/c.json"))

    def test_terra_senza_darkly(self):
        c = d.comando_installa({"id": "xone", "attivaFonte": "terra", "pacchetti": ["xone"]})
        self.assertLess(c.index("terra-release"), c.index("terra.excludepkgs=darkly*"))
        self.assertLess(c.index("terra.excludepkgs=darkly*"), c.index("dnf install -y 'xone'"))

    def test_copr_di_gruppo(self):
        c = d.comando_installa({"id": "copr:x", "copr": "@kernel-vanilla/stable", "pacchetti": []})
        self.assertIn("copr:copr.fedorainfracloud.org:group_kernel-vanilla:stable", c)
        self.assertIn("dnf copr enable -y '@kernel-vanilla/stable'", c)

    def test_virgolette_nei_nomi(self):
        c = d.comando_installa({"id": "pk:x", "pacchetti": ["a'b"]})
        self.assertIn("'a'\\''b'", c)


class Catalogo(unittest.TestCase):
    FEDORA = ("akmod-nvidia|rpmfusion-nonfree-updates|Akmod package\nkmod-nvidia|rpmfusion-nonfree|x\nsteam-devices|fedora|Steam\n"
              "atheros-firmware|fedora|Firmware for Qualcomm Atheros WiFi/Bluetooth network adapters\nlibfprint-devel|fedora|x\n")
    TERRA = "akmod-xone|mocha-elenco-terra-0|Xbox\nopentabletdriver|mocha-elenco-terra-0|Open source tablet driver\n"

    def prova(self, attivi="fedora x\nrpmfusion-free x\nrpmfusion-nonfree x\n", terra=TERRA, fedora=FEDORA, **kw):
        from unittest import mock
        chiesti = self.chiesti = []

        def esegui(*c, **k):
            chiesti.append(c)
            if c[:2] == ("dnf", "repolist"):
                return "id nome\n" + attivi
            if c[:2] == ("dnf", "repoquery"):
                return terra if "--repofrompath" in c else fedora
            return "steam-devices\n" if c[0] == "rpm" else ""
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        for nome, v in (("CATALOGO", t.name + "/c/c.json"), ("KERNEL", t.name + "/c/k.json"), ("_esegui", esegui),
                        ("rileva", lambda: [dev("usb", "045e:02fe", "Controller", driver=["usbhid"])]),
                        ("driver_del_kernel", lambda: [["usbhid", "USB HID core driver", "Tastiere e mouse"]])):
            p = mock.patch.object(d, nome, v)
            p.start()
            self.addCleanup(p.stop)
        return d.catalogo(**kw)

    def test_fonte_spenta_si_vede_e_si_installa_attivandola(self):
        v = {x["id"]: x for x in self.prova()["voci"]}
        self.assertEqual((v["xone"]["attivaFonte"], v["xone"]["disponibile"], v["xone"]["adatto"]), ("terra", True, True))
        self.assertTrue(v["alt-otd"]["disponibile"])
        self.assertIn("terra-release", d.comando_installa(v["alt-otd"]))
        self.assertFalse(v["alt-tmff2"]["disponibile"])                 # il pacchetto non c'è: resta la pagina
        self.assertTrue(v["alt-tmff2"]["link"])

    def test_niente_doppioni_e_niente_pacchetti_tecnici(self):
        c = self.prova()
        ids = [x["id"] for x in c["voci"]]
        self.assertEqual(len(ids), len(set(ids)))
        for no in ("pk:kmod-nvidia", "pk:akmod-nvidia", "pk:libfprint-devel", "pk:steam-devices"):
            self.assertNotIn(no, ids)
        v = {x["id"]: x for x in c["voci"]}
        self.assertEqual(v["pk:atheros-firmware"]["categoria"], "Wi-Fi")
        self.assertTrue(v["steam-devices"]["installato"])
        self.assertTrue(v["kn:usbhid"]["inUso"])
        self.assertEqual(c["mancano"], [])

    def test_nomi_veri_di_terra(self):
        t = "".join("%s|t|%s\n" % x for x in (
            ("akmod-rtl8821cu", "Akmod package for rtl8821cu kernel module(s)"), ("dkms-rtl8821cu", "x"), ("kmod-rtl8821cu", "x"), ("rtl8821cu-doc", "x"),
            ("rtl8821cu-kmod-common", "Common files for rtl8821cu"), ("hid-tmff2-akmod-modules", "x"), ("hid-tmff2", "Thrustmaster wheels"),
            ("akmod-hid-tmff2", "Akmod package for hid-tmff2 kernel module(s)"), ("akmod-xpad-noone", "Akmod package"), ("xpad-noone", "xpad without Xbox One"),
            ("lact-debuginfo", "x"), ("lact", "GPU")))
        v = {x["id"]: x for x in self.prova(terra=t)["voci"] if not x["id"].startswith("kn:")}
        self.assertEqual({i for i in v if i.startswith("pk:")}, {"pk:akmod-xpad-noone", "pk:atheros-firmware"})
        self.assertEqual(v["pk:akmod-xpad-noone"]["spiega"], "xpad without Xbox One")
        self.assertTrue(v["alt-tmff2"]["disponibile"] and v["alt-rtl8821cu"]["disponibile"])

    def test_elenco_a_meta_non_si_ricorda(self):
        c = self.prova(terra="")
        self.assertEqual(c["mancano"], ["Terra (Fyra Labs)"])
        self.assertFalse(os.path.exists(d.CATALOGO))
        self.assertIn("steam-devices", [x["id"] for x in c["voci"]])

    def test_senza_rete_restano_regole_e_kernel(self):
        c = self.prova(terra="", fedora="")
        self.assertEqual(c["mancano"][0], "Fedora")
        self.assertIn("kn:usbhid", [x["id"] for x in c["voci"]])

    def test_cache_finche_non_cambiano_le_fonti(self):
        self.prova()
        prima = sum(c[:2] == ("dnf", "repoquery") for c in self.chiesti)
        d.catalogo()
        self.assertEqual(sum(c[:2] == ("dnf", "repoquery") for c in self.chiesti), prima)

    def test_ricerca_mette_prima_quello_del_pc(self):
        self.prova()
        from unittest import mock
        with mock.patch.object(d, "CACHE", d.CATALOGO + "x"):
            g = d.cerca("adattatore xbox", copr=False)["gruppi"]
        self.assertEqual(g[0]["tipo"], "mio")
        self.assertIn("xone", [v["id"] for v in g[0]["voci"]])
        self.assertNotIn("xpadneo", [v["id"] for v in g[0]["voci"]])
        with mock.patch.object(d, "CACHE", d.CATALOGO + "x"):
            tutti = [v["id"] for x in d.cerca("xbox", copr=False)["gruppi"] for v in x["voci"]]
        self.assertLessEqual({"steam-devices", "xone", "xpadneo"}, set(tutti))
        ids = [v["id"] for x in g for v in x["voci"]]
        self.assertEqual(len(ids), len(set(ids)))


class Alternative(unittest.TestCase):
    def test_ogni_scheda_dice_perche_e_a_che_cosa_stare_attenti(self):
        for r in d.ALTERNATIVE + [x for x in d.REGOLE if x.get("perche")]:
            for campo in ("spiega", "perche", "attenzione"):
                self.assertTrue(r.get(campo), (r["id"], campo))
            self.assertTrue(r["link"].startswith("https://"), r["id"])
        ids = [r["id"] for r in d.REGOLE + d.ALTERNATIVE]
        self.assertEqual(len(ids), len(set(ids)))

    def test_non_entrano_nei_consigli_automatici(self):
        nv = dev("pci", "10de:2786", "Scheda video", "0300", "AD104", ["nouveau"])
        self.assertEqual([r["id"] for r in d.alternative_per(nv)], ["alt-nvk", "alt-lact"])
        self.assertNotIn("alt-nvk", [r["id"] for r in d.regole_per(nv)])

    def test_webcam_mac_e_volanti(self):
        self.assertEqual([r["id"] for r in d.alternative_per(dev("pci", "14e4:1570", "Altro", "0480"))], ["alt-facetimehd"])
        self.assertEqual([r["id"] for r in d.regole_per(dev("usb", "046d:c262", "Altro"))], [])       # G920: basta il driver incluso
        self.assertEqual([r["id"] for r in d.alternative_per(dev("usb", "044f:b66e", "Altro"))], ["alt-tmff2"])

    def test_copr_con_pacchetto_noto_installa_solo_quello(self):
        r = [x for x in d.ALTERNATIVE if x["id"] == "alt-facetimehd"][0]
        c = d.comando_installa(d.proposta(r, {}, set(), set()))
        self.assertIn("dnf copr enable -y 'mulderje/facetimehd-kmod'", c)
        self.assertIn("dnf install -y 'akmod-facetimehd' 'facetimehd-firmware'", c)
        self.assertNotIn("$pk", c)

    def test_modulo_della_comunita_firmato_con_avvio_sicuro(self):
        c = d.comando_installa({"id": "xone", "pacchetti": ["akmod-xone"]}, "12345678")
        self.assertLess(c.index("mokutil --import"), c.index("akmods --force"))


class Kernel(unittest.TestCase):
    def test_legge_moduli_e_descrizioni(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            f = {"modules.builtin": "kernel/drivers/ata/ahci.ko\n",
                 "modules.order": "kernel/drivers/net/wireless/intel/iwlwifi/iwlwifi.ko\nkernel/drivers/hid/hid-playstation.ko\nkernel/fs/xfs/xfs.ko\n"}
            info = "filename:  /x/hid-playstation.ko.xz\ndescription:  HID driver for Sony DualSense\nfilename: /x/iwlwifi.ko.xz\ndescription: Intel(R) Wireless\n"
            with mock.patch.object(d, "KERNEL", t + "/k.json"), mock.patch.object(d, "_leggi", lambda p: f.get(os.path.basename(p), "")), \
                    mock.patch.object(d, "_esegui", lambda *a, **k: info), \
                    mock.patch.object(d.os, "uname", lambda: mock.Mock(release="prova")):      # non le descrizioni del kernel vero
                r = d.driver_del_kernel()
        self.assertEqual(r, [["ahci", "", "Archiviazione"], ["hid_playstation", "HID driver for Sony DualSense", "Controller"],
                             ["iwlwifi", "Intel(R) Wireless", "Wi-Fi"]])


class MemoriaGrafica(unittest.TestCase):
    def test_limite_dalla_riga_di_avvio(self):
        self.assertIsNone(hw._cmdline_pagine("root=UUID=x ro quiet"))
        self.assertEqual(hw._cmdline_pagine("ro ttm.pages_limit=2621440 quiet"), 2621440)
        self.assertEqual(round(hw._cmdline_pagine("ttm.pages_limit=2621440") / 262144), 10)


if __name__ == "__main__":
    unittest.main()
