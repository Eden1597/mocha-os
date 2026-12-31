import datetime
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extras as x  # noqa: E402

D = datetime.datetime


def test_kind_and_partial():
    assert x.kind_of("Foto.JPG") == "Immagini"
    assert x.kind_of("a.tar.gz") == x.trad("Archivi")
    assert x.kind_of("x.torrent") is None
    now = 10_000
    plan = x.sort_plan("/d", now, [("a.pdf", True, 0), ("b.pdf.part", True, 0), ("c.pdf", True, now - 60),
                                   (".h.pdf", True, 0), ("cartella", False, 0), ("x.ovpn", True, 0)])
    assert plan == [("a.pdf", "Documenti")]


def test_free_name():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "a.pdf"), "w").close()
        open(os.path.join(d, "a (2).pdf"), "w").close()
        assert x.free_name(d, "a.pdf") == "a (3).pdf"
        assert x.free_name(d, "nuovo") == "nuovo"


def test_nessuno_davanti():
    """Sfondo fermo: tre minuti se niente tiene sveglio il PC, quindici in ogni caso."""
    class F:
        def __init__(self, idle):
            self.idle = idle
    e = x.Extras.__new__(x.Extras)
    assert not e.nessuno()
    for lontano, fermo, atteso in ((False, False, False), (True, False, True), (False, True, True)):
        e.lontano, e.fermo = F(lontano), F(fermo)
        assert e.nessuno() is atteso


def test_schedule_windows():
    c = x.DEFAULT_SCHEDULE
    assert x.scheduled_mode(c, D(2026, 12, 14, 10, 0)) == "concentrazione"      # lunedi'
    assert x.scheduled_mode(c, D(2026, 12, 13, 10, 0)) == ""                    # domenica
    assert x.scheduled_mode(c, D(2026, 12, 14, 13, 0)) == ""
    assert x.scheduled_mode(c, D(2026, 12, 14, 23, 30)) == "relax"
    assert x.scheduled_mode(c, D(2026, 12, 15, 5, 59)) == "relax"               # dopo mezzanotte
    assert x.scheduled_mode({"attivo": False, "regole": c["regole"]}, D(2026, 12, 14, 10, 0)) == ""


def test_schedule_respects_user_choice():
    assert x.schedule_step("concentrazione", "", "", "") == ("concentrazione", "concentrazione")
    assert x.schedule_step("", "concentrazione", "concentrazione", "concentrazione") == ("off", "")
    # l'utente l'ha spenta a meta': a fine fascia non tocchiamo nulla
    assert x.schedule_step("", "concentrazione", "", "concentrazione") == ("", "")
    # c'e' gia' un'altra modalita' (es. gioco): non la sostituiamo
    assert x.schedule_step("relax", "", "gioco", "") == ("", "")


def test_mic_users_skips_monitors_and_meters():
    so = [{"source": "alsa_output.x.monitor", "properties": {"application.name": "OBS"}},
          {"source": "alsa_input.y", "properties": {"application.name": "plasmashell"}},
          {"source": "alsa_input.y", "properties": {"application.name": "Firefox"}},
          {"source": "alsa_input.y", "properties": {"application.name": "Firefox"}}]
    assert x.mic_users(so) == ["Firefox"]


def test_heat():
    assert x.heat_of(0.1) == 0.0
    assert x.heat_of(0.30) == 0.0
    assert x.heat_of(0.55) == 0.5
    assert x.heat_of(0.95) == 1.0


def test_due_reminders():
    items = [{"id": "a", "at": 100, "text": "x"}, {"id": "b", "at": 500, "text": "y"},
             {"id": "c", "at": 90, "text": "z", "done": True}, {"id": "d", "at": 80, "text": "w", "notified": 85}]
    assert [i["id"] for i in x.due_reminders(items, 200)] == ["a"]
    assert x.due_reminders(items, 100000) == []       # troppo vecchi: niente avvisi a raffica


def test_sort_plan_keeps_files_in_use():
    import extras as x
    now = 10 ** 6
    texts = ["[Containments][1][Wallpaper][org.kde.image][General]\nImage=/d/sfondo.jpg\n",
             "Image=file:///d/blocco.png\nPreviewImage=/d/blocco.png"]
    keep = x.in_use_names("/d", texts)
    assert keep == {"sfondo.jpg", "blocco.png"}
    plan = x.sort_plan("/d", now, [("sfondo.jpg", True, 0), ("altra.jpg", True, 0), ("blocco.png", True, 0)], keep)
    assert plan == [("altra.jpg", "Immagini")]


# --- volume: dopo aver ricollegato le casse i tasti di KDE possono restare sull'uscita di prima
USCITE = {"pebble": (100, True, True), "interna": (60, False, False)}


def test_volume_sull_uscita_sbagliata():
    assert x.uscita_sbagliata(USCITE, {"pebble": (100, True, True), "interna": (70, False, False)})


def test_volume_sull_uscita_giusta():
    assert not x.uscita_sbagliata(USCITE, {"pebble": (90, True, True), "interna": (60, False, False)})


def test_volume_con_predefinita_ferma():
    assert not x.uscita_sbagliata(USCITE, {"pebble": (100, True, False), "interna": (70, False, True)})


def test_disco_quasi_pieno():
    g = 1024 ** 3
    assert [x.quanto_pieno(500 * g, l * g) for l in (100, 6, 4.9, 1.1, 0.9, 0)] == [0, 0, 1, 1, 2, 2]
    assert x.quanto_pieno(500 * g, 5.5 * g, 1) == 1 and x.quanto_pieno(500 * g, 7 * g, 1) == 0      # non va e viene
    assert x.quanto_pieno(500 * g, 1.2 * g, 2) == 2 and x.quanto_pieno(500 * g, 2 * g, 2) == 1
    assert x.quanto_pieno(40 * g, 3 * g) == 0 and x.quanto_pieno(40 * g, 1.5 * g) == 1              # dischi piccoli


def test_webcam_libera(tmp_path):
    import os
    v = tmp_path / "class/video4linux"
    v.mkdir(parents=True)
    vero, modulo = tmp_path / "devices/pci/video0", tmp_path / "module/uvcvideo"
    for d in (vero / "device/driver", modulo):
        d.mkdir(parents=True)
    os.symlink(modulo, vero / "device/driver/module")
    os.symlink(vero, v / "video0")
    for uso, libera in (("0", True), ("1", False), ("", False)):
        (modulo / "refcnt").write_text(uso)
        assert x.webcam_libera(str(tmp_path)) is libera, uso
    assert x.webcam_libera(str(tmp_path / "manca")) is False


if __name__ == "__main__":
    import inspect
    import pathlib
    import tempfile as _t
    prove = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    for n, f in prove:
        if "tmp_path" in inspect.signature(f).parameters:
            with _t.TemporaryDirectory() as d:
                f(pathlib.Path(d))
        else:
            f()
    print("OK", len(prove))
