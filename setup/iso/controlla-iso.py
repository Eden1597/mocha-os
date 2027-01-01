#!/usr/bin/python3
"""Mocha OS: controlli prima di costruire la ISO. Non cambia nulla nel sistema.

  controlla-iso.py            controlla il pacchetto già costruito
  controlla-iso.py --rifai    prima riesporta il repository e ricostruisce il pacchetto
  controlla-iso.py --veloce   salta il controllo dei nomi dei pacchetti (serve la rete)

Esce con 1 se qualcosa impedisce di fare una ISO buona.
"""
import glob
import os
import pwd
import re
import subprocess
import sys
import tempfile

H = os.path.expanduser("~")
SH = os.path.join(H, ".local/share")
QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(H, "Progetti/mocha-os")
KS = os.path.join(QUI, "mocha-os.ks")
# cose di questo PC che non vanno nella ISO, di proposito
FUORI = {"mochaglass-archivio": "copie vecchie", "mochaglass-docs": "documentazione", "mochaglass-fixes": "strumenti di chi sviluppa",
         "mochaglass-promo": "presentazione", "mochaglass-tv": "dati di Mocha TV",
         "mochaglass-notes": "note personali", "mochaglass-temi": "temi fatti da te, con le tue foto",
         "mochaglass-fotocamera": "il modello lo scarica fotocamera.sh"}
# file che un motore web lascia nel profilo: dentro ci sono accessi e cronologia
BROWSER = re.compile(r"(?i)(cookies(-journal)?|login data.*|web data.*|history(-journal)?|local storage|session storage|indexeddb|"
                     r"service worker|favicons(-journal)?|visited links|network persistent state|.*\.leveldb)$")
errori, avvisi = [], []


# chi ha creato Mocha OS vuole essere citato (31/12/2026): solo questa forma, mai email o nome utente
CREDITO = "Cristiano Fareri"


def sh(*c, **k):
    return subprocess.run(c, capture_output=True, text=True, **k)


def ok(testo):
    print("  ok   " + testo)


def esito(problemi, buono, dove=errori):
    if problemi:
        for p in problemi[:15]:
            print("  %s %s" % ("NO  " if dove is errori else "nota", p))
        if len(problemi) > 15:
            print("       … e altri %d" % (len(problemi) - 15))
        dove.extend(problemi)
    else:
        ok(buono)


