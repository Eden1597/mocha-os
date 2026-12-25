"""Catalogo unificato: AppStream (Fedora, RPM Fusion, Terra, Flathub) -> App."""
import re
import subprocess
import threading
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal

DESKTOP_KINDS = {"desktop-application", "web-application"}
RPM_SOURCES = ("fedora", "rpmfusion", "terra", "copr")
LIMIT = 200


@dataclass
class Offer:
    source: str
    ref: str            # ref flatpak "app/<id>/x86_64/stable" o nome pacchetto RPM
    version: str = ""
    size: int | None = None
    installed: bool = False
    origin: str = ""    # repo/remote d'origine


@dataclass
class App:
    key: str
    name: str
    summary: str
    description: str = ""
    icon: str = ""
    categories: list = field(default_factory=list)
    screenshots: list = field(default_factory=list)
    offers: list = field(default_factory=list)
    developer: str = ""
    license: str = ""
    kind: str = "desktop-application"

    @property
    def installed(self):
        return any(o.installed for o in self.offers)


def normalize_id(cid):
    cid = cid.strip().lower()
    return cid[:-8] if cid.endswith(".desktop") else cid


def source_of(origin, bundle_kind):
    o = (origin or "").lower()
    if bundle_kind == "flatpak" or o in ("flathub", "flatpak"):
        return "flathub"
    if o.startswith("rpmfusion"):
        return "rpmfusion"
    if o.startswith("terra"):
        return "terra"
    if o.startswith("copr"):
        return "copr"
    return "fedora"


def _offer(c):
    src = source_of(c.get("origin"), c.get("bundle"))
    ref = c.get("ref") if src == "flathub" else c.get("pkgname")
    return Offer(source=src, ref=ref or "", version=c.get("version", ""), origin=c.get("origin", ""))


def flathub_count(apps):
    return sum(1 for a in apps.values() for o in a.offers if o.source == "flathub")


def merge(components):
    """Raggruppa i componenti per id normalizzato e per alias (desktop-id dei launchable,
    id sostituiti); mai per nome soltanto. Un'offerta per sorgente."""
    apps, alias = {}, {}
    for c in components:
        own = normalize_id(c["id"])
        names = [own] + [normalize_id(a) for a in c.get("aliases") or []]
        key = next((alias[n] for n in names if n in alias), own)
        off = _offer(c)
        if not off.ref:
            continue
        for n in names:
            alias.setdefault(n, key)
        app = apps.get(key)
        if app is None:
            app = apps[key] = App(key=key, name=c["name"], summary=c.get("summary", ""),
                                  description=c.get("description", ""), icon=c.get("icon", ""),
                                  categories=list(c.get("categories", [])),
                                  screenshots=list(c.get("screenshots", [])),
                                  developer=c.get("developer", ""), license=c.get("license", ""),
                                  kind=c.get("kind", "desktop-application"))
        elif off.source == "flathub":
            # Flathub ha di solito screenshot e testi migliori
            app.screenshots = c.get("screenshots") or app.screenshots
            app.icon = c.get("icon") or app.icon
            app.developer = app.developer or c.get("developer", "")
        if all(o.source != off.source for o in app.offers):
            app.offers.append(off)
    _merge_legacy_ids(apps)
    return apps


def _merge_legacy_ids(apps):
    """Vecchi id brevi ("pidgin") e id a dominio inverso ("im.pidgin.pidgin") della stessa
    app: si uniscono solo se l'id breve è l'ultimo segmento dell'altro E il nome è identico."""
    by_short = {}
    for key, app in apps.items():
        if "." not in key:
            by_short.setdefault((key, app.name.strip().lower()), key)
    for key in list(apps):
        app = apps.get(key)
        if app is None or "." not in key:
            continue
        short = by_short.get((key.rsplit(".", 1)[-1], app.name.strip().lower()))
        if not short or short not in apps:
            continue
        target = apps[short]
        for o in app.offers:
            if all(t.source != o.source for t in target.offers):
                target.offers.append(o)
        if any(o.source == "flathub" for o in app.offers):
            target.screenshots = app.screenshots or target.screenshots
            target.icon = app.icon or target.icon
        del apps[key]


