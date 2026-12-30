"""Conta gli aggiornamenti disponibili (per il widget del pannello). Stampa JSON.

Uso: cd ~/.local/share/mochaglass-store && python3 -m mochastore.count [subito]
Lo chiedono in tanti (icona, Salute, Giornata, Studio, controllo all'accesso) e costa circa 1,5 s e 440 MB: il risultato
si ricorda per 20 minuti, e non vale più appena cambia qualcosa fra i programmi installati. «subito» ricontrolla comunque.
"""
import fcntl
import json
import os
import subprocess
import sys
import time

from mochastore.backends import flatpak as FP
from mochastore.backends import rpm as RP


def _run(cmd, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
    except (OSError, subprocess.SubprocessError):
        return False, ""
    ok = RP.pkcon_ok(r.returncode) if cmd[:1] == ["pkcon"] else r.returncode == 0
    return ok, r.stdout


def counts(run=_run):
    env = RP.list_updates_env()
    ok_r, out_r = run(RP.list_updates_cmd(), env)
    ok_f, out_f = run(FP.list_updates_cmd())
    ok_o, out_o = run(RP.offline_prepared_cmd(), env)
    errors = [n for n, ok in (("rpm", ok_r), ("flatpak", ok_f)) if not ok]
    return dict(rpm=len(RP.parse_updates(out_r)) if ok_r else 0,
                flatpak=len(FP.parse_updates(out_f)) if ok_f else 0,
                offline=RP.parse_offline_prepared(out_o) if ok_o else 0,
                error=",".join(errors))


DURA = 20 * 60
SPIE = ("/usr/lib/sysimage/rpm/rpmdb.sqlite", "/var/lib/flatpak/.changed", "~/.local/share/flatpak/.changed",
        "/var/lib/PackageKit/prepared-update", "/system-update")


def segno(spie=SPIE):
    out = []
    for p in spie:
        try:
            out.append(os.lstat(os.path.expanduser(p)).st_mtime_ns)
        except OSError:
            out.append(0)
    return out


def ricordati(run=_run, subito=False, file=None, spie=SPIE, ora=time.time):
    """Come counts(), ma se un altro l'ha appena fatto usa il suo. Gli errori non si ricordano."""
    file = file or os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache"), "mochastore-aggiornamenti.json")
    try:
        fh = open(file, "a+")
        fcntl.flock(fh, fcntl.LOCK_EX)          # due insieme: il secondo aspetta e usa il risultato del primo
    except OSError:
        return counts(run)
    with fh:
        s = segno(spie)
        if not subito:
            try:
                fh.seek(0)
                d = json.load(fh)
                if d["segno"] == s and 0 <= ora() - d["quando"] < DURA:
                    return d["conti"]
            except (ValueError, KeyError, TypeError):
                pass
        c = counts(run)
        fh.seek(0)
        fh.truncate()
        if not c["error"]:
            json.dump({"segno": s, "quando": ora(), "conti": c}, fh)
        return c


def main(run=_run, **k):
    print(json.dumps(ricordati(run, "subito" in sys.argv[1:], **k)))


if __name__ == "__main__":
    main()
