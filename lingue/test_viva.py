"""La lingua che cambia con le finestre aperte: lingua.annota() e aggiorna(), Lingua.js, viva.py."""
import importlib
import os
import subprocess
import sys
import textwrap

import pytest

QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(QUI)


def lancia(tmp_path, codice, **env):
    """Esegue del Python in un processo a parte, entrato in italiano, con la sua cartella di sessione."""
    e = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG", "MOCHA_"))}
    e.update(LANG="it_IT.UTF-8", XDG_RUNTIME_DIR=str(tmp_path), QT_QPA_PLATFORM="offscreen", PYTHONPATH=QUI + os.pathsep + str(tmp_path), **env)
    r = subprocess.run([sys.executable, "-c", textwrap.dedent(codice)], capture_output=True, text=True, env=e, timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.split("\n")[:-1]


def test_chi_si_apre_dopo_il_cambio_parla_la_lingua_nuova(tmp_path):
    giro = """
        import os, subprocess, sys, lingua
        figlio = lambda **k: subprocess.run([sys.executable, "-c", "import lingua; print(lingua.LINGUA, lingua.trad('Impostazioni'), lingua.PAESE)"],
                                            env=dict(os.environ, **k), capture_output=True, text=True).stdout.strip()
        scrivania = dict(os.environ)                       # Plasma resta con la lingua dell'accesso
        for ident, codice in (("de", "de_DE.UTF-8"), ("fr", "fr_FR.UTF-8"), ("it", "it_IT.UTF-8"), ("pt_BR", "pt_BR.UTF-8")):
            lingua.annota(ident, codice)
            dopo = figlio()
            cambiata = lingua.aggiorna()
            print(dopo, "|", cambiata, lingua.LINGUA, "|", figlio(), "|", figlio(LANG="en_US.UTF-8", LANGUAGE="", MOCHA_LINGUA_ACCESSO=""))
    """
    righe = lancia(tmp_path, giro)
    assert righe == ["de Einstellungen DE | True de | de Einstellungen DE | en Settings US",
                     "fr Paramètres FR | True fr | fr Paramètres FR | en Settings US",
                     "it Impostazioni IT | True it | it Impostazioni IT | en Settings US",
                     "pt_BR Configurações BR | True pt_BR | pt_BR Configurações BR | en Settings US"]       # un accesso nuovo, in un'altra lingua, non guarda il segno vecchio


def test_le_costanti_dei_moduli_cambiano_anche_se_importate(tmp_path):
    """Anche passando da un altro modulo, da un decoratore o da una risposta tenuta a mente; il resto del modulo non si tocca."""
    base = tmp_path / "prova"
    base.mkdir()
    for n in ("lingua.py", "en.json", "de.json"):
        (tmp_path / "lingue").mkdir(exist_ok=True)
        (tmp_path / "lingue" / n).write_text(open(os.path.join(QUI, n), encoding="utf-8").read(), encoding="utf-8")
    (base / "__init__.py").write_text("from .uno import registra, VOCI, ELENCO\n")
    (base / "uno.py").write_text(textwrap.dedent("""
        import functools
        from lingua import LINGUA, trad
        VOCI, conto = {}, []
        ELENCO = [trad("Impostazioni")]
        CHIAVI = {t: 1 for t in ELENCO}
        conto.append("una volta sola")
        PIGRA = lambda: trad("Impostazioni")
        def registra(nome):
            def f(g): VOCI[g.__name__] = nome; return g
            return f
        @functools.lru_cache
        def nome(): return trad("Impostazioni")
    """))
    (base / "due.py").write_text("from lingua import trad\nfrom . import registra, ELENCO\nTUTTI = ELENCO + ['x']\n@registra(trad('Impostazioni'))\ndef pag(): pass\n")
    assert lancia(tmp_path, """
        import sys; sys.path.insert(0, %r); sys.path.insert(0, %r)
        import lingua, prova.due as due, prova.uno as uno
        uno.nome(); voci = uno.VOCI
        lingua.annota("de", "de_DE.UTF-8"); print(lingua.aggiorna(), lingua.aggiorna())
        print(uno.LINGUA, uno.ELENCO, list(uno.CHIAVI), uno.conto, uno.PIGRA(), uno.nome(), due.TUTTI, voci is uno.VOCI, voci)
    """ % (str(tmp_path), str(tmp_path / "lingue"))) == [
        "True False",
        "de ['Einstellungen'] ['Einstellungen'] ['una volta sola'] Einstellungen Einstellungen ['Einstellungen', 'x'] True {'pag': 'Einstellungen'}"]


def test_i_testi_aperti_si_riscrivono_da_soli(tmp_path):
    pytest.importorskip("PySide6.QtQml")
    (tmp_path / "A.qml").write_text("""
import QtQuick
import "%s/tools/qml/Lingua.js" as Lingua
Item { property string a: Lingua.t("Impostazioni"); property string n: Lingua.misura("1.5 MB"); property string g: Qt.locale(Lingua.regione()).dayName(1)
    function segui(d) { Lingua.segui(d) } }
""" % REPO)
    giro = """
        import os, lingua
        from PySide6.QtCore import QCoreApplication, Q_ARG, QMetaObject, QTimer
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtQml import QQmlApplicationEngine
        from viva import Viva
        app, e = QGuiApplication([]), QQmlApplicationEngine()
        e.load(%r)
        o = e.rootObjects()[0]
        di = lambda: print(o.property("a"), o.property("n"), o.property("g"))
        di()
        %s
    """
    attesi = ["Impostazioni 1,5 MB lunedì", "Einstellungen 1,5 MB Montag", "Paramètres 1,5 Mo lundi", "Settings 1.5 MB Monday", "Impostazioni 1,5 MB lunedì"]
    # un programma: se ne accorge dal file, senza che nessuno glielo dica
    assert lancia(tmp_path, giro % (str(tmp_path / "A.qml"), """
        giri = [("de", "de_DE"), ("fr", "fr_FR"), ("en", "en_US"), ("it", "it_IT")]
        def prossimo():
            di()
            lingua.annota(*(lambda l, c: (l, c + ".UTF-8"))(*giri.pop(0))) if giri else app.quit()
        v = Viva(e, lambda: QTimer.singleShot(0, prossimo))
        lingua.annota("de", "de_DE.UTF-8"); giri.pop(0)
        QTimer.singleShot(20000, app.quit)
        app.exec()""")) == attesi
    # la scrivania: lo legge Lingua.segui()
    (tmp_path / "mocha-lingua/scelta").unlink()
    assert lancia(tmp_path, giro % (str(tmp_path / "A.qml"), """
        from PySide6.QtQml import QQmlExpression
        for l, c in (("de", "de_DE"), ("fr", "fr_FR"), ("en", "en_US"), ("it", "it_IT")):
            lingua.annota(l, c + ".UTF-8")
            QQmlExpression(e.rootContext(), o, "segui('file://%s')" % os.environ["XDG_RUNTIME_DIR"]).evaluate(); di()
        """), QML_XHR_ALLOW_FILE_READ="1") == attesi


def test_regione_e_lingua_sono_funzioni():
    """Come proprietà restavano ferme alla lingua di prima."""
    r = subprocess.run(["git", "-C", REPO, "grep", "-nE", r"Lingua\.(regione|lingua)([^(a-z]|$)", "--", "*.qml", "*.js"], capture_output=True, text=True)
    assert not r.stdout


def test_niente_trad_dove_il_cambio_non_arriva():
    """aggiorna() rifà le costanti dei moduli: un trad() fra i valori di una classe resterebbe com'era. Studio e Store si riaprono."""
    import ast
    sys.path.insert(0, QUI)
    lingua = importlib.import_module("lingua")
    fuori = []
    for d, _, nomi in os.walk(os.path.join(REPO, "tools")):
        for n in nomi:
            if n.endswith(".py") and not n.startswith("test_"):
                p = os.path.join(d, n)
                for c in ast.parse(open(p, encoding="utf-8").read()).body:
                    if isinstance(c, ast.ClassDef):
                        for s in c.body:
                            parti = s.decorator_list + s.args.defaults + [x for x in s.args.kw_defaults if x] if isinstance(s, ast.FunctionDef) else [s]
                            if any({"trad", "LINGUA", "plurale"} & lingua._nomi(x) for x in parti):
                                fuori.append("%s:%d" % (n, s.lineno))
    assert not fuori
