"""La schermata di accesso segue la lingua scelta: mochaos-login-sync e setup/accesso-lingua.sh, su cartelle finte."""
import getpass
import importlib.machinery
import importlib.util
import os
import pwd
import shutil
import subprocess
from types import SimpleNamespace

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
QML = "usr/share/mochaos/greeter-qml"
COMP = QML + "/org/kde/breeze/components"


@pytest.fixture
def sync(tmp_path, monkeypatch):
    casa = tmp_path / "casa"
    (casa / ".config").mkdir(parents=True)
    vero = pwd.getpwnam
    monkeypatch.setattr(pwd, "getpwnam", lambda n: SimpleNamespace(pw_dir=str(casa), pw_uid=1, pw_gid=1) if n in ("prova", "plasmalogin") else vero(n))
    monkeypatch.setattr("sys.argv", ["x", "prova"])
    c = importlib.machinery.SourceFileLoader("sync_accesso", os.path.join(REPO, "login/mochaos-login-sync"))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sync_accesso", c))
    c.exec_module(m)
    m.AMBIENTE = str(tmp_path / "lingua.env")
    m.installata = lambda n: not n.startswith("pl")

    def prova(testo):
        rc = casa / ".config/plasma-localerc"
        if testo is None:
            rc.unlink(missing_ok=True)
        else:
            rc.write_text(testo)
        m.lingua()
        return [r for r in open(m.AMBIENTE).read().splitlines() if not r.startswith("#")]
    return prova


def test_ogni_lingua_di_mocha_os(sync):
    for lang, l in (("en_US", "en"), ("es_ES", "es"), ("de_DE", "de"), ("fr_FR", "fr"), ("pt_BR", "pt_BR"), ("it_IT", "it")):
        assert sync("[Formats]\nLANG=%s.UTF-8\n\n[Translations]\nLANGUAGE=%s\n" % (lang, l)) == ["LANG=%s.UTF-8" % lang, "LANGUAGE=" + l]


def test_senza_scelta_vale_il_sistema(sync):
    assert sync("[Formats]\nLANG=de_DE.UTF-8\n") == ["LANG=de_DE.UTF-8", "LANGUAGE=de_DE"]
    assert sync(None) == []


def test_formati_ed_elenco_di_kde(sync):
    assert sync("[Formats]\nLANG=en_US.UTF-8\nLC_TIME=it_IT.UTF-8\n[Translations]\nLANGUAGE=en_US:it\n") == \
        ["LANG=en_US.UTF-8", "LC_TIME=it_IT.UTF-8", "LANGUAGE=en_US:it"]


def test_valori_strani_o_lingua_non_installata(sync):
    assert sync("[Formats]\nLANG=de_DE.UTF-8 LD_PRELOAD=/x\n[Translations]\nLANGUAGE=de;rm\nLD_PRELOAD=/x\n") == []
    assert sync("[Formats]\nLANG=pl_PL.UTF-8\n[Translations]\nLANGUAGE=pl\n") == ["LANGUAGE=pl"]


def foto(radice):
    return {os.path.relpath(os.path.join(d, f), radice): open(os.path.join(d, f), "rb").read() for d, _, fs in os.walk(radice) for f in fs}


@pytest.mark.parametrize("pacchetto", (False, True))
def test_installa_e_torna_indietro(tmp_path, pacchetto):
    r = tmp_path / "radice"
    shutil.copytree(os.path.join(REPO, "login/greeter"), r / QML)
    (r / QML / "lingua.env").unlink()
    (r / COMP / "Lingua.js").unlink()
    (r / COMP / "Blocco.qml").write_text("vecchio")
    (r / COMP / "MochaStyleData.js").write_text("stile dell'utente")
    if pacchetto:
        programma, unita = "usr/libexec/mochaos-login-sync", "usr/lib/systemd/system/mochaos-login-sync@.path"
        nome = "mochaos-login-sync@%s.path" % getpass.getuser()
    else:
        programma, unita = "usr/local/libexec/mochaos-login-sync", "etc/systemd/system/mochaos-login-sync.path"
        nome = "mochaos-login-sync.path"
    for f in (programma, unita):
        (r / f).parent.mkdir(parents=True)
        (r / f).write_text("vecchio")
    prima = foto(r)
    nomi = dict(os.environ, MOCHA_PROVA=str(r), MOCHA_LOGIN="login", SUDO_USER=getpass.getuser() if getpass.getuser() != "root" else "nobody")
    if pacchetto:
        nome = nome.replace(getpass.getuser(), nomi["SUDO_USER"])

    def lancia(*a):
        return subprocess.run(["bash", os.path.join(REPO, "setup/accesso-lingua.sh"), *a], env=nomi, capture_output=True, text=True)
    for _ in range(2):                                   # la seconda volta non rovina la copia di prima
        e = lancia()
        assert e.returncode == 0, e.stdout + e.stderr
    assert "Fatto: 0 file" in e.stdout
    dopo = foto(r)
    assert b"Lingua.t(" in dopo[COMP + "/Blocco.qml"] and COMP + "/Lingua.js" in dopo
    assert dopo[COMP + "/MochaStyleData.js"] == b"stile dell'utente"
    assert b"def lingua" in dopo[programma]
    assert b"lingua.env" in dopo["etc/systemd/user/plasma-login.service.d/mocha-lingua.conf"]
    assert b"plasma-localerc" in dopo["etc/systemd/system/%s.d/lingua.conf" % nome]
    e = lancia("--indietro")
    assert e.returncode == 0, e.stdout + e.stderr
    assert foto(r) == prima
    assert lancia("--indietro").returncode == 1
