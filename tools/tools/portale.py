"""Le finestre che un'app apre quando ha bisogno del tuo permesso, nello stile di Mocha OS.

Sostituisce quelle di KDE per: scegliere con che app aprire un file, permessi (fotocamera, sfondo, posizione…),
condividere nome e foto, condividere lo schermo.

Come funziona: xdg-desktop-portal riceve la richiesta dall'app e la passa a noi (portals.conf). Noi mostriamo la
finestra e rispondiamo. Per lo schermo mostriamo solo la scelta: la ripresa la fa sempre il portale di KDE, che
riceve la scelta come se fosse una di quelle che ricorda già («restore_data») e quindi non apre la sua finestra.

Rete di sicurezza: se la nostra finestra non parte o cade, la stessa richiesta passa al portale di KDE.

Due processi: `mt.py portale` (solo GLib, avviato da D-Bus quando serve, si chiude da solo) e
`mt.py portale-ui` (la finestra: legge la richiesta da stdin e scrive la risposta su stdout, una riga JSON).
"""
import json
import os
import pwd
import struct
import subprocess
import sys

NOME = "org.freedesktop.impl.portal.desktop.mocha"
KDE = "org.freedesktop.impl.portal.desktop.kde"
OGGETTO = "/org/freedesktop/portal/desktop"
I = "org.freedesktop.impl.portal."
RIPOSO_S = 120
MT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mt.py")

XML = """<node>
<interface name="org.freedesktop.impl.portal.AppChooser">
 <method name="ChooseApplication"><arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
  <arg type="as" direction="in"/><arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/></method>
 <method name="UpdateChoices"><arg type="o" direction="in"/><arg type="as" direction="in"/></method>
</interface>
<interface name="org.freedesktop.impl.portal.Access">
 <method name="AccessDialog"><arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
  <arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/>
  <arg type="u" direction="out"/><arg type="a{sv}" direction="out"/></method>
</interface>
<interface name="org.freedesktop.impl.portal.Account">
 <method name="GetUserInformation"><arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
  <arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/></method>
</interface>
<interface name="org.freedesktop.impl.portal.ScreenCast">
 <method name="CreateSession"><arg type="o" direction="in"/><arg type="o" direction="in"/><arg type="s" direction="in"/>
  <arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/></method>
 <method name="SelectSources"><arg type="o" direction="in"/><arg type="o" direction="in"/><arg type="s" direction="in"/>
  <arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/></method>
 <method name="Start"><arg type="o" direction="in"/><arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
  <arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/></method>
 <property name="AvailableSourceTypes" type="u" access="read"/>
 <property name="AvailableCursorModes" type="u" access="read"/>
 <property name="version" type="u" access="read"/>
</interface>
<interface name="org.freedesktop.impl.portal.Request"><method name="Close"/></interface>
<interface name="org.freedesktop.impl.portal.Session"><method name="Close"/><signal name="Closed"/>
 <property name="version" type="u" access="read"/></interface>
</node>"""
PREDEFINITE = {"AvailableSourceTypes": 7, "AvailableCursorModes": 7, "version": 5}


# ------------------------------------------------------------------ la scelta, nella forma che KDE ricorda
def _stringa(t):
    b = t.encode("utf-16-be")
    return struct.pack(">I", len(b)) + b


def ricordo(schermi=(), finestre=()):
    """Il contenuto di «restore_data» del portale di KDE: una QVariantMap scritta con QDataStream.
    `schermi`: identificativi «XxY» (o «Workspace»); `finestre`: coppie (id dell'app, titolo)."""
    voci = []
    lista = b"".join(struct.pack(">IB", 10, 0) + _stringa(s) for s in schermi)
    voci.append(("outputs", struct.pack(">IBI", 9, 0, len(schermi)) + lista))
    if finestre:
        tipo = b"QList<WindowRestoreInfo>\0"
        corpo = b"".join(_stringa(a) + _stringa(t) for a, t in finestre)
        voci.append(("windows", struct.pack(">IB", 65536, 0) + struct.pack(">I", len(tipo)) + tipo + struct.pack(">I", len(finestre)) + corpo))
    return struct.pack(">I", len(voci)) + b"".join(_stringa(k) + v for k, v in voci)


