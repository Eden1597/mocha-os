#!/usr/bin/env python3
"""Mocha OS — check-up del sistema e "cosa e' cambiato" dopo i grandi aggiornamenti.

  checkup.py            controlli in JSON (per Studio)
  checkup.py login      all'accesso: avvisa solo se qualcosa non va o se Plasma/Fedora sono cambiati
  checkup.py repair     riavvia i servizi di Mocha OS

Tutto senza password: salute del disco da UDisks2, aggiornamenti da Mocha Store, snapshot da snapper.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
STATE = os.path.join(HOME, ".local/state/mochaglass-checkup.json")
CONFIG = os.path.join(HOME, ".config/mochaglass/checkup.json")
STORE = os.path.join(HOME, ".local/share/mochaglass-store")
SALUTE = os.path.join(HOME, ".local/share/mochaglass-tools/mt.py")
DAY = 86400
MOCHA_UNITS = {
    "mochaglass-accent.path": trad("accento dagli sfondi"),
    "mochaglass-accent-listen.service": trad("accento dagli sfondi"),
    "mochaglass-lockscreen.path": trad("schermata di blocco"),
    "mochaglass-daycycle.timer": trad("giornata"),
}


def item(id_, title, state, detail, action=""):
    return {"id": id_, "title": title, "state": state, "detail": detail, "action": action}


# ------------------------------------------------------------------ valutazioni (testate)
def disk_health(attrs, warning, hours, temp_k):
    if not attrs or warning is None:
        return item("disk", trad("Salute del disco"), "info", trad("Il disco non fornisce dati di salute"))
    used = attrs.get("percent_used", 0)
    temp = round(temp_k - 273) if temp_k else None
    detail = trad("Usura %d%% · %d ore di uso") % (used, hours or 0) + (" · %d °C" % temp if temp is not None else "")
    if warning:
        return item("disk", trad("Salute del disco"), "bad", trad("Il disco segnala un problema (%s): fai subito un backup")
                    % ", ".join(warning))
    if used >= 80 or attrs.get("media_errors", 0) > 0 or (temp is not None and temp >= 70) \
            or attrs.get("avail_spare", 100) <= attrs.get("spare_thresh", 0) + 10:
        return item("disk", trad("Salute del disco"), "warn", detail)
    return item("disk", trad("Salute del disco"), "ok", detail)


def disk_space(total, free):
    detail = trad("%d GB liberi su %d GB") % (round(free / 1024 ** 3), round(total / 1024 ** 3))
    pct = free / total if total else 1
    state = "bad" if pct < 0.05 else "warn" if pct < 0.15 else "ok"
    return item("space", trad("Spazio sul disco"), state, detail)


def updates(c):
    if c.get("error"):
        return item("updates", trad("Aggiornamenti"), "info", trad("Non sono riuscito a controllarli ora"), "store")
    n = c.get("rpm", 0) + c.get("flatpak", 0)
    if c.get("offline"):
        return item("updates", trad("Aggiornamenti"), "info", trad("Pronti: si installano al riavvio"), "store")
    if n:
        return item("updates", trad("Aggiornamenti"), "warn", trad("%d aggiornamenti da installare") % n, "store")
    return item("updates", trad("Aggiornamenti"), "ok", trad("Tutto aggiornato"), "store")


def snapshots(last, now=None):
    now = time.time() if now is None else now
    if last is None:
        return item("snap", trad("Snapshot del sistema"), "warn", trad("Nessuna snapshot: in caso di guai non si torna indietro"), "snapshot")
    if last == RISERVATI:
        return item("snap", trad("Snapshot del sistema"), "ok", trad("Le gestisce chi amministra il PC"), "snapshot")
    days = int((now - last) // DAY)
    if days > 14:
        return item("snap", trad("Snapshot del sistema"), "warn", trad("L'ultima è di %d giorni fa") % days, "snapshot")
    when = trad("oggi") if days == 0 else trad("ieri") if days == 1 else trad("%d giorni fa") % days
    return item("snap", trad("Snapshot del sistema"), "ok", trad("L'ultima è di ") + when, "snapshot")


def scrub(log, now=None):
    """Controllo d'integrita' mensile di Btrfs (btrfs-scrub.timer). log = testo del registro dell'ultimo giro."""
    if not log:
        return item("scrub", trad("Integrità dei dati"), "info", trad("Il controllo mensile non è ancora partito"))
    m = re.search(r"Error summary:\s*(.*)", log)
    summary = m.group(1).strip() if m else ""
    if summary and "no errors" not in summary:
        return item("scrub", trad("Integrità dei dati"), "bad", trad("Il controllo mensile ha trovato errori: ") + summary)
    return item("scrub", trad("Integrità dei dati"), "ok", trad("Ultimo controllo del disco: nessun errore"))


def services(system_failed, user_failed):
    names = [re.sub(r"\.(service|timer|path|mount|socket)$", "", n) for n in system_failed + user_failed]
    if names:
        return item("services", trad("Servizi"), "bad", trad("Non partiti: ") + ", ".join(names))
    return item("services", trad("Servizi"), "ok", trad("Tutti partiti regolarmente"))


