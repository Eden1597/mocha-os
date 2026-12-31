#!/usr/bin/env python3
"""Mocha OS — guardiano degli aggiornamenti.

Gira dopo ogni aggiornamento di Fedora (hook di dnf5 -> /var/lib/mochaglass/aggiornato -> unita'
mochaglass-guard.path), dopo gli aggiornamenti di Steam e a ogni accesso. Controlla le parti di Mocha
Glass che si appoggiano a file di sistema e le rimette a posto da sola; avvisa solo se ha sistemato
qualcosa o se serve una mano (es. un pacchetto da reinstallare).

  guard.py            controlla e ripara
  guard.py --dry      solo controlla (stampa cosa farebbe)
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
SH = os.path.join(HOME, ".local/share")
STATE = os.path.join(HOME, ".local/state/mochaglass-guard.json")
OSD_LOCAL = os.path.join(SH, "mochaglass-osd/qml/org/kde/plasma/workspace/osd")
OSD_SYS = "/usr/lib64/qt6/qml/org/kde/plasma/workspace/osd"
OSD_DROPIN = os.path.join(HOME, ".config/systemd/user/plasma-plasmashell.service.d/mochaglass-osd.conf")
OSD_OWN = {"Osd.qml", "OsdItem.qml", "qmldir"}
STEAM_HOOK = os.path.join(HOME, ".steam/steam/ubuntu12_32/libXtst.so.6")
MILLENNIUM = "/usr/lib/millennium/libmillennium_bootstrap_x86.so"
KWIN_PLUGINS = ["mochahoverEnabled", "mochaglass-screentimeEnabled", "mochaglass-ontopEnabled"]


def run(*cmd, timeout=120):
    try:
        r = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


# ------------------------------------------------------------------ controlli (puri dove possibile)
def osd_qmldir(system_text):
    """Il nostro qmldir = quello di sistema senza 'prefer' (altrimenti Qt userebbe quello compilato)."""
    return "".join(l for l in system_text.splitlines(True) if not l.startswith("prefer "))


def osd_check(dry, fixed, problems, local=OSD_LOCAL, system=OSD_SYS):
    if not os.path.isdir(local) or not os.path.isdir(system):
        return
    want = osd_qmldir(open(os.path.join(system, "qmldir")).read())
    mine = os.path.join(local, "qmldir")
    if open(mine).read() != want:
        if not dry:
            open(mine, "w").write(want)
        fixed.append(trad("indicatore del volume (modulo aggiornato)"))
    for f in os.listdir(system):              # file nuovi o collegamenti rotti
        if f in OSD_OWN:
            continue
        p = os.path.join(local, f)
        if not os.path.islink(p) or os.readlink(p) != os.path.join(system, f):
            if not dry:
                if os.path.lexists(p):
                    os.remove(p)
                os.symlink(os.path.join(system, f), p)
            fixed.append(trad("indicatore del volume (collegamenti)"))
    for f in os.listdir(local):
        p = os.path.join(local, f)
        if os.path.islink(p) and not os.path.exists(p) and not dry:
            os.remove(p)


def osd_errors():
    """Errori QML del nostro indicatore nel registro di plasmashell da quando e' partito."""
    _, out = run("journalctl", "--user", "-u", "plasma-plasmashell", "-b", "--no-pager", "-o", "cat", timeout=30)
    return [l for l in out.splitlines() if "mochaglass-osd" in l and re.search(r"error|is not a type|unavailable", l, re.I)]


def steam_hook(dry, fixed, problems, hook=STEAM_HOOK, lib=MILLENNIUM):
    """Millennium entra in Steam con un collegamento: un aggiornamento di Steam puo' rimetterci il file vero."""
    if not os.path.exists(lib) or not os.path.isdir(os.path.dirname(hook)):
        return
    if os.path.islink(hook) and os.readlink(hook) == lib:
        return
    if not dry:
        if os.path.lexists(hook):
            os.replace(hook, hook + ".steam-originale")
        os.symlink(lib, hook)
    fixed.append(trad("tema di Steam (Millennium ricollegato: vale dal prossimo avvio di Steam)"))


