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


prove = []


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
    m.avvio = lambda scelta: None
    prove.append(m)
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


AVVIO = ("setup/iso/avvio/41_mochaos", "setup/iso/avvio/grub/mochaglass/theme.txt", "setup/iso/avvio/plymouth/mochaglass/mochaglass.script",
         "setup/iso/avvio/dracut/90mochaos-password/mochaos-password", "setup/iso/avvio/99-mochaos.install")


def leggi(f):
    with open(os.path.join(REPO, f), encoding="utf-8") as fh:
        return fh.read()


def test_ogni_frase_di_avvio_e_nell_elenco(sync):
    """Una frase cambiata nel menu o nelle schermate va cambiata anche in mochaos-login-sync."""
    m, tutto = prove[-1], "\n".join(leggi(f) for f in AVVIO)
    for frase in m.FRASI:
        assert len(frase) == len(m.CODICI) and '"%s"' % frase[0] in tutto, frase[0]
        assert not any('"' in f or "\\" in f or "$" in f or f.count("%d") != frase[0].count("%d") for f in frase)


def test_avvio_in_ogni_lingua_e_ritorno(sync):
    m = prove[-1]
    for f in AVVIO:
        prima = leggi(f)
        percorso = next(p for p in m.FILE_AVVIO + m.NOMI_AVVIO if p.endswith(os.path.basename(f)))
        testo = prima
        for n in (1, 2, 3, 4, 5):                       # da una all'altra senza tornare all'italiano
            testo = m.traduci(testo, percorso, n)
            assert testo != prima and testo == m.traduci(prima, percorso, n), (f, n)
        assert m.traduci(testo, percorso, 0) == prima


def test_grub_cfg_cambia_solo_le_voci_di_mocha(sync):
    m = prove[-1]
    cfg = 'menuentry "Riavvia" --class x --id mocha-riavvia { reboot }\nmenuentry "Riavvia" --class windows { chainloader }\nset a="Spegni"\n'
    assert m.traduci(cfg, "/boot/grub2/grub.cfg", 3) == cfg.replace("Riavvia", "Neu starten", 1)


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


def test_chi_aggiorna_riceve_le_scritte_del_menu(sync, tmp_path):
    m = prove[-1]
    nuovo, menu = tmp_path / "pacchetto", tmp_path / "menu"
    shutil.copytree(os.path.join(REPO, "setup/iso/avvio/grub/mochaglass"), nuovo)
    shutil.copytree(os.path.join(REPO, "setup/pacchetto/avvio-1.0"), menu)
    m.scritte_menu(str(nuovo), str(menu))
    assert foto(menu)["theme.txt"] == foto(nuovo)["theme.txt"] and foto(menu)["sfondo.png"] == foto(nuovo)["sfondo.png"]
    tedesco = m.traduci((menu / "theme.txt").read_text(), "/boot/grub2/themes/mochaglass/theme.txt", 3)
    (menu / "theme.txt").write_text(tedesco)
    m.scritte_menu(str(nuovo), str(menu))                # già a posto, in un'altra lingua: non si tocca
    assert (menu / "theme.txt").read_text() == tedesco
    m.scritte_menu(str(nuovo), str(tmp_path / "manca"))


def test_i_menu_seguono_la_lingua_senza_rifare_l_avvio(tmp_path):
    """boot-sync.sh con un generatore finto: accento invariato, lingua cambiata."""
    casa, ply, grub, efi = (tmp_path / n for n in ("casa", "temi/mochaglass", "grub", "efi"))
    fissi = casa / ".local/share/mochaglass-fixes/boot"
    for d in (fissi, casa / ".local/share/mochaglass-accent", ply, grub, efi / "icone"):
        d.mkdir(parents=True)
    (casa / ".local/share/mochaglass-accent/current").write_text("#dfaa90\n")
    (ply / ".accent").write_text("#dfaa90\n")
    (efi / ".mochaos-menu").touch()
    (grub / "theme.txt").write_text('title-text: ""\n')
    (fissi / "make-boot-theme.py").write_text("""import os, sys
q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
assert sys.argv[1:] == ["#dfaa90", "--menu"]
for f in ("grub/mochaglass/sfondo.png", "refind/sfondo.png", "refind/icone/func_reset.png", "refind/icone/finta.png"):
    os.makedirs(os.path.dirname(os.path.join(q, f)), exist_ok=True)
    open(os.path.join(q, f), "wb").write(b"no" if "finta" in f else b"\\x89PNG\\r\\n\\x1a\\nnuova")
""")
    lingua = tmp_path / "lingua.env"
    amb = dict(os.environ, MG_TEST="1", MG_CASA=str(casa), PLY_DIR=str(ply), GRUB_DIR=str(grub), MOUSE_DIR=str(efi),
               LINGUA_ENV=str(lingua), SEGNO=str(tmp_path / "stato/lingua"))

    def lancia():
        return subprocess.run(["bash", os.path.join(REPO, "avvio-sorgenti/boot-sync.sh")], env=amb, capture_output=True, text=True).stdout
    lingua.write_text("LANG=de_DE.UTF-8\nLANGUAGE=de\n")
    assert "nella lingua scelta (de)" in lancia()
    assert sorted(os.listdir(efi / "icone")) == ["func_reset.png"] and (efi / "sfondo.png").exists() and (grub / "sfondo.png").exists()
    tema = (grub / "theme.txt").read_text()
    assert tema.count("+ label") == 2 and '"Scegli cosa avviare"' in tema
    assert "niente da rifare" in lancia()
    lingua.write_text("LANG=fr_FR.UTF-8\nLANGUAGE=fr\n")
    assert "nella lingua scelta (fr)" in lancia()
    assert (grub / "theme.txt").read_text() == tema and os.listdir(ply) == [".accent"]
