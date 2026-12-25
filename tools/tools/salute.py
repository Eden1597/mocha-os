"""Salute: come sta il PC in una frase, cosa sistemare e da dove.

  mt.py salute           la finestra
  mt.py salute stato     quello che ha trovato, in JSON

I controlli sono quelli di mochaglass-checkup, più velocità e driver. La finestra non cancella e non installa niente da sola:
«Sistema» fa solo i passi segnati `auto` (riavviare i servizi di Mocha OS, una copia sul disco già collegato).
Pulizia, Perché è lento?, Driver, Custodia e Ripristina si aprono da qui e hanno una freccia per tornare.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import core

CHECKUP = os.path.join(os.path.dirname(core.HERE), "mochaglass-checkup/checkup.py")
STORE = os.path.join(core.HOME, ".local/share/mochaglass-store/store.py")
STRUMENTI = ("pulizia", "lento", "driver", "custodia", "ripristina")
RIQUADRI = ("spazio", "velocita", "copia", "driver", "aggiornamenti", "ripristino")


def _checkup():
    spec = importlib.util.spec_from_file_location("checkup", CHECKUP)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ logica (testata)
def voce(id_, titolo, valore, sotto, stato="ok", apre="", problema="", passo="", auto=False):
    """Un controllo. stato: ok, info (da sapere, non è un problema), warn, bad.
    problema: come lo dice il titolo, se è l'unico. passo: cosa farò. auto: lo faccio io, senza aprire niente."""
    return {"id": id_, "titolo": titolo, "valore": valore, "sotto": sotto, "stato": stato, "apre": apre,
            "problema": problema, "passo": passo, "auto": auto}


def gb(n):
    return "%d GB" % round(n / 1024 ** 3)


def v_spazio(totale, liberi, stato):
    return voce("spazio", "Spazio", gb(liberi), "liberi su " + gb(totale), stato, "pulizia", "Il disco è quasi pieno",
                "Apro Pulizia: scegli tu cosa togliere")


def v_velocita(s):
    """Un momento di lavoro intenso è normale: si vede, ma non è un problema da sistemare."""
    app = next((a for a in s.get("apps", []) if not a.get("system")), None)
    chi = "%s usa il %s" % (app["name"], app["cpuText"]) if app and app.get("cpuText") else ""
    nome = {"ok": "Va bene", "mem": "Memoria piena", "disk": "Disco al lavoro", "gpu": "Video al massimo"}.get(s["kind"], "Al lavoro")
    return voce("velocita", "Velocità", nome, chi or ("nessuna app pesa" if s["kind"] == "ok" else "guarda chi pesa"),
                "ok" if s["kind"] == "ok" else "info", "lento")


