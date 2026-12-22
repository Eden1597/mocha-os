"""Colori Mocha OS condivisi tra backend e QML."""
import os
import re

ACCENT_FILE = os.path.expanduser("~/.local/share/mochaglass-accent/current")
FALLBACK = "#89dceb"

SOURCE_COLORS = {
    "flathub": "#89dceb", "fedora": "#89b4fa", "rpmfusion": "#fab387",
    "terra": "#a6e3a1", "copr": "#f9e2af", "appimage": "#cba6f7",
    "kdestore": "#f5c2e7",
}

SOURCE_NAMES = {
    "flathub": "Flathub", "fedora": "Fedora", "rpmfusion": "RPM Fusion",
    "terra": "Terra", "copr": "COPR", "appimage": "AppImage",
    "kdestore": "KDE Store",
}


def accent(path=None):
    """Accento corrente di Mocha OS (hex), con ripiego se assente o non valido."""
    try:
        with open(path or ACCENT_FILE) as f:
            val = f.read().strip()
    except OSError:
        return FALLBACK
    return val if re.fullmatch(r"#[0-9a-fA-F]{6}", val) else FALLBACK
