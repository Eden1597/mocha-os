"""Acqua e pause: due promemoria gentili, spenti finché non li accendi.

  mt.py benessere               la finestra per accenderli e scegliere i tempi
  mt.py benessere interruttore  li spegne, o riaccende quelli di prima (riquadro nelle Impostazioni rapide)
  mt.py benessere servizio      il servizio in sottofondo: gira solo se almeno un promemoria è acceso

Da dove vengono i tempi iniziali:
- Acqua, un bicchiere ogni 90 minuti dalle 9 alle 21. Il servizio sanitario inglese (NHS) consiglia 6-8 bicchieri o
  tazze di liquidi al giorno, tè e caffè compresi: è una quantità, non un intervallo. L'intervallo l'abbiamo ricavato
  noi: 12 ore diviso 8 bicchieri = 90 minuti.
- Pausa, ogni 60 minuti davanti al PC, di almeno 5. L'ente inglese per la sicurezza sul lavoro (HSE) scrive che 5-10
  minuti ogni ora sono meglio di 20 ogni due. In Italia il minimo di legge è 15 minuti ogni 120 (d.lgs. 81/2008, art. 175).

Che cosa guarda per non disturbare: Non disturbare, schermo bloccato, modalità Gioco e Presentazione, un programma che
tiene acceso lo schermo (i video), una finestra a schermo intero. Che cosa salva: solo i conteggi di oggi. Non legge
quale programma usi e non manda niente fuori dal PC.
"""
import datetime
import json
import os
import subprocess
import sys
import time

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

CONF = os.path.join(core.CONF, "benessere.json")
DIR = os.path.join(core.HOME, ".local/state/mochaglass-benessere")
STATO = os.path.join(DIR, "stato.json")
BREVE = os.path.join(DIR, "breve")           # due righe per le Impostazioni rapide, senza lanciare processi
MODO = os.path.join(core.HOME, ".local/state/mochaglass-mode.json")
UNITA = "mochaglass-benessere.service"
NOME = "org.cristiano.MochaBenessere"
VIA = "/org/cristiano/MochaBenessere"
PASSO = 15                # secondi tra due controlli
FERMO = 60                # mouse e tastiera fermi da un minuto: il tempo al PC non si conta più
DISTANZA = 3 * 60         # tra un avviso e l'altro
IGNORATA = 30 * 60        # una pausa ignorata si ripropone dopo mezz'ora, non prima
AVVIO = 5 * 60            # niente avvisi appena acceso il PC

PREDEFINITI = {
    "acqua": {"attivo": False, "ogni": 90, "dalle": 9, "alle": 21, "rimanda": 10},
    "pausa": {"attivo": False, "ogni": 60, "dalle": 0, "alle": 0, "rimanda": 10, "durata": 5},     # 0-0: tutto il giorno
    "suono": True,
    "ultimi": [],         # quali erano accesi, per il riquadro
}
LIMITI = {"ogni": (15, 240), "dalle": (0, 23), "alle": (0, 23), "rimanda": (5, 60), "durata": (3, 30)}


# ------------------------------------------------------------------ logica (testata)
def pulita(d):
    """La configurazione con i valori mancanti o fuori misura rimessi a posto."""
    d = d if isinstance(d, dict) else {}
    out = {"suono": bool(d.get("suono", True)),
           "ultimi": [t for t in ("acqua", "pausa") if isinstance(d.get("ultimi"), list) and t in d["ultimi"]]}
    for t in ("acqua", "pausa"):
        mio = d.get(t) if isinstance(d.get(t), dict) else {}
        out[t] = {}
        for k, v in PREDEFINITI[t].items():
            x = mio.get(k, v)
            if k == "attivo":
                out[t][k] = x is True
            elif isinstance(x, (int, float)) and not isinstance(x, bool):
                out[t][k] = int(min(LIMITI[k][1], max(LIMITI[k][0], x)))
            else:
                out[t][k] = v
    return out


def accesi(conf):
    return [t for t in ("acqua", "pausa") if conf[t]["attivo"]]


def interruttore(conf):
    """Il riquadro: spegne tutto, o riaccende quelli di prima. None = non ha mai scelto, va aperta la finestra."""
    c = pulita(conf)
    ora = accesi(c)
    if ora:
        c["ultimi"] = ora
        for t in ora:
            c[t]["attivo"] = False
        return c
    if not c["ultimi"]:
        return None
    for t in c["ultimi"]:
        c[t]["attivo"] = True
    return c