def mocha(states):
    off = sorted({MOCHA_UNITS[u] for u, s in states.items() if u in MOCHA_UNITS and s != "active"})
    if off:
        return item("mocha", "Mocha OS", "warn", trad("Fermo: ") + ", ".join(off), "repair")
    return item("mocha", "Mocha OS", "ok", trad("Accento, giornata e schermata di blocco attivi"))


def firewall(state):
    if state.strip() in ("active", "running"):
        return item("firewall", trad("Firewall"), "ok", trad("Attivo"))
    return item("firewall", trad("Firewall"), "warn", trad("Spento: il PC è più esposto sulle reti pubbliche"))


def backup(c, now=None):
    """c = impostazioni di Custodia; vuoto se non è mai stata accesa."""
    if not c.get("disco"):
        return item("backup", trad("Copia dei file"), "info", trad("Custodia è spenta: i tuoi file non hanno una copia"))
    if not c.get("ultima"):
        return item("backup", trad("Copia dei file"), "warn", trad("Custodia è accesa, ma non ha ancora fatto una copia"))
    gg = int(((now or time.time()) - c["ultima"]) // 86400)
    quando = trad("Ultima copia oggi") if gg < 1 else trad("Ultima copia ieri") if gg == 1 else trad("Ultima copia %d giorni fa") % gg
    if gg > 14:
        return item("backup", trad("Copia dei file"), "warn", quando + trad(": collega il disco «%s»") % c.get("nome", ""))
    if not c.get("completa", True):
        return item("backup", trad("Copia dei file"), "warn", quando + trad(", ma alcuni file non si possono leggere"))
    return item("backup", trad("Copia dei file"), "ok", quando)


def boot(seconds):
    if seconds is None:
        return item("boot", trad("Avvio"), "info", trad("Durata non disponibile"))
    state = "warn" if seconds > 60 else "ok"
    return item("boot", trad("Avvio"), state, trad("%d secondi dall'accensione al desktop") % round(seconds))


def summary(items):
    count = {k: sum(1 for i in items if i["state"] == k) for k in ("ok", "warn", "bad", "info")}
    state = "bad" if count["bad"] else "warn" if count["warn"] else "ok"
    return dict(state=state, **count)


LABELS = {"fedora": "Fedora", "plasma": "Plasma", "kernel": "Kernel"}


def changes(prev, cur):
    if not prev:
        return []
    return ["%s %s → %s" % (LABELS[k], prev[k], cur[k])
            for k in ("fedora", "plasma", "kernel") if prev.get(k) and cur.get(k) and prev[k] != cur[k]]


def is_big(ch):
    return any(c.startswith(("Plasma", "Fedora")) for c in ch)


# ------------------------------------------------------------------ letture dal sistema
def sh(*cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def read_disk():
    drives = [l.strip() for l in sh("busctl", "tree", "org.freedesktop.UDisks2", "--list").splitlines()
              if "/drives/" in l]
    nvme = None
    for d in drives:
        if "NVMe.Controller" in sh("busctl", "introspect", "org.freedesktop.UDisks2", d):
            nvme = d
            break
    if not nvme:
        return {}, None, None, None
    ifc = "org.freedesktop.UDisks2.NVMe.Controller"
    prop = lambda p: sh("busctl", "get-property", "org.freedesktop.UDisks2", nvme, ifc, p).split()
    attrs = {}
    raw = sh("busctl", "--json=short", "call", "org.freedesktop.UDisks2", nvme, ifc, "SmartGetAttributes", "a{sv}", "0")
    try:
        for k, v in json.loads(raw)["data"][0].items():
            if isinstance(v.get("data"), int):
                attrs[k] = v["data"]
    except (ValueError, KeyError, IndexError):
        pass
    warn = prop("SmartCriticalWarning")
    try:
        warning = warn[2:] if len(warn) > 1 and warn[1] != "0" else []
        hours = int(prop("SmartPowerOnHours")[1])
        temp = int(prop("SmartTemperature")[1])
    except (IndexError, ValueError):
        return attrs, None, None, None
    return attrs, warning, hours, temp


def read_updates():
    try:
        r = subprocess.run([sys.executable, "-m", "mochastore.count"], cwd=STORE, capture_output=True,
                           text=True, timeout=300)
        return json.loads(r.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"error": "store"}


RISERVATI = -1        # i punti ci sono, ma li vede solo l'amministratore del PC


def read_last_snapshot():
    if os.path.isdir("/.snapshots") and not os.access("/.snapshots", os.R_OK):
        return RISERVATI
    try:
        rows = json.loads(sh("snapper", "-c", "root", "--jsonout", "list"))["root"]
        rows = [r for r in rows if r.get("number")]
        if not rows:
            return None
        return time.mktime(time.strptime(rows[-1]["date"], "%Y-%m-%d %H:%M:%S"))
    except (ValueError, KeyError, OverflowError):
        return None


def failed(user=False):
    out = sh("systemctl", *(["--user"] if user else []), "--failed", "--no-legend", "--plain")
    # le app aperte da te sono unità «app-…»: una chiusa male non è un servizio che non parte
    # mcelog legge gli errori dei processori Intel: con un AMD si ferma sempre, e non è un guasto
    return [u for u in (l.split()[0] for l in out.splitlines() if l.strip())
            if not u.startswith("app-") and not (u == "mcelog.service" and "AuthenticAMD" in sh("cat", "/proc/cpuinfo"))]


def unit_states():
    return {u: sh("systemctl", "--user", "is-active", u).strip() for u in MOCHA_UNITS}


def boot_seconds():
    m = re.search(r"=\s*(?:(\d+)min )?([\d.]+)s", sh("systemd-analyze"))
    return (int(m.group(1) or 0) * 60 + float(m.group(2))) if m else None


def versions():
    def rpmq(p):
        v = sh("rpm", "-q", "--qf", "%{VERSION}", p).strip()
        return v if re.fullmatch(r"\d[\w.~^+-]*", v) else ""       # rpm scrive anche i suoi errori: non sono una versione
    rel = ""
    try:
        rel = re.search(r'VERSION_ID=(\S+)', open("/etc/os-release").read()).group(1).strip('"')
    except (OSError, AttributeError):
        pass
    return {"fedora": rel, "plasma": rpmq("plasma-workspace"), "kernel": os.uname().release.split("-")[0]}


def backup_configured():
    try:
        c = json.load(open(os.path.join(HOME, ".config/mochaglass/custodia.json")))
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def run_all():
    st = shutil.disk_usage("/")
    items = [
        disk_health(*read_disk()),
        disk_space(st.total, st.free),
        updates(read_updates()),
        snapshots(read_last_snapshot()),
        services(failed(), failed(user=True)),
        mocha(unit_states()),
        firewall(sh("systemctl", "is-active", "firewalld")),
        backup(backup_configured()),
        boot(boot_seconds()),
        scrub(sh("journalctl", "-u", "btrfs-scrub.service", "-n", "60", "--no-pager", "-o", "cat")),
    ]
    return items


# ------------------------------------------------------------------ comandi
def load_state():
    try:
        with open(STATE) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + ".tmp", "w") as fh:
        json.dump(st, fh, indent=1)
    os.replace(STATE + ".tmp", STATE)


def report():
    st = load_state()
    items = run_all()
    cur = versions()
    out = {"summary": summary(items), "items": items, "versions": cur,
           "changes": st.get("lastChanges", []), "changedAt": st.get("changedAt", 0), "checkedAt": int(time.time()), "notify": notify_enabled()}
    st["last"] = out["summary"]
    save_state(st)
    return out


def notify_enabled():
    try:
        with open(CONFIG) as fh:
            return bool(json.load(fh).get("notify", True))
    except (OSError, ValueError):
        return True


def set_notify(on):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG + ".tmp", "w") as fh:
        json.dump({"notify": bool(on)}, fh)
    os.replace(CONFIG + ".tmp", CONFIG)


