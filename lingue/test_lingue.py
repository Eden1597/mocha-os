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


# qui il nome italiano è un nome interno, e la traduzione passa da un altro file
ALTROVE = ("avvio-sorgenti/make-boot-theme.py", "accent/accento_serie.py", "accent/colorazioni.py", "accent/sfondi_gpu.py", "accent/sfondi_mocha.py", "accent/temi_miei.py", "ai/file_pronti.py",
           "setup/", "docs/", "archivio/", "hover-extra/", "kwin/scripts/", "osd/", "studio/schema_def.py", "studio/studio.py", "studio/qml/Main.qml",
           "tools/keys.py", "tools/core.py", "widgets/code/hub.py", "plasma/plasmoids/", "lingue/", "lockscreen/shell/")


# i nomi delle categorie nelle tabelle dei Driver: li traduce chi le legge, con trad(...)
CATEGORIE_DRIVER = {"Altro", "Archiviazione", "Controller", "Rete", "Scanner", "Scheda video", "Sensori", "Stampante", "Tastiere e mouse"}


def frasi_nude():
    """(file, riga, testo): i testi del catalogo scritti nel codice senza passare dalla traduzione."""
    note = json.load(open(os.path.join(QUI, "en.json"), encoding="utf-8"))
    note = {k for k, v in note.items() if v != k and re.search(r"^[A-ZÀÈ]|\s|[àèéìòù]", k.strip()) and len(k.strip()) > 2}
    for radice, cartelle, nomi in os.walk(REPO):
        cartelle[:] = [c for c in cartelle if not c.startswith(".") and c not in ("__pycache__", "tests", "prove")]
        for n in nomi:
            p = os.path.join(radice, n)
            rel = os.path.relpath(p, REPO)
            if rel.startswith(ALTROVE) or n.startswith("test_") or n == "Lingua.js" or not n.endswith((".py", ".qml")):
                continue
            testo = open(p, encoding="utf-8").read()
            if n.endswith(".qml"):
                testo = re.sub(r"(?<![:\"'])//[^\n]*", "", testo)
                testo = re.sub(r'\bt\(\s*"(?:[^"\\]|\\.)*"', "t(", testo)
                for i, riga in enumerate(testo.split("\n"), 1):
                    for m in re.finditer(r'(\w+\s*===?\s*|startsWith\()?"((?:[^"\\]|\\.)*)"(\s*[:\]])?', riga):      # confronti e chiavi: nomi interni
                        if m[2] in note and not m[1] and not m[3]:
                            yield rel, i, m[2]
                continue
            albero, salta = ast.parse(testo), set()
            for x in ast.walk(albero):
                if isinstance(x, ast.Call) and getattr(x.func, "id", getattr(x.func, "attr", "")) in ("trad", "plurale", "in_tutte", "di_serie", "run", "cartella", "cartella_mocha", "join", "f", "compile", "match", "search", "fullmatch", "sub", "emit_signal", "signal_subscribe", "chiama", "split", "_u"):
                    salta |= {id(a) for a in ast.walk(x) if isinstance(a, ast.Constant)}
                if isinstance(x, (ast.Compare, ast.Subscript)):
                    salta |= {id(a) for a in ast.walk(x) if isinstance(a, ast.Constant)}
                if isinstance(x, ast.Dict):
                    salta |= {id(k) for k in x.keys if k}
            for x in ast.walk(albero):
                if isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value in note and id(x) not in salta \
                        and not (rel == "tools/tools/driver.py" and x.value in CATEGORIE_DRIVER):
                    yield rel, x.lineno, x.value


def test_nessuna_frase_del_catalogo_senza_traduzione():
    assert not list(frasi_nude())


def test_le_pagine_del_telefono_sono_tutte_tradotte():
    """Ogni testo visibile di ponte.js, webcam.js e delle due pagine sta in telefono.json, in tutte le lingue."""
    testi = json.load(open(os.path.join(QUI, "telefono.json"), encoding="utf-8"))
    assert not [k for k, v in testi.items() if set(v) != set(LINGUE) or not all(v.values())]
    mancano = []
    for n in ("ponte.js", "webcam.js"):
        testo = re.sub(r"(?<![:\"'])//[^\n]*", "", open(os.path.join(REPO, "tools/telefono", n), encoding="utf-8").read())
        for f in re.findall(r'"([^"\n]*)"', testo):
            if re.match(r"[A-ZÀÈ][^A-Z]*[ a-zàèéìòù…]{3}", f) and f not in testi and f not in INTERNI:
                mancano.append((n, f))
    assert not mancano


INTERNI = {"Backspace", "Down", "Left", "Right", "Enter", "Escape", "Esc", "Mocha TV", "NotAllowedError"}


def test_i_comandi_della_dettatura_ci_sono_in_ogni_lingua():
    casi = {"it_IT": "prima, a capo, dopo", "en_US": "prima, new line, dopo", "es_ES": "prima, nueva línea, dopo",
            "de_DE": "prima, neue Zeile, dopo", "fr_FR": "prima, à la ligne, dopo", "pt_BR": "prima, nova linha, dopo"}
    for l, frase in casi.items():
        e = subprocess.run([sys.executable, "-c", "import sys; sys.path[:0] = sys.argv[1:3]; from tools import detta; print(repr(detta.sistema(sys.argv[3])))",
                            os.path.join(REPO, "tools"), os.path.join(REPO, "lingue"), frase],
                           env=dict(os.environ, LANGUAGE=l, LANG=l + ".UTF-8"), capture_output=True, text=True)
        assert e.stdout.strip() == "'prima\\nDopo'", (l, e.stdout, e.stderr)