def kwin_check(dry, fixed, problems):
    _, rc = run("kreadconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", "mochahoverEnabled")
    missing = []
    for key in KWIN_PLUGINS:
        _, v = run("kreadconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", key)
        if v.strip() != "true":
            missing.append(key)
    if missing:
        if not dry:
            for key in missing:
                run("kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", key, "true")
            run("gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", "/KWin",
                "--method", "org.kde.KWin.reconfigure")
        fixed.append(trad("effetti e script di KWin riattivati"))


def style_check(problems):
    _, style = run("kreadconfig6", "--group", "KDE", "--key", "widgetStyle")
    style = style.strip()
    if style.lower().startswith("darkly") and not glob.glob("/usr/lib64/qt6/plugins/styles/*arkly*.so"):
        problems.append(trad("lo stile Darkly non è più installato: reinstallalo da Mocha Store (pacchetto darkly)"))
    code, _ = run(sys.executable, "-c", "import PySide6.QtQuick", timeout=60)
    if code:
        problems.append(trad("PySide6 non funziona più: gli strumenti Mocha (Giochi, Note, Oggi…) non si aprono. "
                        "Reinstalla python3-pyside6 da Mocha Store"))


def refresh(dry, fixed):
    """Passaggi idempotenti: rifanno le copie locali solo se i file di sistema sono cambiati."""
    steps = [
        (trad("schermata di blocco"), [os.path.join(SH, "mochaglass-lockscreen/rebuild.sh")]),
        (trad("italiano dei widget e delle app di altri autori"), [sys.executable, os.path.join(SH, "mochaglass-fixes/traduzioni/traduci.py")]),
        (trad("griglia del desktop"), [sys.executable, os.path.join(SH, "mochaglass-widgets/desktopgrid/grid.py"), "aggiorna"]),
    ]
    for name, cmd in steps:
        if os.path.exists(cmd[1] if cmd[0] == sys.executable else cmd[0]) and not dry:
            code, out = run(*cmd, timeout=300)
            if re.search(r"ricostruit|(?<!gia' )(?<!già )aggiornat|creat|(?<!non )applicat", out, re.I):
                fixed.append(name)
    try:
        cur = open(os.path.join(SH, "mochaglass-accent/current")).read().strip()
    except OSError:      # primo accesso: l'accento si sta ancora calcolando, e ci pensa lui
        return
    if not dry:   # GTK e app: riscrivono solo cio' che e' cambiato (kde-gtk-config a volte rifa' gtk.css)
        run("bash", os.path.join(SH, "mochaglass-accent/gtk-accent.sh"), cur)
        run(sys.executable, os.path.join(SH, "mochaglass-accent/apps-accent.py"), cur)


def portale(dry, fixed):
    """Finestre dei permessi di Mocha: su un PC nuovo le mette al loro posto (valgono dal prossimo accesso).
    Chi ha rimesso quelle di KDE con togli.sh ha il segno «portale-kde», e non si tocca niente."""
    q = os.path.join(SH, "mochaglass-tools/portale/installa.sh")
    dati = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    conf = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    if not os.path.exists(q) or os.path.exists(os.path.join(conf, "mochaglass/portale-kde")) or (
            os.path.exists(os.path.join(dati, "xdg-desktop-portal/portals/mocha.portal"))
            and os.path.exists(os.path.join(conf, "xdg-desktop-portal/kde-portals.conf"))):
        return
    if dry or run("sh", q)[0] == 0:
        try:
            nuovo = not json.load(open(STATE)).get("versioni")
        except (OSError, ValueError):
            nuovo = True
        if not nuovo:                 # al primo accesso su un PC nuovo non c'è niente da raccontare
            fixed.append(trad("finestre dei permessi di Mocha"))


