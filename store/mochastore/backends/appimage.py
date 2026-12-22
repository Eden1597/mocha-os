"""AppImage dal catalogo AppImageHub."""
import html
import os
import re
import sys

FEED_URL = "https://appimage.github.io/feed.json"
DB_URL = "https://appimage.github.io/database/"
APPS_DIR = os.path.expanduser("~/Applications")
STORE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return s or "app"


def _plain(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text or ""))).strip()


def parse_feed(feed):
    items = feed.get("items") if isinstance(feed, dict) else None
    if not isinstance(items, list):
        return []
    out = []
    for it in items:
        if not isinstance(it, dict) or not it.get("name"):
            continue
        repo = next((ln.get("url") for ln in it.get("links") or []
                     if isinstance(ln, dict) and ln.get("type") == "GitHub"), None)
        if not repo or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            continue
        icons = it.get("icons") or []
        shots = it.get("screenshots") or []
        out.append(dict(
            key="appimage:" + slug(it["name"]), name=it["name"], summary=_plain(it.get("description"))[:160],
            description=_plain(it.get("description")), repo=repo,
            icon=DB_URL + icons[0] if icons else "",
            screenshots=[DB_URL + s for s in shots[:4] if isinstance(s, str)],
            categories=[c for c in it.get("categories") or [] if isinstance(c, str)],
            license=it.get("license") or ""))
    return out


def pick_asset(assets):
    cands = [a for a in assets if a.get("name", "").endswith(".AppImage")]
    for a in cands:
        if re.search(r"x86[_-]64|amd64", a["name"], re.I):
            return a
    cands = [a for a in cands if not re.search(r"arm|aarch64|i[36]86", a["name"], re.I)]
    return cands[0] if cands else None


def _clean(text):
    return re.sub(r"[\x00-\x1f\x7f;]+", " ", text or "").strip()


def desktop_entry(name, path, icon, categories):
    name = _clean(name) or "AppImage"
    cats = "".join(re.sub(r"[^A-Za-z0-9-]", "", c) + ";" for c in categories
                   if re.sub(r"[^A-Za-z0-9-]", "", c)) or "Utility;"
    icon = _clean(icon)
    return ("[Desktop Entry]\nType=Application\nName=%s\nExec=\"%s\" %%U\nIcon=%s\n"
            "Categories=%s\nTerminal=false\nX-MochaStore=appimage\n" % (name, path, icon or "application-x-executable", cats))


def paths(name):
    s = slug(name)
    return (os.path.join(APPS_DIR, s + ".AppImage"),
            os.path.expanduser("~/.local/share/applications/appimage-%s.desktop" % s))


def installed(name):
    return os.path.exists(paths(name)[0])


def install_cmd(app):
    return [sys.executable, "-m", "mochastore.backends.fetch", "appimage", app["repo"], app["name"],
            app.get("icon") or "", ",".join(app.get("categories") or [])]


def remove_cmd(app):
    return [sys.executable, "-m", "mochastore.backends.fetch", "remove-appimage", app["name"]]
