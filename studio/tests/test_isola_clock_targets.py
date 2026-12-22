import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from targets import clock, isola  # noqa: E402
import schema_def  # noqa: E402


def defaults(prefix):
    return {p["id"]: p["default"] for p in schema_def.build() if p["id"].startswith(prefix)}


def test_isola_keeps_other_keys_and_maps_sections():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "isola.json")
        json.dump({"monitor": "DP-1", "popupSpenti": [["a", "b"]]}, open(path, "w"))
        v = defaults("isola.")
        v["isola.show.volume"] = False
        v["isola.show.notifiche"] = False
        v["isola.idle.meteo"] = True
        isola.apply(v, path)
        c = json.load(open(path))
        assert c["monitor"] == "DP-1" and c["popupSpenti"] == [["a", "b"]]
        assert c["notifiche"] is False and "notifiche" not in c["mostra"]
        assert c["mostra"]["volume"] is False and c["riposo"]["meteo"] is True
        assert c["aspetto"]["bordo"] == "accento"


def test_clock_writes_style():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "o.json")
        v = defaults("clock.")
        clock.apply(v, path)
        c = json.load(open(path))
        assert c["font"] == "Inter Display" and c["date.visible"] is True


def test_icone_writes_conf_and_runs_generator():
    from targets import icone
    calls = []

    class R:
        returncode = 0
        stderr = ""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "icone.json")
        v = defaults("icone.")
        v["icone.forma"] = "cerchio"
        assert icone.apply(v, path, run=lambda *a, **k: calls.append(a) or R()) == "ok"
        assert json.load(open(path))["forma"] == "cerchio" and len(calls) == 1
        icone.apply(v, path, run=lambda *a, **k: calls.append(a) or R())
        assert len(calls) == 1          # niente cambi: non si ridisegna
