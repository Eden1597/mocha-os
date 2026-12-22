"""Conta gli aggiornamenti disponibili (per il widget del pannello). Stampa JSON.

Uso: cd ~/.local/share/mochaglass-store && python3 -m mochastore.count
"""
import json
import subprocess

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


def main(run=_run):
    print(json.dumps(counts(run)))


if __name__ == "__main__":
    main()
