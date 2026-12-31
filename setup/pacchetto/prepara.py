#!/usr/bin/python3
"""Mocha OS: dispone i file del pacchetto RPM in una radice (la usa %install del .spec).

  prepara.py REPOSITORY RADICE VERSIONE [LIBDIR]

Si può lanciare anche senza rpmbuild, per provare: prepara.py ~/Progetti/mocha-os /tmp/radice 0.4
"""
import json
import os
import shutil
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
FUORI = {"__pycache__", "tests", "iso", "pacchetto", ".git", "build", "prove"}       # cartelle che non vanno all'utente
# messaggi-iphone.sh installa BlueFerry, scelto solo per il PC di chi sviluppa: senza, «Telefono» propone schermo e controllo
FUORI_FILE = ("test_", "PRIVACY-CHECK", "messaggi-iphone.sh")
FUORI_ESTENSIONI = (".pyc", ".orig", ".bak", ".log")


def copia_albero(src, dst):
    n = 0
    for d, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if x not in FUORI)
        for f in sorted(files):
            if f.startswith(FUORI_FILE) or f.endswith(FUORI_ESTENSIONI):
                continue
            p = os.path.join(d, f)
            if os.path.islink(p):
                continue
            q = os.path.join(dst, os.path.relpath(p, src))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copy2(p, q)
            os.chmod(q, 0o755 if os.access(p, os.X_OK) or f.endswith((".sh", ".py")) and open(p, "rb").read(2) == b"#!" else 0o644)
            n += 1
    return n


def installa(dst, src, modo=0o644):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    os.chmod(dst, modo)


