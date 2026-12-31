"""Chi usa la rete: byte per programma, dai contatori che il kernel tiene per ogni connessione (scheda di «Perché è lento?»).

Si vedono le connessioni TCP. Le altre (alcuni giochi, chiamate, video via QUIC) non hanno un contatore per programma:
la differenza col totale della scheda di rete compare come «Altro», non si nasconde.
"""
import os
import re
import subprocess
import time

from tools import slow
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

_CHI = re.compile(r'\("((?:[^"\\]|\\.)*)",pid=(\d+),fd=\d+\)')


def leggi_ss(testo):
    """Uscita di «ss -tinpHO» -> {connessione: (programma, pid, ricevuti, inviati)}, senza quelle interne al PC."""
    out = {}
    for r in testo.splitlines():
        p = r.split()
        if len(p) < 5 or p[0] in ("LISTEN", "TIME-WAIT"):
            continue
        da, a = p[3], p[4]
        if a.startswith(("127.", "[::1]", "[::ffff:127.")):
            continue
        g = re.search(r"bytes_received:(\d+)", r)
        s = re.search(r"bytes_acked:(\d+)", r)
        chi = _CHI.search(r)
        out[da + ">" + a] = (chi.group(1) if chi else "", int(chi.group(2)) if chi else 0,
                             int(g.group(1)) if g else 0, int(s.group(1)) if s else 0)
    return out


def schede(rotte, dev):
    """Totale (ricevuti, inviati) delle schede da cui si esce su Internet."""
    fuori = {r.split()[0] for r in rotte.splitlines()[1:] if len(r.split()) > 7 and r.split()[1] == "00000000"}
    giu = su = 0
    for r in dev.splitlines():
        nome, due, resto = r.partition(":")
        if due and nome.strip() in fuori:
            v = resto.split()
            giu, su = giu + int(v[0]), su + int(v[8])
    return giu, su


def somma(prima, ora, dt):
    """Velocità per pid (byte al secondo) fra due letture. Una connessione nuova conta da zero: è nata nel frattempo."""
    out = {}
    for k, (nome, pid, g, s) in ora.items():
        vecchia = prima.get(k)
        pg, ps = (vecchia[2], vecchia[3]) if vecchia and vecchia[2] <= g and vecchia[3] <= s else (0, 0)
        v = out.setdefault(pid, {"comm": nome, "giu": 0.0, "su": 0.0})
        v["giu"] += (g - pg) / dt
        v["su"] += (s - ps) / dt
    return out


def dillo(b):
    if b < 1000:
        return ""
    return ("%.1f MB/s" % (b / 1e6)).replace(".", ",") if b >= 1e6 else "%d KB/s" % (b / 1e3)


class Contatore:
    def __init__(self):
        self.prima, self.tot, self.t, self.sessione = None, None, 0.0, {}

    def _ora(self):
        try:
            t = subprocess.run(["ss", "-tinpHO"], capture_output=True, text=True, timeout=5, errors="replace").stdout
        except (OSError, subprocess.SubprocessError):
            t = ""
        return leggi_ss(t), schede(slow.read("/proc/net/route"), slow.read("/proc/net/dev")), time.monotonic()

    def leggi(self):
        ora, tot, t = self._ora()
        prima, ptot, pt = self.prima, self.tot, self.t
        self.prima, self.tot, self.t = ora, tot, t
        if prima is None:
            return None
        dt = max(0.2, t - pt)
        app = {}
        for pid, v in somma(prima, ora, dt).items():
            cmd = slow.read("/proc/%d/cmdline" % pid) if pid else ""
            nome = slow.nice_name(v["comm"], cmd) if pid else trad("Sistema")
            nome = re.sub(r" \(una scheda\)$", "", nome)
            try:
                mio = bool(pid) and os.stat("/proc/%d" % pid).st_uid == slow.ME
            except OSError:
                mio = False
            a = app.setdefault(nome, {"name": nome, "giu": 0.0, "su": 0.0, "pids": [], "icon": slow.icon_for(v["comm"], cmd) if pid else "computer",
                                      "system": False, "stopped": True})
            a["giu"] += v["giu"]
            a["su"] += v["su"]
            if pid:
                a["pids"].append(pid)
                a["stopped"] = a["stopped"] and ") T " in slow.read("/proc/%d/stat" % pid)
            a["system"] = a["system"] or not mio or v["comm"] in slow.SYSTEM or nome == "Mocha OS"
        giu, su = max(0.0, (tot[0] - ptot[0]) / dt), max(0.0, (tot[1] - ptot[1]) / dt)
        resto = max(0.0, giu - sum(a["giu"] for a in app.values()))
        rsu = max(0.0, su - sum(a["su"] for a in app.values()))
        # intestazioni e piccoli ritardi fra le due letture non sono «altro»
        if resto + rsu > max(30_000, (giu + su) * 0.12):
            app["\0altro"] = {"name": trad("Altro"), "giu": resto, "su": rsu, "pids": [], "icon": "network-wired", "system": True, "stopped": False, "altro": True}
        for a in app.values():
            q = self.sessione.setdefault(a["name"], [0.0, 0.0])
            q[0] += a["giu"] * dt
            q[1] += a["su"] * dt
            a["tot"] = sum(q)
        lst = sorted(app.values(), key=lambda a: (-(a["giu"] + a["su"]), -a["tot"]))
        vivi = [a for a in lst if a["giu"] + a["su"] >= 1000 or a["tot"] >= 50_000 or (a["stopped"] and a["pids"])][:9]
        cima = max([a["giu"] + a["su"] for a in vivi] or [1]) or 1
        for a in vivi:
            a["share"] = (a["giu"] + a["su"]) / cima
            a["giuText"], a["suText"], a["totText"] = dillo(a["giu"]), dillo(a["su"]), peso(a["tot"])
        return {"giu": dillo(giu) or "0 KB/s", "su": dillo(su) or "0 KB/s", "frase": frase(vivi, giu, su), "apps": vivi}


def peso(b):
    for u, d in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if b >= d:
            return ("%.1f %s" % (b / d, u)).replace(".", ",") if u != "KB" else "%d KB" % (b / d)
    return ""


def frase(app, giu, su):
    if giu + su < 100_000 or not app:
        return trad("La rete è tranquilla")
    a = app[0]
    if a.get("altro"):
        return trad("Qualcuno usa la rete, ma non so dire chi")
    return a["name"] + (trad(" sta scaricando") if a["giu"] >= a["su"] else trad(" sta inviando dati"))
