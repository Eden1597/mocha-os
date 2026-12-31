"""Sorgenti di software: stato e comandi per attivarle/disattivarle."""
import json
import os
import platform
import re
import subprocess
from dataclasses import dataclass
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

SETTINGS = os.path.expanduser("~/.config/mochaglass/store.json")
COPR_RE = re.compile(r"^[A-Za-z0-9_][\w.-]*/[\w.+-]+$")

TERRA_ENABLE = ["pkexec", "dnf5", "-y", "install", "--nogpgcheck", "--repofrompath",
                "terra,https://repos.fyralabs.com/terra$releasever", "terra-release"]
RPMFUSION_REPOS = ["rpmfusion-free", "rpmfusion-free-updates", "rpmfusion-nonfree", "rpmfusion-nonfree-updates"]


def reenable_or(check_pkgs, repos, install_sh):
    """Se il pacchetto release c'è già (sorgente spenta in precedenza) riaccende i repo,
    altrimenti lo installa. Stringa fissa: nessun input dell'utente."""
    on = " ".join("%s.enabled=1" % r for r in repos)
    return ["pkexec", "sh", "-c", "if rpm -q %s >/dev/null 2>&1; then dnf5 config-manager setopt %s; else %s; fi"
            % (" ".join(check_pkgs), on, install_sh)]


def terra_enable_cmd():
    c = reenable_or(["terra-release"], ["terra"],
                    "dnf5 -y install --nogpgcheck --repofrompath "
                    "'terra,https://repos.fyralabs.com/terra$releasever' terra-release")
    # Terra divide Darkly in pacchetti diversi da quelli in uso: senza l'esclusione si bloccano tutti gli aggiornamenti
    return c[:-1] + [c[-1] + " && dnf5 config-manager setopt 'terra.excludepkgs=darkly*'"]


@dataclass
class Source:
    key: str
    name: str
    kind: str            # rpm | flatpak | file | theme
    description: str
    official: bool
    enabled: bool
    enable_cmd: list | None = None
    disable_cmd: list | None = None
    toggle: bool = True  # l'utente può attivarla/disattivarla


def fedora_release():
    try:
        return platform.freedesktop_os_release().get("VERSION_ID", "45")
    except OSError:
        return "45"


def rpmfusion_enable_cmd(release=None):
    rel = release or fedora_release()
    if not re.fullmatch(r"\d+", rel):
        raise ValueError(trad("versione di Fedora non valida: %r") % rel)
    base = "https://mirrors.rpmfusion.org/{0}/fedora/rpmfusion-{0}-release-%s.noarch.rpm" % rel
    install = ("dnf5 -y install %s %s" % (base.format("free"), base.format("nonfree"))
               + " && dnf5 -y install rpmfusion-free-appstream-data rpmfusion-nonfree-appstream-data")
    return reenable_or(["rpmfusion-free-release", "rpmfusion-nonfree-release"], RPMFUSION_REPOS, install)


def setopt_cmd(repos, value):
    return ["pkexec", "dnf5", "config-manager", "setopt"] + ["%s.enabled=%d" % (r, value) for r in repos]


def parse_repolist(text):
    ids = set()
    for line in text.splitlines():
        tok = line.split()
        if tok and tok[0] not in ("repo", "id") and not line.startswith(" "):
            ids.add(tok[0])
    return ids


def parse_remotes(text):
    return {line.split()[0] for line in text.splitlines() if line.strip()}


def copr_list(repo_ids):
    out = []
    for r in sorted(repo_ids):
        if r.startswith("copr:"):
            parts = r.split(":")
            if len(parts) >= 4:
                out.append(parts[2] + "/" + parts[3])
    return sorted(out, key=str.lower)


def copr_enable_cmd(name):
    if not COPR_RE.match(name or "") or ".." in name:
        raise ValueError(trad("nome COPR non valido: usa proprietario/progetto"))
    return ["pkexec", "dnf5", "-y", "copr", "enable", name]


def copr_disable_cmd(name):
    if not COPR_RE.match(name or "") or ".." in name:
        raise ValueError(trad("nome COPR non valido"))
    return ["pkexec", "dnf5", "-y", "copr", "disable", name]


def load_settings(path=SETTINGS):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_settings(data, path=SETTINGS):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(data, f, indent=2)
    os.replace(path + ".tmp", path)


def detect(repo_ids, remotes, settings):
    rf = {"rpmfusion-free", "rpmfusion-nonfree"}
    return [
        Source("fedora", "Fedora", "rpm",
               trad("I pacchetti ufficiali di Fedora, con gli aggiornamenti di sicurezza."),
               True, "fedora" in repo_ids, toggle=False),
        Source("flathub", "Flathub", "flatpak",
               trad("Il catalogo principale di app Linux in sandbox: ideale per le app desktop."),
               True, "flathub" in remotes, toggle=False),
        Source("rpmfusion", "RPM Fusion", "rpm",
               trad("Software che Fedora non può distribuire: codec, VLC, OBS completo, driver, Discord."),
               True, rf <= repo_ids, rpmfusion_enable_cmd(), setopt_cmd(RPMFUSION_REPOS, 0)),
        Source("terra", "Terra", "rpm",
               trad("Repository della comunità (Fyra Labs) con app recenti non presenti in Fedora."),
               False, "terra" in repo_ids, terra_enable_cmd(), setopt_cmd(["terra"], 0)),
        Source("copr", "COPR", "rpm",
               trad("Pacchetti preparati da singoli sviluppatori: usali solo se ti fidi dell'autore."),
               False, bool(copr_list(repo_ids)), toggle=False),
        Source("appimage", "AppImage", "file",
               trad("App in un solo file dal catalogo AppImageHub: nessuna sandbox, scaricate in ~/Applications."),
               False, bool(settings.get("appimage"))),
        Source("github", "GitHub", "file",
               trad("Strumenti pubblicati dagli sviluppatori su GitHub: Mocha Store sceglie il file giusto per Fedora. Non verificati: controlla l'autore."),
               False, settings.get("github", True)),
        Source("kdestore", "KDE Store", "theme",
               trad("Widget, temi, icone e colori creati dalla comunità KDE."),
               False, True, toggle=False),
    ]


def scan():
    """Legge lo stato reale (bloccante: chiamare da un thread)."""
    def run(argv):
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
    repos = parse_repolist(run(["dnf5", "repolist"]))
    remotes = parse_remotes(run(["flatpak", "remotes", "--columns=name"]))
    return repos, remotes
