"""Oggetto `store` esposto al QML: catalogo, sorgenti, operazioni, aggiornamenti."""
import json
import os
import subprocess
import sys
import threading

from PySide6.QtCore import Property, QObject, QProcess, QTimer, QUrl, Signal, Slot
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from mochastore import catalog as C
from mochastore import sources as S
from mochastore import theme
from mochastore.backends import appimage as AI
from mochastore.backends import flatpak as FP
from mochastore.backends import github as GH
from mochastore.backends import kdestore as KS
from mochastore.backends import rpm as RP
from mochastore.jobs import JobQueue
from mochastore.network import Watcher
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

CATEGORIES = [
    dict(key="games", label=trad("Giochi"), icon="applications-games-symbolic", cats=["Game"]),
    dict(key="graphics", label=trad("Grafica e foto"), icon="applications-graphics-symbolic", cats=["Graphics"]),
    dict(key="media", label=trad("Audio e video"), icon="applications-multimedia-symbolic", cats=["AudioVideo", "Audio", trad("Video")]),
    dict(key="internet", label="Internet", icon="applications-internet-symbolic", cats=["Network"]),
    dict(key="office", label=trad("Ufficio"), icon="applications-office-symbolic", cats=["Office"]),
    dict(key="dev", label=trad("Sviluppo"), icon="applications-development-symbolic", cats=["Development"]),
    dict(key="education", label=trad("Istruzione e scienza"), icon="applications-education-symbolic", cats=["Education", "Science"]),
    dict(key="system", label=trad("Sistema e utilità"), icon="applications-utilities-symbolic", cats=["System", "Utility", "Settings"]),
]
SENZA_RETE = trad("Sei senza Internet.")
FEATURED = ["org.mozilla.firefox", "org.videolan.vlc", "com.obsproject.studio", "org.kde.krita",
            "org.gimp.gimp", "com.valvesoftware.steam", "org.libreoffice.libreoffice",
            "com.discordapp.discord"]
APP_DIRS = ["/usr/share/applications", "/var/lib/flatpak/exports/share/applications",
            os.path.expanduser("~/.local/share/applications")]


