import os
import unittest

from tools import polkit


class TestPolkit(unittest.TestCase):
    def test_utente_collegato_preferito(self):
        self.assertEqual(polkit.scegli_utente([("unix-user", {"uid": 0}), ("unix-user", {"uid": 1000})], uid=1000), 1000)

    def test_primo_utente_se_non_ci_sono(self):
        self.assertEqual(polkit.scegli_utente([("unix-user", {"uid": 0})], uid=1000), 0)

    def test_nessuno(self):
        self.assertIsNone(polkit.scegli_utente([], uid=1000))

    def test_gruppo_espanso(self):
        import grp
        import pwd
        me = pwd.getpwuid(os.getuid()).pw_name
        gruppi = [g for g in grp.getgrall() if me in g.gr_mem]
        if not gruppi:
            self.skipTest("utente in nessun gruppo secondario")
        self.assertEqual(polkit.scegli_utente([("unix-group", {"gid": gruppi[0].gr_gid})]), os.getuid())

    def test_programma(self):
        self.assertEqual(polkit.programma({"command_line": "/usr/bin/true"}), "/usr/bin/true")
        self.assertEqual(polkit.programma({"polkit.caller-pid": str(os.getpid())}), open("/proc/self/comm").read().strip())
        self.assertEqual(polkit.programma({}), "")

    def test_prompt(self):
        self.assertEqual(polkit.pulisci_prompt("Password: "), "Password")
        self.assertEqual(polkit.pulisci_prompt("password:"), "Password")
        self.assertEqual(polkit.pulisci_prompt("PIN:"), "PIN")


if __name__ == "__main__":
    unittest.main()