def app_info(ident):
    """(nome, icona) di un'app dal suo identificativo; senza file .desktop resta l'identificativo."""
    from gi.repository import Gio
    for n in (ident + ".desktop", ident):
        try:
            a = Gio.DesktopAppInfo.new(n) if n.endswith(".desktop") else None
        except TypeError:
            a = None
        if a:
            ic = a.get_icon()
            return a.get_display_name(), ic.to_string() if ic else "application-x-executable"
    return ident, "application-x-executable"


def nome_file(opzioni):
    from urllib.parse import unquote
    n = opzioni.get("filename") or opzioni.get("uri") or ""
    if "://" in n and not n.startswith("file:"):
        return n
    return os.path.basename(unquote(n))


# ------------------------------------------------------------------ servizio (solo GLib)
class Portale:
    def __init__(self):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.richieste = {}         # percorso della richiesta -> {proc, reg, kde}
        self.sessioni = {}          # percorso della sessione -> {reg, app, opzioni, segnale}
        self.prop = {}
        self.attiva, self.coda = False, []      # una finestra alla volta: ognuna copre lo schermo e prende la tastiera
        self._riposo = 0
        self.nodo = Gio.DBusNodeInfo.new_for_xml(XML)
        self.interfacce = {i.name: i for i in self.nodo.interfaces}

    def esegui(self):
        self.loop = self.GLib.MainLoop()
        self.Gio.bus_own_name(self.Gio.BusType.SESSION, NOME, self.Gio.BusNameOwnerFlags.NONE, self._bus, None, lambda *a: self.loop.quit())
        self._riposa_dopo()
        self.loop.run()

    def _bus(self, conn, nome):
        self.conn = conn
        for n in ("AppChooser", "Access", "Account", "ScreenCast"):
            conn.register_object(OGGETTO, self.interfacce[I + n], self._chiamata, self._proprieta, None)

    def _riposa_dopo(self):
        if self._riposo:
            self.GLib.source_remove(self._riposo)
        self._riposo = self.GLib.timeout_add_seconds(RIPOSO_S, self._riposa)

    def _riposa(self):
        if self.richieste or self.sessioni:
            return True
        self._riposo = 0
        self.loop.quit()
        return False

    # --- verso KDE
    def _kde(self, oggetto, iface, metodo, params, fatto=None):
        def fine(c, res):
            try:
                r = c.call_finish(res)
            except self.GLib.Error as e:
                print("portale: KDE:", e.message, file=sys.stderr, flush=True)
                r = None
            if fatto:
                fatto(r)
        self.conn.call(KDE, oggetto, I + iface, metodo, params, None, self.Gio.DBusCallFlags.NONE, 2147483647, None, fine)

    def _gira(self, inv, iface, metodo, params, handle=None):
        """Passa la richiesta così com'è al portale di KDE."""
        if handle:
            self._registra(handle)["kde"] = True

        def fatto(r):
            if handle:
                self._togli(handle)
            if r is None:
                inv.return_value(self.GLib.Variant("(ua{sv})", (2, {})))
            else:
                inv.return_value(r)
        self._kde(OGGETTO, iface, metodo, params, fatto)

    def _proprieta(self, conn, sender, path, iface, nome):
        if iface.endswith(".Session"):
            return self.GLib.Variant("u", 1)
        if nome not in self.prop:
            try:
                r = conn.call_sync(KDE, OGGETTO, "org.freedesktop.DBus.Properties", "Get", self.GLib.Variant("(ss)", (iface, nome)), None,
                                   self.Gio.DBusCallFlags.NONE, 4000, None)
                self.prop[nome] = r.unpack()[0]
            except self.GLib.Error:
                return self.GLib.Variant("u", PREDEFINITE[nome])
        return self.GLib.Variant("u", self.prop[nome])

    # --- richieste aperte
    def _registra(self, handle):
        r = {"proc": None, "kde": False, "chiusa": False}
        try:
            r["reg"] = self.conn.register_object(handle, self.interfacce[I + "Request"], self._chiudi_richiesta, None, None)
        except (self.GLib.Error, TypeError):
            r["reg"] = 0
        self.richieste[handle] = r
        return r

    def _togli(self, handle):
        r = self.richieste.pop(handle, None)
        if r and r["reg"]:
            self.conn.unregister_object(r["reg"])
        self._riposa_dopo()

    def _chiudi_richiesta(self, conn, sender, path, iface, metodo, params, inv):
        r = self.richieste.get(path)
        if r:
            r["chiusa"] = True
            if r["kde"]:
                self._kde(path, "Request", "Close", None)
            elif r["proc"]:
                r["proc"].terminate()
            elif r.get("attesa"):
                self.coda.remove(r["attesa"])
                r["attesa"][2]({"no": True})
                self._togli(path)
        inv.return_value(None)

    def _chiedi(self, handle, dati, risposta, riserva):
        """Mostra la finestra. `risposta(dict)` con la scelta (o {"no": True}); `riserva()` se la finestra non ha funzionato."""
        r = self._registra(handle)
        if self.attiva:
            r["attesa"] = (handle, dati, risposta, riserva)
            self.coda.append(r["attesa"])
        else:
            self._apri(r, handle, dati, risposta, riserva)

    def _prossima(self):
        self.attiva = False
        if self.coda:
            v = self.coda.pop(0)
            r = self.richieste[v[0]]
            r["attesa"] = None
            self._apri(r, *v)

    def _apri(self, r, handle, dati, risposta, riserva):
        self.attiva = True
        try:
            p = subprocess.Popen([sys.executable, MT, "portale-ui"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, close_fds=True)
            p.stdin.write((json.dumps(dati) + "\n").encode())
            p.stdin.flush()
        except OSError:
            self._togli(handle)
            self._prossima()
            return riserva()
        r["proc"], r["buf"] = p, b""

        def leggi(fd, cond):
            pezzo = os.read(fd, 65536) if cond & self.GLib.IOCondition.IN else b""
            r["buf"] += pezzo
            if pezzo and b"\n" not in r["buf"]:
                return True
            try:
                scelta = json.loads(r["buf"].split(b"\n", 1)[0])
            except ValueError:
                scelta = None
            for s in (p.stdin, p.stdout):
                try:
                    s.close()
                except OSError:
                    pass
            self.GLib.timeout_add(500, lambda: p.poll() is None)      # raccoglie il processo quando esce
            chiusa = r["chiusa"]
            self._togli(handle)
            if chiusa:
                risposta({"no": True})
            elif scelta is None:
                print("portale: la finestra non ha risposto, uso quella di KDE", file=sys.stderr, flush=True)
                riserva()
            else:
                risposta(scelta)
            self._prossima()
            return False
        self.GLib.io_add_watch(p.stdout.fileno(), self.GLib.PRIORITY_DEFAULT, self.GLib.IOCondition.IN | self.GLib.IOCondition.HUP, leggi)

    # --- le chiamate
    def _chiamata(self, conn, sender, path, iface, metodo, params, inv):
        try:
            getattr(self, "_" + metodo)(params, inv)
        except Exception as e:      # mai lasciare un'app in attesa per un nostro errore
            print("portale: %s: %r" % (metodo, e), file=sys.stderr, flush=True)
            self._gira(inv, iface[len(I):], metodo, params)

    def _rispondi(self, inv, codice, dati=None):
        inv.return_value(self.GLib.Variant("(ua{sv})", (codice, dati or {})))

    def _ChooseApplication(self, params, inv):
        V = self.GLib.Variant
        handle, app, _padre, scelte, op = params.unpack()
        dati = {"tipo": "app", "chi": app_info(app)[0], "file": nome_file(op), "mime": op.get("content_type", ""),
                "scelte": scelte, "ultima": op.get("last_choice", "")}
        self._chiedi(handle, dati,
                     lambda s: self._rispondi(inv, 1) if s.get("no") else self._rispondi(inv, 0, {"choice": V("s", s["app"]), "activation_token": V("s", s.get("token", ""))}),
                     lambda: self._gira(inv, "AppChooser", "ChooseApplication", params, handle))

    def _UpdateChoices(self, params, inv):
        handle, scelte = params.unpack()
        r = self.richieste.get(handle)
        if r and r["kde"]:
            self._kde(OGGETTO, "AppChooser", "UpdateChoices", params)
        elif r and r["proc"]:
            try:
                r["proc"].stdin.write((json.dumps({"scelte": scelte}) + "\n").encode())
                r["proc"].stdin.flush()
            except OSError:
                pass
        inv.return_value(None)

    def _AccessDialog(self, params, inv):
        V = self.GLib.Variant
        handle, app, _padre, titolo, sotto, corpo, op = params.unpack()
        nome, icona = app_info(app)
        dati = {"tipo": "permesso", "chi": nome, "icona_app": icona if nome else "", "icona": op.get("icon", ""), "titolo": titolo, "sotto": sotto,
                "corpo": corpo, "si": op.get("grant_label", ""), "no": op.get("deny_label", ""),
                "scelte": [{"id": i, "nome": n, "opzioni": [list(o) for o in oo], "valore": v} for i, n, oo, v in op.get("choices", [])]}

        def risposta(s):
            if s.get("no"):
                return self._rispondi(inv, 1)
            self._rispondi(inv, 0, {"choices": V("a(ss)", [tuple(c) for c in s.get("scelte", [])])})
        self._chiedi(handle, dati, risposta, lambda: self._gira(inv, "Access", "AccessDialog", params, handle))

    def _GetUserInformation(self, params, inv):
        V = self.GLib.Variant
        handle, app, _padre, op = params.unpack()
        from tools.polkit import avatar
        p = pwd.getpwuid(os.getuid())
        nome, foto = p.pw_gecos.split(",")[0] or p.pw_name, avatar(p.pw_name)
        n, icona = app_info(app)
        dati = {"tipo": "utente", "chi": n, "icona_app": icona if n else "", "motivo": op.get("reason", ""), "nome": nome, "utente": p.pw_name, "foto": foto}

        def risposta(s):
            if s.get("no"):
                return self._rispondi(inv, 1)
            self._rispondi(inv, 0, {"id": V("s", p.pw_name), "name": V("s", nome), "image": V("s", self.GLib.filename_to_uri(foto, None) if foto else "")})
        self._chiedi(handle, dati, risposta, lambda: self._gira(inv, "Account", "GetUserInformation", params, handle))

    # --- schermo condiviso: la nostra scelta, la ripresa di KDE
    def _CreateSession(self, params, inv):
        _handle, sess, app, _op = params.unpack()

        def fatto(r):
            if r is None or r.unpack()[0] != 0:
                return inv.return_value(r) if r is not None else self._rispondi(inv, 2)
            s = {"app": app, "opzioni": None}
            s["reg"] = self.conn.register_object(sess, self.interfacce[I + "Session"], self._sessione, self._proprieta, None)
            s["segnale"] = self.conn.signal_subscribe(KDE, I + "Session", "Closed", sess, None, self.Gio.DBusSignalFlags.NONE,
                                                      lambda c, m, p, *a: self._sessione_finita(p, True))
            self.sessioni[sess] = s
            inv.return_value(r)
        self._kde(OGGETTO, "ScreenCast", "CreateSession", params, fatto)

    def _sessione(self, conn, sender, path, iface, metodo, params, inv):
        self._kde(path, "Session", "Close", None)
        inv.return_value(None)
        self._sessione_finita(path, False)

    def _sessione_finita(self, path, avvisa):
        s = self.sessioni.pop(path, None)
        if not s:
            return
        if avvisa:
            self.conn.emit_signal(None, path, I + "Session", "Closed", None)
        self.conn.signal_unsubscribe(s["segnale"])
        self.conn.unregister_object(s["reg"])
        self._riposa_dopo()

    def _SelectSources(self, params, inv):
        sess = params.unpack()[1]
        if sess in self.sessioni:           # le altre sono del controllo remoto, che resta tutto di KDE
            self.sessioni[sess]["opzioni"] = params
        self._gira(inv, "ScreenCast", "SelectSources", params)

    def _Start(self, params, inv):
        V = self.GLib.Variant
        handle, sess, app, _padre, _op = params.unpack()
        s = self.sessioni.get(sess)
        gira = lambda: self._gira(inv, "ScreenCast", "Start", params, handle)       # noqa: E731
        if not s:
            return gira()
        op = s["opzioni"].unpack()[3] if s["opzioni"] else {}
        if op.get("restore_data"):          # l'app ha già il tuo permesso
            return gira()
        nome, icona = app_info(app)
        dati = {"tipo": "schermo", "chi": nome, "icona_app": icona if nome else "", "tipi": op.get("types", 1) or 1, "molti": bool(op.get("multiple")),
                "ricordabile": op.get("persist_mode", 0) > 0}

        def risposta(r):
            if r.get("no"):
                return self._rispondi(inv, 1)
            if r.get("altro"):
                return gira()
            nuove = {k: s["opzioni"].get_child_value(3).lookup_value(k, None) for k in op} if s["opzioni"] else {}
            if not r.get("ricorda"):
                nuove["persist_mode"] = V("u", 0)
            nuove["restore_data"] = V("(suv)", ("KDE", 1, V("ay", ricordo(r.get("schermi", []), [tuple(f) for f in r.get("finestre", [])]))))
            self._kde(OGGETTO, "ScreenCast", "SelectSources", V("(oosa{sv})", (handle, sess, app, nuove)), lambda _r: gira())
        self._chiedi(handle, dati, risposta, gira)


# ------------------------------------------------------------------ finestra (Qt)
def finestre_aperte():
    """Le finestre che si possono condividere, da KWin: [{app, titolo, nome, icona}]."""
    import dbus
    bus = dbus.SessionBus()
    out, visti = [], set()
    try:
        trovate = dbus.Interface(bus.get_object("org.kde.KWin", "/WindowsRunner"), "org.kde.krunner1").Match("", timeout=3)
        kwin = dbus.Interface(bus.get_object("org.kde.KWin", "/KWin"), "org.kde.KWin")
    except dbus.DBusException:
        return out
    for t in trovate:
        uuid = str(t[0]).split("_", 1)[-1]
        if uuid in visti:
            continue
        visti.add(uuid)
        try:
            i = kwin.getWindowInfo(uuid, timeout=2)
        except dbus.DBusException:
            continue
        if not i or i.get("skipTaskbar") or not i.get("caption"):
            continue
        app = str(i.get("desktopFile") or i.get("resourceName") or "")
        nome, icona = app_info(app)
        out.append({"app": app, "titolo": str(i["caption"]), "nome": nome or app, "icona": icona})
    return sorted(out, key=lambda f: (f["nome"].lower(), f["titolo"].lower()))


def ui_main():
    from PySide6.QtCore import Property, QObject, QSocketNotifier, QTimer, Signal, Slot
    import core

    class Ui(QObject):
        cambiato = Signal()

        def __init__(self):
            super().__init__()
            riga = sys.stdin.buffer.raw.readline()
            self._d = json.loads(riga)
            self._fatto = False
            if self._d["tipo"] == "app":
                self._app()
            elif self._d["tipo"] == "schermo":
                self._d["finestre"] = finestre_aperte() if self._d["tipi"] & 2 else []
                self._d["schermi"] = []

        dati = Property("QVariantMap", lambda s: s._d, notify=cambiato)

        def _app(self):
            from tools.pagine import app
            d = self._d
            self._tutte = app.app()
            voce = lambda i: {"id": i[:-8] if i.endswith(".desktop") else i, "nome": self._tutte[i]["nome"], "icona": self._tutte[i].get("Icon") or "application-x-executable"}      # noqa: E731
            ids = [i + ".desktop" for i in d["scelte"] if i + ".desktop" in self._tutte]
            pred = app.predefinita(d["mime"], self._tutte, app.mimeapps()[0]) if d["mime"] else ""
            prima = [x for x in (d["ultima"] + ".desktop", pred) if x in ids]
            ids = list(dict.fromkeys(prima + ids))
            d["consigliate"] = [voce(i) for i in ids]
            d["altre"] = sorted((voce(i) for i, a in self._tutte.items() if i not in ids and a.get("NoDisplay", "").lower() != "true"), key=lambda v: v["nome"].lower())
            d["predefinita"] = pred[:-8] if pred else ""

        @Slot(result=str)
        def accento(self):
            return core.accent()

        @Slot()
        def avvia(self):
            from PySide6.QtGui import QGuiApplication
            if self._d["tipo"] == "schermo":
                sc = QGuiApplication.screens()
                self._d["schermi"] = [{"id": "%dx%d" % (s.geometry().x(), s.geometry().y()), "x": s.geometry().x(), "y": s.geometry().y(),
                                       "w": s.geometry().width(), "h": s.geometry().height(), "nome": " ".join(x for x in (s.manufacturer(), s.model()) if x) or s.name(),
                                       "misure": "%d × %d" % (round(s.geometry().width() * s.devicePixelRatio()), round(s.geometry().height() * s.devicePixelRatio()))}
                                      for s in sorted(sc, key=lambda s: (s.geometry().x(), s.geometry().y()))]
                self.cambiato.emit()
            self._n = QSocketNotifier(sys.stdin.fileno(), QSocketNotifier.Read, self)
            self._n.activated.connect(self._leggi)

        def _leggi(self, *a):
            riga = sys.stdin.buffer.raw.readline()
            if not riga:                        # chi ha chiesto non c'è più
                self._n.setEnabled(False)
                self.no()
                return
            try:
                self._d["scelte"] = json.loads(riga).get("scelte", self._d.get("scelte"))
                self._app()
                self.cambiato.emit()
            except (ValueError, KeyError):
                pass

        def _rispondi(self, d):
            if self._fatto:
                return
            self._fatto = True
            try:
                sys.stdout.write(json.dumps(d) + "\n")
                sys.stdout.flush()
            except OSError:
                pass
            from PySide6.QtWidgets import QApplication
            QTimer.singleShot(300, QApplication.instance().quit)      # il tempo della dissolvenza

        @Slot()
        def no(self):
            self._rispondi({"no": True})

        @Slot()
        def altro(self):
            self._rispondi({"altro": True})

        @Slot(str, bool)
        def apri(self, ident, sempre):
            self._rispondi({"app": ident, "token": os.environ.get("XDG_ACTIVATION_TOKEN", "")})
            if sempre and self._d["mime"]:      # può durare secondi: fuori di qui, o la finestra già trasparente terrebbe mouse e tastiera
                subprocess.Popen([sys.executable, MT, "portale-ui", "--predefinita", self._d["mime"], ident + ".desktop"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, start_new_session=True)

        @Slot(str)
        def password(self, testo):              # solo sulla pipe, verso l'agente di rete
            self._rispondi({"password": testo})

        @Slot("QVariantList")
        def concedi(self, scelte):
            self._rispondi({"scelte": [[str(a), str(b)] for a, b in scelte]})

        @Slot("QVariantList", "QVariantList", bool)
        def condividi(self, schermi, finestre, ricorda):
            tutte = [(f["app"], f["titolo"]) for f in self._d["finestre"]]
            if any(tutte.count((str(a), str(b))) > 1 for a, b in finestre):      # KDE le riconosce da app e titolo: due uguali le distingue solo il suo elenco
                return self._rispondi({"altro": True})
            self._rispondi({"schermi": [str(s) for s in schermi], "finestre": [[str(a), str(b)] for a, b in finestre], "ricorda": ricorda})

    return core.run("Portale", Ui(), layer=True)


def main(name, args):
    if name == "portale-ui" and args[:1] == ["--predefinita"]:
        from tools.pagine import app
        app.scegli_app([args[1]], args[2])
        return 0
    if name == "portale-ui":
        return ui_main()
    Portale().esegui()
    return 0
