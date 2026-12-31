"""Operazioni RPM via PackageKit (pkcon) e ricerca nei COPR via dnf5."""
import os
import re
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

PKG_RE = re.compile(r"^[A-Za-z0-9_+][\w.+-]*$")
UPD_RE = re.compile(r"(\S+)\s+\((\S+)\)\s*$")
QUERY_RE = re.compile(r"^[\w.+-]{2,}$")


def _pkg(offer):
    if not PKG_RE.match(offer.ref or ""):
        raise ValueError(trad("nome pacchetto non valido: %r") % offer.ref)
    return offer.ref


def install_cmd(offer):
    return ["pkcon", "-y", "--plain", "install", _pkg(offer)]


def remove_cmd(offer):
    return ["pkcon", "-y", "--plain", "remove", _pkg(offer)]


def update_all_cmd():
    return ["pkcon", "-y", "--plain", "update"]


def list_updates_cmd():
    return ["pkcon", "--plain", "get-updates"]


def list_updates_env():
    return dict(os.environ, LC_ALL="C", LANG="C")


def _split_nevra(nevra):
    base = re.sub(r"\.(x86_64|noarch|i686|aarch64)$", "", nevra)
    parts = base.rsplit("-", 2)
    if len(parts) < 3:
        return base, ""
    return parts[0], parts[1] + "-" + parts[2]


def parse_updates(text):
    out = []
    for line in text.splitlines():
        m = UPD_RE.search(line.strip())
        if not m or "." not in m.group(1):
            continue
        name, ver = _split_nevra(m.group(1))
        out.append(dict(name=name, source=m.group(2), from_v="", to_v=ver))
    return out


def search_copr_cmd(query, repos):
    q = (query or "").strip()
    if not repos or not QUERY_RE.match(q):
        return None
    cmd = ["dnf5", "repoquery", "--quiet", "--qf", "%{name}\t%{version}\t%{repoid}\t%{summary}\n"]
    for r in repos:
        cmd += ["--repo", r]
    return cmd + ["--latest-limit", "1", "*%s*" % q]


def parse_repoquery(text):
    out, seen = [], set()
    for line in text.splitlines():
        cols = line.split("\t")
        if len(cols) < 4 or cols[0] in seen:
            continue
        seen.add(cols[0])
        parts = cols[2].split(":")
        repo = parts[2] + "/" + parts[3] if len(parts) >= 4 else cols[2]
        out.append(dict(name=cols[0], version=cols[1], repo=repo, summary=cols[3].strip()))
    return out


# ---- snapshot (snapper) e aggiornamento al riavvio (PackageKit offline)


def _snapper(cmd):
    import subprocess
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def snapshots_ready(run=_snapper):
    """Snapshot creabili senza password: snapper risponde per la config "root" (ALLOW_USERS).
    Il file in /etc/snapper/configs non e' leggibile dagli utenti, quindi si chiede a snapper."""
    code, _ = run(["snapper", "-c", "root", "--jsonout", "list"])
    return code == 0


def list_snapshots(run=_snapper):
    """Snapshot del sistema, la piu' recente prima (senza la voce "current")."""
    import json
    code, out = run(["snapper", "-c", "root", "--jsonout", "list"])
    if code != 0:
        return []
    try:
        rows = json.loads(out).get("root", [])
    except ValueError:
        return []
    snaps = [dict(number=r.get("number", 0), date=r.get("date", ""), description=r.get("description", ""),
                  type=r.get("type", ""), important=(r.get("userdata") or {}).get("important") == "yes")
             for r in rows if r.get("number", 0) != 0]
    return sorted(snaps, key=lambda s: s["number"], reverse=True)


def snapshot_cmd(desc):
    return ["snapper", "-c", "root", "create", "-t", "single", "-c", "number",
            "-u", "important=yes", "-d", desc]


def offline_download_cmd():
    return ["pkcon", "-y", "--plain", "update", "--only-download"]


def offline_trigger_cmd():
    return ["pkcon", "--plain", "offline-trigger"]


def offline_cancel_cmd():
    return ["pkcon", "--plain", "offline-cancel"]


def offline_prepared_cmd():
    return ["pkcon", "--plain", "offline-get-prepared"]


def parse_offline_prepared(text):
    """Quanti pacchetti sono pronti per l'installazione al riavvio."""
    if not text or "no offline" in text.lower() or "nessun" in text.lower():
        return 0
    return sum(1 for l in text.splitlines() if re.match(r"^[\w.+-]+-[\w.+~^]+-[\w.+~^]+\.\w+$", l.strip()))


def pkcon_ok(code):
    """pkcon esce con 5 ("nothing useful was done") quando non ci sono aggiornamenti: non e' un errore."""
    return code in (0, 5)
