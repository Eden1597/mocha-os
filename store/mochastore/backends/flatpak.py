"""Operazioni Flatpak (installazione di sistema, autorizzate da polkit)."""
BASE = ["--system", "-y", "--noninteractive"]


def _app_id(offer):
    parts = offer.ref.split("/")
    return parts[1] if len(parts) > 1 else offer.ref


def install_cmd(offer):
    return ["flatpak", "install", *BASE, "flathub", offer.ref]


def remove_cmd(offer):
    return ["flatpak", "uninstall", *BASE, offer.ref]


def update_all_cmd():
    return ["flatpak", "update", *BASE]


def run_cmd(offer):
    return ["flatpak", "run", _app_id(offer)]


def list_updates_cmd():
    return ["flatpak", "remote-ls", "--system", "--updates", "--columns=application,version,origin"]


def parse_updates(text):
    out = []
    for line in text.splitlines():
        cols = line.split("\t")
        if cols and cols[0].strip():
            out.append(dict(name=cols[0].strip(), source=(cols[2] if len(cols) > 2 else "flathub").strip(),
                            from_v="", to_v=(cols[1] if len(cols) > 1 else "").strip()))
    return out
