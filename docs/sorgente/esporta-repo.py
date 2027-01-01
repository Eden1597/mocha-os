#!/usr/bin/env python3
"""Mocha OS: prepara la cartella del repository per GitHub (NON pubblica nulla).

Copia solo il codice e i temi di Mocha OS, per elenco di cose AMMESSE, e lascia fuori:
dati personali, cache, copie di sicurezza, chiavi, modelli e video pesanti, plasmoidi di altri autori.
Alla fine controlla i file copiati in cerca di dati privati e scrive PRIVACY-CHECK.md:
va letto prima di pubblicare.

Uso: esporta-repo.py CARTELLA     (es. ~/Progetti/mocha-os)
"""
import fnmatch
import os
import re
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
SH = os.path.join(HOME, ".local/share")
ACCENTO = "#f2b48c"      # quello dello sfondo di partenza («Curva di luce»): uguale in pacchetto/predefiniti.py

# sorgente (relativa a ~/.local/share) -> destinazione nel repository
PEZZI = {
    "mochaglass-accent": "accent", "mochaglass-ai": "ai", "mochaglass-auto": "auto", "mochaglass-checkup": "checkup",
    "mochaglass-dolphin": "dolphin", "mochaglass-docs": "docs/sorgente", "mochaglass-fixes": "setup",
    "mochaglass-guard": "guard", "mochaglass-lockscreen": "lockscreen", "mochaglass-login": "login",
    "mochaglass-modes": "modes", "mochaglass-osd": "osd", "mochaglass-hover-extra": "hover-extra",
    "mochaglass-store": "store", "mochaglass-studio": "studio", "mochaglass-tools": "tools",
    "mochaglass-widgets": "widgets", "mochaglass-windows": "windows",
    "mochaglass-iphone": "iphone", "mochaglass-lingue": "lingue",
    "plasma/desktoptheme/MochaGlass": "plasma/desktoptheme/MochaGlass",
    "plasma/look-and-feel/org.cristiano.mochaglass": "plasma/look-and-feel/org.cristiano.mochaglass",
    "plasma/wallpapers/org.cristiano.mochavivo": "plasma/wallpapers/org.cristiano.mochavivo",
    "kwin/effects/mochaglass-finestre": "kwin/effects/mochaglass-finestre",
    "kwin/effects/mochahover": "kwin/effects/mochahover",
    "kwin/scripts/mochaglass-luce": "kwin/scripts/mochaglass-luce",
    "kwin/scripts/mochaglass-ontop": "kwin/scripts/mochaglass-ontop",
    "kwin/scripts/mochaglass-screentime": "kwin/scripts/mochaglass-screentime",
    "kwin/scripts/mochaglass-scuoti": "kwin/scripts/mochaglass-scuoti",
    "kwin/tabbox/mochaglass": "kwin/tabbox/mochaglass",
    # il timbro di partenza e quelli dei temi pronti (suoni_temi.py installa), ognuno con la variante per la notte
    **{"sounds/mochaglass" + t + n: "sounds/mochaglass" + t + n for n in ("", "-notte")
       for t in ("", "-ceramica", "-gocce", "-legno", "-onda", "-carillon", "-geometrico")},
}
# plasmoidi di altri autori, con licenza libera, di cui Mocha OS usa una versione adattata (vedi CREDITS.md)
TERZI = ["io.github.daydve.fancytasksng", "luisbocanegra.panel.colorizer"]
# file singoli: sorgente (relativa alla home, con *) -> cartella nel repository
FILE = {
    ".local/share/applications/mochaglass-*.desktop": "applications",
    ".local/share/applications/mochaos-*.desktop": "applications",
    ".local/share/applications/systemsettings.desktop": "applications",
    ".local/share/kio/servicemenus/mochaglass-*.desktop": "servicemenus",
    ".local/share/krunner/dbusplugins/mochaglass-*.desktop": "krunner/dbusplugins",
    ".local/share/dbus-1/services/org.cristiano.mochaglass.*.service": "dbus-services",
    ".local/share/color-schemes/CatppuccinMochaGlass.colors": "color-schemes",
    ".local/bin/mochaos-polkit-agent": "bin", ".local/bin/mocha-terminale": "bin", ".local/bin/systemsettings": "bin",
    ".config/systemd/user/mocha*": "systemd/user",
    ".config/systemd/user/plasma-kwin_wayland.service.d/moch*": "systemd/user/plasma-kwin_wayland.service.d",
    ".config/systemd/user/plasma-plasmashell.service.d/moch*": "systemd/user/plasma-plasmashell.service.d",
    ".config/systemd/user/plasma-ksplash.service.d/moch*.conf": "systemd/user/plasma-ksplash.service.d",
}
FILE_VERSO = {"applications": ".local/share/applications", "servicemenus": ".local/share/kio/servicemenus",
              "krunner/dbusplugins": ".local/share/krunner/dbusplugins", "dbus-services": ".local/share/dbus-1/services",
              "color-schemes": ".local/share/color-schemes", "bin": ".local/bin", "systemd/user": ".config/systemd/user",
              "sfondi": ".local/share/mochaglass-sfondi", "plasma/plasmoids": ".local/share/plasma/plasmoids"}