def test_i_testi_di_serie_salvati_seguono_la_lingua():
    import lingua
    adesso = lingua.trad("Lavoro")
    for salvato in ("Lavoro", "Work", "Trabajo"):
        assert lingua.di_serie(salvato, ("Studio", "Lavoro")) == adesso
    assert lingua.di_serie("Il mio lavoro", ("Lavoro",)) == "Il mio lavoro" and lingua.di_serie("", ("Lavoro",)) == ""


def test_numeri_e_misure_seguono_la_lingua():
    casi = {"it_IT": "1,5 MB|1.234,5|1.234,5", "en_US": "1.5 MB|1,234.5|1,234.5", "de_DE": "1,5 MB|1.234,5|1.234,5",
            "es_MX": "1.5 MB|1,234.5|1,234.5", "fr_FR": "1,5 Mo|1\u202f234,5|1\u202f234,5", "pt_BR": "1,5 MB|1.234,5|1.234,5"}
    codice = "import sys; sys.path[:0] = sys.argv[1:3]; import lingua; from tools import misure; print(lingua.misura('1.5 MB'), lingua.migliaia('1,234.5'), misure.scrivi(1234.5, 1), sep='|')"
    for l, atteso in casi.items():
        e = subprocess.run([sys.executable, "-c", codice, os.path.join(REPO, "tools"), os.path.join(REPO, "lingue")],
                           env=dict(os.environ, LANGUAGE=l, LANG=l + ".UTF-8"), capture_output=True, text=True, encoding="utf-8")
        assert e.stdout.strip() == atteso, (l, e.stdout, e.stderr)


def test_nessun_numero_scritto_solo_all_italiana():
    """Decimali e unità passano da misura(): niente virgole messe a mano, né date nella lingua dei formati invece che in quella dei testi."""
    vietati = ('replace(".", ",")', "Qt.locale()")
    fuori = []
    for f in subprocess.run(["git", "ls-files", "*.py", "*.qml"], cwd=REPO, capture_output=True, text=True).stdout.splitlines():
        if "test_" in f or f.startswith(("lingue/", "archivio/", "plasma/plasmoids/io.github")) or not os.path.isfile(os.path.join(REPO, f)):
            continue
        testo = open(os.path.join(REPO, f), encoding="utf-8").read()
        fuori += [(f, v) for v in vietati if v in testo]
    assert not fuori


def test_conti_e_conversioni_nella_lingua():
    codice = ("import sys; sys.path[:0] = sys.argv[1:3]; from tools import misure as m; c = m.converti('10 km', chiesto=True, rete=False); "
              "print(m.calcola(m.cifre(sys.argv[3])), c['a'], c['nota'], sep='|')")
    for l, conto, atteso in (("it_IT", "1.234,5*2", "2469.0|6,21 miglia|Lunghezza"), ("it_IT", "1.000*2", "2000|6,21 miglia|Lunghezza"),
                             ("en_US", "1,000*2", "2000|6.21 miles|Length"), ("en_US", "1.125*2", "2.25|6.21 miles|Length"),
                             ("en_US", "1,234.5*2", "2469.0|6.21 miles|Length"), ("de_DE", "0,5*2", "1.0|6,21 Meilen|Länge")):
        e = subprocess.run([sys.executable, "-c", codice, os.path.join(REPO, "tools"), os.path.join(REPO, "lingue"), conto],
                           env=dict(os.environ, LANGUAGE=l, LANG=l + ".UTF-8"), capture_output=True, text=True, encoding="utf-8")
        assert e.stdout.strip() == atteso, (l, e.stdout, e.stderr)


def test_mille_e_cinquecento_metri():
    codice = "import sys; sys.path[:0] = sys.argv[1:3]; from tools import misure as m; print(m.converti(sys.argv[3], chiesto=True, rete=False)['a'])"
    for l, frase, atteso in (("it_IT", "1.500 m", "0,93 miglia"), ("en_US", "1.500 m", "0 miles"), ("it_IT", "1.500 miles", "2,41 km")):
        e = subprocess.run([sys.executable, "-c", codice, os.path.join(REPO, "tools"), os.path.join(REPO, "lingue"), frase],
                           env=dict(os.environ, LANGUAGE=l, LANG=l + ".UTF-8"), capture_output=True, text=True, encoding="utf-8")
        assert e.stdout.strip() == atteso, (l, frase, e.stdout, e.stderr)


def test_le_copie_nei_widget_sono_uguali():
    import filecmp
    import glob
    diverse = [d for f in glob.glob(REPO + "/widgets/code/*.py")
               for d in glob.glob(REPO + "/plasma/plasmoids/org.cristiano.*/contents/code/" + os.path.basename(f)) if not filecmp.cmp(f, d, False)]
    assert not diverse
