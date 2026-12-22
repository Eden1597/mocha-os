import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sicurezza as S  # noqa: E402

HOSTS = "127.0.0.1 localhost\n\n# --- Mocha OS adblock (90396 domini, 2026-12-16) ---\n0.0.0.0 ads.example\n"
LIST = """FedoraWorkstation (default, active)
  services: dhcpv6-client kdeconnect mdns samba-client
  ports: 7000-7001/tcp 7100/tcp 6000-6001/udp 7011/udp
"""


class Sicurezza(unittest.TestCase):
    def test_adblock(self):
        self.assertEqual(S.adblock_info(HOSTS, False), {"on": True, "domini": 90396, "data": "2026-12-16"})
        self.assertFalse(S.adblock_info(HOSTS, True)["on"])
        self.assertEqual(S.adblock_info("127.0.0.1 localhost\n", False), {"on": False, "domini": 0, "data": ""})

    def test_consentiti_e_pulizia(self):
        self.assertEqual(S.consentiti("# commento\nexample.com\n\n  foo.it \n"), ["example.com", "foo.it"])
        ok, bad = S.pulisci_domini("https://Www.Example.com/pagina, foo.it foo.it\nbad;rm  localhost  a.b-c.it:8080")
        self.assertEqual(ok, ["www.example.com", "foo.it", "a.b-c.it"])
        self.assertEqual(bad, ["bad", "rm", "localhost"])   # il punto e virgola separa, come la virgola

    def test_firewall(self):
        f = S.firewall_info("running\n", LIST)
        self.assertEqual((f["on"], f["telefono"], f["airplay"], f["sshAperto"], f["letto"]), (True, True, True, False, True))
        self.assertFalse(S.firewall_info("not running", "")["on"])

    def test_aggiornamenti_e_backup(self):
        self.assertEqual(S.aggiornamenti_info("enabled\n", "[commands]\nupgrade_type = security\n"), {"on": True, "solo_sicurezza": True})
        self.assertEqual(S.aggiornamenti_info("disabled", ""), {"on": False, "solo_sicurezza": False})
        self.assertEqual(S.backup_info(True, "true\n", "'2026-12-10T21:00:00Z'\n"), {"installato": True, "periodico": True, "ultimo": "2026-12-10"})
        self.assertEqual(S.backup_info(False, "", ""), {"installato": False, "periodico": False, "ultimo": ""})

    def test_cambia(self):
        self.assertEqual(S.cambia(["ssh", "off"], run=lambda c, timeout=0: (0, "ok")), (True, ""))
        self.assertEqual(S.cambia(["ssh", "off"], run=lambda c, timeout=0: (126, ""))[0], False)
        r = S.cambia(["x"], run=lambda c, timeout=0: (2, "atteso on oppure off\n"))
        self.assertEqual(r, (False, "atteso on oppure off"))


if __name__ == "__main__":
    unittest.main()