# temi di icone e cursori: un archivio ciascuno (migliaia di file e collegamenti), il pacchetto li apre in /usr/share/icons
ICONE = ["Colloid-Dark", "Colloid-Light", "catppuccin-mocha-lavender-cursors"]
PLASMOIDI = "plasma/plasmoids/org.cristiano.*"          # solo i nostri
SCARTA = ["__pycache__", ".superpowers", "superpowers", "*.pyc", "*.pre-*", "*.bak", "*.bak-*", "*.orig", "*.log", "*.tmp", "*~",
          "*.key", "*apikey*", "*api_key*", "*token*", "*secret*", "*.pem", "*.kwl", "*cache*", "storia*", "cronologia*", "history*",
          "voce", "widevine", "firefox", "boot", "dock-loading-bak", "*.mp4", "*.wav", "*.crx*",
          "*.so", "*.rpm", "*.iso", "*.tar*", "*.zip", "ai.json", "*.sqlite*", "*.db",
          # dati di navigazione (Mocha TV): mai fuori da questo PC
          "cookies*", "login data*", "web data*", "local storage", "session storage", "indexeddb", "service worker", "favicons*",
          "visited links", "network persistent state",
          "span", "zelda*", "current", "calore", "live", ".stamp", ".lucchetto", ".sfondi", "arrivo", "barra", "barra.tmp", "backdrop.*", ".git", "build"]
MAX_BYTE = 3 * 1024 * 1024


def scarta(nome):
    return any(fnmatch.fnmatch(nome.lower(), p.lower()) for p in SCARTA)


# cartelle da lasciare fuori solo in quel punto (altrove lo stesso nome è codice: accent/steam)
# l'ambiente Wine di «Programmi Windows»: file di Microsoft e dati di chi usa il PC
# iphone/servizi: copie dei servizi che stanno già in systemd/user
SCARTA_PERCORSI = ["mochaglass-fixes/steam", "mochaglass-windows/prefix", "mochaglass-windows/dati", "mochaglass-iphone/servizi"]
# file NUOVI ancora in lavorazione altrove, da non salvare per ora: MOCHA_SALTA="mochaglass-accent/a.py:…" salva.sh
# (non usarlo con un file già salvato: sparirebbe dall'archivio)
SALTA = set(filter(None, os.environ.get("MOCHA_SALTA", "").split(":")))


def copia(src, dst, saltati):
    for d, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if not scarta(x) and not os.path.islink(os.path.join(d, x))
                         and os.path.relpath(os.path.join(d, x), SH) not in SCARTA_PERCORSI)
        rel = os.path.relpath(d, src)
        for f in sorted(files):
            p = os.path.join(d, f)
            if scarta(f) or os.path.islink(p) or os.path.relpath(p, SH) in SALTA:
                continue
            if os.path.getsize(p) > MAX_BYTE:
                saltati.append(os.path.relpath(p, SH))
                continue
            q = os.path.join(dst, rel, f)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copy2(p, q)