def leggi(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def pacchetti_ks():
    corpo = re.search(r"^%packages\n(.*?)^%end", leggi(KS), re.S | re.M).group(1)
    return [r.strip() for r in corpo.split("\n") if r.strip() and r.strip()[0] not in "#-@"]


def dati_personali():
    """Parole che non devono comparire nel pacchetto. Lette al momento, mai scritte qui."""
    u = pwd.getpwuid(os.getuid())
    parole = {H + "/", H + '"'}
    nome = u.pw_gecos.split(",")[0].strip()
    if " " in nome:
        parole.add(nome)
    for riga in leggi(os.path.join(H, ".gitconfig")).split("\n") + sh("git", "config", "--global", "user.email").stdout.split("\n"):
        m = re.search(r"[\w.+-]+@[\w.-]+", riga)
        if m:
            parole.add(m.group(0))
    m = re.search(r'"emailAddress"\s*:\s*"([^"]+)"', leggi(os.path.join(H, ".claude.json")))     # l'email dell'account in uso
    if m:
        parole |= {m.group(1), m.group(1).split("@")[0]}
    m = re.findall(r'"(?:query|name)"\s*:\s*"([^"]{3,})"', leggi(os.path.join(H, ".config/mochaglass/widgets.json")))
    citta = {x.split(",")[0] for x in m}
    return parole, citta


def main():
    a = sys.argv[1:]
    if "--rifai" in a:
        print("Pacchetto")
        for c in ([sys.executable, os.path.join(SH, "mochaglass-docs/esporta-repo.py"), REPO],
                  ["bash", os.path.join(REPO, "setup/pacchetto/costruisci-rpm.sh"), REPO]):
            r = sh(*c)
            if r.returncode:
                print((r.stdout + r.stderr)[-3000:])
                sys.exit("Costruzione del pacchetto non riuscita")
        ok("costruito")
    rpm = [p for p in glob.glob(REPO + "/build/RPMS/noarch/mocha-os-[0-9]*.rpm")]
    if not rpm:
        sys.exit("Manca il pacchetto: lancia con --rifai")

    with tempfile.TemporaryDirectory(prefix="mocha-iso-", dir=os.environ.get("TMPDIR", "/var/tmp")) as t:
        subprocess.run("rpm2cpio '%s' | cpio -idm --quiet -D '%s'" % (rpm[0], t), shell=True, check=True)
        base = os.path.join(t, "usr/share/mochaos")
        pay, pred = os.path.join(base, "payload"), os.path.join(base, "config-predefinita")
        ha = lambda rel: os.path.lexists(os.path.join(pay, rel))

        print("File")
        manca = [d for d in sorted(os.listdir(SH)) if d.startswith("mochaglass-") and os.path.isdir(os.path.join(SH, d))
                 and d not in FUORI and not ha(".local/share/" + d)]
        for d in ("plasma/plasmoids", "kwin/effects", "kwin/scripts", "kwin/tabbox", "sounds"):
            manca += [d + "/" + n for n in sorted(os.listdir(os.path.join(SH, d))) if re.search("mocha|org.cristiano", n)
                      and not ha(".local/share/%s/%s" % (d, n))]
        manca += [x for x in (".local/share/mochaglass-tools/keys.py", ".local/share/plasma/plasmoids/org.cristiano.mgkeys/metadata.json",
                              ".local/share/mochaglass-widgets/code/keys.py", ".local/bin/mochaos-polkit-agent",
                              ".local/share/applications/systemsettings.desktop") if not ha(x)]
        esito(["manca: " + m for m in manca], "tutte le parti di Mocha OS sono nel pacchetto")
        n = [f for f in glob.glob(pay + "/.local/share/mochaglass-sfondi/*") if "(" not in f]
        esito([] if len(n) == 12 else ["sfondi: %d invece di 12" % len(n)], "12 sfondi")

        testi = {}
        navigazione = []            # anche i file binari: cookie e archivi dei browser non sono testo e prima passavano
        parole_b = [x.encode() for x in dati_personali()[0]]
        for d, dd, ff in os.walk(t):
            if "/usr/share/icons/" in d:
                continue
            navigazione += [os.path.relpath(os.path.join(d, x), base) for x in dd + ff if BROWSER.match(x)]
            for f in ff:
                p = os.path.join(d, f)
                if not os.path.islink(p):
                    with open(p, "rb") as h:
                        b = h.read()
                    if b.startswith(b"SQLite format 3") or any(x in b.replace(CREDITO.encode(), b"") for x in parole_b):
                        navigazione.append(os.path.relpath(p, base))
                if not os.path.islink(p) and os.path.getsize(p) < 3 << 20:
                    s = leggi(p)
                    if s:
                        testi[os.path.relpath(p, base)] = s

        print("Dati personali")
        parole, citta = dati_personali()
        esito(sorted("%s contiene un dato personale" % f for f, s in testi.items() if any(x in s.replace(CREDITO, "") for x in parole)), "nessun percorso, nome o email")
        cp = [f for f, s in testi.items() if f.startswith("config-predefinita") and any(c in s for c in citta)]
        esito(["%s contiene la tua città" % f for f in cp], "impostazioni iniziali senza città")
        chiavi = re.compile(r"sk-ant-[\w-]{20,}|gh[pousr]_\w{30,}|AIza[\w-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|eyJhbGciOi[\w.-]{40,}")
        esito(["%s sembra contenere una chiave" % f for f, s in testi.items() if chiavi.search(s)], "nessuna chiave")
        vietati = [f for f in testi if re.search(r"tmdb\.key|\.key$|tv-piattaforme\.json|zelda|store\.json$", f, re.I)]
        esito(["da togliere: " + f for f in vietati], "nessun file privato")
        esito(["dati di navigazione o archivio: " + f for f in sorted(set(navigazione))], "nessun accesso o cookie, neanche nei file binari")

        print("Codice")
        esito(["%s: numero fisso di un widget" % f for f, s in testi.items() if re.search(r"activate widget \d", s)], "nessun numero fisso di widget")
        rotti = []
        for f, s in testi.items():
            if f.endswith(".desktop") or f.endswith(".service"):
                for p in re.findall(r"@MOCHAOS_HOME@/([^\s\"';%]+)|%h/([^\s\"';%]+)", re.sub(r"(?m)^ConditionPathExists=.*", "", s)):
                    p = (p[0] or p[1]).rstrip("/")
                    if p.startswith((".local/share/", ".local/bin/")) and "$" not in p and not ha(p):
                        rotti.append("%s punta a %s, che non c'è" % (os.path.basename(f), p))
        esito(sorted(set(rotti)), "voci di menu e servizi puntano a file che ci sono")
        py = [f for f, s in testi.items() if f.endswith(".py") and not _compila(s, f)]
        esito(["%s non si legge" % f for f in py], "Python corretto")
        lay = glob.glob(t + "/usr/share/plasma/look-and-feel/*/contents/layouts/*.js")
        manca = []
        if lay:
            for w in set(re.findall(r'(?:addWidget|metti)\("([\w.]+)"', leggi(lay[0]))):
                if not ha(".local/share/plasma/plasmoids/%s/metadata.json" % w) and not os.path.isdir("/usr/share/plasma/plasmoids/" + w) \
                        and not glob.glob("/usr/lib64/qt6/plugins/plasma/applets/%s.so" % w):
                    manca.append("il layout usa %s, che non c'è" % w)
        esito(manca if lay else ["manca il layout iniziale"], "layout iniziale completo")
        esito([x for x in ("kdeglobals", "kwinrc", "plasmarc", "kcminputrc", "autostart/mochaglass-benvenuto.desktop")
               if not os.path.exists(os.path.join(pred, ".config", x))], "impostazioni iniziali presenti")

        print("Servizi")
        attivi = []
        for u in glob.glob(H + "/.config/systemd/user/moch*"):
            n = os.path.basename(u)
            if os.path.isfile(u) and "[Install]" in leggi(u) \
                    and sh("systemctl", "--user", "is-enabled", n).stdout.strip() == "enabled" and not ha(".config/systemd/user/" + n):
                attivi.append("attivo qui ma non nella ISO: " + n)
        esito(attivi, "tutti i servizi attivi qui ci sono anche nella ISO")
        fermi = set(re.findall(r'"(mocha[\w.-]+)"', re.search(r"NON_ATTIVARE = \{(.*?)\}", leggi(t + "/usr/bin/mochaos-aggiorna"), re.S).group(1)))
        esito(["spento qui ma si accenderebbe da solo a chi installa: " + n for n in sorted(os.listdir(pay + "/.config/systemd/user"))
               if n not in fermi and "[Install]" in leggi(pay + "/.config/systemd/user/" + n)
               and sh("systemctl", "--user", "is-enabled", n).stdout.strip() == "disabled"], "nessun servizio facoltativo si accende da solo")

    print("Aggiornamenti")
    fonti = {os.path.basename(f): leggi(f) for f in glob.glob(QUI + "/fonti/*.repo")}
    problemi = ["manca la fonte di " + n for n in ("darkly", "plasma-panel-colorizer") if not any(f.endswith(":%s.repo" % n) for f in fonti)]
    problemi += [f + ": firma non controllata" for f, s in fonti.items() if not re.search(r"(?m)^gpgcheck=1$", s) or "gpgkey=https://" not in s]
    problemi += [f + ": contiene un segnaposto" for f, s in fonti.items() if "@" in s]
    esito(problemi, "fonti di Darkly e Panel Colorizer nel sistema installato")
    esito([] if any(f.endswith(":mocha-os.repo") for f in fonti) else
          ["Mocha OS non ha ancora una fonte: chi installa non riceve gli aggiornamenti (pacchetto/pubblica-copr.sh)"],
          "fonte di Mocha OS", avvisi)

    print("Ricetta")
    r = sh("ksvalidator", KS)
    esito([] if r.returncode == 0 else [(r.stdout + r.stderr).strip()[-400:]], "sintassi della ricetta")
    for s in ("costruisci.sh", "../pacchetto/pubblica-copr.sh", "mocha-live.sh", "mocha-primo-avvio.sh", "mocha-installa.sh",
              "avvio/firma/mochaos-firma", "avvio/dracut/90mochaos-password/mochaos-password", "avvio/dracut/90mochaos-password/module-setup.sh"):
        r = sh("bash", "-n", os.path.join(QUI, s))
        esito([s + ": " + r.stderr.strip()] if r.returncode else [], s)
    # errori già visti nella macchina virtuale: non devono tornare
    part = leggi(os.path.join(QUI, "calamares/modules/partition.conf"))
    seq = leggi(os.path.join(QUI, "calamares/settings.conf"))
    esito([x for x, buono in (
        ("Calamares ignora «btrfs» minuscolo e usa ext4", re.search(r'^defaultFileSystemType:\s*"Btrfs"', part, re.M)),
        ("mochafs deve stare fra partition e mount", "  - partition\n  - mochafs\n  - mount\n" in seq),
        ("mochaboot deve sostituire dracut, grubcfg e bootloader", "  - mochaboot\n  - umount\n" in seq
         and not re.search(r"^  - (dracut|grubcfg|bootloader)$", seq, re.M)),
        ("manca la schermata di avvio", os.path.exists(os.path.join(QUI, "avvio/plymouth/mochaglass/mochaglass.script"))
         and os.path.exists(os.path.join(QUI, "avvio/firma/mochaos-firma.service")) and "plymouth-plugin-script" in pacchetti_ks()
         and os.path.exists(os.path.join(QUI, "avvio/grub/mochaglass/theme.txt"))),
        ("manca isomd5sum: il controllo della chiavetta si blocca", "isomd5sum" in pacchetti_ks()),
        ("mocha-installa: serve il percorso intero dello schermo", 'WAYLAND_DISPLAY="$XDG_RUNTIME_DIR/' in leggi(os.path.join(QUI, "mocha-installa.sh"))),
        ("traduzioni dell'installatore da rifare (calamares/lang/genera.py)", sh(sys.executable, os.path.join(QUI, "calamares/lang/genera.py"), "--controlla").returncode == 0),
        ("menu di avvio da rifare (grub/genera.py)", sh(sys.executable, os.path.join(QUI, "grub/genera.py"), "--controlla").returncode == 0),
        ("la lingua scelta all'avvio non arriva alla sessione di prova", "mocha.lingua=" in leggi(os.path.join(QUI, "grub/grub2-efi.cfg"))
         and "mocha\\.lingua=" in leggi(os.path.join(QUI, "mocha-live.sh"))),
        ("il Paese cambierebbe la lingua scelta (geoip in welcome.conf)", not re.search(r"^geoip:", leggi(os.path.join(QUI, "calamares/modules/welcome.conf")), re.M)),
        ("manca la password del disco nella lingua scelta", os.access(os.path.join(QUI, "avvio/dracut/90mochaos-password/mochaos-password"), os.X_OK)
         and "90mochaos-password" in leggi(KS)),
        ("i marchi di Fedora vanno tolti (generic-logos, generic-release, generic-release-notes)", {"generic-logos", "generic-release", "generic-release-notes",
            "redhat-systemd-presets-desktop"} <= set(pacchetti_ks()) and "\n-fedora-logos\n-fedora-release*\n" in leggi(KS)),
        ("codec coperti da brevetti nella ricetta: li propone il Benvenuto", not [p for p in pacchetti_ks() if "freeworld" in p or p in
            ("intel-media-driver", "gstreamer1-plugins-ugly", "libva-intel-driver", "fdk-aac")]),
        ("manca l'avviso «non fornito da Fedora» nell'installatore", "Fedora Project" in leggi(os.path.join(QUI, "calamares/branding/mocha/show.qml"))
         and "Progetto Fedora" in leggi(os.path.join(QUI, "calamares/lang/testi.py"))),
        ("la versione non è la stessa dappertutto (VERSIONE, mocha-os.ks, costruisci.sh, branding.desc)", _versioni()),
        ("il menu GRUB non mostra che ci sono altre voci", "scrollbar = true" in leggi(os.path.join(QUI, "avvio/grub/mochaglass/theme.txt"))),
        ("l'installatore resterebbe senza la colonna dei passi", "sidebar: qml" not in leggi(os.path.join(QUI, "calamares/branding/mocha/branding.desc"))
         or os.path.exists(os.path.join(QUI, "calamares/branding/mocha/calamares-sidebar.qml"))),
        ("prima di cancellare un disco ci vuole la conferma (prompt-install)", re.search(r"^prompt-install: true", leggi(os.path.join(QUI, "calamares/settings.conf")), re.M)),
        ("il menu della chiavetta resterebbe senza aspetto", "mocha/icons/" in leggi(os.path.join(QUI, "costruisci.sh"))),
        ("mancano i menu di avvio", all(os.path.exists(os.path.join(QUI, "grub/grub2-%s.cfg" % g)) for g in ("efi", "bios"))),
    ) if not buono], "installatore e menu di avvio")
    if "--veloce" not in a:
        nomi = [p for p in pacchetti_ks() if not p.startswith(("mocha-os", "mocha-testata"))]      # questi li costruiamo noi
        r = sh("dnf", "-q", "repoquery", "--available", "--qf", "%{name}\n", *nomi)
        trovati = set(r.stdout.split())
        esito(["pacchetto inesistente: " + p for p in nomi if p not in trovati] if trovati else ["dnf non risponde: " + r.stderr[-200:]],
              "%d pacchetti esistono tutti" % len(nomi))
        r = sh("rpm", "-qpR", rpm[0])
        dip = sorted({x.split()[0] for x in r.stdout.split("\n") if x and not x.startswith(("rpmlib", "/", "config("))})
        r = sh("dnf", "-q", "repoquery", "--available", "--qf", "%{name}\n", *dip)
        esito(["dipendenza inesistente: " + d for d in dip if d not in r.stdout.split()], "dipendenze del pacchetto")

    print("\n%s" % ("Pronto." if not errori else "%d cose da sistemare." % len(errori)))
    return 1 if errori else 0


def _versioni():
    v = leggi(os.path.join(SH, "mochaglass-tools/VERSIONE")).strip()
    b, c = leggi(os.path.join(QUI, "calamares/branding/mocha/branding.desc")), leggi(os.path.join(QUI, "costruisci.sh"))
    return bool(v) and 'VERSION="%s"' % v in leggi(KS) and 'PRETTY_NAME="Mocha OS %s"' % v in leggi(KS) and 'version:             "%s"' % v in b \
        and set(re.findall(r"Mocha-OS-([\d.]+\d)", c)) == {v} and "--releasever %s " % v in c


def _compila(s, f):
    try:
        compile(s, f, "exec")
        return True
    except SyntaxError:
        return False


if __name__ == "__main__":
    sys.exit(main())