def scorciatoie(dry, conf=os.path.expanduser("~/.config")):
    """Al primo accesso Plasma tiene a mente la scorciatoia dei widget (Hover, menu, elenco dei tasti) ma non la scrive:
    dall'accesso dopo il tasto è morto. Fa fede il file: se manca lì, si riassegna (svuotata e rimessa, altrimenti Plasma
    non scrive). Se l'hai tolta tu, KDE segna «none» e resta tolta."""
    applets = open(os.path.join(conf, "plasma-org.kde.plasma.desktop-appletsrc"), encoding="utf-8").read()
    tasti = open(os.path.join(conf, "kglobalshortcutsrc"), encoding="utf-8").read()
    voluti = {}
    for n, plugin in re.findall(r"^\[Containments\]\[\d+\]\[Applets\]\[(\d+)\]\n(?:[^\[\n].*\n)*?plugin=(org\.cristiano\.\S+)$", applets, re.M):
        if re.search(r"^\[Containments\]\[\d+\]\[Applets\]\[%s\]\[Shortcuts\]$" % n, applets, re.M):
            continue
        m = re.search(r"^activate widget %s=([^,\n]*)," % n, tasti, re.M)
        if m and m.group(1) not in ("", "none"):
            voluti[n] = m.group(1).split("\\t")[0]
    if voluti and not dry:
        run("busctl", "--user", "call", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript", "s",
            "var T = %s; panels().forEach(p => p.widgets().forEach(w => { if (T[w.id]) { w.globalShortcut = ''; w.globalShortcut = T[w.id] } }))"
            % json.dumps(voluti), timeout=20)
    return voluti


def versions():
    v = {}
    for pkg in ("plasma-workspace", "kwin", "qt6-qtbase", "python3-pyside6", "steam"):
        code, out = run("rpm", "-q", "--qf", "%{VERSION}", pkg, timeout=30)
        v[pkg] = out.strip() if code == 0 else ""
    v["fedora"] = open("/etc/os-release").read().split("VERSION_ID=")[1].split()[0] if os.path.exists("/etc/os-release") else ""
    return v


def main(argv):
    if "--tasti" in argv:                             # primo accesso: solo le scorciatoie dei widget
        scorciatoie(False)
        return 0
    dry = "--dry" in argv
    fixed, problems = [], []
    for fn in (lambda: osd_check(dry, fixed, problems), lambda: steam_hook(dry, fixed, problems),
               lambda: kwin_check(dry, fixed, problems), lambda: style_check(problems), lambda: refresh(dry, fixed),
               lambda: portale(dry, fixed), lambda: scorciatoie(dry)):
        try:
            fn()
        except Exception as e:
            problems.append(trad("controllo interrotto: %s") % e)
    errs = osd_errors()
    if errs and os.path.exists(OSD_DROPIN) and not dry:
        # l'indicatore a pillola non si carica con questa versione di Plasma: torna quello di KDE
        os.replace(OSD_DROPIN, OSD_DROPIN + ".disattivato")
        run("systemctl", "--user", "daemon-reload")
        problems.append(trad("l'indicatore del volume a pillola non è compatibile con questa versione di Plasma: "
                        "per ora torna quello di KDE (si riattiva rinominando %s)") % os.path.basename(OSD_DROPIN + ".disattivato"))
    fixed = list(dict.fromkeys(fixed))
    st = {}
    try:
        st = json.load(open(STATE))
    except (OSError, ValueError):
        pass
    v = versions()
    changed = [k for k in v if st.get("versioni", {}).get(k) and st["versioni"][k] != v[k]]
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump({"versioni": v, "ultimo": int(time.time()), "sistemato": fixed, "problemi": problems},
              open(STATE, "w"), indent=1)
    print(json.dumps({"sistemato": fixed, "problemi": problems, "cambiati": changed}, ensure_ascii=False))
    if dry:
        return 0
    if problems:
        subprocess.run(["notify-send", "-a", "Mocha OS", "-u", "critical", "-i", "dialog-warning",
                        trad("Mocha OS dopo l'aggiornamento"), "\n".join("• " + p for p in problems)])
    elif fixed and st.get("versioni"):                # al primo avvio di un PC nuovo non c'è stato nessun aggiornamento
        subprocess.run(["notify-send", "-a", "Mocha OS", "-i", "security-high", trad("Mocha OS è rimasto com'era"),
                        trad("Dopo l'aggiornamento ho rimesso a posto: ") + ", ".join(fixed) + "."])
    elif changed and "--dnf" in argv:
        subprocess.run(["notify-send", "-a", "Mocha OS", "-i", "security-high", trad("Aggiornamento controllato"),
                        trad("Tutte le personalizzazioni di Mocha OS sono al loro posto.")])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
