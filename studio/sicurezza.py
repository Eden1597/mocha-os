"""Sezione «Sicurezza e rete» di Mocha Studio: stato delle protezioni e comandi per cambiarle.

Leggere lo stato non chiede permessi. Cambiare passa da pkexec /usr/local/sbin/mochaos-sicurezza
(installato da ~/.local/share/mochaglass-fixes/sicurezza-setup.sh): finestra della password di sistema,
che per 5 minuti non viene richiesta di nuovo. Logica pura qui (testata); l'oggetto QML e' in sicurezza_qt.py.
"""
import os
import re
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HELPER = "/usr/local/sbin/mochaos-sicurezza"
SETUP_CMD = "sudo bash ~/.local/share/mochaglass-fixes/sicurezza-setup.sh"
ADBLOCK_DIR = "/etc/mochaos-adblock"
AIRPLAY_PORT = "7000-7001/tcp"
DOMINIO = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")


def _run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, LC_ALL="C"))
        return r.returncode, r.stdout + r.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return 127, str(e)


def _read(path):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return ""


# ---------------------------------------------------------------- lettura (testata)
def adblock_info(hosts_text, spento):
    """(acceso, domini bloccati, data dell'ultimo aggiornamento) da /etc/hosts."""
    m = re.search(r"# --- Mocha OS adblock \((\d+) domini, (\d{4}-\d{2}-\d{2})\) ---", hosts_text)
    if not m or spento:
        return {"on": False, "domini": 0, "data": m.group(2) if m else ""}
    return {"on": True, "domini": int(m.group(1)), "data": m.group(2)}


def consentiti(text):
    return [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]


def pulisci_domini(testo):
    """Dal testo scritto dall'utente: domini validi (minuscoli, senza http:// e percorsi) e quelli scartati."""
    ok, bad = [], []
    for x in re.split(r"[\s,;]+", testo.strip()):
        if not x:
            continue
        d = re.sub(r"^[a-z]+://", "", x.lower()).split("/")[0].split(":")[0].strip(".")
        (ok if DOMINIO.match(d) and len(d) <= 253 else bad).append(d if DOMINIO.match(d) else x)
    seen = []
    for d in ok:
        if d not in seen:
            seen.append(d)
    return seen, bad


def firewall_info(state_out, list_out):
    """Dallo stato e da `firewall-cmd --list-all`: acceso, telefono e AirPlay aperti, SSH aperto."""
    on = state_out.strip() in ("active", "running")
    services = re.search(r"^\s*services:(.*)$", list_out, re.M)
    ports = re.search(r"^\s*ports:(.*)$", list_out, re.M)
    sv = services.group(1).split() if services else []
    pt = ports.group(1).split() if ports else []
    return {"on": on, "telefono": "kdeconnect" in sv, "airplay": AIRPLAY_PORT in pt, "sshAperto": "ssh" in sv,
            "letto": bool(services)}


def aggiornamenti_info(enabled_out, conf_text):
    on = enabled_out.strip() == "enabled"
    m = re.search(r"^\s*upgrade_type\s*=\s*(\w+)", conf_text, re.M)
    return {"on": on, "solo_sicurezza": (m.group(1) if m else "default") == "security"}


def backup_info(installed, periodic_out, last_out):
    """Déjà Dup: installato, backup periodico acceso, ultimo backup (data ISO o vuoto)."""
    last = last_out.strip().strip("'")
    return {"installato": installed, "periodico": periodic_out.strip() == "true", "ultimo": last[:10] if last else ""}


# ---------------------------------------------------------------- lettura dal sistema
def stato(run=_run):
    # non «firewall-cmd --state»: a chi non è amministratore chiede la password
    _, st = run(["systemctl", "is-active", "firewalld"])
    _, la = run(["firewall-cmd", "--list-all"])
    _, ssh = run(["systemctl", "is-active", "sshd"])
    _, au = run(["systemctl", "is-enabled", "dnf5-automatic.timer"])
    dd = os.path.exists("/usr/bin/deja-dup")
    _, per = run(["gsettings", "get", "org.gnome.DejaDup", "periodic"]) if dd else (1, "")
    _, last = run(["gsettings", "get", "org.gnome.DejaDup", "last-backup"]) if dd else (1, "")
    return {
        "pronto": os.path.exists(HELPER),
        "adblock": adblock_info(_read("/etc/hosts"), os.path.exists(os.path.join(ADBLOCK_DIR, "spento"))),
        "consentiti": consentiti(_read(os.path.join(ADBLOCK_DIR, "consentiti.txt"))),
        "firewall": firewall_info(st, la),
        "ssh": ssh.strip() == "active",
        "aggiornamenti": aggiornamenti_info(au, _read("/etc/dnf/automatic.conf")),
        "backup": backup_info(dd, per, last),
    }


# ---------------------------------------------------------------- comandi
def cambia(args, run=_run):
    """pkexec dell'aiutante: (riuscito, messaggio). Annullare la finestra della password non e' un errore."""
    code, out = run(["pkexec", HELPER] + list(args), timeout=600)
    if code == 0:
        return True, ""
    if code == 126:                 # finestra chiusa o password non accettata
        return False, trad("Annullato: nessuna modifica.")
    if code == 127 and not os.path.exists(HELPER):
        return False, trad("Prima va attivata la sezione (comando qui sopra).")
    return False, (out.strip().splitlines() or ["errore"])[-1]
