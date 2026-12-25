"""Disco pieno: il file di prima resta intero, si avvisa una volta sola, i promemoria non suonano a ripetizione."""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [QUI, os.path.join(QUI, "../mochaglass-auto")]
import core  # noqa: E402


class Pieno(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.f = os.path.join(self.d.name, "note.json")
        core._detto[0] = 0.0

    def test_resta_il_vecchio_e_avvisa_una_volta(self):
        core.save_json(self.f, ["vecchia"])
        with mock.patch.object(core, "notify") as n:
            for _ in range(3):
                os.symlink("/dev/full", self.f + ".tmp")        # scrivere qui dà davvero «spazio esaurito»
                with self.assertRaises(OSError):
                    core.save_json(self.f, ["nuova"] * 50)
                self.assertFalse(os.path.lexists(self.f + ".tmp"))
        self.assertEqual(json.load(open(self.f)), ["vecchia"])
        self.assertEqual(n.call_count, 1)
        self.assertIn("pieno", n.call_args[0][1])

    def test_altri_errori_non_parlano_di_disco(self):
        with mock.patch.object(core, "notify") as n, self.assertRaises(OSError):
            core.save_json("/proc/niente/x.json", [])
        n.assert_not_called()

    def test_promemoria_una_volta_sola(self):
        import extras
        p = os.path.join(self.d.name, "promemoria.json")
        json.dump([{"id": "a", "at": int(time.time()) - 5, "text": "Latte", "done": False}], open(p, "w"))
        x = extras.Extras.__new__(extras.Extras)
        with mock.patch.object(extras, "CONF", self.d.name), mock.patch.object(extras, "notify_async") as n, \
                mock.patch.object(extras, "suono"), mock.patch.object(extras, "dnd_attivo", return_value=True), \
                mock.patch.object(extras, "scrivi_intero", side_effect=OSError(28, "pieno")):
            for _ in range(3):
                try:
                    x.check_reminders()
                except OSError:
                    pass
        self.assertEqual(n.call_count, 1)


if __name__ == "__main__":
    unittest.main()
