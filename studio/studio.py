#!/usr/bin/env python3
"""Mocha Studio: l'app. Interfaccia QML costruita dallo schema; modifiche applicate dal vivo."""
import colorsys, json, os, queue, subprocess, sys, threading, warnings
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from PySide6.QtCore import Qt, QObject, Property, QSize, QTimer, QUrl, Signal, Slot  # noqa: E402
from PySide6.QtGui import QFontDatabase, QGuiApplication, QIcon  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine, QQmlPropertyMap  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402
from PySide6.QtQuick import QQuickImageProvider, QQuickWindow  # noqa: E402,F401

import store  # noqa: E402
from store import Schema, Store, Debouncer  # noqa: E402
from targets.common import H, accent, kread, sub, wall_file  # noqa: E402
import backup, engine, mgstudio  # noqa: E402
from walls_qt import WallsBackend  # noqa: E402
from temi_qt import TemiBackend  # noqa: E402
import walls  # noqa: E402
from sysmgr_qt import SysBackend  # noqa: E402
from sicurezza_qt import SicBackend  # noqa: E402
from checkup_qt import CheckBackend
from places_qt import PlaceBackend  # noqa: E402

LOCK_SRC = H + "/.local/share/mochaglass-lockscreen"


SETTINGS = os.path.join(store.ROOT, "studio.json")


class Icone(QQuickImageProvider):
    """image://icon/NOME, come negli strumenti (mochaglass-tools/core.py)."""
    def __init__(self):
        super().__init__(QQuickImageProvider.Pixmap)

    def requestPixmap(self, ident, size, requested):
        nome = ident.split("?")[0]
        ic = QIcon(nome) if nome.startswith("/") else QIcon.fromTheme(nome, QIcon.fromTheme("application-x-executable"))
        return ic.pixmap(requested if requested.width() > 0 else QSize(64, 64))


