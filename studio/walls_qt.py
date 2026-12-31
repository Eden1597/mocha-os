"""Oggetto QML `walls` per la pagina Sfondi di Mocha Studio (logica in walls.py)."""
import os, shutil, subprocess, sys, threading

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot

import online
import sources
import temi_qt
import walls
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


class WallsBackend(QObject):
    screensChanged = Signal()
    galleryChanged = Signal()
    rotationChanged = Signal()
    dayChanged = Signal()
    _dayReady = Signal("QVariant")
    busyChanged = Signal()
    statusChanged = Signal()
    _applied = Signal(str, "QVariant")
    _thumbsReady = Signal("QVariant")
    onlineChanged = Signal()
    prefetched = Signal(str, str)
    keysChanged = Signal()           # risultato online -> file intero in cache (per l'anteprima)
    _onlineReady = Signal(int, "QVariant", "QVariant", str)
    _onlineThumbs = Signal(int, "QVariant")

    def __init__(self, on_rotation=None):
        super().__init__()
        self._screens, self._gallery, self._groups = [], [], []
        self._rot = walls.rotation()
        self._day = walls.parse_day("")
        self._dayReady.connect(self._day_done)
        threading.Thread(target=lambda: self._dayReady.emit(walls.day_state()), daemon=True).start()
        self._busy = False
        self._status = ""
        self._on_rotation = on_rotation          # tiene allineata l'impostazione di Studio
        self._applied.connect(self._done)
        self._thumbsReady.connect(self._merge_thumbs)
        self._online, self._ometa, self._obusy, self._oerr, self._oq, self._ogen = [], {}, False, "", {}, 0
        self._known = {}
        self._oseen = set()
        self._full = {}                               # risultato online -> file intero gia' scaricato
        self._fetching = set()                              # id Wallhaven -> risultato (per scaricarlo all'Applica)
        self._onlineReady.connect(self._online_done)
        self._sayLater.connect(self._say)
        self._onlineThumbs.connect(self._online_merge)
        QTimer.singleShot(0, self.refresh)
        threading.Thread(target=self._clean_cache, daemon=True).start()

    @staticmethod
    def _clean_cache(days=7):
        """Le immagini intere scaricate per l'anteprima e mai applicate spariscono dopo una settimana."""
        import time
        try:
            temi_qt.motore.pulisci_colori()               # solo all'avvio: durante l'uso una colorazione provata puo' servire ancora
        except Exception:
            pass
        d = sources.FULL_CACHE
        try:
            for f in os.listdir(d):
                p = os.path.join(d, f)
                if time.time() - os.path.getmtime(p) > days * 86400:
                    os.remove(p)
        except OSError:
            pass

    # ---- proprieta'
    @Property("QVariantList", notify=screensChanged)
    def screens(self):
        return self._screens

    @Property("QVariantList", notify=galleryChanged)
    def gallery(self):
        return self._gallery

    @Property("QVariantList", notify=galleryChanged)
    def groups(self):
        return self._groups

    @Property(bool, notify=rotationChanged)
    def rotation(self):
        return self._rot["enabled"]

    # ---- il desktop che segue la giornata (daycycle.py)
    @Property(bool, notify=dayChanged)
    def dayOn(self):
        return self._day["enabled"]

    @Property(str, notify=dayChanged)
    def dayLock(self):
        return self._day["lock"]

    @Property(str, notify=dayChanged)
    def dayGlass(self):
        return self._day["glass"]

    @Property(bool, notify=dayChanged)
    def dayBright(self):
        return self._day["bright"]

    @Slot(str)
    def setGlass(self, level):
        self._day = dict(self._day, glass=level)
        self.dayChanged.emit()
        self._day_run("glass", level, msg=trad("Vetro ") + level)

    @Slot(bool)
    def setDayBright(self, on):
        self._day = dict(self._day, bright=on)
        self.dayChanged.emit()
        self._day_run("bright", "on" if on else "off",
                      msg=trad("Luminosità dei monitor: ") + (trad("segue la giornata") if on else trad("la regoli tu")))

    @Property(str, notify=dayChanged)
    def dayInfo(self):
        d = self._day
        if not d["phase"]:
            return ""
        names = {"alba": "alba", "giorno": "giorno", "tramonto": "tramonto", "notte": "notte"}
        return trad("Ora: %s  ·  alba %s, tramonto %s") % (names.get(d["phase"], d["phase"]), d["sunrise"], d["sunset"])

    def _day_done(self, d):
        self._day = d
        self.dayChanged.emit()

    def _day_run(self, *args, msg=""):
        def work():
            walls.day_set(*args)
            self._dayReady.emit(walls.day_state())
            if msg:
                self._sayLater.emit(msg)
        threading.Thread(target=work, daemon=True).start()

    @Slot(bool)
    def setDay(self, on):
        if on and not self._rot["enabled"]:
            self.setRotation(True)              # la giornata sceglie tra gli sfondi della rotazione
        self._day = dict(self._day, enabled=on)
        self.dayChanged.emit()
        self._day_run("on" if on else "off",
                      msg=trad("Gli sfondi seguono la giornata") if on else trad("Sfondi di nuovo da tutta la cartella"))

    @Slot(str)
    def setDayLock(self, phase):
        self._day = dict(self._day, lock=phase)
        self.dayChanged.emit()
        self._day_run("lock", phase, msg=trad("Momento fisso: ") + phase if phase else trad("Il momento segue l'ora vera"))

    @Property(int, notify=rotationChanged)
    def minutes(self):
        return self._rot["minutes"]

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property(str, notify=statusChanged)
    def status(self):
        return self._status

    @Property("QVariantList", notify=onlineChanged)
    def online(self):
        return self._online

    @Property(str, constant=True)
    def testQuery(self):  # solo per i collaudi con MGSTUDIO_SHOT
        return os.environ.get("MGSTUDIO_WALLS_QUERY", "")

    @Property(bool, notify=onlineChanged)
    def onlineBusy(self):
        return self._obusy

    @Property(str, notify=onlineChanged)
    def onlineInfo(self):
        if not self._ometa and not self._oerr:
            return ""
        srcs = sorted({i["source"] for i in self._online})
        txt = trad("%d risultati") % len(self._online) + (trad(" da ") + ", ".join(srcs) if srcs else "")
        return txt + (trad("  ·  non risponde: ") + self._oerr if self._oerr else "")

    @Property(bool, notify=onlineChanged)
    def onlineMore(self):
        return any(v.get("more") for v in self._ometa.get("state", {}).values())

    # ---- ricerca online: tutte le fonti insieme (sources.py)
    @Slot("QVariantMap")
    def search(self, q):
        self._ogen += 1
        self._oq = dict(q)
        self._online, self._ometa, self._oerr = [], {}, ""
        self._oseen = set()
        self._run_search(None)

    @Slot()
    def searchMore(self):
        if self._obusy or not self.onlineMore:
            return
        self._run_search(self._ometa.get("state"))

    def _run_search(self, state):
        self._obusy = True
        self.onlineChanged.emit()
        gen, q, seen = self._ogen, dict(self._oq), self._oseen

        def work():
            try:
                items, st, errs = sources.search_all(q.get("query", ""), q, state=state, seen=seen)
                self._onlineReady.emit(gen, items, {"state": st}, ", ".join(e.split(":")[0] for e in errs))
            except Exception as e:
                self._onlineReady.emit(gen, [], {}, trad("ricerca non riuscita (%s)") % e)
                return
            from concurrent.futures import ThreadPoolExecutor, as_completed
            batch = {}
            with ThreadPoolExecutor(6) as pool:   # miniature di fonti diverse in parallelo
                futs = {pool.submit(online.fetch_thumb, it["thumbUrl"], ok=lambda u, it=it: sources.thumb_ok(it)): it
                        for it in items}
                for n, fu in enumerate(as_completed(futs), 1):
                    # "" = miniatura irraggiungibile: di solito anche l'originale e' sparito
                    batch[futs[fu]["path"]] = fu.result() or ""
                    if len(batch) >= 8 or n == len(futs):
                        self._onlineThumbs.emit(gen, dict(batch))
                        batch = {}
        threading.Thread(target=work, daemon=True).start()

    def _online_done(self, gen, items, meta, err):
        if gen != self._ogen:
            return
        self._obusy = False
        self._oerr = err
        if meta:
            self._ometa = meta
        for it in items:
            self._known[it["path"]] = it
        self._online = self._online + list(items)
        self.onlineChanged.emit()

    def _online_merge(self, gen, batch):
        if gen != self._ogen or not batch:
            return
        out = []
        for i in self._online:
            if batch.get(i["path"]) == "":
                continue
            if i["path"] in batch:
                i = dict(i, thumb=batch[i["path"]], file=batch[i["path"]])
                self._known[i["path"]] = i
            out.append(i)
        self._online = out
        self.onlineChanged.emit()

    @Slot(str)
    def openPage(self, path):
        it = self._known.get(path)
        if it and it.get("pageUrl", "").startswith("https://"):
            import subprocess
            subprocess.Popen(["xdg-open", it["pageUrl"]], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Property("QVariantList", constant=True)
    def keySources(self):
        return sources.KEY_INFO

    @Property("QVariantMap", notify=keysChanged)
    def keys(self):
        """Quali fonti hanno le credenziali complete (mai i valori)."""
        k = sources.load_keys()
        return {s: sources.has_keys(s, k) for s in sorted(sources.KEYED)}

    @Slot(str, "QVariantMap")
    def saveKey(self, which, fields):
        """fields: {campo: valore}; i campi vuoti restano com'erano. {} = rimuove la fonte."""
        if which not in sources.KEYED:
            return
        k = sources.load_keys()
        if fields:
            cur = dict(k.get(which, {}))
            cur.update({f: str(v).strip() for f, v in fields.items() if str(v).strip()})
            k[which] = cur
        else:
            k.pop(which, None)
        sources.save_keys(k)
        if which == "reddit":
            sources._REDDIT_TOKEN.clear()
        self.keysChanged.emit()
        ok = sources.has_keys(which, sources.load_keys())
        self._say("%s %s" % (sources.LABEL[which], trad("attivo: comparirà nelle prossime ricerche") if ok
                             else (trad("rimosso") if not fields else trad("salvato, ma mancano dei campi"))))

    @Slot(str)
    def openSignup(self, which):
        url = next((s["url"] for s in sources.KEY_INFO if s["id"] == which), "")
        if url.startswith("https://"):
            import subprocess
            subprocess.Popen(["xdg-open", url], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot(str)
    def prefetch(self, path):
        """Scelto un risultato online: scarica subito l'immagine intera, per un'anteprima nitida."""
        it = self._known.get(path)
        if not it or path in self._fetching:
            return
        if path in self._full and os.path.exists(self._full[path]):
            self.prefetched.emit(path, self._full[path])
            return
        self._fetching.add(path)
        self._say(trad("Scarico l'immagine da %s…") % it["source"])

        def work():
            try:
                f = sources.download(dict(it, credit=""), sources.FULL_CACHE)
                self._full[path] = f
                self.prefetched.emit(path, f)
                self._sayLater.emit(trad("Pronta: %s") % it.get("res", ""))
            except Exception as e:
                self._sayLater.emit(trad("Non riesco a scaricare l'immagine: %s") % e)
            finally:
                self._fetching.discard(path)
        threading.Thread(target=work, daemon=True).start()

    # ---- azioni
    @Slot()
    def refresh(self):
        try:
            self._screens = walls.screens()
        except Exception as e:  # plasmashell non raggiungibile
            self._screens = []
            self._say(trad("Non riesco a leggere i monitor: premi «Aggiorna» tra poco."))
            print("monitor:", e, file=sys.stderr)
        self.screensChanged.emit()
        items = walls.gallery()
        for it in items:
            it["thumb"] = ""
        self._gallery = items
        self._groups = [g for g, _ in walls.GALLERY_DIRS if any(i["group"] == g for i in items)]
        self.galleryChanged.emit()
        self._rot = walls.rotation()
        self.rotationChanged.emit()
        threading.Thread(target=self._make_thumbs, args=([i["file"] for i in items],), daemon=True).start()

    def _make_thumbs(self, files):
        batch = {}
        for n, f in enumerate(files, 1):
            t = walls.gallery_thumb(f)
            if t:
                batch[f] = t
            if len(batch) >= 12 or n == len(files):
                self._thumbsReady.emit(dict(batch))
                batch = {}

    def _merge_thumbs(self, batch):
        if not batch:
            return
        self._gallery = [dict(i, thumb=batch.get(i["file"], i["thumb"])) for i in self._gallery]
        self.galleryChanged.emit()

    @Slot(str, "QVariantMap")
    def apply(self, mode, picks):
        if self._busy or not self._screens:
            return
        self._busy = True
        self.busyChanged.emit()
        self._say(trad("Applico gli sfondi…") if mode != "span" else trad("Preparo lo sfondo esteso…"))
        scr = [dict(s) for s in self._screens]
        # {path, colore}: nostro sfondo che di giorno e di notte cambia colori (temi.py)
        coppie = {}
        picks = dict(picks)
        for k, v in picks.items():
            if isinstance(v, dict):
                nome, formato = temi_qt.leggi_nome(v["path"])
                coppie[k] = {"nome": nome, "colore": v["colore"], "formato": formato}
                picks[k] = v["path"]
        was_rot = self._rot["enabled"]

        known = dict(self._known)
        full = dict(self._full)

        def work():
            try:
                picks2, warn = {}, []
                for k, v in dict(picks).items():
                    if isinstance(v, str) and v in known:
                        pre = full.get(v)
                        if pre and os.path.exists(pre):       # gia' scaricata per l'anteprima
                            os.makedirs(online.DEST, exist_ok=True)
                            dst = os.path.join(online.DEST, os.path.basename(pre))
                            if not os.path.exists(dst):
                                shutil.copy2(pre, dst)
                            if known[v].get("credit"):
                                sources.add_credit(online.DEST, os.path.basename(dst), known[v]["credit"])
                            v = dst
                        else:
                            self._say_later(trad("Scarico lo sfondo da %s…") % known[v]["source"])
                            v = sources.download(known[v])
                        w = walls.small_warning(v, mode, scr if k == "all" else
                                                [x for x in scr if str(x["id"]) == k])
                        if w:
                            warn.append(w)
                    picks2[k] = v
                if coppie:
                    res = temi_qt.applica_coppia(mode, {**picks2, **coppie})
                else:
                    res = walls.apply(mode, picks2, scr)
                    subprocess.run([sys.executable, temi_qt.MOTORE, "scelto"], capture_output=True, timeout=120)
                msg = ("ok|" + "; ".join(warn)) if res else trad("niente da applicare")
            except Exception as e:
                msg = trad("errore: %s") % e
            self._applied.emit(msg, was_rot)
        threading.Thread(target=work, daemon=True).start()

    def _done(self, msg, was_rot):
        self._busy = False
        self.busyChanged.emit()
        warn = ""
        if msg.startswith("ok|"):
            msg, warn = "ok", msg[3:]
        if msg == "ok":
            self._say((trad("Attenzione: ") + warn + ". " if warn else trad("Sfondi applicati: accento e schermata di blocco si aggiornano da soli."))
                      + (trad(" Rotazione automatica spenta.") if was_rot else ""))
        elif msg == trad("niente da applicare"):
            self._say(trad("Scegli prima uno sfondo"))
        else:
            self._say(trad("Non sono riuscito ad applicare gli sfondi (%s)") % msg)
        try:
            self._screens = walls.screens()
            self.screensChanged.emit()
        except Exception:
            pass
        self._rot = walls.rotation()
        self.rotationChanged.emit()
        if self._on_rotation:
            self._on_rotation(self._rot["enabled"])
        if msg == "ok":
            self._reload_gallery()

    def _reload_gallery(self):
        old = {i["file"]: i["thumb"] for i in self._gallery}
        items = walls.gallery()
        for it in items:
            it["thumb"] = old.get(it["file"], "")
        self._gallery = items
        self._groups = [g for g, _ in walls.GALLERY_DIRS if any(i["group"] == g for i in items)]
        self.galleryChanged.emit()
        missing = [i["file"] for i in items if not i["thumb"]]
        if missing:
            threading.Thread(target=self._make_thumbs, args=(missing,), daemon=True).start()

    @Slot(bool)
    def setRotation(self, on):
        walls.set_rotation(on)
        self._rot = walls.rotation()
        self.rotationChanged.emit()
        if self._on_rotation:
            self._on_rotation(self._rot["enabled"])
        self._say(trad("Rotazione automatica %s") % (trad("accesa: ogni %d min") % self._rot["minutes"] if self._rot["enabled"] else trad("spenta")))

    _sayLater = Signal(str)

    def _say_later(self, msg):
        self._sayLater.emit(msg)

    def _say(self, msg):
        self._status = msg
        self.statusChanged.emit()
