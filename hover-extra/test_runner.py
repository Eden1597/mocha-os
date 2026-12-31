import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as r  # noqa: E402


def test_timer_minutes_with_label():
    assert r.parse_timer("timer 10 min tè") == (600, "tè")


def test_timer_di_e_nelle_altre_lingue():
    assert r.parse_timer("timer di 5 minuti") == (300, "") and r.parse_timer("timer da mezz'ora") == (1800, "")
    for l, frasi in {"en": ("timer 5 min", "timer 10 min tea", "timer 1h"), "de": ("timer 5 Minuten",), "es": ("timer 5 minutos",),
                     "fr": ("timer 5 minutes",), "pt_BR": ("timer 5 minutos",)}.items():
        for f in frasi:
            assert r.parse_timer(r.frasi.hover(f, l)), (l, f, r.frasi.hover(f, l))


def test_timer_bare_number_is_minutes():
    assert r.parse_timer("timer 5") == (300, "")


def test_timer_hours_and_minutes():
    assert r.parse_timer("promemoria 1h30 chiama Luca") == (5400, "chiama Luca")


def test_timer_seconds():
    assert r.parse_timer("timer 90s") == (90, "")


def test_timer_words_with_e():
    assert r.parse_timer("tra 1 ora e 20 minuti pasta") == (4800, "pasta")


def test_timer_rejects_nonsense_and_too_long():
    assert r.parse_timer("timer abc") is None
    assert r.parse_timer("timer 30 ore") is None
    assert r.parse_timer("spegni") is None


def test_human():
    assert r.human(5400) == "1 ora e 30 minuti"
    assert r.human(61) == "1 minuto e 1 secondo"


def test_emoji_search_ranks_exact_first():
    idx = [("😀", "faccina", ["faccina", "sorriso"]), ("🐱", "gatto", ["gatto", "micio"]),
           ("😸", "gatto che ride", ["gatto che ride", "sorriso"])]
    assert r.search_emoji("gatto", idx)[0][0] == "🐱"
    assert [c for c, _ in r.search_emoji("sorr", idx)] == ["😀", "😸"]


def test_emoji_real_data_has_italian():
    res = r.search_emoji("cuore")
    assert res and any("cuore" in d for _, d in res)


def test_clipboard_only_with_keyword():
    hist = ["password segreta", "ciao mondo"]
    assert r.matches("ciao", history=hist, timers=[]) == []
    got = r.matches("appunti ciao", history=hist, timers=[])
    assert [m["id"] for m in got] == ["clip:1"]


def test_clipboard_ids_point_to_history_index():
    hist = ["a", "b", "c"]
    assert [m["id"] for m in r.matches("appunti", history=hist, timers=[])] == ["clip:0", "clip:1", "clip:2"]


def test_emoji_query_forms():
    assert r.matches(":gatto", history=[], timers=[])[0]["id"].startswith("emoji:")
    assert r.matches("emoji gatto", history=[], timers=[])[0]["id"].startswith("emoji:")


def test_timer_match_and_active_list():
    m = r.matches("timer 10 min tè", history=[], timers=[])
    assert m[0]["id"] == "timer:600:tè"
    lst = r.matches("timer", history=[], timers=[("mochaglass-timer-1", "tè (10 minuti)", 125)])
    assert lst[0]["id"] == "cancel:mochaglass-timer-1" and "2 minuti e 5 secondi" in lst[0]["subtext"]


def test_emoji_named_exactly_comes_first():
    idx = [("😍", "faccina con occhi a cuore", ["faccina con occhi a cuore", "cuore"]),
           ("❤️", "cuore rosso", ["cuore rosso", "cuore"])]
    assert r.search_emoji("cuore", idx)[0][0] == "❤️"


def test_emoji_popular_wins_and_no_skin_tone_variants():
    res = [c for c, _ in r.search_emoji("pollice")]
    assert res[0] == "👍"
    assert not any(ch in "".join(res) for ch in r.SKIN_TONES)
    assert r.search_emoji("cuore")[0][0] == "❤️"


