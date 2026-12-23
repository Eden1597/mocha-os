"""I modelli dell'orologio: lo stesso elenco nel widget (modelli.js) e nello schema dello Studio."""
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import schema_def  # noqa: E402

JS = os.path.join(os.path.dirname(HERE), "mochaglass-widgets/org.cristiano.mgclock/contents/ui/modelli.js")


def elenco(nome):
    testo = open(JS).read()
    blocco = re.search(r"var %s = \[(.*?)\]" % nome, testo, re.S).group(1)
    return [list(x) for x in re.findall(r'id: "(\w+)", nome: "([^"]+)"', blocco)]


def test_stessi_modelli_nel_widget_e_nello_schema():
    p = {x["id"]: x for x in schema_def.PARAMS}
    assert p["clock.digitale"]["choices"] == elenco("DIGITALI")
    assert p["clock.analogico"]["choices"] == elenco("ANALOGICI")


def test_chi_non_sceglie_resta_come_prima():
    p = {x["id"]: x for x in schema_def.PARAMS}
    assert p["clock.tipo"]["default"] == "digitale" and p["clock.digitale"]["default"] == "classico"