def sfondi(repo):
    """I 12 sfondi scelti per Mocha OS, in tutti i formati. Quelli grandi diventano JPEG (qualità 92), tenuti in cache."""
    src, dst = os.path.join(SH, "mochaglass-sfondi"), os.path.join(repo, "sfondi")
    cache = os.path.join(HOME, ".cache/mochaos-sfondi")
    os.makedirs(dst, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    for f in sorted(os.listdir(src)):
        p = os.path.join(src, f)
        if not (f.startswith("Mocha OS - ") and f.endswith(".png")):        # i vecchi .jpg restano solo qui
            continue
        if os.path.getsize(p) < 1024 * 1024:
            shutil.copy(p, os.path.join(dst, f))
            os.chmod(os.path.join(dst, f), 0o644)
            continue
        j = os.path.join(cache, f[:-4] + ".jpg")
        if not os.path.exists(j) or os.path.getmtime(j) < os.path.getmtime(p):
            subprocess.run(["magick", p, "-strip", "-sampling-factor", "4:4:4", "-quality", "92", j], check=True)
        shutil.copy(j, dst)


# vetro di giorno (daycycle.py, «medio»): sul PC da cui si esporta cambia con l'ora e con lo sfondo, nel pacchetto è sempre questo
VETRO = {"dialogs/background.svg": "0.7", "widgets/background.svg": "0.62", "widgets/tooltip.svg": "0.8"}


def vetro(repo):
    for f, v in VETRO.items():
        p = os.path.join(repo, "plasma/desktoptheme/MochaGlass", f)
        with open(p, encoding="utf-8") as h:
            t, n = re.subn(r'(fill="currentColor" fill-opacity=")[0-9.]+"', r'\g<1>%s"' % v, h.read())
        if n != 9:                                        # quattro angoli, quattro lati e il centro
            sys.exit("Vetro di %s: trovati %d pezzi invece di 9" % (f, n))
        with open(p, "w", encoding="utf-8") as h:
            h.write(t)


def icone(repo):
    import tarfile
    dst = os.path.join(repo, "icone")
    os.makedirs(dst, exist_ok=True)
    pulisci = lambda t: None if t.name.endswith("icon-theme.cache") else (setattr(t, "uname", "root"), setattr(t, "gname", "root"),
                                                                       setattr(t, "uid", 0), setattr(t, "gid", 0), t)[-1]
    for n in ICONE:
        with tarfile.open(os.path.join(dst, n + ".tar.xz"), "w:xz", preset=6) as t:
            t.add(os.path.join(SH, "icons", n), arcname=n, filter=pulisci)
    # tema ricolorato già pronto con l'accento di partenza: rifarlo al primo accesso farebbe aspettare.
    # Solo il tema di base: le icone ridisegnate dipendono dalle app di chi usa il PC.
    import tempfile
    with tempfile.TemporaryDirectory() as casa:
        ic = os.path.join(casa, ".local/share/icons")
        os.makedirs(ic)
        for n in ICONE:
            shutil.copytree(os.path.join(SH, "icons", n), os.path.join(ic, n), symlinks=True)
        acc = os.path.join(SH, "mochaglass-accent")
        env = dict(os.environ, HOME=casa)
        subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import icons; icons.main(sys.argv[2])", acc, ACCENTO],
                       env=env, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, "-B", os.path.join(acc, "cursors.py"), ACCENTO, "all"], env=env, check=True, stdout=subprocess.DEVNULL)
        for n in ("MochaAccent", "MochaAccent-cursors"):
            for d, dirs, files in os.walk(os.path.join(ic, n)):
                for f in dirs + files:
                    p = os.path.join(d, f)
                    if os.path.islink(p) and os.readlink(p).startswith(ic):
                        v = "/usr/share/icons" + os.readlink(p)[len(ic):]
                        os.remove(p)
                        os.symlink(v, p)
            with tarfile.open(os.path.join(dst, n + ".tar.xz"), "w:xz", preset=6) as t:
                t.add(os.path.join(ic, n), arcname=n, filter=pulisci)
    # icone delle app di Mocha, con l'accento di partenza al posto di quello di oggi (poi si ricolorano da sole)
    accento = open(os.path.join(SH, "mochaglass-accent/current")).read().strip()
    src, app = os.path.join(SH, "icons/hicolor/scalable/apps"), os.path.join(dst, "hicolor/scalable/apps")
    os.makedirs(app, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.startswith("mochaglass"):
            with open(os.path.join(src, f)) as h, open(os.path.join(app, f), "w") as g:
                g.write(h.read().replace(accento, ACCENTO))
    # …e nella forma del tema Mocha, non in quella del tema acceso oggi
    import tempfile
    sys.path.insert(0, os.path.join(SH, "mochaglass-accent"))
    import icons
    with tempfile.TemporaryDirectory() as finta:
        icons.HOME = finta
        icons.app_icons(ACCENTO, "squircle", 24)
        d = os.path.join(finta, ".local/share/icons/hicolor/scalable/apps")
        for f in os.listdir(d):
            if f.startswith("mochaglass"):
                shutil.copy(os.path.join(d, f), app)


    # logo del caricamento: stesso colore dell'avvio, non quello di oggi su questo PC
    with open(os.path.join(repo, "plasma/look-and-feel/org.cristiano.mochaglass/contents/splash/Accent.js"), "w") as g:
        g.write('.pragma library\nvar accent = "%s";\n' % ACCENTO)
    # sfondi e monitor di questo PC: li riscrive splash-dati.py a ogni accesso, nel pacchetto partono vuoti
    with open(os.path.join(repo, "plasma/look-and-feel/org.cristiano.mochaglass/contents/splash/Dati.js"), "w") as g:
        g.write('.pragma library\nvar accesso = "", monitor = "", stile = "", schermi = {};\n')


# cosa cercare prima di pubblicare
def utente():
    return os.path.basename(HOME)


def nome_reale():
    import pwd
    return pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()


def controlli():
    c = [("percorso della tua home", re.escape(HOME)),
         ("nome utente", r"\b%s\b" % re.escape(utente())),
         ("indirizzo email", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"),
         ("possibile IBAN", r"\bIT\d{2}[A-Z]\d{10}[0-9A-Z]{12}\b"),
         ("possibile chiave API", r"\b(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,})"),
         ("numero di telefono", r"(?<!\d)(\+39\s?)?3\d{2}[\s.]?\d{6,7}(?!\d)")]
    n = nome_reale()
    if n:
        c.append(("nome e cognome", re.escape(n)))
    return [(t, re.compile(r)) for t, r in c]


SICURE = ("@anthropic.com", "@kde.org", "@example", "noreply@", "@gmail.com>", "@users.noreply")


def privacy(repo):
    trovati = {}
    for d, _, files in os.walk(repo):
        if "/.git" in d:
            continue
        for f in files:
            p = os.path.join(d, f)
            try:
                dati = open(p, "rb").read()
            except OSError:
                continue
            if dati.startswith(b"SQLite format 3"):
                trovati.setdefault("archivio di dati", []).append("%s:1" % os.path.relpath(p, repo))
            try:
                testo = dati.decode("utf-8")
            except UnicodeDecodeError:
                continue
            for tipo, rx in controlli():
                for m in rx.finditer(testo):
                    s = m.group(0)
                    if tipo == "indirizzo email" and any(x in s for x in SICURE):
                        continue
                    riga = testo.count("\n", 0, m.start()) + 1
                    trovati.setdefault(tipo, []).append("%s:%d" % (os.path.relpath(p, repo), riga))
    out = ["# Controllo privacy prima di pubblicare", "",
           "Generato da `esporta-repo.py`. Ogni voce indica file e riga: da guardare prima di rendere pubblico il repository.", ""]
    if not trovati:
        out.append("Nessun dato privato trovato.")
    for tipo, dove in sorted(trovati.items()):
        out.append("## %s (%d)" % (tipo.capitalize(), len(dove)))
        out.append("")
        unici = sorted(set(x.rsplit(":", 1)[0] for x in dove))
        for f in unici[:200]:
            righe = [x.rsplit(":", 1)[1] for x in dove if x.rsplit(":", 1)[0] == f]
            out.append("- `%s` (righe %s)" % (f, ", ".join(righe[:12]) + (" …" if len(righe) > 12 else "")))
        out.append("")
    open(os.path.join(repo, "PRIVACY-CHECK.md"), "w").write("\n".join(out) + "\n")
    return {k: len(v) for k, v in trovati.items()}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    repo = os.path.abspath(os.path.expanduser(sys.argv[1]))
    os.makedirs(repo, exist_ok=True)
    # si rifà tutto tranne .git e i file scritti a mano nella radice
    tieni = {".git", "README.md", "README.it.md", "LICENSES", "LICENSE", ".gitignore", "INSTALL.md", "INSTALL.it.md", "CREDITS.md", "CREDITS.it.md", "CHANGELOG.md", "installa.sh"}
    for x in os.listdir(repo):
        if x not in tieni:
            p = os.path.join(repo, x)
            if x == "docs":           # le schermate del README sono fatte a mano
                for y in os.listdir(p):
                    if y != "immagini":
                        q = os.path.join(p, y)
                        shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
                continue
            shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    saltati = []
    for src, dst in PEZZI.items():
        if os.path.isdir(os.path.join(SH, src)):
            copia(os.path.join(SH, src), os.path.join(repo, dst), saltati)
    import glob
    for p in sorted(glob.glob(os.path.join(SH, PLASMOIDI))):
        copia(p, os.path.join(repo, "plasma/plasmoids", os.path.basename(p)), saltati)
    for n in TERZI:
        copia(os.path.join(SH, "plasma/plasmoids", n), os.path.join(repo, "plasma/plasmoids", n), saltati)
    for modello, verso in FILE.items():
        for p in sorted(glob.glob(os.path.join(HOME, modello))):
            n = os.path.basename(p)
            if os.path.isdir(p):
                copia(p, os.path.join(repo, verso, n), saltati)
            elif not os.path.islink(p) and not scarta(n):
                os.makedirs(os.path.join(repo, verso), exist_ok=True)
                shutil.copy2(p, os.path.join(repo, verso))
    # quello che serve ad «avvio-rifinito» per ritoccare avvio e spegnimento di chi aggiorna: stessi file, nessuna copia a mano
    da, a = os.path.join(SH, "mochaglass-fixes"), os.path.join(repo, "setup/pacchetto/avvio-1.3")
    if os.path.isdir(os.path.dirname(a)):
        for f in ["avvio-rifinito.sh", "boot/mochaglass.script"] + sorted(
                os.path.relpath(p, da) for p in glob.glob(os.path.join(da, "iso/avvio/grub/mochaglass/terminal_box_*.png"))):
            os.makedirs(os.path.dirname(os.path.join(a, f)), exist_ok=True)
            shutil.copy2(os.path.join(da, f), os.path.join(a, f))
    sfondi(repo)
    vetro(repo)
    icone(repo)
    subprocess.run([sys.executable, os.path.join(SH, "mochaglass-fixes/pacchetto/predefiniti.py"), repo], check=True)
    # mappa cartella del repository -> percorso nella home, per il pacchetto RPM (setup/pacchetto)
    import json
    mappa = {dst: ".local/share/" + src for src, dst in PEZZI.items()}
    mappa.update(FILE_VERSO)
    if os.path.isdir(os.path.join(repo, "setup/pacchetto")):
        with open(os.path.join(repo, "setup/pacchetto/mappa.json"), "w") as f:
            json.dump(mappa, f, indent=1, sort_keys=True)
    # pagina e changelog
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "genera.py"),
                    "--repo", repo], check=False)
    # il percorso della tua home diventa un segnaposto: mochaos-aggiorna lo sostituisce con la home di chi usa Mocha
    me = HOME.encode()
    for d, dirs, files in os.walk(repo):
        dirs[:] = [x for x in dirs if x != ".git"]
        for f in files:
            p = os.path.join(d, f)
            dati = open(p, "rb").read()
            if me in dati and b"\0" not in dati[:4096]:
                open(p, "wb").write(dati.replace(me, b"@MOCHAOS_HOME@"))
    trovati = privacy(repo)
    n = sum(len(f) for _, _, f in os.walk(repo))
    print("file copiati:", n)
    print("lasciati fuori perché troppo grandi:", len(saltati))
    for s in saltati:
        print("   ", s)
    print("controllo privacy:", trovati or "pulito", "-> PRIVACY-CHECK.md")


if __name__ == "__main__":
    main()