def notify(title, body, action_label):
    """Notifica con un pulsante che apre «Salute»."""
    r = subprocess.run(["notify-send", "-a", "Mocha OS", "-i", "preferences-system", "-t", "15000",
                        "--action=open=" + action_label, title, body], capture_output=True, text=True)
    if r.stdout.strip() == "open":
        subprocess.Popen(["setsid", "-f", sys.executable, SALUTE, "salute"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def login():
    st = load_state()
    cur = versions()
    ch = changes(st.get("versions", {}), cur)
    if ch:
        st.update(lastChanges=ch, changedAt=int(time.time()))
    st["versions"] = {**st.get("versions", {}), **{k: v for k, v in cur.items() if v}}
    save_state(st)
    items = run_all()
    bad = [i for i in items if i["state"] == "bad"]
    if not notify_enabled():
        return
    if is_big(ch):
        notify(trad("Benvenuto nel sistema aggiornato"), "\n".join(ch) + trad(".\nApri Salute per vedere che tutto vada bene."),
               trad("Apri Salute"))
    elif bad:
        notify(trad("Il check-up ha trovato un problema"), "\n".join("%s: %s" % (i["title"], i["detail"]) for i in bad),
               trad("Vedi"))


def repair():
    for u in MOCHA_UNITS:
        subprocess.run(["systemctl", "--user", "reset-failed", u], check=False)
        subprocess.run(["systemctl", "--user", "restart", u], check=False)


def main(argv):
    cmd = argv[0] if argv else "report"
    if cmd == "login":
        login()
    elif cmd == "notify" and len(argv) > 1:
        set_notify(argv[1] == "on")
        print("notify=" + ("on" if notify_enabled() else "off"))
    elif cmd == "repair":
        repair()
        print(json.dumps(mocha(unit_states()), ensure_ascii=False))
    else:
        print(json.dumps(report(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
