import os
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
    assert c.parse("che tempo farà a Parigi la settimana prossima?") is None
    assert c.parse("scrivi una mail a Marco") is None
    assert c.parse("cerca un ristorante buono a Roma stasera") is None
    # una parte non capita: tutta la frase va all'IA
    assert c.parse("abbassa la luminosità e scrivimi una poesia") is None


COMPLETA = {"Ricordami domani alle 9 di ": "chiamare Marco", "Nota: ": "comprare il latte", "Cerca il file ": "fattura", "Copia in Scaricati il file ": "fattura",
            "Crea la cartella ": "Viaggio", "Apri ": "la cartella Documenti", "Chiudi ": "tutte le finestre", "Installa ": "VLC", "Cerca su Internet ": "ricetta pizza",
            "Cerca su YouTube ": "gatti", "Apri il sito ": "example.com"}


def test_ogni_voce_dell_elenco_e_capita():
    import azioni
    for g in azioni.GRUPPI:
        for etichetta, frase in g["voci"]:
            assert not frase.endswith(" ") or frase in COMPLETA, frase
            assert c.parse(frase + COMPLETA.get(frase, "")), frase


def test_la_frase_del_video():
    a = c.parse("Metti non disturbare per un'ora e abbassa la luce")
    assert [c.nome(x) for x in a] == ["Non disturbare", "Luminosità"]
    assert c.racconta([(a[0], True, ""), (a[1], True, "Luminosità al 40%.")]) == "Fatto: **Non disturbare** è acceso per un'ora e la luminosità è al 40%."


def test_errori_di_battitura():
    assert labels("abassa il volumme") == ["Volume −15%"]
    assert c.parse("nota comprare il volumme")[0]["testo"] == "comprare il volumme"      # il testo libero non si tocca


def test_file_detti_a_parole():
    for q, cosa, dove, muovi in (("copia il file in allegato su path “Scaricati”", "il file in allegato", "Scaricati", False),
                                 ("Sposta la fattura di Luglio nei Documenti", "la fattura di Luglio", "Documenti", True),
                                 ("copia in scaricati il file Ricetta", "il file Ricetta", "scaricati", False)):
        a = c.parse(q)[0]
        assert (a["id"], a["cosa"], a["muovi"]) == ("file", cosa, muovi) and dove in a["dove"], a
    for q in ("copia questo testo in italiano", "metti la musica in pausa", "sposta la riunione a domani", "elimina la mia amicizia"):
        assert not c.parse(q) or not c.parse(q)[0].get("id", "").startswith("file"), q


class Casa:
    """Cartelle finte: niente di vero viene letto o spostato."""
    def __enter__(self):
        import os, shutil, tempfile
        import azioni, file_pronti as f
        self.d = tempfile.mkdtemp()
        self.vecchi = (f.HOME, f._cartella_utente, f._cestina, f.STATO, f.file_copiati)
        f.HOME, f.STATO = self.d, os.path.join(self.d, ".stato/u.json")
        for x in ("Scaricati", "Documenti", "Immagini", "Lavoro", "Vecchi/Lavoro", ".cestino"):
            os.makedirs(os.path.join(self.d, x))
        f._cartella_utente = lambda n: os.path.join(self.d, {"DOWNLOAD": "Scaricati", "DOCUMENTS": "Documenti", "PICTURES": "Immagini"}.get(n, "Altro"))
        f._cestina = lambda p: shutil.move(p, os.path.join(self.d, ".cestino", str(len(os.listdir(os.path.join(self.d, ".cestino"))))))
        f.file_copiati = lambda: []
        return self

    def scrivi(self, p, t="x"):
        import os
        with open(os.path.join(self.d, p), "w") as fh:
            fh.write(t)
        return os.path.join(self.d, p)

    def leggi(self, p):
        import os
        p = os.path.join(self.d, p)
        return open(p).read() if os.path.exists(p) else None

    def di(self, frase, risposte=(), allegati=()):
        chieste, r = [], list(risposte)
        esiti = c.esegui(c.parse(frase), chieste.append, allegati)
        while chieste and r:
            d = chieste.pop()
            esiti = c.esegui([d["opzioni"][r.pop(0)]["azione"]], chieste.append, allegati)
        return esiti, chieste

    def __exit__(self, *a):
        import shutil
        import file_pronti as f
        f.HOME, f._cartella_utente, f._cestina, f.STATO, f.file_copiati = self.vecchi
        shutil.rmtree(self.d)


def test_copia_allegato_e_annulla():
    with Casa() as k:
        p = k.scrivi("Lavoro/nota.txt", "ciao")
        (e,), _ = k.di("copia il file in allegato in Scaricati", allegati=[p])
        assert e[1] and k.leggi("Scaricati/nota.txt") == "ciao" and k.leggi("Lavoro/nota.txt") == "ciao", e
        k.di("annulla")
        assert k.leggi("Scaricati/nota.txt") is None and k.leggi("Lavoro/nota.txt") == "ciao"
        (e,), _ = k.di("copia il file in allegato in Scaricati")
        assert not e[1] and "Trascinalo" in e[2]