class Backend(QObject):
    valuesChanged = Signal()
    pendingChanged = Signal()
    profilesChanged = Signal()
    statusChanged = Signal()
    historyChanged = Signal()
    liveChanged = Signal()
    busyChanged = Signal()
    _done = Signal(str, object, object)

    def __init__(self):
        super().__init__()
        self.schema = Schema.load()
        self.st = Store(self.schema)
        mgstudio.first_run(self.st)
        self.deb = Debouncer(fast_ms=150, heavy_ms=900)
        self._status = trad("Pronto")
        self._accent = accent()
        self._busy = 0
        try:
            self._live = bool(json.load(open(SETTINGS)).get("live", False))
        except (OSError, ValueError):
            self._live = False
        # valori per chiave: una riga si aggiorna solo quando cambia il suo valore
        warnings.filterwarnings("ignore", category=DeprecationWarning)
        self._vals = QQmlPropertyMap(self)
        for k, v in self.st.values().items():
            self._vals.insert(k, v)
        self._q = queue.Queue()
        threading.Thread(target=self._worker, daemon=True).start()
        self._done.connect(self._on_done)
        self.tick = QTimer(self, interval=60, timeout=self._tick)
        self.tick.start()
        self._sections = []
        for p in self.schema.list:
            if p["section"] not in self._sections:
                self._sections.append(p["section"])
        # pagina Sfondi: non ha parametri, la disegna WallsPage.qml
        self._sections.insert(1 if self._sections else 0, "Sfondi")
        # pagina Temi: la disegna TemiPage.qml (temi_qt.py)
        self._sections.append("Temi")
        # pagina Store e avvio: la disegna SystemPage.qml (aggiornamenti, snapshot, tema di avvio)
        self._sections.append("Store e avvio")
        # pagina Sicurezza e rete: la disegna SicurezzaPage.qml (sicurezza.py)
        self._sections.append("Sicurezza e rete")
        # pagina Check-up: la disegna CheckupPage.qml (mochaglass-checkup)
        self._sections.append("Check-up")
        # ordine del menu: per argomento (i titoli dei gruppi li mette Main.qml)
        ordine = ["Temi", "Generale", "Sfondi", "Tema e finestre", "Icone",
                  "Pannelli e dock", "Menu e Hover", "Impostazioni rapide", "Isola", "Widget del desktop", "Orologio della scrivania", "Schermata di blocco",
                  "Modalità", "Store e avvio", "Sicurezza e rete", "Check-up"]
        self._sections.sort(key=lambda x: ordine.index(x) if x in ordine else len(ordine))

    def sync_rotation(self, on):
        """La pagina Sfondi ha acceso/spento la rotazione: allinea l'impostazione senza riapplicarla."""
        if self.st.get("wall.rotate") == on:
            return
        self.st.set("wall.rotate", on, record=False)
        self.st.mark_applied(["wall.rotate"])
        self._vals.insert("wall.rotate", on)
        self.valuesChanged.emit()
        self.pendingChanged.emit()

    def ricarica(self, ids):
        """Il motore dei temi ha cambiato questi valori da un altro processo: si rileggono, senza riapplicarli."""
        altro = Store(self.schema)
        vals = altro.values()
        ids = [k for k in ids if k in self.schema.params]
        for k in ids:
            self.st.set(k, vals[k], record=False)
            self._vals.insert(k, vals[k])
        self.st.mark_applied(ids)
        self.sync_rotation(walls.rotation()["enabled"])
        self._accent = accent()
        self.valuesChanged.emit()
        self.pendingChanged.emit()
        self.profilesChanged.emit()

    # ---- applicazione in un thread separato, una alla volta
    def _enqueue(self, targets):
        if targets:
            self._busy += 1
            self.busyChanged.emit()
            self._q.put((set(targets), self.st.values()))

    def _worker(self):
        while True:
            targets, snap = self._q.get()
            n = 1
            while not self._q.empty():  # unisci le richieste arrivate nel frattempo
                t2, snap = self._q.get()
                targets |= t2
                n += 1
            res = engine.apply(snap, targets)
            if "accent" in res or "palette" in res:
                self._accent = accent()
            self._done.emit(json.dumps(res), snap, n)

    def _on_done(self, res, snap, n):
        res = json.loads(res)
        self._busy = max(0, self._busy - n)
        ok = {t for t, r in res.items() if not engine.fallito(r)}
        self.st.mark_applied([p for p, d in self.schema.params.items() if d["target"] in ok], snap)
        bad = {t: r for t, r in res.items() if not r.startswith("ok")}
        self._status = (trad("Applicato: ") + ", ".join(engine.LABELS[t] for t in res)) if not bad else \
            "; ".join("%s: %s" % (engine.LABELS[t], r) for t, r in bad.items())
        self.statusChanged.emit()
        self.busyChanged.emit()
        self.pendingChanged.emit()
        self.valuesChanged.emit()  # l'accento può essere cambiato

    def _tick(self):
        due = self.deb.pop_due()
        if due:
            self._enqueue(due)

    def _changed(self, ids, now=False):
        """ids cambiati nella bozza: aggiorna l'interfaccia; dal vivo li applica anche."""
        v = self.st.values()
        for k in ids:
            self._vals.insert(k, v[k])
        if self._live:
            for t in engine.targets_for(self.schema, ids):
                self.deb.push(t, heavy=t in {"accent", "palette", "theme", "kwin", "wall"})
            if now:
                self._enqueue(self.deb.flush_heavy())
        self.valuesChanged.emit()
        self.pendingChanged.emit()
        self.historyChanged.emit()
        self.profilesChanged.emit()

    # ---- dati per l'interfaccia
    @Property("QVariantList", constant=True)
    def params(self):
        return self.schema.list

    @Property(str, constant=True)
    def paramsJson(self):
        """Lo schema come testo: JSON.parse in QML e' istantaneo, la conversione della lista costava ~1,3 s a lettura."""
        import json
        return json.dumps(self.schema.list, ensure_ascii=False)

    @Property("QVariantList", constant=True)
    def sections(self):
        return self._sections

    @Property(QObject, constant=True)
    def vals(self):
        return self._vals

    @Property("QVariantMap", notify=valuesChanged)
    def values(self):
        return self.st.values()

    @Property(str, notify=valuesChanged)
    def valuesJson(self):
        import json
        return json.dumps(self.st.values(), ensure_ascii=False)

    @Property(int, notify=pendingChanged)
    def pendingCount(self):
        return len(self.st.pending_ids())

    @Property("QVariantMap", notify=pendingChanged)
    def changedCounts(self):
        """Per sezione: quanti valori differiscono da Mocha OS."""
        out = {}
        for k in self.st.overrides():
            sec = self.schema.params[k]["section"]
            out[sec] = out.get(sec, 0) + 1
        return out

    @Property(bool, notify=liveChanged)
    def liveMode(self):
        return self._live

    @liveMode.setter
    def liveMode(self, on):
        if bool(on) == self._live:
            return
        self._live = bool(on)
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
        json.dump({"live": self._live}, open(SETTINGS, "w"))
        self.liveChanged.emit()
        if self._live:
            self.applyDraft()

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy > 0

    @Property("QVariantMap", notify=valuesChanged)
    def lockStyle(self):
        v = self.st.values()
        d = sub(v, "lock.")
        d.update({"logout_" + k: x for k, x in sub(v, "logout.").items()})
        return d

    @Property(str, notify=valuesChanged)
    def accentColor(self):
        """Accento come risulterà dalla bozza (per le anteprime)."""
        v, a = self.st.values(), self.st.applied()
        if v["accent.mode"] == "fixed":
            sys.path.append(os.path.join(H, ".local/share/mochaglass-accent"))
            try:
                from leggibile import leggibile
                return leggibile(v["accent.color"])
            except ImportError:
                return v["accent.color"]
        r, g, b = (int(self._accent[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        if v["accent.mode"] == "tuned" or a["accent.mode"] == "tuned":
            # togli la correzione applicata e metti quella della bozza
            ah, asat = (a["accent.hue"], a["accent.saturation"]) if a["accent.mode"] == "tuned" else (0, 1.0)
            vh, vsat = (v["accent.hue"], v["accent.saturation"]) if v["accent.mode"] == "tuned" else (0, 1.0)
            h = (h + (vh - ah) / 360) % 1
            s = max(0, min(1, s / max(asat, 0.01) * vsat))
        if v["accent.lightness"] != a["accent.lightness"]:
            l = v["accent.lightness"]
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

    @Property(str, constant=True)
    def lockDir(self):
        return QUrl.fromLocalFile(LOCK_SRC).toString()

    @Property(str, constant=True)
    def lockWallpaper(self):
        img = kread("kscreenlockerrc", ["Greeter", "Wallpaper", "org.kde.image", "General"], "Image", "")
        img = wall_file(img)          # anche sfondi a pacchetto KDE
        return QUrl.fromLocalFile(img).toString() if img else ""

    @Property(str, constant=True)
    def startSection(self):
        a = [x for x in sys.argv[1:] if not x.startswith("-")]
        return next((s for s in self._sections if a and s.lower() == a[0].lower()), "")      # nome sbagliato: si parte dalla prima pagina

    @Property(str, constant=True)
    def homeUrl(self):
        return QUrl.fromLocalFile(H).toString()

    @Property("QVariantList", constant=True)
    def fonts(self):
        return sorted(set(QFontDatabase.families()))

    @Property(str, notify=statusChanged)
    def status(self):
        return self._status

    @Property("QVariantList", notify=profilesChanged)
    def profiles(self):
        return self.st.profile_list()

    @Property(str, notify=profilesChanged)
    def activeProfile(self):
        return self.st.active_profile or ""

    @Property(bool, notify=profilesChanged)
    def dirty(self):
        return self.st.dirty

    @Property(bool, notify=historyChanged)
    def canUndo(self):
        return self.st.can_undo()

    @Property(bool, notify=historyChanged)
    def canRedo(self):
        return self.st.can_redo()

    # ---- azioni
    @Slot(str, "QVariant")
    def set(self, pid, value):
        if pid in self.schema.params and self.st.set(pid, value):
            self._changed([pid])

    @Slot()
    def release(self):
        """Cursore rilasciato: dal vivo applica subito anche le destinazioni pesanti."""
        if self._live:
            self._enqueue(self.deb.flush_heavy())

    @Slot()
    def applyDraft(self):
        """Applica al desktop tutto ciò che nella bozza differisce dallo stato applicato."""
        t = engine.targets_for(self.schema, self.st.pending_ids())
        if t:
            self._enqueue(t)
            self._say(trad("Applico: ") + ", ".join(engine.LABELS[x] for x in engine.ORDER if x in t) + "…")
        else:
            self._say(trad("Niente da applicare"))

    @Slot()
    def discardDraft(self):
        """Riporta la bozza a ciò che è applicato sul desktop (annullabile)."""
        self._changed(self.st.replace(self.st.applied()))
        self._say(trad("Modifiche scartate"))

    @Slot("QVariantList")
    def reset(self, ids):
        self._changed(self.st.reset(list(ids) or None), now=True)

    @Slot("QVariantList")
    def revert(self, ids):
        self._changed(self.st.revert(list(ids) or None), now=True)

    @Slot()
    def undo(self):
        self._changed(self.st.undo(), now=True)

    @Slot()
    def redo(self):
        self._changed(self.st.redo(), now=True)

    @Slot(str, result=str)
    def saveProfile(self, name):
        n = self.st.profile_save(name or None)
        self.profilesChanged.emit()
        self._say(trad("Profilo salvato: ") + n)
        return n

    @Slot(str)
    def loadProfile(self, name):
        try:
            self._changed(self.st.profile_load(name), now=True)
            self._say(trad("Profilo caricato: ") + name)
        except ValueError as e:
            self._say(trad("Non riesco ad aprire il profilo «%s»: il file sembra rovinato.") % name)
            print(name, e, file=sys.stderr)

    @Slot(str)
    def deleteProfile(self, name):
        self.st.profile_delete(name)
        self.profilesChanged.emit()

    @Slot(str, str)
    def renameProfile(self, old, new):
        self.st.profile_rename(old, new)
        self.profilesChanged.emit()

    @Slot(str, str)
    def duplicateProfile(self, name, new):
        self.st.profile_duplicate(name, new)
        self.profilesChanged.emit()

    @Slot(str, str)
    def exportProfile(self, name, url):
        path = QUrl(url).toLocalFile() or url
        if not path.endswith(".json"):
            path += ".json"
        self.st.export(name, path)
        self._say(trad("Esportato in ") + path)

    @Slot(str)
    def importProfile(self, url):
        try:
            n = self.st.import_(QUrl(url).toLocalFile() or url)
            self.profilesChanged.emit()
            self._say(trad("Importato: ") + n)
        except ValueError as e:
            self._say(trad("File non valido: %s") % e)

    @Slot()
    def restoreOriginal(self):
        self.st.reset()
        backup.restore(skip=backup.RESTORE_SKIP)
        self._changed(list(self.schema.params))
        self._enqueue(set(engine.APPLY))
        self._say(trad("Ripristino di Mocha OS originale in corso…"))

    @Slot()
    def applyAll(self):
        self._enqueue(set(engine.APPLY))
        self._say(trad("Applico tutto…"))

    @Slot()
    def testLock(self):
        pend = [p for p in self.st.pending_ids() if self.schema.params[p]["target"] == "lock"]
        if pend:  # la lockscreen vera deve mostrare la bozza: si applica solo lei (è veloce)
            snap = self.st.values()
            engine.apply(snap, {"lock"})
            self.st.mark_applied([p for p, d in self.schema.params.items() if d["target"] == "lock"], snap)
            self.pendingChanged.emit()
        subprocess.Popen(["/usr/libexec/kscreenlocker_greet", "--testing"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._say(trad("Blocco di prova: inserisci la password per uscire"))

    def _say(self, msg):
        self._status = msg
        self.statusChanged.emit()


def main():
    app = QGuiApplication(sys.argv)
    # i controlli di Mocha OS. Non con una variabile d'ambiente: passerebbe ai programmi che apro, come la schermata di blocco di prova
    stile = os.path.join(os.path.dirname(HERE), "mochaglass-tools", "qml", "MochaStile")
    nostro = os.path.isdir(stile) and "--stile-kde" not in sys.argv
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        QQuickStyle.setStyle("MochaStile" if nostro else "org.kde.desktop")
    app.setApplicationName("Mocha Studio")
    app.setDesktopFileName("mochaglass-studio")
    app.setWindowIcon(QIcon.fromTheme("mochaglass-studio"))
    import single
    sec = next((a for a in sys.argv[1:] if not a.startswith("-")), "")
    if not os.environ.get("MGSTUDIO_SHOT") and single.already_running("mocha-studio", sec):
        return 0  # Studio e' gia' aperto: va in primo piano sulla sezione chiesta
    backend = Backend()
    eng = QQmlApplicationEngine()
    eng.addImportPath(os.path.join(os.path.dirname(HERE), "mochaglass-tools", "qml"))   # colori comuni
    eng.rootContext().setContextProperty("studio", backend)
    try:                                                  # «Lentezza animazioni», come negli strumenti: 1,25 e' il valore di serie, 0 = spente
        lento = max(0.0, min(4.0, float(kread("kdeglobals", ["KDE"], "AnimationDurationFactor", "1.25")))) / 1.25
    except ValueError:
        lento = 1.0
    eng.rootContext().setContextProperty("animFactor", lento)
    sys.path.append(os.path.join(os.path.dirname(HERE), "mochaglass-tools"))
    from PySide6.QtQuick import QQuickWindow
    from sfocato import Vetri
    vetri = Vetri(app)                              # sfondo sfocato da KWin, come kitty
    eng.rootContext().setContextProperty("vetri", vetri)
    eng.rootContext().setContextProperty("iconeSubito", True)         # vedi Ico.qml
    QQuickWindow.setDefaultAlphaBuffer(True)
    wb = WallsBackend(on_rotation=backend.sync_rotation)
    eng.rootContext().setContextProperty("walls", wb)
    eng.addImageProvider("icon", Icone())                 # le icone dei componenti Mocha (Ico, Btn)
    tb = TemiBackend(backend, wb)
    eng.rootContext().setContextProperty("temi", tb)
    sb = SysBackend()
    eng.rootContext().setContextProperty("sysm", sb)
    sic = SicBackend()
    eng.rootContext().setContextProperty("sic", sic)
    cb = CheckBackend()
    eng.rootContext().setContextProperty("chk", cb)
    pb = PlaceBackend()
    eng.rootContext().setContextProperty("places", pb)
    eng.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not eng.rootObjects():
        if nostro:                                       # un aggiornamento di Qt ha rotto un controllo: meglio quelli di KDE che niente
            os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "--stile-kde"] + sys.argv[1:])
        return 1
    def front(msg):
        w = eng.rootObjects()[0]
        if msg:
            w.setProperty("section", msg)
        w.show(); w.raise_(); w.requestActivate()
    app._single = single.serve("mocha-studio", front, app)
    shot = os.environ.get("MGSTUDIO_SHOT")  # solo per i collaudi: salva la finestra ed esce
    if shot:
        from PySide6.QtQuick import QQuickWindow  # noqa: F401 (serve per grabWindow)
        win = eng.rootObjects()[0]
        win.setOpacity(0.0)  # invisibile a schermo: l'immagine si cattura lo stesso
        win.setFlag(Qt.WindowDoesNotAcceptFocus, True)
        QTimer.singleShot(int(os.environ.get("MGSTUDIO_SHOT_MS", "4000")),
                          lambda: (win.grabWindow().save(shot), app.exit(0)))
    r = app.exec()
    # prima la finestra, poi i dati che usa: al contrario riempiva il registro di errori a ogni chiusura
    import shiboken6
    shiboken6.delete(eng)
    return r


if __name__ == "__main__":
    sys.exit(main())
