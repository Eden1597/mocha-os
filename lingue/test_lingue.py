"""Le traduzioni: cataloghi completi, file generati aggiornati, nomi interni mai tradotti."""
import ast
import json
import os
import re
import subprocess
import sys

QUI = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(QUI)
LINGUE = ("en", "es", "de", "fr", "pt_BR")
MAI = {"emit_signal", "signal_subscribe"}                # nomi D-Bus


def sorgenti():
    for radice, cartelle, nomi in os.walk(REPO):
        cartelle[:] = [c for c in cartelle if not c.startswith(".") and c != "__pycache__"]
        for n in nomi:
            if n.endswith(".py") and not n.startswith("test_"):
                yield os.path.join(radice, n)


def test_stesse_frasi_in_ogni_lingua():
    c = {x: json.load(open(os.path.join(QUI, x + ".json"), encoding="utf-8")) for x in LINGUE}
    for x in LINGUE[1:]:
        assert set(c[x]) == set(c["en"]), x
    assert not [k for x in LINGUE for k, v in c[x].items() if not v.strip() and k.strip() not in ("all'", "alle")]


def test_file_generati_aggiornati():
    r = subprocess.run([sys.executable, os.path.join(QUI, "aggiorna.py"), "--controlla"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]


def test_i_nomi_interni_non_si_traducono():
    """core.run("Salute") apre qml/Salute.qml: tradotto, la finestra non si aprirebbe più."""
    male = []
    for p in sorgenti():
        testo = open(p, encoding="utf-8").read()
        if "trad(" not in testo:
            continue
        for n in ast.walk(ast.parse(testo)):
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.args):
                continue
            prova = n.args[:1] if n.func.attr == "run" and getattr(n.func.value, "id", "") == "core" else n.args if n.func.attr in MAI else []
            if any(isinstance(a, ast.Call) and getattr(a.func, "id", "") == "trad" for a in prova):
                male.append("%s:%d" % (os.path.relpath(p, REPO), n.lineno))
        male += ["%s: %s" % (os.path.relpath(p, REPO), m) for m in re.findall(r'trad\("\w+"\)[^\n]*\+ "\.qml"', testo)]
    assert not male


def test_le_scritte_del_blocco_arrivano_al_suo_file():
    """lockui.py le mette nel QML di KDE: devono stare nel Lingua.js che quel QML importa."""
    testo = open(os.path.join(REPO, "lockscreen/Lingua.js"), encoding="utf-8").read()
    for f in ("Password sbagliata", "Accesso non riuscito. Riprova."):
        assert testo.count(f) == len(LINGUE), f


def test_frasi_degli_script():
    """t "…" negli script di shell: ogni frase è nei cataloghi."""
    noti = json.load(open(os.path.join(QUI, "en.json"), encoding="utf-8"))
    mancano = []
    for f in subprocess.run(["git", "-C", REPO, "grep", "-lE", r"^ *t\(\) *\{.*lingua\.py"], capture_output=True, text=True).stdout.split():
        testo = open(os.path.join(REPO, f), encoding="utf-8").read()
        mancano += [(f, x) for x in re.findall(r'\$\(t "([^"$]+)"', testo) if not x.startswith("--") and x not in noti]
    assert not mancano


def test_nomi_delle_app_nella_lingua():
    """Nome e descrizione di app ed effetti: mai fissi all'italiano."""
    fissi = [p for p in sorgenti() if not p.startswith(QUI) and "/iso/" not in p and re.search(r'\w\[it\]"', open(p, encoding="utf-8").read())]
    assert not fissi
    prova = ("import lingua; d = {'Name': 'Files', 'Name[it]': 'File', 'Name[de]': 'Dateien', 'Name[pt]': 'Fich', 'Name[pt_BR]': 'Arquivos'};"
             "print(lingua.voce(d, 'Name'), lingua.voce({'Name': 'X'}, 'Name', solo=True) or '-')")
    for lang, atteso in (("it_IT", "File -"), ("en_US", "Files X"), ("de_AT", "Dateien -"), ("pt_BR", "Arquivos -"), ("es_ES", "Files -")):
        r = subprocess.run([sys.executable, "-c", prova], cwd=QUI, capture_output=True, text=True, env={"PATH": os.environ["PATH"], "LANG": lang + ".UTF-8"})
        assert r.stdout.strip() == atteso, (lang, r.stdout, r.stderr)