def test_nome_vago_scelta_e_mai_sopra():
    with Casa() as k:
        k.scrivi("Documenti/Fattura luglio 2026.pdf", "nuova")
        (e,), ch = k.di("copia la fattura di lulgio in Scaricati")            # con un errore di battitura
        assert e[1] and not ch and k.leggi("Scaricati/Fattura luglio 2026.pdf") == "nuova"
        k.scrivi("Scaricati/Fattura luglio 2026.pdf", "vecchia")
        k.scrivi("Lavoro/Fattura luglio 2026.pdf", "nuova")
        esiti, ch = k.di("sposta ~/Lavoro/Fattura luglio 2026.pdf in Scaricati".replace("~", k.d))
        assert not esiti and "c'è già" in ch[0]["domanda"] and k.leggi("Scaricati/Fattura luglio 2026.pdf") == "vecchia"
        k.di("sposta %s/Lavoro/Fattura luglio 2026.pdf in Scaricati" % k.d, [0])
        assert k.leggi("Scaricati/Fattura luglio 2026.pdf") == "vecchia" and k.leggi("Scaricati/Fattura luglio 2026 (2).pdf") == "nuova"
        _, ch = k.di("copia la fattura in Immagini")
        assert ch and len(ch[0]["opzioni"]) >= 2 and ch[0]["domanda"] == "Quale file intendi?"
        _, ch = k.di("copia la fattura bolletta in Immagini")                 # combacia solo metà: non si indovina
        assert not ch


def test_somiglia_solo_in_parte_chiede():
    with Casa() as k:
        k.scrivi("Documenti/contratto casa.pdf")
        esiti, ch = k.di("copia il contratto casa affitto in Scaricati")
        assert not esiti and ch[0]["domanda"] == "Intendi questo?"


def test_due_cartelle_con_lo_stesso_nome():
    with Casa() as k:
        p = k.scrivi("Documenti/a.txt")
        esiti, ch = k.di("copia questo file nella cartella Lavoro", allegati=[p])
        assert not esiti and len(ch[0]["opzioni"]) == 2
        k.di("copia questo file nella cartella Lavoro", [1], [p])
        assert k.leggi("Lavoro/a.txt") or k.leggi("Vecchi/Lavoro/a.txt")


def test_allegato_detto_in_tanti_modi():
    import tempfile, file_pronti
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(__file__))) as d:
        p = os.path.join(d, "a.txt")
        open(p, "w").close()
        for s in ("l'allegato", "il file in allegato", "gli allegati", "questo file", "il file"):
            assert file_pronti.trova(s, [p]) == [[p]], s


def test_cio_che_non_si_annulla_chiede():
    import azioni
    vecchio, azioni.cestino = azioni.cestino, lambda: (2, 3100000)
    fatte, vera = [], azioni.fai
    azioni.fai = lambda a: fatte.append(a["id"]) or "ok"
    try:
        for q in ("svuota il cestino", "svuota gli appunti", "spegni il bluetooth", "chiudi tutte le finestre"):
            ch = []
            assert c.esegui(c.parse(q), ch.append) == [] and len(ch) == 1 and not fatte, q
            c.esegui([ch[0]["opzioni"][0]["azione"]], ch.append)
            assert fatte, q
            fatte.clear()
        assert "2 elementi, 3,1 MB" in azioni.prepara(c.parse("svuota il cestino")[0])[1]["domanda"]
        # senza finestra (Hover, isola) non si esegue: si apre Mocha AI con la frase
        aperte, bg = [], c._bg
        c._bg = lambda *x: aperte.append(x[-1])
        assert c.execute(c.parse("svuota il cestino")) == ["Te lo chiedo in Mocha AI."] and aperte == ["svuota il cestino"] and not fatte
        c._bg = bg
    finally:
        azioni.cestino, azioni.fai = vecchio, vera


def test_conti_e_date():
    import datetime
    import azioni
    for q, r in (("15% di 80", "12"), ("12 x 8", "96"), ("3,5 + 2", "5,5"), ("100 euro più 22%", "122 €"), ("1.000 - 10%", "900"), ("7 diviso 0", "Non si può dividere per zero.")):
        assert azioni.conto(c.norm(q)) == r, (q, azioni.conto(c.norm(q)))
    assert azioni.conto("la radice") is None
    assert azioni._pasqua(2026) == datetime.date(2026, 4, 5) and azioni._pasqua(2027) == datetime.date(2027, 3, 28)
    assert azioni.quando_cade("natale", datetime.date(2026, 12, 26)) == datetime.date(2027, 12, 25)
    assert azioni.quando_cade("29 febbraio", datetime.date(2026, 1, 1)) == datetime.date(2028, 2, 29)


def test_approssimazione_senza_ia():
    import azioni
    assert azioni.vicina("mi serve lo screenshot") == "Fai uno screenshot"
    assert azioni.vicina("quanta carica ha la batteria") == "Quanta batteria ho?"
    assert azioni.vicina("raccontami una barzelletta divertente") is None and azioni.vicina("luce") is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