def inizio_orario(ora, dalle, alle):
    """Da quando siamo dentro l'orario scelto (secondi), o None se siamo fuori. Uguali = tutto il giorno."""
    if dalle == alle:
        return 0
    d = datetime.datetime.fromtimestamp(ora)
    da = d.replace(hour=dalle, minute=0, second=0, microsecond=0)
    if dalle < alle:
        return da.timestamp() if dalle <= d.hour < alle else None
    if d.hour >= dalle:                     # a cavallo della mezzanotte
        return da.timestamp()
    return (da - datetime.timedelta(days=1)).timestamp() if d.hour < alle else None


def tra(secondi):
    m = max(1, int(-(-secondi // 60)))
    if m == 1:
        return trad("tra un minuto")
    if m < 60:
        return trad("tra %d minuti") % m
    h, r = divmod(m, 60)
    return trad("tra ") + (trad("un'ora") if h == 1 else trad("%d ore") % h) + (trad(" e %d min") % r if r else "")


class Motore:
    """Decide quando è il momento. Non sa niente di finestre e notifiche: riceve l'ora e se sei al PC."""

    def __init__(self, conf, stato=None, ora=0.0):
        self.conf = pulita(conf)
        s = stato if isinstance(stato, dict) else {}

        def n(k, v=0):
            x = s.get(k, v)
            return x if isinstance(x, (int, float)) and not isinstance(x, bool) else v
        self.giorno = s.get("giorno", "")
        self.bicchieri, self.pause = int(n("bicchieri")), int(n("pause"))
        self.acqua_da = min(n("acqua_da", ora), ora)
        self.usati, self.pausa_dopo = max(0, n("usati")), min(n("pausa_dopo"), ora + IGNORATA)
        if ora - n("salvato") >= self.conf["pausa"]["durata"] * 60:      # il PC era spento: la pausa c'è già stata
            self.usati, self.pausa_dopo = 0, 0
        self.zitto_fino = ora + AVVIO
        self.ora = ora
        self.oggi(ora)

    def salva(self):
        return {"giorno": self.giorno, "bicchieri": self.bicchieri, "pause": self.pause, "acqua_da": int(self.acqua_da),
                "usati": int(self.usati), "pausa_dopo": int(self.pausa_dopo), "salvato": int(self.ora)}

    def oggi(self, ora):
        g = time.strftime("%Y-%m-%d", time.localtime(ora))
        if g != self.giorno:
            self.giorno, self.bicchieri, self.pause = g, 0, 0

    def configura(self, conf, ora):
        prima, self.conf = self.conf, pulita(conf)
        if self.conf["acqua"]["attivo"] and not prima["acqua"]["attivo"]:
            self.acqua_da = ora             # appena acceso: il primo avviso dopo un intervallo intero
        if self.conf["pausa"]["attivo"] and not prima["pausa"]["attivo"]:
            self.usati, self.pausa_dopo = 0, 0

    def passo(self, ora, al_pc, lontano=0.0, guarda=False):
        """Un giro. al_pc: mouse o tastiera usati da poco. lontano: secondi di assenza vera (o schermo bloccato).
        guarda: fermo ma davanti a un video o a un gioco: il tempo non si conta e non si azzera.
        Dice True se una pausa è finita proprio adesso."""
        dt, self.ora = ora - self.ora, ora
        ieri = self.giorno
        self.oggi(ora)
        durata = self.conf["pausa"]["durata"] * 60
        if dt < 0:                          # orologio spostato indietro
            self.acqua_da, self.pausa_dopo = min(self.acqua_da, ora), 0
            return False
        if dt > PASSO * 4:                  # il PC dormiva
            lontano, guarda, dt = max(lontano, dt), False, 0
            self.zitto_fino = max(self.zitto_fino, ora + AVVIO)     # niente avvisi appena lo riapri
        if lontano >= durata and not guarda:
            finita = self.usati >= 10 * 60          # sotto i 10 minuti non c'era niente da interrompere
            if finita and self.conf["pausa"]["attivo"] and ieri == self.giorno:     # la notte non è una pausa di oggi
                self.pause += 1
            self.usati, self.pausa_dopo = 0, 0
            return finita
        if al_pc:
            self.usati += dt
        return False

    def manca(self, tipo, ora):
        """Secondi al prossimo avviso (0 = adesso); None se è spento o fuori orario."""
        c = self.conf[tipo]
        inizio = inizio_orario(ora, c["dalle"], c["alle"])
        if not c["attivo"] or inizio is None:
            return None
        if tipo == "acqua":
            return max(0, max(self.acqua_da, inizio) + c["ogni"] * 60 - ora)
        return max(0, c["ogni"] * 60 - self.usati, self.pausa_dopo - ora)

    def tocca(self, ora):
        """Quale promemoria va mostrato adesso, uno alla volta: prima la pausa."""
        if ora < self.zitto_fino:
            return None
        for t in ("pausa", "acqua"):
            if self.manca(t, ora) == 0:
                return t
        return None

    def mostrato(self, tipo, ora):
        self.zitto_fino = ora + DISTANZA
        if tipo == "acqua":
            self.acqua_da = ora             # ignorato: se ne riparla al prossimo giro
        else:
            self.pausa_dopo = ora + IGNORATA

    def fatto(self, tipo, ora):
        if tipo == "acqua":
            self.acqua_da, self.bicchieri = ora, self.bicchieri + 1
        else:
            self.usati, self.pausa_dopo, self.pause = 0, 0, self.pause + 1

    def rimanda(self, tipo, ora):
        c = self.conf[tipo]
        if tipo == "acqua":
            self.acqua_da = ora - (c["ogni"] - c["rimanda"]) * 60
        else:
            self.pausa_dopo = ora + c["rimanda"] * 60

    def frase(self, tipo, ora, motivo="", misura=True):
        """Lo stato di un promemoria, per la finestra."""
        c = self.conf[tipo]
        if not c["attivo"]:
            return trad("Spento")
        m = self.manca(tipo, ora)
        if m is None:
            return trad("Riprende alle %d") % c["dalle"]
        if tipo == "pausa" and not misura:
            return trad("Non riesco a misurare il tempo al PC. Esci dalla sessione e rientra.")
        if m == 0:
            return trad("Aspetto: ") + motivo if motivo else trad("Tra poco")
        if tipo == "pausa" and self.pausa_dopo - ora < c["ogni"] * 60 - self.usati:
            return trad("Al PC da %d min. Prossima %s d'uso") % (self.usati // 60, tra(m))
        return (trad("Prossima ") if tipo == "pausa" else trad("Prossimo ")) + tra(m)

    def breve(self, ora):
        """La riga del riquadro nelle Impostazioni rapide."""
        a = accesi(self.conf)
        if not a:
            return trad("Spenti")
        vicini = [(self.manca(t, ora), t) for t in a if self.manca(t, ora) is not None]
        if not vicini:
            return trad("Fuori orario")
        m, t = min(vicini)
        nome = trad("Acqua") if t == "acqua" else trad("Pausa")
        return nome + trad(" tra poco") if m == 0 else trad("%s tra %d min") % (nome, -(-m // 60))


TESTI = {
    "acqua": (trad("Un bicchiere d'acqua?"), trad("Se ti va, è un buon momento.")),
    "pausa": (trad("Ti alzi un momento?"), trad("Sei al PC da %s. Fai due passi e guarda lontano.")),
}


def testo_avviso(tipo, usati):
    m = max(1, int(usati // 60))
    t = TESTI[tipo][1]
    return t % (trad("un minuto") if m == 1 else trad("%d minuti") % m) if "%s" in t else t


def scrivi_breve(testo, acceso):
    os.makedirs(DIR, exist_ok=True)
    nuovo = "ben=%s\nbent=%s\n" % ("on" if acceso else "off", testo)
    try:
        if open(BREVE).read() == nuovo:
            return
    except OSError:
        pass
    with open(BREVE + ".tmp", "w") as fh:
        fh.write(nuovo)
    os.replace(BREVE + ".tmp", BREVE)


def applica(conf):
    """Salva la scelta e accende o spegne il servizio. Torna "" o una frase per chi guarda."""
    conf = pulita(conf)
    if accesi(conf):
        conf["ultimi"] = accesi(conf)
        if not accesi(pulita(core.load_json(CONF, {}))):        # il servizio era fermo: il tempo passato da spento non conta
            s = core.load_json(STATO, {})
            core.save_json(STATO, dict(s if isinstance(s, dict) else {}, acqua_da=int(time.time()), usati=0, pausa_dopo=0))
    core.save_json(CONF, conf)
    si = bool(accesi(conf))
    if not si:
        scrivi_breve(trad("Spenti"), False)
    r = subprocess.run(["systemctl", "--user", "enable" if si else "disable", "--now", UNITA], capture_output=True, text=True)
    if r.returncode:
        print("benessere:", r.stderr.strip(), file=sys.stderr)
        return trad("Non riesco ad accendere i promemoria. Esci dalla sessione, rientra e riprova.") if si else \
            trad("Non riesco a spegnerli. Esci dalla sessione e rientra.")
    return ""


# ------------------------------------------------------------------ servizio
IFACE = """<node><interface name="%s">
  <method name="Stato"><arg type="s" name="json" direction="out"/></method>
  <method name="Fatto"><arg type="s" name="tipo" direction="in"/></method>
  <method name="Rimanda"><arg type="s" name="tipo" direction="in"/></method>
  <method name="Prova"><arg type="s" name="tipo" direction="in"/><arg type="s" name="esito" direction="out"/></method>
  <method name="Schermo"><arg type="b" name="intero" direction="in"/></method>
</interface></node>""" % NOME

# KWin risponde soltanto sì o no: nessun nome di finestra arriva qui
INTERO_JS = """let si = false;
for (const w of workspace.windowList())
    if (w.fullScreen && !w.minimized && !w.desktopWindow && (w.onAllDesktops || w.desktops.indexOf(workspace.currentDesktop) >= 0)) si = true;
callDBus("%s", "%s", "%s", "Schermo", si);
""" % (NOME, VIA, NOME)


def servizio():
    from gi.repository import Gio, GLib
    sys.path.insert(0, os.path.join(core.HOME, ".local/share/mochaglass-auto"))
    from idle import IdleWatcher
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    def chiedi(dest, via, iface, metodo, arg=None):
        return bus.call_sync(dest, via, iface, metodo, arg, None, Gio.DBusCallFlags.NO_AUTO_START, 1500, None).unpack()

    def vero(*a):
        try:
            return bool(chiedi(*a)[0])
        except GLib.Error:
            return False

    class Servizio:
        def __init__(self):
            ora = time.time()
            self.letta = None
            self.m = Motore(core.load_json(CONF, {}), core.load_json(STATO, {}), ora)
            self.motivo, self.salvato = "", 0
            self.fermo_da = None            # orologio monotono: da quando mouse e tastiera sono fermi
            self.guardava = 0.0
            self.note = {}                  # tipo -> id della notifica; resta anche dopo, perché si può rispondere dalla cronologia
            self.attesa = None              # promemoria che aspetta la risposta di KWin
            self.idle = IdleWatcher(FERMO * 1000, self.su_idle)
            self.idle.start()
            bus.signal_subscribe("org.freedesktop.Notifications", "org.freedesktop.Notifications", "ActionInvoked",
                                 "/org/freedesktop/Notifications", None, 0, self.su_azione)
            GLib.timeout_add_seconds(PASSO, self.giro)
            self.giro()

        def su_idle(self, fermo):           # dal thread di Wayland
            self.fermo_da = time.monotonic() - FERMO if fermo else None

        # --- quando stare zitti
        def video(self):
            return vero("org.kde.Solid.PowerManagement.PolicyAgent", "/org/kde/Solid/PowerManagement/PolicyAgent",
                        "org.kde.Solid.PowerManagement.PolicyAgent", "HasInhibition", GLib.Variant("(u)", (4,)))

        def modo(self):
            return core.load_json(MODO, {}).get("mode", "")

        def silenzio(self):
            """Il motivo per aspettare, o "". Lo schermo intero si chiede a parte, perché KWin risponde dopo."""
            if vero("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver", "GetActive"):
                return trad("schermo bloccato")
            if self.fermo_da is not None:
                return trad("sei lontano dal PC")
            if vero("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.DBus.Properties",
                    "Get", GLib.Variant("(ss)", ("org.freedesktop.Notifications", "Inhibited"))):
                return trad("Non disturbare è acceso")
            if self.modo() == "gioco":
                return trad("stai giocando")
            if self.modo() == "presentazione":
                return trad("stai presentando")
            return trad("c'è un video") if self.video() else ""

        def chiedi_schermo(self):
            p = os.path.join(DIR, "schermo.js")
            with open(p, "w") as fh:
                fh.write(INTERO_JS)
            q = ("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting")
            try:
                chiedi(*q, "unloadScript", GLib.Variant("(s)", (UNITA,)))
                n = chiedi(*q, "loadScript", GLib.Variant("(ss)", (p, UNITA)))[0]
                if n < 0:
                    raise OSError(trad("KWin non carica lo script"))
                chiedi("org.kde.KWin", "/Scripting/Script%d" % n, "org.kde.kwin.Script", "run")
            except (GLib.Error, OSError) as e:
                print("benessere: schermo intero non verificato:", e, file=sys.stderr, flush=True)
                self.attesa = None
                self.motivo = trad("non so se c'è qualcosa a schermo intero")

        def togli_script(self):
            try:
                chiedi("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", GLib.Variant("(s)", (UNITA,)))
            except GLib.Error:
                pass
            return False

        def schermo(self, intero):
            t, self.attesa = self.attesa, None
            GLib.idle_add(self.togli_script)
            ora = time.time()
            if t is None:
                return
            self.motivo = trad("c'è qualcosa a schermo intero") if intero else ""
            if not intero and self.m.tocca(ora) == t:
                self.m.mostrato(t, ora)
                self.avvisa(t)
                self.scrivi()

        # --- il giro
        def giro(self):
            try:
                self.un_giro()
            except Exception as e:          # un errore di un giro non spegne il servizio
                print("benessere:", type(e).__name__, e, file=sys.stderr, flush=True)
            return True

        def un_giro(self):
            ora = time.time()
            try:
                t = os.stat(CONF).st_mtime_ns
            except OSError:
                t = None
            if t != self.letta:
                self.letta = t
                self.m.configura(core.load_json(CONF, {}), ora)
            mono = time.monotonic()
            bloccato = vero("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver", "GetActive")
            if bloccato and self.fermo_da is None:
                self.bloccato_da = getattr(self, "bloccato_da", None) or mono
            elif not bloccato:
                self.bloccato_da = None
            da = self.fermo_da if self.fermo_da is not None else self.bloccato_da
            guarda = da is not None and not bloccato and (self.modo() == "gioco" or self.video())
            if guarda:
                self.guardava = mono
            lontano = mono - max(da, self.guardava) if da is not None else 0
            if self.m.passo(ora, da is None and self.idle.ok, lontano, guarda):
                self.chiudi("pausa")        # ti sei alzato: l'invito non serve più
            t = self.m.tocca(ora)
            if t == "pausa" and not self.idle.ok:
                t = None
            if t is None:
                self.motivo, self.attesa = "", None
            else:
                self.motivo = self.silenzio()
                if not self.motivo:
                    self.attesa = t
                    self.chiedi_schermo()
            self.scrivi(ora - self.salvato >= 60)

        def scrivi(self, disco=True):
            if disco:                       # nei giri normali basta una volta al minuto
                self.salvato = time.time()
                core.save_json(STATO, self.m.salva())
            scrivi_breve(self.m.breve(time.time()), bool(accesi(self.m.conf)))

        # --- l'avviso
        def avvisa(self, tipo, prova=False):
            titolo, testo = TESTI[tipo][0], testo_avviso(tipo, self.m.usati)
            chi = "prova" if prova else tipo        # i pulsanti di una prova la chiudono soltanto: non contano niente
            azioni = ["fatto", trad("Bevuto") if tipo == "acqua" else trad("Mi alzo"), "dopo", trad("Tra %d minuti") % self.m.conf[tipo]["rimanda"]]
            hints = {"desktop-entry": GLib.Variant("s", "mochaglass-benessere"), "suppress-sound": GLib.Variant("b", True),
                     "x-mocha-segno": GLib.Variant("s", tipo)}      # icona animata dell'isola, se c'è
            r = chiedi("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify",
                       GLib.Variant("(susssasa{sv}i)", ("Mocha OS", self.note.get(chi, 0), "mochaglass-benessere", titolo, testo,
                                                        azioni, hints, -1)))
            self.note[chi] = r[0]
            if self.m.conf["suono"]:
                import suoni
                suoni.play("mocha-reminder")

        def chiudi(self, tipo):
            n = self.note.pop(tipo, None)
            if n:
                try:
                    chiedi("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                           "CloseNotification", GLib.Variant("(u)", (n,)))
                except GLib.Error:
                    pass

        def su_azione(self, _c, _m, _v, _i, _s, par):
            n, azione = par.unpack()
            for tipo, mio in list(self.note.items()):
                if mio == n and azione in ("fatto", "dopo"):
                    self.chiudi(tipo) if tipo == "prova" else self.segna(tipo, azione)

        def segna(self, tipo, azione):
            if tipo not in TESTI:
                return
            getattr(self.m, "fatto" if azione == "fatto" else "rimanda")(tipo, time.time())
            self.chiudi(tipo)
            self.scrivi()

        # --- le domande della finestra
        def stato(self):
            ora = time.time()
            return json.dumps({"acqua": self.m.frase("acqua", ora, self.motivo), "bicchieri": self.m.bicchieri,
                               "pausa": self.m.frase("pausa", ora, self.motivo, self.idle.ok), "pause": self.m.pause}, ensure_ascii=False)

        def chiamata(self, _c, _m, _v, _i, metodo, par, inv):
            a = par.unpack()
            try:
                if metodo == "Stato":
                    self.un_giro_conf()
                    return inv.return_value(GLib.Variant("(s)", (self.stato(),)))
                if metodo == "Prova":
                    motivo = self.silenzio() if a[0] in TESTI else ""
                    if motivo == trad("Non disturbare è acceso"):
                        return inv.return_value(GLib.Variant("(s)", (trad("Non disturbare è acceso: spegnilo per vedere l'avviso."),)))
                    if a[0] in TESTI:
                        self.avvisa(a[0], True)
                    return inv.return_value(GLib.Variant("(s)", ("",)))
                if metodo == "Schermo":
                    self.schermo(a[0])
                elif metodo in ("Fatto", "Rimanda"):
                    self.segna(a[0], "fatto" if metodo == "Fatto" else "dopo")
                inv.return_value(None)
            except GLib.Error as e:
                inv.return_dbus_error(NOME + ".Errore", str(e))

        def un_giro_conf(self):
            """La finestra ha appena cambiato qualcosa: la risposta deve già tenerne conto."""
            try:
                t = os.stat(CONF).st_mtime_ns
            except OSError:
                return
            if t != self.letta:
                self.letta = t
                self.m.configura(core.load_json(CONF, {}), time.time())

    os.makedirs(DIR, exist_ok=True)
    s = Servizio()
    bus.register_object(VIA, Gio.DBusNodeInfo.new_for_xml(IFACE).interfaces[0], s.chiamata, None, None)
    Gio.bus_own_name_on_connection(bus, NOME, Gio.BusNameOwnerFlags.NONE, None, None)
    GLib.MainLoop().run()


# ------------------------------------------------------------------ finestra
def finestra():
    from PySide6.QtCore import QObject, Signal, Slot
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    def chiama(metodo, arg=None):
        return bus.call_sync(NOME, VIA, NOME, metodo, arg, None, Gio.DBusCallFlags.NO_AUTO_START, 2500, None).unpack()

    class Api(QObject):
        stato = Signal("QVariantMap")
        esito = Signal(str)

        @Slot(result="QVariantMap")
        def conf(self):
            return pulita(core.load_json(CONF, {}))

        @Slot(str, str, "QVariant")
        def metti(self, tipo, chiave, valore):
            c = pulita(core.load_json(CONF, {}))
            if tipo:
                c[tipo][chiave] = int(valore) if chiave != "attivo" else bool(valore)
            else:
                c[chiave] = bool(valore)
            if chiave == "attivo":
                self.esito.emit(applica(c))
            else:
                core.save_json(CONF, pulita(c))     # il servizio la rilegge da solo

        @Slot()
        def leggi(self):
            c = pulita(core.load_json(CONF, {}))
            if not accesi(c):
                s = core.load_json(STATO, {})
                oggi = s.get("giorno") == time.strftime("%Y-%m-%d")
                self.stato.emit({"acqua": trad("Spento"), "pausa": trad("Spento"), "bicchieri": s.get("bicchieri", 0) if oggi else 0,
                                 "pause": s.get("pause", 0) if oggi else 0})
                return
            try:
                self.stato.emit(json.loads(chiama("Stato")[0]))
            except GLib.Error:                      # appena acceso ci mette un attimo a rispondere
                self.stato.emit({"attesa": True})

        @Slot(str)
        def fatto(self, tipo):
            try:
                chiama("Fatto", GLib.Variant("(s)", (tipo,)))
            except GLib.Error:
                self.esito.emit(trad("Il promemoria non risponde. Spegnilo e riaccendilo."))
            self.leggi()

        @Slot(str)
        def prova(self, tipo):
            try:
                self.esito.emit(chiama("Prova", GLib.Variant("(s)", (tipo,)))[0])
            except GLib.Error:
                self.esito.emit(trad("Il promemoria non risponde. Spegnilo e riaccendilo."))

    return core.run("Benessere", Api())


def main(cmd, args):
    if args[:1] == ["servizio"]:
        return servizio()
    if args[:1] == ["interruttore"]:
        c = interruttore(core.load_json(CONF, {}))
        if c is not None:
            e = applica(c)
            if e:
                core.notify(trad("Acqua e pause"), e, "mochaglass-benessere")
            return 0
    return finestra()
