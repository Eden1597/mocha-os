"""Pagine di Impostazioni scritte da Mocha OS al posto dei moduli di KDE.

Una pagina è una funzione che riceve un Costruttore e aggiunge righe già pronte: titolo, valore e cosa fare quando
cambia. Il disegno è uno solo (qml/Pagina.qml), quindi una pagina nuova non richiede QML:

    @pagina("kcm_mouse", "Mouse", "Velocità e pulsanti")
    def mouse(b):
        b.sezione("Movimento")
        b.interruttore("inverti", "Scorrimento inverso", "", valore, lambda v: conf.scrivi(…))

Le preferenze restano quelle di KDE, negli stessi file: chi apre la pagina di KDE trova gli stessi valori.
"""
import os
import re
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import misura, trad  # noqa: E402

PAGINE = {}


class Errore(Exception):
    """Messaggio da mostrare così com'è: dice anche come rimediare."""


def pagina(ident, titolo, sotto, ogni=0, cerca="", completa=True):
    """ogni: secondi fra una rilettura e l'altra (0 = mai). cerca: testo del campo di ricerca della pagina.
    completa: in fondo c'è il collegamento alla pagina di KDE, per le regolazioni rare."""
    def registra(f):
        PAGINE[ident] = {"id": ident, "titolo": titolo, "sotto": sotto, "f": f, "ogni": ogni, "cerca": cerca, "completa": completa}
        return f
    return registra


class Costruttore:
    def __init__(self, cerca=""):
        self.sezioni, self.az, self.cerca = [], {}, cerca

    def sezione(self, titolo="", nota=""):
        self.sezioni.append({"titolo": titolo, "nota": nota, "righe": []})

    def _riga(self, tipo, ident, titolo, sotto, fai, **k):
        r = dict({"tipo": tipo, "id": ident, "titolo": titolo, "sotto": sotto or ""}, **k)
        if fai:
            self.az[ident] = fai
        if not self.sezioni:
            self.sezione()
        self.sezioni[-1]["righe"].append(r)
        return r

    def interruttore(self, ident, titolo, sotto, valore, fai, **k):
        return self._riga("interruttore", ident, titolo, sotto, fai, valore=bool(valore), **k)

    def scelta(self, ident, titolo, sotto, valore, opzioni, fai, **k):
        """opzioni: [(valore, testo)]. Un valore che non è in elenco si mostra com'è, senza cambiarlo."""
        op = [{"v": str(v), "t": t} for v, t in opzioni]
        if str(valore) not in [o["v"] for o in op]:
            op.insert(0, {"v": str(valore), "t": k.pop("ignoto", "") or (trad("Personalizzato (%s)") % valore if str(valore) else trad("Non scelto"))})
        k.pop("ignoto", None)
        return self._riga("scelta", ident, titolo, sotto, fai, valore=str(valore), opzioni=op, **k)

    def cursore(self, ident, titolo, sotto, valore, minimo, massimo, passo, fai, unita="", **k):
        return self._riga("cursore", ident, titolo, sotto, fai, valore=valore, min=minimo, max=massimo, passo=passo, unita=unita, **k)

    def testo(self, ident, titolo, sotto, valore, fai, esempio="", segreto=False, bottone="", **k):
        return self._riga("testo", ident, titolo, sotto, fai, valore=valore or "", esempio=esempio, segreto=segreto, bottone=bottone or trad("Salva"), **k)

    def info(self, titolo, valore, sotto="", **k):
        return self._riga("info", "", titolo, sotto, None, valore=str(valore), **k)

    def voce(self, ident, titolo, sotto="", icona="", azioni=(), dettagli=None, **k):
        """azioni: [(nome, testo, funzione, {"pericolo": True, "conferma": True o una frase, "scelto": True})].
        dettagli: funzione che riceve un Costruttore e aggiunge le righe che si aprono sotto la voce."""
        lista = []
        for a in azioni:
            nome, testo, fai = a[:3]
            opz = a[3] if len(a) > 3 else {}
            self.az[ident + "/" + nome] = fai
            lista.append(dict({"id": ident + "/" + nome, "testo": testo}, **opz))
        dentro = []
        if dettagli:
            c = Costruttore()
            c.sezione()
            dettagli(c)
            for s in c.sezioni:
                for r in s["righe"]:
                    if r["id"]:
                        r["id"] = ident + ">" + r["id"]
                    for x in r.get("azioni", []):
                        x["id"] = ident + ">" + x["id"]
                    dentro.append(r)
            self.az.update({ident + ">" + k: v for k, v in c.az.items()})
        return self._riga("voce", ident, titolo, sotto, None, icona=icona, azioni=lista, dettagli=dentro, **k)


# ------------------------------------------------------------------ comandi
def sh(*cmd, timeout=8, ingresso=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=ingresso, env=dict(os.environ, LC_ALL="C.UTF-8"))
        return r.stdout.rstrip("\n")
    except (OSError, subprocess.SubprocessError):
        return ""