def scrivi(dst, testo, modo=0o644):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w") as f:
        f.write(testo)
    os.chmod(dst, modo)


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    repo = os.path.abspath(os.path.expanduser(sys.argv[1]))
    radice, ver = os.path.abspath(sys.argv[2]), sys.argv[3]
    libdir = sys.argv[4] if len(sys.argv) > 4 else "/usr/lib64"
    base = os.path.join(radice, "usr/share/mochaos")
    payload = os.path.join(base, "payload")
    with open(os.path.join(repo, "setup/pacchetto/mappa.json")) as f:
        mappa = json.load(f)

    # 1. la copia di riferimento per le home
    totale = 0
    for cartella, verso in sorted(mappa.items()):
        if not os.path.isdir(os.path.join(repo, cartella)):
            continue
        totale += copia_albero(os.path.join(repo, cartella), os.path.join(payload, verso))
    scrivi(os.path.join(base, "VERSION"), ver + "\n")
    # impostazioni del primo avvio: la ISO le mette anche in /etc/skel, «mochaos-aggiorna» solo se mancano
    copia_albero(os.path.join(repo, "predefiniti"), os.path.join(base, "config-predefinita"))
    # tema di caricamento e layout anche nel sistema: al primissimo accesso servono prima che la home sia pronta
    copia_albero(os.path.join(repo, "plasma/look-and-feel/org.cristiano.mochaglass"),
                 os.path.join(radice, "usr/share/plasma/look-and-feel/org.cristiano.mochaglass"))
    copia_albero(os.path.join(repo, "plasma/desktoptheme/MochaGlass"),
                 os.path.join(radice, "usr/share/plasma/desktoptheme/MochaGlass"))
    installa(os.path.join(radice, "usr/share/color-schemes/CatppuccinMochaGlass.colors"),
             os.path.join(repo, "color-schemes/CatppuccinMochaGlass.colors"))
    # icone e cursori di base, condivisi da tutti gli utenti; quelli ricolorati nascono nella home
    ic = os.path.join(radice, "usr/share/icons")
    os.makedirs(ic, exist_ok=True)
    import tarfile
    for f in sorted(os.listdir(os.path.join(repo, "icone"))):
        if f.endswith(".tar.xz"):
            with tarfile.open(os.path.join(repo, "icone", f)) as t:
                t.extractall(ic, filter="tar")
    copia_albero(os.path.join(repo, "icone/hicolor"), os.path.join(ic, "hicolor"))
    # variabili di Plasma e KWin: servono già al primo accesso, prima che la home sia pronta
    for u in ("plasma-plasmashell.service.d", "plasma-kwin_wayland.service.d", "plasma-ksplash.service.d"):
        copia_albero(os.path.join(repo, "systemd/user", u), os.path.join(radice, "usr/lib/systemd/user", u))
    # finestra della password: senza questo le due partono insieme e vince quella di KDE
    installa(os.path.join(radice, "usr/lib/systemd/user/plasma-polkit-agent.service.d/mochaos.conf"),
             os.path.join(QUI, "systemd/plasma-polkit-mochaos.conf"))
    installa(os.path.join(radice, "usr/bin/mochaos"), os.path.join(QUI, "mochaos"), 0o755)

    # 2. aggiornamento per utente: programma, servizio e attivazione per tutti
    installa(os.path.join(radice, "usr/bin/mochaos-aggiorna"), os.path.join(QUI, "mochaos-aggiorna"), 0o755)
    for f in ("mochaos-aggiorna.service", "mochaos-aggiorna.path", "mochaos-aggiorna-sessione.service",
              "mochaos-primo-avvio.service", "mochaos-passaggio.service", "mochaos-poco-spazio.service"):
        installa(os.path.join(radice, "usr/lib/systemd/user", f), os.path.join(QUI, "systemd", f))
    for u in ("plasma-kwin_wayland", "plasma-login-kwin_wayland"):
        d = os.path.join(radice, "usr/lib/systemd/user", u + ".service.wants")
        os.makedirs(d, exist_ok=True)
        os.symlink("../mochaos-poco-spazio.service", os.path.join(d, "mochaos-poco-spazio.service"))
    installa(os.path.join(radice, "usr/lib/systemd/user-preset/80-mochaos.preset"), os.path.join(QUI, "systemd/80-mochaos.preset"))

    installa(os.path.join(radice, "usr/lib/udev/rules.d/70-mochaos-uinput.rules"), os.path.join(QUI, "systemd/70-mochaos-uinput.rules"))

    # schermo dell'iPhone: le porte del firewall si aprono solo mentre la finestra è aperta
    installa(os.path.join(radice, "usr/libexec/mochaos-iphone-rete"), os.path.join(QUI, "mochaos-iphone-rete"), 0o755)
    installa(os.path.join(radice, "usr/lib/systemd/system/mochaos-iphone-rete.service"), os.path.join(QUI, "systemd/mochaos-iphone-rete.service"))
    installa(os.path.join(radice, "usr/share/polkit-1/rules.d/60-mochaos-iphone.rules"), os.path.join(QUI, "systemd/60-mochaos-iphone.rules"))

    # nome del sistema e menu di avvio, che stanno fuori dal pacchetto
    installa(os.path.join(radice, "usr/libexec/mochaos-sistema"), os.path.join(QUI, "mochaos-sistema"), 0o755)
    for v in ("avvio-1.0", "avvio-1.3"):
        copia_albero(os.path.join(QUI, v), os.path.join(base, v))

    # 3. schermata di accesso (sottopacchetto mocha-os-login)
    g = os.path.join(repo, "login/greeter")
    qml = os.path.join(base, "greeter-qml")
    copia_albero(g, qml)
    comp = os.path.join(qml, "org/kde/breeze/components")
    os.symlink(os.path.join(libdir, "qt6/qml/org/kde/breeze/components/libcomponents.so"),
               os.path.join(comp, "libcomponents.so"))
    installa(os.path.join(radice, "usr/libexec/mochaos-login-sync"), os.path.join(repo, "login/mochaos-login-sync"), 0o755)
    installa(os.path.join(radice, "usr/libexec/mochaos-accesso"), os.path.join(repo, "login/mochaos-accesso"), 0o755)
    for f in ("mochaos-login-sync@.service", "mochaos-login-sync@.path"):
        installa(os.path.join(radice, "usr/lib/systemd/system", f), os.path.join(QUI, "systemd", f))
    installa(os.path.join(radice, "usr/lib/systemd/user/plasma-login.service.d/mochaos.conf"),
             os.path.join(QUI, "systemd/plasma-login-mochaos.conf"))
    print("payload: %d file, versione %s" % (totale, ver))


if __name__ == "__main__":
    main()