def v_copia(c, stato, collegato, adesso):
    if not c.get("disco"):
        return voce("copia", "Copia dei file", "Spenta", "serve un disco esterno", "info", "custodia")
    gg = int((adesso - c["ultima"]) // 86400) if c.get("ultima") else None
    quando = "Mai fatta" if gg is None else "Oggi" if gg < 1 else "Ieri" if gg == 1 else "%d giorni fa" % gg
    if stato == "ok":
        return voce("copia", "Copia dei file", quando, "sul disco «%s»" % c.get("nome", ""), "ok", "custodia")
    vecchia = gg is None or gg > 14
    return voce("copia", "Copia dei file", quando, ("disco collegato" if collegato else "collega il disco") if vecchia else "manca qualche file", stato, "custodia",
                "La copia dei file è vecchia" if gg is not None and vecchia else "Manca la copia dei file" if vecchia else "La copia dei file non è completa",
                "Faccio una copia adesso sul disco collegato" if vecchia and collegato else
                "Collega il disco «%s»: la copia parte da Custodia" % c.get("nome", "") if vecchia else "Apro Custodia: dice quali file non riesce a leggere", vecchia and collegato)


def v_driver(d):
    n = [x for x in d if not x.get("funziona")]
    if not n:
        return voce("driver", "Driver", "Tutti a posto", "1 dispositivo" if len(d) == 1 else "%d dispositivi" % len(d), "ok", "driver")
    # senza una soluzione da proporre resta un'informazione: non c'è niente da sistemare
    pronti = [x for x in n if any(not c.get("installato") for c in x.get("consigli", []))]
    return voce("driver", "Driver", "1 manca" if len(n) == 1 else "%d mancano" % len(n), n[0]["nome"] if len(n) == 1 else "su %d dispositivi" % len(d),
                "warn" if pronti else "info", "driver", "Manca un driver" if len(pronti) == 1 else "Mancano %d driver" % len(pronti),
                "Apro Driver: scegli tu se installare quello che serve")


def in_rete():
    """C'è una strada verso l'esterno?"""
    try:
        with open("/proc/net/route") as f:
            return any(r.split()[1:2] == ["00000000"] for r in f.readlines()[1:])
    except OSError:
        return True


def v_aggiornamenti(u):
    """Ce n'è quasi ogni giorno: sono da sapere, non un problema."""
    if u.get("error"):
        return voce("aggiornamenti", "Aggiornamenti", "Non lo so", "controllo non riuscito" if in_rete() else "manca Internet", "info", "store")
    if u.get("offline"):
        return voce("aggiornamenti", "Aggiornamenti", "Pronti", "si installano al riavvio", "info", "store")
    n = u.get("rpm", 0) + u.get("flatpak", 0)
    if n:
        return voce("aggiornamenti", "Aggiornamenti", "1 pronto" if n == 1 else "%d pronti" % n, "li trovi nello Store", "info", "store")
    return voce("aggiornamenti", "Aggiornamenti", "Tutto aggiornato", "niente da fare", "ok", "store")


def v_ripristino(quando, adesso):
    if not quando:
        return voce("ripristino", "Ripristino", "Nessun punto", "non si torna indietro", "info", "ripristina")
    if quando < 0:
        return voce("ripristino", "Ripristino", "Riservato", "lo gestisce chi amministra il PC", "info", "ripristina")
    gg = int((adesso - quando) // 86400)
    return voce("ripristino", "Ripristino", "Oggi" if gg < 1 else "Ieri" if gg == 1 else "%d giorni fa" % gg, "ultimo punto salvato", "ok", "ripristina")


ALTRI = {"disk": ("Il disco dà segni di stanchezza", "Copia subito i file importanti su un altro disco", "custodia", False),
         "services": ("Qualcosa non è partito", "Riavvia il PC. Se resta così, chiedi a Mocha AI", "", False),
         "mocha": ("Un pezzo di Mocha OS è fermo", "Riavvio i servizi di Mocha OS", "", True),
         "firewall": ("La protezione di rete è spenta", "Riaccendila dal firewall prima di usare reti pubbliche", "", False),
         "boot": ("L'avvio è lento", "Non serve fare niente adesso", "", False),
         "scrub": ("Il controllo del disco ha trovato errori", "Copia subito i file importanti su un altro disco", "custodia", False)}


def v_altro(i):
    problema, passo, apre, auto = ALTRI[i["id"]]
    stato = "info" if i["id"] == "boot" and i["state"] == "warn" else i["state"]
    return voce(i["id"], i["title"], "", i["detail"], stato, apre, problema, passo, auto)


def giudizio(voci, pronto=True):
    """Dalle voci al riquadro in alto: {titolo, sotto, bene, passi, auto, primo}."""
    guai = sorted([v for v in voci if v["stato"] in ("bad", "warn")], key=lambda v: v["stato"] != "bad")
    passi = [{"id": v["id"], "testo": v["passo"], "perche": v["problema"], "apre": v["apre"], "auto": v["auto"]} for v in guai]
    base = {"passi": passi, "auto": sum(p["auto"] for p in passi), "primo": next((p for p in passi if p["apre"]), None), "bene": not guai}
    if not pronto:
        return dict(base, titolo="Controllo il PC…", sotto="Ci vuole qualche secondo.", bene=False, passi=[], auto=0, primo=None)
    if not guai:
        u = next((v for v in voci if v["id"] == "aggiornamenti"), None)
        n = u["valore"].split()[0] if u and u["valore"].split()[-1] in ("pronto", "pronti") else ""
        c = next((v for v in voci if v["id"] == "copia"), None)
        return dict(base, titolo="Tutto a posto", sotto="C'è un aggiornamento da installare quando vuoi." if n == "1" else "Ci sono %s aggiornamenti da installare quando vuoi." % n if n
                    else "Se vuoi stare più tranquillo, accendi la copia dei file." if c and c["valore"] == "Spenta" else "Non c'è niente da fare.")
    if len(guai) == 1:
        return dict(base, titolo=guai[0]["problema"], sotto=guai[0]["passo"] + ".")
    nomi = [v["problema"][0].lower() + v["problema"][1:] for v in guai]
    return dict(base, titolo="%s cose da sistemare" % {2: "Due", 3: "Tre", 4: "Quattro", 5: "Cinque"}.get(len(guai), len(guai)),
                sotto=_frase(nomi))


def _frase(nomi):
    f = " e ".join(nomi) if len(nomi) <= 2 else ", ".join(nomi[:2]) + " e altro"
    return f[0].upper() + f[1:] + "."


# ------------------------------------------------------------------ letture
def controlli():
    """{nome: funzione che dà una voce}. Uno rotto non ferma gli altri."""
    C = _checkup()

    def spazio():
        d = shutil.disk_usage("/")
        return v_spazio(d.total, d.free, C.disk_space(d.total, d.free)["state"])

    def velocita():
        from tools import slow
        s = slow.Sampler()
        time.sleep(0.9)
        return v_velocita(s.sample())

    def copia():
        from tools import custodia
        c = custodia.conf()
        return v_copia(c, C.backup(c)["state"], bool(c.get("disco") and custodia.collegato(c)), time.time())

    def driver():
        from tools import driver as D
        return v_driver(D.panoramica())
    r = {"spazio": spazio, "velocita": velocita, "copia": copia, "driver": driver,
         "ripristino": lambda: v_ripristino(C.read_last_snapshot(), time.time()),
         "aggiornamenti": lambda: v_aggiornamenti(C.read_updates()),
         "disk": lambda: v_altro(C.disk_health(*C.read_disk())),
         "services": lambda: v_altro(C.services(C.failed(), C.failed(user=True))),
         "mocha": lambda: v_altro(C.mocha(C.unit_states())),
         "firewall": lambda: v_altro(C.firewall(C.sh("systemctl", "is-active", "firewalld"))),
         "boot": lambda: v_altro(C.boot(C.boot_seconds())),
         "scrub": lambda: v_altro(C.scrub(C.sh("journalctl", "-u", "btrfs-scrub.service", "-n", "60", "--no-pager", "-o", "cat")))}
    return r


def leggi(quali=None, detto=lambda v: None):
    """Fa i controlli insieme e chiama `detto` a ognuno che finisce. -> le voci."""
    def uno(k, f):
        try:
            v = f()
        except Exception as e:
            print("salute:", k, type(e).__name__, e, file=sys.stderr, flush=True)
            v = voce(k, {"velocita": "Velocità", "copia": "Copia dei file"}.get(k, k.capitalize()), "Non lo so", "controllo non riuscito", "info",
                     {"spazio": "pulizia", "velocita": "lento", "copia": "custodia", "driver": "driver", "aggiornamenti": "store", "ripristino": "ripristina"}.get(k, ""))
        detto(v)
        return v
    c = controlli()
    # la velocità per prima e da sola: gli altri controlli fanno lavorare il processore
    prima = [uno(k, c.pop(k)) for k in ("velocita",) if k in c and (not quali or k in quali)]
    with ThreadPoolExecutor(6) as p:
        return prima + list(p.map(lambda x: uno(*x), [(k, f) for k, f in c.items() if not quali or k in quali]))


def cambiato():
    """Cosa è cambiato con l'ultimo grande aggiornamento, dal check-up all'accesso: {righe, quando}."""
    st = core.load_json(os.path.join(core.HOME, ".local/state/mochaglass-checkup.json"), {})
    q = st.get("changedAt", 0)
    return {"righe": st.get("lastChanges", []), "quando": time.strftime("%d/%m", time.localtime(q)) if q else ""}


# ------------------------------------------------------------------ finestra
def main(cmd, args):
    if args and args[0] == "stato":
        v = leggi()
        print(json.dumps({"giudizio": giudizio(v), "voci": v}, ensure_ascii=False, indent=1))
        return 0
    from PySide6.QtCore import QObject, Signal, Slot

    class Api(QObject):
        voci = Signal("QVariantMap", "QVariantMap")         # {id: voce}, giudizio
        fatto = Signal(str, bool)

        def __init__(self):
            super().__init__()
            self.v, self.giro, self.lock = {}, 0, threading.Lock()

        def _dillo(self):
            # gli aggiornamenti chiedono alla rete e possono tardare: non cambiano il giudizio, quindi non lo tengono fermo
            pronto = all(k in self.v for k in list(RIQUADRI) + list(ALTRI) if k != "aggiornamenti")
            self.voci.emit(dict(self.v), giudizio(list(self.v.values()), pronto))

        def _leggi(self, quali=None):
            with self.lock:
                self.giro += 1
                n = self.giro

            def detto(v):
                with self.lock:
                    if n != self.giro:                       # intanto è partito un controllo nuovo
                        return
                    self.v[v["id"]] = v
                    self._dillo()
            leggi(quali, detto)

        @Slot()
        def carica(self):
            threading.Thread(target=self._leggi, daemon=True).start()

        @Slot(result="QVariantMap")
        def cambiato(self):
            return cambiato()

        @Slot(str)
        def apri(self, cosa):
            """Apre lo strumento al posto di questa finestra (lo Store invece accanto)."""
            if cosa in STRUMENTI:
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), cosa], env=dict(os.environ, MOCHA_DA="salute"), start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif cosa == "store":
                subprocess.Popen([sys.executable, STORE], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        @Slot()
        def sistema(self):
            """Solo i passi che non chiedono scelte e non tolgono niente."""
            passi = [p for p in giudizio(list(self.v.values()))["passi"] if p["auto"]]

            def lavora():
                bene = True
                for p in passi:
                    try:
                        if p["id"] == "mocha":
                            _checkup().repair()
                        elif p["id"] == "copia":
                            r = subprocess.run([sys.executable, os.path.join(core.HERE, "mt.py"), "custodia", "copia"], capture_output=True, text=True)
                            bene = bene and r.returncode == 0
                    except (OSError, subprocess.SubprocessError):
                        bene = False
                self._leggi([p["id"] for p in passi])
                self.fatto.emit("Fatto" if bene else "Un passo non è riuscito: aprilo dal suo riquadro", bene)
            threading.Thread(target=lavora, daemon=True).start()

    return core.run("Salute", Api())