def test_screen_capture_entries():
    assert r.matches("testo", history=[], timers=[])[0]["id"] == "shot:text"
    assert r.matches("Registra", history=[], timers=[])[0]["id"] == "shot:record"
    assert r.matches("testo lungo qualsiasi", history=[], timers=[], search=lambda *_: []) == []


def test_tool_note_and_shutdown_phrases():
    assert r.tool_matches("nota latte", "nota latte")[0]["id"] == "mt:nota\tlatte"
    assert r.tool_matches("spegni tra 30 min", "spegni tra 30 min")[0]["id"].startswith("mt:spegni\t")
    assert r.tool_matches("annulla spegnimento", "annulla spegnimento")[0]["id"] == "mt:spegni\tannulla"
    assert r.tool_matches("spegni", "spegni") == []      # senza orario: lascia lo spegnimento di Plasma


def test_tool_words_need_three_letters():
    assert r.tool_matches("co", "co") == []
    assert r.tool_matches("giochi", "giochi")[0]["id"] == "mt:giochi"


def test_ask_mocha_ai():
    m = r.matches("? perché il pc è lento", history=[], timers=[])
    assert m[0]["id"] == "mt:chiedi\tperché il pc è lento"
    assert r.matches("chiedi metti non disturbare", history=[], timers=[])[0]["id"].startswith("mt:chiedi\t")
    assert r.matches("?", history=[], timers=[]) == [] or not r.matches("?", history=[], timers=[])[0]["id"].startswith("mt:chiedi")


def test_content_search_prefix():
    got = r.content_matches("fattura", search=lambda t: ["/home/x/Documenti/fattura luce.pdf"])
    assert got[0]["id"] == "file:/home/x/Documenti/fattura luce.pdf" and "fattura" in got[0]["subtext"]
    assert r.content_matches("zzz", search=lambda t: [])[0]["id"] == "noop:"


def test_phrase_around_the_word():
    t = "Premessa. Il contratto si rinnova ogni anno. " + "Seguono altre clausole. " * 5
    assert r.frase(t, "rinnova") == "Il contratto si rinnova ogni anno."
    assert r.frase("La società è già chiusa", "societa") == "La società è già chiusa"      # accenti
    assert r.frase(t, "bicicletta") == ""


def test_files_show_the_phrase_and_open_by_path(tmp_path):
    a, b = tmp_path / "Casa.txt", tmp_path / "Vuoto.txt"
    a.write_text("Il contratto si rinnova ogni anno.")
    b.write_text("niente")
    res = r.file_matches("rinnova", search=lambda *_: [str(a), str(b)])
    assert [m["id"] for m in res] == [str(a)]                 # quello senza la parola non compare
    assert "contratto si rinnova" in res[0]["subtext"]
    assert r.file_matches("ri", search=lambda *_: [str(a)]) == []


def test_exact_tools_do_not_search_files():
    def mai(*_):
        raise AssertionError("ricerca di file non richiesta")
    assert r.matches("timer 5", history=[], timers=[], search=mai)


def test_file_di_windows_passano_da_programmi_windows():
    import tempfile
    d = tempfile.mkdtemp()
    visti, vero, win = [], r.subprocess.Popen, r.WIN
    r.subprocess.Popen = lambda cmd, **_: visti.append(cmd)
    r.WIN = os.path.join(d, "win.py")
    try:
        for n in ("win.py", "Gioco d'oro.EXE", "a.msi", "foto.png", "script.sh"):
            open(os.path.join(d, n), "w").close()
        os.mkdir(os.path.join(d, "cartella.exe"))
        for n in ("Gioco d'oro.EXE", "a.msi", "foto.png", "script.sh", "cartella.exe"):
            r.run(os.path.join(d, n))
            r.run("file:" + os.path.join(d, n))
        attesi = [[sys.executable, r.WIN, "run"]] * 4 + [["xdg-open"]] * 6
        assert [c[:-1] for c in visti] == attesi, visti
        os.remove(r.WIN)                                # senza il motore resta la via normale
        r.run(os.path.join(d, "a.msi"))
        assert visti[-1][0] == "xdg-open"
    finally:
        r.subprocess.Popen, r.WIN = vero, win
        __import__("shutil").rmtree(d)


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
