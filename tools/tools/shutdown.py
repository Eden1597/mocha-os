"""Spegnimento programmato: "spegni tra 30 min", "alle 23", "sospendi tra 1 ora", "riavvia alle 7:30", "annulla".
Usa timer utente di systemd: un avviso 5 minuti prima e, all'ora, un ultimo minuto con "Annulla"."""
import datetime
import os
import re
import subprocess
import sys
import time

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import trad  # noqa: E402

UNIT = "mochaglass-spegni"
STATEF = os.path.join(core.STATE, "spegnimento.json")
VERBS = {"spegni": ("poweroff", trad("Spegnimento"), "system-shutdown"), "sospendi": ("suspend", trad("Sospensione"), "system-suspend"),
         "riavvia": ("reboot", trad("Riavvio"), "system-reboot")}


def parse(text, now=None):
    """-> (azione, datetime) oppure ("annulla", None) oppure None."""
    now = now or datetime.datetime.now()
    t = frasi.quando(frasi.italiano(text)).lower().strip()
    if re.search(r"\b(annulla|stop|ferma)\b", t):
        return ("annulla", None)
    verb = next((v for v in VERBS if v in t), "spegni")
    from tools import reminders
    t = " " + reminders._plain(t) + " "
    d = reminders.durata(t)
    if d:
        return (verb, now + d[0]) if d[0].total_seconds() >= 60 else None
    if " a mezzanotte " in t:
        return (verb, (now + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))
    o = reminders.orario(t)
    if o:
        at = now.replace(hour=o[0], minute=o[1], second=0, microsecond=0)
        if at <= now:
            at += datetime.timedelta(days=1)
        return (verb, at)
    return None


def cancel(quiet=False):
    for u in (UNIT + ".timer", UNIT + "-avviso.timer", UNIT + ".service", UNIT + "-avviso.service"):
        subprocess.run(["systemctl", "--user", "stop", u], capture_output=True)
    subprocess.run(["pkill", "-f", "mt.py spegni --esegui"], capture_output=True)
    had = os.path.exists(STATEF)
    if had:
        os.remove(STATEF)
    if not quiet:
        core.notify(trad("Spegnimento annullato") if had else trad("Nessuno spegnimento programmato"), "", "system-shutdown")


def schedule(verb, at):
    cancel(quiet=True)
    mt = os.path.join(core.HERE, "mt.py")
    left = (at - datetime.datetime.now()).total_seconds()
    fire = max(1, int(left - 60))
    subprocess.run(["systemd-run", "--user", "--unit=" + UNIT, "--on-active=%ds" % fire, "--collect", "--quiet",
                    sys.executable, mt, "spegni", "--esegui", verb])
    if left > 6 * 60:
        subprocess.run(["systemd-run", "--user", "--unit=" + UNIT + "-avviso", "--on-active=%ds" % int(left - 300),
                        "--collect", "--quiet", sys.executable, mt, "spegni", "--avviso", verb])
    core.save_json(STATEF, {"verb": verb, "at": at.isoformat(timespec="minutes")})
    label = VERBS[verb][1]
    when = at.strftime("%H:%M") + ("" if at.date() == datetime.date.today() else trad(" di domani"))
    act = core.notify(trad("%s alle %s") % (label, when), trad("Scrivi «annulla spegnimento» in Hover per fermarlo."),
                      VERBS[verb][2], {"annulla": trad("Annulla")}, wait=True)
    if act == "annulla":
        cancel()


def execute(verb):
    """Ultimo minuto: notifica con Annulla, poi l'azione."""
    sysverb, label, icon = VERBS[verb]
    p = subprocess.Popen(["notify-send", "-a", "Mocha OS", "-u", "critical", "-i", icon, "-A", trad("annulla=Annulla"),
                          trad("%s tra un minuto") % label, trad("Salva il lavoro aperto.")], stdout=subprocess.PIPE, text=True)
    end = time.time() + 60
    while time.time() < end:
        if p.poll() is not None:
            if (p.stdout.read() or "").strip() == "annulla":
                cancel()
                return 0
            break
        time.sleep(0.5)
    while time.time() < end:
        time.sleep(1)
    if os.path.exists(STATEF):
        os.remove(STATEF)
    subprocess.run(["systemctl", sysverb])
    return 0


def main(cmd, args):
    if args[:1] == ["--esegui"]:
        return execute(args[1])
    if args[:1] == ["--avviso"]:
        v = VERBS[args[1]]
        core.notify(trad("%s tra 5 minuti") % v[1], trad("Scrivi «annulla spegnimento» in Hover per fermarlo."), v[2])
        return 0
    if not args:
        st = core.load_json(STATEF, None)
        core.notify(trad("%s alle %s") % (VERBS[st["verb"]][1], st["at"][11:]) if st else trad("Nessuno spegnimento programmato"),
                    "", "system-shutdown")
        return 0
    r = parse(" ".join(args))
    if not r:
        core.notify(trad("Non ho capito l'orario"), trad("Esempi: «tra 30 min», «alle 23», «sospendi tra 1 ora»"), "dialog-question")
        return 1
    if r[0] == "annulla":
        cancel()
        return 0
    schedule(*r)
    return 0
