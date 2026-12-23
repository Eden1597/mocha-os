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


class MemoriaGrafica(unittest.TestCase):
    def test_limite_dalla_riga_di_avvio(self):
        self.assertIsNone(hw._cmdline_pagine("root=UUID=x ro quiet"))
        self.assertEqual(hw._cmdline_pagine("ro ttm.pages_limit=2621440 quiet"), 2621440)
        self.assertEqual(round(hw._cmdline_pagine("ttm.pages_limit=2621440") / 262144), 10)


if __name__ == "__main__":
    unittest.main()
