import datetime
import comandi as c


def labels(q):
    a = c.parse(q)
    return [x["label"] for x in a] if a else None


def test_multi_reminder_and_brightness():
    a = c.parse("Ricordami di andare dal dentista domani alle 9 ed abbassa la luminosità al 40%")
    assert [x["kind"] for x in a] == ["promemoria", "luminosita"]
    assert a[1]["modo"] == "set" and a[1]["valore"] == 40
    assert "09:00" in a[0]["label"] and "dentista" in a[0]["label"]


def test_vague_amounts():
    assert c.parse("abbassa la luminosità")[0]["valore"] == -15
    assert c.parse("abbassa molto la luminosità")[0]["valore"] == -40
    assert c.parse("alza un po' il volume")[0]["valore"] == 8
    assert c.parse("alza molto il volume")[0]["valore"] == 40


def test_and_inside_reminder_is_not_split():
    a = c.parse("ricordami di comprare pane e latte tra 20 minuti")
    assert len(a) == 1 and "pane e latte" in a[0]["label"]


def test_power_and_toggles():
    assert c.parse("riavvia il pc")[0]["azione"] == "riavvia"
    assert c.parse("spegni il computer")[0]["azione"] == "spegni"
    assert c.parse("spegni la luce notturna")[0]["kind"] == "notturna"
    assert c.parse("sospendi")[0]["azione"] == "sospendi"


def test_notes_timer_files():
    assert c.parse("nota comprare il latte")[0]["testo"] == "comprare il latte"
    t = c.parse("timer 10 minuti per la pasta")[0]
    assert t["secondi"] == 600 and t["etichetta"] == "la pasta"
    assert c.parse("cerca fattura")[0]["kind"] == "cerca"


def test_non_disturbare_a_tempo():
    a = c.parse("non disturbare per un'ora")[0]
    assert a["acceso"] and a["minuti"] == 60
    assert c.parse("attiva non disturbare per due ore e mezza")[0]["minuti"] == 150
    assert c.parse("attiva non disturbare")[0]["minuti"] is None
    assert c.parse("togli non disturbare")[0]["acceso"] is False
    assert 1 <= c.durata("fino alle 18:30") <= 1440
    assert c.fine_silenzio().startswith("2099") and not c.fine_silenzio(60).startswith("2099")


def test_unknown_goes_to_ai():
    assert c.parse("che tempo fa domani?") is None
    assert c.parse("scrivi una mail a Marco") is None
    assert c.parse("cerca un ristorante buono a Roma stasera") is None
    # una parte non capita: tutta la frase va all'IA
    assert c.parse("abbassa la luminosità e scrivimi una poesia") is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