def quality(a):
    """Ordinamento senza dati di popolarità: prima le app presenti in più sorgenti,
    con screenshot e descrizione ricca (di solito le più curate), poi per nome."""
    return (-len(a.offers), not a.screenshots, -(min(len(a.description), 1600) // 400),
            not a.name[:1].isalnum(), a.name.lower())


class Backend(QObject):
    accentChanged = Signal()
    catalogChanged = Signal()
    loadingChanged = Signal()
    sourcesChanged = Signal()
    jobsChanged = Signal()
    updatesChanged = Signal()
    bannerChanged = Signal()
    kdeChanged = Signal()
    appimageChanged = Signal()
    coprChanged = Signal()
    githubChanged = Signal()
    _ghReady = Signal(str, list, str)
    _ghInfo = Signal(str, str, "QVariant")
    _updatesReady = Signal(list)
    _offlineReady = Signal(int)
    _sourcesReady = Signal(object, object)
    _coprReady = Signal(list)

    def __init__(self, parent=None, autoload=True, run_jobs=True):
        super().__init__(parent)
        self._accent = theme.accent()
        self._catalog = C.Catalog(self)
        self._catalog.ready.connect(self._on_catalog)
        self._catalog.failed.connect(self._on_catalog_failed)
        self._apps = {}
        self._loading = autoload
        self._error = ""
        self._queue = JobQueue(self, paused=not run_jobs)
        self._queue.changed.connect(self.jobsChanged)
        self._queue.jobFinished.connect(self._on_job_finished)
        self._queue.networkWarning.connect(self._set_banner)
        self._banner = ""
        self._job_keys = {}          # job -> chiave app/sorgente
        self._settings = S.load_settings()
        self._sources = S.detect(set(), set(), self._settings)
        self._repo_ids = set()
        self._updates, self._upd_loading, self._upd_checked = [], False, False
        self._upd_error = ""
        self._kde, self._kde_loading, self._kde_error = [], False, ""
        self._appimages, self._ai_loading, self._ai_senza_rete = [], False, False
        self._copr = []
        self._gh, self._gh_query, self._gh_loading, self._gh_error = [], "", False, ""
        self._nam = QNetworkAccessManager(self)
        self._updatesReady.connect(self._set_updates)
        self._offline = 0
        self._offlineReady.connect(self._set_offline)
        self._sourcesReady.connect(self._set_sources)
        self._coprReady.connect(self._set_copr)
        self._ghReady.connect(self._set_github)
        self._ghInfo.connect(self._set_github_info)
        if autoload:
            self._watch = Watcher(self)
            self._watch.connectionChanged.connect(self._queue.on_connection_changed)
            self._watch.connectionChanged.connect(self._torna_rete)
            self._catalog.load()
            self.refreshSources()
            if self._settings.get("appimage"):
                self._load_appimages()

    # ------------------------------------------------------------------ util
    def set_apps(self, apps):
        self._apps = apps
        self._loading = False
        self.catalogChanged.emit()
        self.loadingChanged.emit()

    def _card(self, a):
        rec = C.recommended(a)
        return dict(key=a.key, name=a.name, summary=a.summary, icon=a.icon or "application-x-executable",
                    sources=[o.source for o in a.offers], installed=a.installed,
                    recommended=rec.source if rec else "")

    def _ai_card(self, a):
        return dict(key=a["key"], name=a["name"], summary=a["summary"], icon=a["icon"] or "application-x-executable",
                    sources=["appimage"], installed=AI.installed(a["name"]), recommended="appimage")

    def _find_ai(self, key):
        return next((a for a in self._appimages if a["key"] == key), None)

    def _submit(self, title, argv, kind, key):
        job = self._queue.submit(title, argv, kind)
        self._job_keys[job] = key
        return job

    # ------------------------------------------------------------------ proprietà
    @Property(str, notify=accentChanged)
    def accent(self):
        return self._accent

    @Property(str, constant=True)
    def startPage(self):
        return os.environ.get("MOCHASTORE_PAGE", "home")

    @Property(str, constant=True)
    def startQuery(self):
        return os.environ.get("MOCHASTORE_QUERY", "")

    @Property(str, constant=True)
    def startApp(self):
        return os.environ.get("MOCHASTORE_APP", "")

    @Property(bool, notify=loadingChanged)
    def loading(self):
        return self._loading

    @Property(bool, notify=catalogChanged)
    def flathubMissing(self):
        return not self._loading and C.flathub_count(self._apps) == 0

    @Slot()
    def refreshFlathub(self):
        self._submit(trad("Aggiorno il catalogo di Flathub"),
                     ["flatpak", "update", "--appstream", "--system", "-y", "--noninteractive"],
                     "flatpak", "source:flathub-appstream")

    @Property(str, notify=loadingChanged)
    def catalogError(self):
        return self._error

    @Property(int, notify=catalogChanged)
    def appCount(self):
        return len(self._apps) + len(self._appimages)

    @Property("QVariantList", constant=True)
    def categories(self):
        return [dict(key=c["key"], label=c["label"], icon=c["icon"]) for c in CATEGORIES]

    @Property("QVariantList", notify=catalogChanged)
    def featured(self):
        return [self._card(self._apps[k]) for k in FEATURED if k in self._apps]

    @Property("QVariantList", notify=catalogChanged)
    def installed(self):
        out = [self._card(a) for a in self._apps.values() if a.installed and a.kind != "console-application"]
        out += [self._ai_card(a) for a in self._appimages if AI.installed(a["name"])]
        return sorted(out, key=lambda c: c["name"].lower())

    @Property("QVariantList", notify=sourcesChanged)
    def sources(self):
        return [dict(key=s.key, name=s.name, kind=s.kind, description=s.description, official=s.official,
                     enabled=s.enabled, toggle=s.toggle, color=theme.SOURCE_COLORS.get(s.key, "#cdd6f4"))
                for s in self._sources]

    @Property("QVariantList", notify=sourcesChanged)
    def coprRepos(self):
        return S.copr_list(self._repo_ids)

    @Property("QVariantList", notify=jobsChanged)
    def jobs(self):
        return list(reversed(self._queue.jobs))

    @Property(int, notify=jobsChanged)
    def activeJobs(self):
        return sum(1 for j in self._queue.jobs if j.active)

    @Property("QVariantMap", notify=jobsChanged)
    def busy(self):
        """chiave app -> {state, progress} dei job attivi."""
        return {self._job_keys[j]: dict(state=j.state, progress=j.progress)
                for j in self._queue.jobs if j.active and j in self._job_keys}

    @Property(str, notify=bannerChanged)
    def banner(self):
        return self._banner

    @Property("QVariantList", notify=updatesChanged)
    def updates(self):
        return self._updates

    @Property(str, notify=updatesChanged)
    def updatesError(self):
        return self._upd_error

    @Property(bool, notify=updatesChanged)
    def updatesChecked(self):
        return self._upd_checked

    @Property(bool, notify=updatesChanged)
    def updatesLoading(self):
        return self._upd_loading

    @Property("QVariantList", notify=kdeChanged)
    def kdeItems(self):
        return self._kde

    @Property(bool, notify=kdeChanged)
    def kdeLoading(self):
        return self._kde_loading

    @Property(str, notify=kdeChanged)
    def kdeError(self):
        return self._kde_error

    @Property("QVariantList", constant=True)
    def kdeKinds(self):
        return [dict(key=k, label=KS.LABELS[k]) for k in KS.CATEGORIES]

    @Property("QVariantList", notify=coprChanged)
    def coprResults(self):
        return self._copr

    @Property("QVariantList", notify=githubChanged)
    def githubResults(self):
        return [dict(r, installed=GH.installed(r["repo"])) for r in self._gh]

    @Property(bool, notify=githubChanged)
    def githubLoading(self):
        return self._gh_loading

    @Property(str, notify=githubChanged)
    def githubError(self):
        return self._gh_error

    @Property(bool, notify=sourcesChanged)
    def githubOn(self):
        return self._settings.get("github", True)

    # ------------------------------------------------------------------ catalogo
    def _on_catalog(self):
        self.set_apps(self._catalog.apps)

    def _on_catalog_failed(self, msg):
        self._error = trad("Non riesco a leggere il catalogo delle app: ") + msg
        self._loading = False
        self.loadingChanged.emit()

    @Slot(str, result="QVariantList")
    def search(self, query):
        res = [self._card(a) for a in C.search(self._apps, query)]
        q = (query or "").strip().lower()
        if q:
            res += [self._ai_card(a) for a in self._appimages
                    if q in a["name"].lower() or q in a["summary"].lower()][:40]
        return res

    @Slot(str, result="QVariantList")
    def byCategory(self, key):
        cat = next((c for c in CATEGORIES if c["key"] == key), None)
        if not cat:
            return []
        wanted = set(cat["cats"])
        apps = [a for a in self._apps.values()
                if a.kind != "console-application" and wanted & set(a.categories)]
        apps.sort(key=quality)
        return [self._card(a) for a in apps[:120]]

    @Slot(str, result="QVariantMap")
    def app(self, key):
        ai = self._find_ai(key)
        if ai:
            return dict(key=key, name=ai["name"], summary=ai["summary"], description=ai["description"],
                        icon=ai["icon"], screenshots=ai["screenshots"], developer=ai["repo"],
                        license=ai["license"], recommended="appimage",
                        offers=[dict(source="appimage", version=trad("ultima release GitHub"),
                                     installed=AI.installed(ai["name"]), ref=ai["repo"])])
        a = self._apps.get(key)
        if not a:
            return {}
        rec = C.recommended(a)
        return dict(key=a.key, name=a.name, summary=a.summary, description=a.description,
                    icon=a.icon or "application-x-executable", screenshots=a.screenshots,
                    developer=a.developer, license=a.license, recommended=rec.source if rec else "",
                    offers=[dict(source=o.source, version=o.version, installed=o.installed, ref=o.ref)
                            for o in a.offers])

    # ------------------------------------------------------------------ operazioni
    def _offer(self, key, source):
        a = self._apps.get(key)
        return next((o for o in a.offers if o.source == source), None) if a else None

    @Slot(str, str)
    def install(self, key, source):
        if source == "appimage":
            ai = self._find_ai(key)
            if ai:
                self._submit(trad("Installo %s (AppImage)") % ai["name"], AI.install_cmd(ai), "file", key)
            return
        off = self._offer(key, source)
        if not off:
            return
        name = self._apps[key].name
        label = theme.SOURCE_NAMES.get(source, source)
        if source == "flathub":
            self._submit(trad("Installo %s da %s") % (name, label), FP.install_cmd(off), "flatpak", key)
        else:
            try:
                self._submit(trad("Installo %s da %s") % (name, label), RP.install_cmd(off), "rpm", key)
            except ValueError:
                pass

    @Slot(str, str)
    def remove(self, key, source):
        if source == "appimage":
            ai = self._find_ai(key)
            if ai:
                self._submit(trad("Rimuovo %s") % ai["name"], AI.remove_cmd(ai), "file", key)
            return
        off = self._offer(key, source)
        if not off:
            return
        name = self._apps[key].name
        if source == "flathub":
            self._submit(trad("Rimuovo %s") % name, FP.remove_cmd(off), "flatpak", key)
        else:
            try:
                self._submit(trad("Rimuovo %s") % name, RP.remove_cmd(off), "rpm", key)
            except ValueError:
                pass

    @Slot(str)
    def launch(self, key):
        ai = self._find_ai(key)
        if ai:
            QProcess.startDetached(AI.paths(ai["name"])[0], [])
            return
        a = self._apps.get(key)
        if not a:
            return
        inst = [o for o in a.offers if o.installed]
        if any(o.source == "flathub" for o in inst):
            off = next(o for o in inst if o.source == "flathub")
            cmd = FP.run_cmd(off)
            QProcess.startDetached(cmd[0], cmd[1:])
            return
        for d in APP_DIRS:
            try:
                names = os.listdir(d)
            except OSError:
                continue
            for n in names:
                if n.lower() in (a.key + ".desktop", a.key):
                    QProcess.startDetached("kioclient", ["exec", os.path.join(d, n)])
                    return
        for o in inst:
            QProcess.startDetached("kioclient", ["exec", "/usr/share/applications/%s.desktop" % o.ref])
            return

    @Slot(int)
    def cancelJob(self, job_id):
        for j in self._queue.jobs:
            if j.jobId == job_id:
                self._queue.cancel(j)

    @Slot(int)
    def retryJob(self, job_id):
        for j in self._queue.jobs:
            if j.jobId == job_id:
                self._queue.retry(j)

    @Slot()
    def clearJobs(self):
        self._queue.clear_finished()
        self._job_keys = {j: k for j, k in self._job_keys.items() if j in self._queue.jobs}

    @Slot()
    def dismissBanner(self):
        self._set_banner("")

    def _set_banner(self, text):
        self._banner = text
        self.bannerChanged.emit()

    def _on_job_finished(self, job):
        key = self._job_keys.get(job, "")
        if job.state == "failed" and "connessione" in job.message:
            self._set_banner(job.message)
        if key.startswith("source:"):
            self.refreshSources()
            if key in ("source:rpmfusion", "source:terra", "source:flathub-appstream") and job.state == "done":
                self._catalog.loading = False
                self._catalog.load()      # nuovi metadati AppStream
            return
        if key.startswith("kde:"):
            return
        if key.startswith("github:"):
            self.githubChanged.emit()
            self._catalog.refresh_installed()
            return
        if key == "offline":
            self._check_offline()
            return
        if job.state == "done":
            if key == "updates":
                self.refreshUpdates()
            self._catalog.refresh_installed()
            self.appimageChanged.emit()
            self.catalogChanged.emit()

    # ------------------------------------------------------------------ sorgenti
    @Slot()
    def refreshSources(self):
        def work():
            repos, remotes = S.scan()
            self._sourcesReady.emit(repos, remotes)
        threading.Thread(target=work, daemon=True).start()

    def _set_sources(self, repos, remotes):
        self._repo_ids = repos
        self._sources = S.detect(repos, remotes, self._settings)
        self.sourcesChanged.emit()

    @Slot(str, bool)
    def toggleSource(self, key, on):
        src = next((s for s in self._sources if s.key == key), None)
        if not src or not src.toggle:
            return
        if key == "github":
            self._settings["github"] = on
            S.save_settings(self._settings)
            src.enabled = on
            self._gh_query = ""
            self._gh = []
            self.sourcesChanged.emit()
            self.githubChanged.emit()
            return
        if key == "appimage":
            self._settings["appimage"] = on
            S.save_settings(self._settings)
            src.enabled = on
            self.sourcesChanged.emit()
            if on:
                self._load_appimages()
            else:
                self._appimages = []
                self.catalogChanged.emit()
            return
        cmd = src.enable_cmd if on else src.disable_cmd
        if cmd:
            self._submit((trad("Attivo la sorgente %s") if on else trad("Disattivo la sorgente %s")) % src.name, cmd, "rpm", "source:" + key)

    @Slot(str, result=bool)
    def addCopr(self, name):
        try:
            cmd = S.copr_enable_cmd(name.strip())
        except ValueError:
            return False
        self._submit(trad("Aggiungo il COPR %s") % name.strip(), cmd, "rpm", "source:copr")
        return True

    @Slot(str)
    def removeCopr(self, name):
        try:
            self._submit(trad("Rimuovo il COPR %s") % name, S.copr_disable_cmd(name), "rpm", "source:copr")
        except ValueError:
            pass

    @Slot(str)
    def searchCopr(self, query):
        repos = sorted(r for r in self._repo_ids if r.startswith("copr:"))
        cmd = RP.search_copr_cmd(query, repos)
        if not cmd:
            self._set_copr([])
            return

        def work():
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=90).stdout
            except (OSError, subprocess.TimeoutExpired):
                out = ""
            self._coprReady.emit(RP.parse_repoquery(out)[:30])
        threading.Thread(target=work, daemon=True).start()

    def _set_copr(self, items):
        rpms = set()
        if items:
            try:
                out = subprocess.run(["rpm", "-q", "--qf", "%{NAME}\n"] + [i["name"] for i in items],
                                     capture_output=True, text=True, timeout=20).stdout
                # le righe dei pacchetti non installati sono frasi con spazi: si scartano
                rpms = {ln.strip() for ln in out.splitlines() if ln.strip() and " " not in ln.strip()}
            except (OSError, subprocess.TimeoutExpired):
                pass
        for i in items:
            i["installed"] = i["name"] in rpms
        self._copr = items
        self.coprChanged.emit()

    @Slot(str)
    def installPackage(self, name):
        try:
            self._submit(trad("Installo %s (COPR)") % name, RP.install_cmd(C.Offer("copr", name)), "rpm",
                         "copr:" + name)
        except ValueError:
            pass

    # ------------------------------------------------------------------ GitHub
    @Slot(str)
    def searchGithub(self, query):
        """Cerca su GitHub (dopo una breve pausa nella digitazione: la ricerca anonima e' limitata)."""
        q = query.strip()
        if q == self._gh_query:
            return
        self._gh_query = q
        if len(q) < 2 or not self.githubOn:
            self._gh, self._gh_loading, self._gh_error = [], False, ""
            self.githubChanged.emit()
            return
        if not hasattr(self, "_gh_timer"):
            self._gh_timer = QTimer(self, singleShot=True, interval=700)
            self._gh_timer.timeout.connect(self._github_now)
        self._gh_loading = True
        self.githubChanged.emit()
        self._gh_timer.start()

    def _github_now(self):
        q = self._gh_query

        def work():
            try:
                self._ghReady.emit(q, GH.parse_search(GH.get(GH.search_path(q))), "")
            except OSError as e:
                code = getattr(e, "code", 0)
                msg = (trad("GitHub chiede di aspettare un minuto prima di cercare ancora.") if code in (403, 429)
                       else trad("GitHub non risponde: controlla la connessione."))
                self._ghReady.emit(q, [], msg)
            except ValueError:
                self._ghReady.emit(q, [], trad("Risposta di GitHub non leggibile."))
        threading.Thread(target=work, daemon=True).start()

    def _set_github(self, q, items, err):
        if q != self._gh_query:          # risposta di una ricerca vecchia
            return
        self._gh, self._gh_loading, self._gh_error = [dict(r, checking=True) for r in items], False, err
        self.githubChanged.emit()
        # poi, per i primi progetti, si guarda l'ultima versione: per quali sistemi e' e se si installa davvero
        repos = [(r["repo"], r.get("topics") or []) for r in items[:10]]

        def work():
            for repo, topics in repos:
                if q != self._gh_query:
                    return
                try:
                    info = GH.inspect(repo, topics)
                except (OSError, ValueError) as e:
                    code = getattr(e, "code", 0)
                    info = {"platforms": GH.platforms([], topics), "kind": "", "unknown": True,
                            "note": trad("limite di GitHub: riprova tra poco") if code in (403, 429) else ""}
                self._ghInfo.emit(q, repo, info)
        threading.Thread(target=work, daemon=True).start()

    def _set_github_info(self, q, repo, info):
        if q != self._gh_query:
            return
        self._gh = [dict(r, checking=False, **info) if r["repo"] == repo else r for r in self._gh]
        self.githubChanged.emit()

    @Slot(str)
    def installGithub(self, repo):
        if GH.REPO_RE.match(repo):
            self._submit(trad("Installo %s da GitHub") % repo, GH.install_cmd(repo), "github", "github:" + repo)

    @Slot(str)
    def removeGithub(self, repo):
        if GH.REPO_RE.match(repo):
            self._submit(trad("Rimuovo %s") % repo, GH.remove_cmd(repo), "github", "github:" + repo)

    # ------------------------------------------------------------------ aggiornamenti
    @Slot()
    def refreshUpdates(self):
        if self._upd_loading:
            return
        self._upd_loading = True
        self.updatesChanged.emit()
        if not self._queue.paused:
            self._check_offline()

        def run(cmd, env=None):
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
                ok = RP.pkcon_ok(r.returncode) if cmd[:1] == ["pkcon"] else r.returncode == 0
                return ok, r.stdout
            except (OSError, subprocess.TimeoutExpired):
                return False, ""

        def work():
            failed = []
            ok, out = run(FP.list_updates_cmd())
            if not ok:
                failed.append("Flatpak")
            ups = [dict(u, kind="flatpak") for u in FP.parse_updates(out)]
            ok, out = run(RP.list_updates_cmd(), RP.list_updates_env())
            if not ok:
                failed.append(trad("pacchetti di sistema"))
            ups += [dict(u, kind="rpm") for u in RP.parse_updates(out)]
            self._updatesReady.emit([ups, failed])
        threading.Thread(target=work, daemon=True).start()

    def _set_updates(self, payload):
        self._set_updates_result(*payload)

    def _set_updates_result(self, ups, failed):
        self._updates, self._upd_loading, self._upd_checked = ups, False, True
        self._upd_error = (trad("Non sono riuscito a controllare: ") + ", ".join(failed)
                           + trad(". Controlla la connessione e riprova.")) if failed else ""
        self.updatesChanged.emit()

    @Property(bool, notify=updatesChanged)
    def snapshotsReady(self):
        import time
        now = time.monotonic()
        if now - getattr(self, "_snap_at", -99) > 30:      # snapper costa un processo: al massimo ogni 30 s
            self._snap_ready, self._snap_at = RP.snapshots_ready(), now
        return self._snap_ready

    @Property(int, notify=updatesChanged)
    def offlinePending(self):
        """Pacchetti pronti da installare al prossimo riavvio."""
        return self._offline

    def _snapshot(self, why):
        self._snap_at = -99
        if self.snapshotsReady:
            self._submit(trad("Snapshot del sistema"), RP.snapshot_cmd("Mocha Store: " + why), "rpm", "snapshot")

    @Slot()
    def updateAll(self):
        if any(u["kind"] == "flatpak" for u in self._updates):
            self._submit(trad("Aggiorno le app Flatpak"), FP.update_all_cmd(), "flatpak", "updates")
        if any(u["kind"] == "rpm" for u in self._updates):
            self._snapshot(trad("prima dell'aggiornamento"))
            self._submit(trad("Aggiorno i pacchetti di sistema"), RP.update_all_cmd(), "rpm", "updates")

    @Slot()
    def updateOnReboot(self):
        """Le app Flatpak subito; i pacchetti di sistema scaricati ora e installati al riavvio,
        a sistema fermo (il modo piu' sicuro per gli aggiornamenti grossi)."""
        if any(u["kind"] == "flatpak" for u in self._updates):
            self._submit(trad("Aggiorno le app Flatpak"), FP.update_all_cmd(), "flatpak", "updates")
        if any(u["kind"] == "rpm" for u in self._updates):
            self._submit(trad("Scarico gli aggiornamenti di sistema"), RP.offline_download_cmd(), "rpm", "download")
            self._snapshot(trad("prima dell'aggiornamento al riavvio"))
            self._submit(trad("Preparo l'installazione al riavvio"), RP.offline_trigger_cmd(), "rpm", "offline")

    @Slot()
    def cancelOffline(self):
        self._submit(trad("Annullo l'aggiornamento al riavvio"), RP.offline_cancel_cmd(), "rpm", "offline")

    @Slot()
    def rebootNow(self):
        """La finestra di riavvio di Plasma (con il conto alla rovescia e Annulla)."""
        QProcess.startDetached("qdbus-qt6", ["org.kde.LogoutPrompt", "/LogoutPrompt", "org.kde.LogoutPrompt.promptReboot"])

    def _check_offline(self):
        def work():
            try:
                r = subprocess.run(RP.offline_prepared_cmd(), capture_output=True, text=True, timeout=60,
                                   env=RP.list_updates_env())
                n = RP.parse_offline_prepared(r.stdout) if r.returncode == 0 else 0
            except (OSError, subprocess.SubprocessError):
                n = 0
            self._offlineReady.emit(n)
        threading.Thread(target=work, daemon=True).start()

    def _set_offline(self, n):
        self._offline = n
        self.updatesChanged.emit()

    # ------------------------------------------------------------------ rete (AppImage, KDE Store)
    def _get(self, url, done):
        req = QNetworkRequest(QUrl(url))
        req.setHeader(QNetworkRequest.UserAgentHeader, "MochaStore/1.0")
        req.setTransferTimeout(30000)
        reply = self._nam.get(req)

        def finished():
            ok = reply.error() == QNetworkReply.NoError
            data = bytes(reply.readAll()) if ok else b""
            err = "" if ok else SENZA_RETE if reply.error() in (
                QNetworkReply.HostNotFoundError, QNetworkReply.TemporaryNetworkFailureError,
                QNetworkReply.NetworkSessionFailedError, QNetworkReply.UnknownNetworkError) else reply.errorString()
            reply.deleteLater()
            done(data, err)
        reply.finished.connect(finished)

    def _torna_rete(self):
        """La connessione è cambiata: se l'elenco era rimasto indietro si riprova, e l'avviso sparisce da solo."""
        if self._ai_senza_rete and self._settings.get("appimage"):
            QTimer.singleShot(2500, self._load_appimages)

    def _load_appimages(self):
        if self._ai_loading:
            return
        self._ai_loading = True

        def done(data, err):
            self._ai_loading = False
            if not err and self._banner.startswith(SENZA_RETE):
                self._set_banner("")
            gia, self._ai_senza_rete = self._ai_senza_rete, err == SENZA_RETE
            try:
                self._appimages = AI.parse_feed(json.loads(data)) if data else self._appimages
            except ValueError:
                self._appimages = []
            if err != SENZA_RETE and err:
                print("AppImage:", err, file=sys.stderr)
            if err and not (gia and err == SENZA_RETE):      # avviso già dato (e magari chiuso): non si ripete
                self._set_banner(SENZA_RETE + trad(" Le app già in elenco si vedono, ma per installarle serve la connessione.") if err == SENZA_RETE
                                 else trad("Non riesco a leggere l'elenco delle AppImage: riprova più tardi."))
            self.catalogChanged.emit()
        self._get(AI.FEED_URL, done)

    @Slot(str, str)
    def kdeBrowse(self, kind, query):
        if kind not in KS.CATEGORIES:
            return
        self._kde_loading, self._kde_error = True, ""
        self.kdeChanged.emit()

        def done(data, err):
            self._kde = [dict(it, kind=kind) for it in KS.parse_ocs(data.decode("utf-8", "replace"))] if data else []
            self._kde_loading = False
            self._kde_error = "" if not err else SENZA_RETE + trad(" Collegati e premi «Riprova».") if err == SENZA_RETE else trad("KDE Store non risponde: riprova più tardi.")
            self.kdeChanged.emit()
        self._get(KS.browse_url(kind, query), done)

    @Slot(str, str, int)
    def kdeInstall(self, kind, item_id, index):
        it = next((i for i in self._kde if i["id"] == item_id), None)
        if not it or not (0 <= index < len(it["downloads"])):
            return
        dl = it["downloads"][index]
        self._submit(trad("Installo %s (%s)") % (it["name"], KS.LABELS.get(kind, kind)),
                     KS.install_cmd(kind, dl["url"], dl["name"]), "file", "kde:" + item_id)