def fai(*cmd, timeout=40, errore=trad("Non ci sono riuscito"), ingresso=None):
    """Come sh, ma se il comando non riesce lo dice."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=ingresso, env=dict(os.environ, LC_ALL="C.UTF-8"))
    except (OSError, subprocess.SubprocessError):
        raise Errore(errore + ".")
    if r.returncode:
        if re.search(r"not authorized|dismissed|Authorization|authentication", r.stderr or "", re.I):
            raise Errore(trad("Annullato: serviva la password."))
        raise Errore(errore + ".")
    return r.stdout.rstrip("\n")


# ------------------------------------------------------------------ preferenze di KDE
def cartella_conf():
    return os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")


def leggi_ini(testo):
    """{(gruppo, …): {chiave: valore}}; le chiavi tradotte ([it]) si saltano, i segni [$e] e [$i] si tolgono."""
    out, g = {}, ()
    for riga in testo.splitlines():
        riga = riga.strip()
        if riga.startswith("[") and riga.endswith("]"):
            g = tuple(x for x in riga[1:-1].split("][") if not x.startswith("$"))
            out.setdefault(g, {})
        elif "=" in riga and not riga.startswith("#"):
            k, v = riga.split("=", 1)
            m = re.match(r"^(.*?)((?:\[[^\]]*\])*)$", k.strip())
            segni = re.findall(r"\[([^\]]*)\]", m.group(2))
            if any(not s.startswith("$") for s in segni):
                continue
            if any(s.startswith("$d") for s in segni):
                out.setdefault(g, {}).pop(m.group(1), None)
                continue
            v = v.strip()
            v = re.sub(r"\\([snt\\])", lambda x: {"s": " ", "n": "\n", "t": "\t", "\\": "\\"}[x.group(1)], v)
            if any("e" in s for s in segni):
                v = os.path.expandvars(v)
            out.setdefault(g, {})[m.group(1)] = v
    return out


class Conf:
    """Un file di KDE: prima quello dell'utente, poi i predefiniti. Si rilegge a ogni pagina, perché altri lo cambiano."""
    def __init__(self, nome):
        self.nome, self.strati = nome, []
        # le stesse cartelle di KDE: un valore uguale al predefinito di sistema non viene scritto nel file dell'utente
        for d in [cartella_conf(), os.path.join(cartella_conf(), "kdedefaults")] + [x for x in (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":") if x]:
            try:
                with open(os.path.join(d, nome), encoding="utf-8", errors="replace") as fh:
                    self.strati.append(leggi_ini(fh.read()))
            except OSError:
                pass

    def leggi(self, gruppo, chiave, predefinito=""):
        g = (gruppo,) if isinstance(gruppo, str) else tuple(gruppo)
        for s in self.strati:
            if chiave in s.get(g, {}):
                return s[g][chiave]
        return predefinito

    def si(self, gruppo, chiave, predefinito=False):
        v = self.leggi(gruppo, chiave, None)
        return predefinito if v is None else v.lower() in ("true", "1", "yes", "on")

    def numero(self, gruppo, chiave, predefinito=0.0):
        try:
            return float(self.leggi(gruppo, chiave, predefinito))
        except (TypeError, ValueError):
            return float(predefinito)

    def intero(self, gruppo, chiave, predefinito=0):
        return int(self.numero(gruppo, chiave, predefinito))


def scrivi(nome, gruppo, chiave, valore, tipo=None):
    """Scrive come farebbe KDE e avvisa i programmi aperti (--notify). valore None = torna al predefinito."""
    cmd = ["kwriteconfig6", "--notify", "--file", nome]
    for g in ((gruppo,) if isinstance(gruppo, str) else gruppo):
        cmd += ["--group", g]
    cmd += ["--key", chiave]
    if valore is None:
        cmd += ["--delete", ""]
    elif isinstance(valore, bool):
        cmd += ["--type", "bool", "true" if valore else "false"]
    else:
        if isinstance(valore, float):
            valore = "%g" % valore
        cmd += (["--type", tipo] if tipo else []) + ["--", str(valore)]
    fai(*cmd, errore=trad("Non riesco a salvare la preferenza"))


def kwin():
    """KWin rilegge le sue preferenze."""
    bus("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")


def bus(dest, percorso, interfaccia, metodo, firma="", valori=(), sistema=False, attesa=8000, risposta=False):
    """Chiamata D-Bus. Con risposta=True dà il risultato (tupla) o solleva Errore; altrimenti gli errori si ignorano."""
    from gi.repository import Gio, GLib
    try:
        c = Gio.bus_get_sync(Gio.BusType.SYSTEM if sistema else Gio.BusType.SESSION, None)
        r = c.call_sync(dest, percorso, interfaccia, metodo, GLib.Variant("(" + firma + ")", tuple(valori)) if firma else None,
                        None, Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, attesa, None)
        return r.unpack() if r else ()
    except GLib.Error as e:
        if risposta:
            t = e.message or ""
            if re.search(r"NotAuthorized|not authorized|PermissionDenied|dismissed|AuthenticationFailed", t):
                raise Errore(trad("Annullato: serviva la password."))
            raise Errore(re.sub(r"^GDBus\.Error:[\w.]+: ", "", t) or trad("Il servizio non risponde."))
        return None


def proprieta(dest, percorso, interfaccia, sistema=False):
    r = bus(dest, percorso, "org.freedesktop.DBus.Properties", "GetAll", "s", (interfaccia,), sistema=sistema)
    return r[0] if r else {}


def metti(dest, percorso, interfaccia, nome, firma, valore, sistema=False):
    from gi.repository import GLib
    bus(dest, percorso, "org.freedesktop.DBus.Properties", "Set", "ssv", (interfaccia, nome, GLib.Variant(firma, valore)), sistema=sistema, risposta=True)


def segnale(percorso, interfaccia, nome):
    from gi.repository import Gio, GLib
    try:
        c = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        c.emit_signal(None, percorso, interfaccia, nome, None)
        c.flush_sync(None)
    except GLib.Error:
        pass


def minuti(sec):
    sec = int(sec)
    if sec < 60:
        return trad("%d secondi") % sec
    m = sec // 60
    if m < 60:
        return trad("1 minuto") if m == 1 else trad("%d minuti") % m
    return trad("1 ora") if m == 60 else (trad("%d ore") % (m // 60) if m % 60 == 0 else trad("%d h %02d min") % (m // 60, m % 60))


def dimensione(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return misura(("%.0f %s" if u in ("B", "KB", "MB") else "%.1f %s") % (n, u))
        n /= 1024