def recommended(app):
    """Offerta suggerita: quella installata, poi Flathub per app grafiche, poi RPM."""
    for o in app.offers:
        if o.installed:
            return o
    if app.kind in DESKTOP_KINDS:
        for o in app.offers:
            if o.source == "flathub":
                return o
    for src in RPM_SOURCES:
        for o in app.offers:
            if o.source == src:
                return o
    return app.offers[0] if app.offers else None


def search(apps, query, limit=LIMIT):
    q = (query or "").strip().lower()
    if not q:
        return []
    by_name, by_text = [], []
    for app in apps.values():
        name = app.name.lower()
        if q in name or q in app.key:
            by_name.append((0 if name.startswith(q) else 1, len(name), app))
        elif q in app.summary.lower():
            by_text.append((2, len(name), app))
    by_name.sort(key=lambda t: t[:2])
    by_text.sort(key=lambda t: t[:2])
    return [t[2] for t in by_name + by_text][:limit]


# ---------------------------------------------------------------- AppStream reale
def _pick_icon(comp):
    best, best_w = "", -1
    for ic in comp.get_icons():
        fn = ic.get_filename()
        name = ic.get_name() or ""
        if fn and ic.get_width() > best_w and ic.get_width() <= 128:
            best, best_w = "file://" + fn, ic.get_width()
        elif not best and ic.get_kind().value_nick == "stock":
            best = name
    return best


def _pick_shots(comp):
    out = []
    shots = comp.get_screenshots_all()
    for s in shots[:6]:
        imgs = [i for i in s.get_images_all() if i.get_url()]
        if not imgs:
            continue
        # la più vicina a 1248 px di larghezza, altrimenti la prima
        imgs.sort(key=lambda i: abs((i.get_width() or 1248) - 1248))
        out.append(imgs[0].get_url())
    return out


def load_components():
    import gi
    gi.require_version("AppStream", "1.0")
    from gi.repository import AppStream as AS

    pool = AS.Pool()
    pool.load()
    out = []
    for c in pool.get_components().as_array():
        kind = AS.ComponentKind.to_string(c.get_kind())
        if kind not in ("desktop-application", "console-application", "web-application"):
            continue
        b = c.get_bundle(AS.BundleKind.FLATPAK)
        rel = c.get_releases_plain().get_entries()
        dev = c.get_developer()
        aliases = []
        for lk in (AS.LaunchableKind.DESKTOP_ID,):
            la = c.get_launchable(lk)
            if la:
                aliases += list(la.get_entries())
        aliases += [r for r in c.get_replaces() or []]
        out.append(dict(aliases=aliases,
            id=c.get_id(), name=c.get_name() or c.get_id(), summary=c.get_summary() or "",
            description=c.get_description() or "", icon=_pick_icon(c),
            categories=list(c.get_categories()), screenshots=_pick_shots(c),
            origin=c.get_origin() or "", bundle="flatpak" if b else "package",
            pkgname=c.get_pkgname(), ref=b.get_id() if b else None,
            developer=dev.get_name() if dev else "", license=c.get_project_license() or "",
            kind=kind, version=rel[0].get_version() if rel else ""))
    return out


def installed_sets():
    def run(argv):
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
    rpms = set(run(["rpm", "-qa", "--qf", "%{NAME}\n"]).split())
    fl = set(run(["flatpak", "list", "--app", "--columns=application"]).split())
    return rpms, {x.lower() for x in fl}


def mark_installed(apps, rpms, flatpaks):
    for app in apps.values():
        for o in app.offers:
            if o.source == "flathub":
                parts = o.ref.split("/")
                o.installed = len(parts) > 1 and parts[1].lower() in flatpaks
            else:
                o.installed = o.ref in rpms


def rendi_memoria():
    """Leggere AppStream occupa circa 240 MB che poi non servono più: tornano subito al sistema."""
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


class Catalog(QObject):
    ready = Signal()
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.apps = {}
        self.loading = False

    def load(self):
        if self.loading:
            return
        self.loading = True
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        try:
            apps = merge(load_components())
            mark_installed(apps, *installed_sets())
            self.apps = apps
            self.loading = False
            self.ready.emit()
            rendi_memoria()
        except Exception as e:  # noqa: BLE001 - il motivo va mostrato all'utente
            self.loading = False
            self.failed.emit(str(e))

    def refresh_installed(self):
        threading.Thread(target=lambda: (mark_installed(self.apps, *installed_sets()),
                                         self.ready.emit()), daemon=True).start()
