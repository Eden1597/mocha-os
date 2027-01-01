"""Mocha Tools — base comune: finestre di vetro QML (PySide6 + Qt di sistema), accento, icone, avvisi.

Ogni strumento e' un file QML in qml/ con un piccolo "backend" Python esposto come `api`.
Le finestre sovrapposte (pillole, schede, pannelli) usano layer-shell: si posizionano da sole
sopra a tutto, come i pannelli di Plasma.
"""
import errno
import json
import os
import shutil
import subprocess
import sys
import time
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- le app aperte da Mocha NON devono ereditare le impostazioni delle finestre di Mocha:
# con QT_WAYLAND_SHELL_INTEGRATION=layer-shell un'app (es. Gwenview) si apriva come un pannello,
# senza bordi e incollata al monitor. Ogni programma lanciato da qui riceve l'ambiente di partenza.
_ORIG_ENV = {k: os.environ.get(k) for k in ("QT_WAYLAND_SHELL_INTEGRATION", "QT_QUICK_CONTROLS_STYLE")}


# «Salute» apre gli altri strumenti e loro sanno tornarci; quello che aprono loro, invece, non eredita il ritorno
DA = os.environ.pop("MOCHA_DA", "")


def child_env(env=None):
    e = dict(os.environ if env is None else env)
    for k, v in _ORIG_ENV.items():
        if v is None:
            e.pop(k, None)
        else:
            e[k] = v
    return e


def restore_env():
    """Dopo aver creato l'applicazione: rimette l'ambiente di partenza anche per i lanci fatti da Qt stesso."""
    for k, v in _ORIG_ENV.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


class _CleanPopen(subprocess.Popen):
    def __init__(self, *args, **kw):
        kw["env"] = child_env(kw.get("env"))
        super().__init__(*args, **kw)


subprocess.Popen = _CleanPopen          # vale anche per subprocess.run/call/check_output
ACCENT_DIR = os.path.join(HOME, ".local/share/mochaglass-accent")
STATE = os.path.join(HOME, ".local/state/mochaglass-tools")
CONF = os.path.join(HOME, ".config/mochaglass")


def anim_factor():
    """Velocità delle animazioni di KDE rispetto a quella di serie di Mocha OS (1,25); 0 = spente."""
    try:
        t = open(os.path.join(HOME, ".config/kdeglobals")).read().split("[KDE]", 1)[1].split("\n[", 1)[0]
        for r in t.splitlines():
            if r.startswith("AnimationDurationFactor="):
                return max(0.0, min(4.0, float(r.split("=", 1)[1]))) / 1.25
    except (OSError, IndexError, ValueError):
        pass
    return 1.0


def testo_factor():
    """Quanto è grande il testo scelto nelle impostazioni rispetto a quello di serie (10 punti): da 1 a 1,3, oltre non ci sta."""
    try:
        t = open(os.path.join(HOME, ".config/kdeglobals")).read().split("[General]", 1)[1].split("\n[", 1)[0]
        for r in t.splitlines():
            if r.startswith("font="):
                return max(1.0, min(1.3, float(r.split(",")[1]) / 10))
    except (OSError, IndexError, ValueError):
        pass
    return 1.0


def forma_icone():
    """Forma scelta per le icone del tema, e raggio di «Quadrato»: valgono anche per le icone degli utenti."""
    c = load_json(os.path.join(CONF, "icone.json"), {})
    return [str(c.get("forma") or "squircle"), float(c.get("raggio") or 24)]


def accent(heat=False):
    """Accento attuale: 'live' (puo' seguire la musica), altrimenti quello degli sfondi.
    heat=True: scaldato verso il rosa-rosso quanto il PC lavora (file 'calore', 0-1), come nei widget."""
    v = "#b4befe"
    for name in ("live", "current"):
        try:
            c = open(os.path.join(ACCENT_DIR, name)).read().strip()
            if len(c) == 7 and c.startswith("#"):
                v = c
                break
        except OSError:
            pass
    if heat:
        try:
            h = min(1.0, max(0.0, float(open(os.path.join(ACCENT_DIR, "calore")).read()))) * 0.55
        except (OSError, ValueError):
            h = 0
        if h > 0.02:
            a = [int(v[i:i + 2], 16) for i in (1, 3, 5)]
            t = (243, 139, 168)
            v = "#%02x%02x%02x" % tuple(round(a[i] * (1 - h) + t[i] * h) for i in range(3))
    return v


def load_json(path, default):
    try:
        with open(path) as fh:
            d = json.load(fh)
    except OSError:
        return default
    except ValueError:
        return _da_parte(path, default)
    # un file rovinato può essere JSON valido ma di un altro tipo: conta come illeggibile
    return _da_parte(path, default) if isinstance(default, (dict, list)) and not isinstance(d, type(default)) else d


def _da_parte(path, default):
    """Il prossimo salvataggio coprirebbe il file illeggibile: la prima copia resta accanto, col nome che finisce in .illeggibile."""
    try:
        if os.path.getsize(path) and not os.path.exists(path + ".illeggibile"):
            shutil.copy2(path, path + ".illeggibile")
    except OSError:
        pass
    return default


def save_json(path, data):
    """Mai a metà: il file di prima resta finché quello nuovo non è completo. Se non c'è posto, lo si dice."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w") as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
        os.replace(path + ".tmp", path)
    except OSError as e:
        try:
            os.remove(path + ".tmp")
        except OSError:
            pass
        _non_salvato(e)
        raise


_detto = [0.0]


def _non_salvato(e):
    """Un avviso solo ogni minuto: una finestra può provare a salvare a ogni tasto."""
    if e.errno in (errno.ENOSPC, errno.EDQUOT):
        testo = trad("Il disco è pieno. Libera un po' di spazio con Pulizia, poi riprova.")
    elif e.errno == errno.EROFS:
        testo = trad("Il disco è in sola lettura. Riavvia il PC, poi riprova.")
    else:
        return
    if time.monotonic() - _detto[0] < 60 and _detto[0]:
        return
    _detto[0] = time.monotonic()
    try:
        notify(trad("Non ho potuto salvare"), testo, icon="dialog-warning")
    except OSError:
        pass


def notify(title, body="", icon="preferences-desktop-theme", actions=None, wait=False):
    """Notifica di Plasma. Con actions={"id": "Testo"} e wait=True restituisce l'azione scelta."""
    cmd = ["notify-send", "-a", "Mocha OS", "-i", icon]
    for k, v in (actions or {}).items():
        cmd += ["-A", "%s=%s" % (k, v)]
    cmd += [title, body]
    if wait:
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r.stdout.strip()
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return ""


def osd(text, icon="preferences-desktop-theme"):
    """Pillola OSD di Mocha OS (la stessa di volume e luminosita')."""
    # senza aspettare: se il desktop è fermo non si ferma anche chi chiama (l'isola)
    subprocess.Popen(["gdbus", "call", "--session", "--timeout", "3", "--dest", "org.kde.plasmashell", "--object-path",
                      "/org/kde/osdService", "--method", "org.kde.osdService.showText", icon, text],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def _ritorno(app):
    """`tornaA` nel QML: da dove è stata aperta la finestra, e come tornarci."""
    from PySide6.QtCore import Property, QObject, Slot

    class Ritorno(QObject):
        @Property(str, constant=True)
        def nome(self):
            return {"salute": trad("Salute"), "oggi": trad("Giornata")}.get(DA, "")

        @Slot()
        def vai(self):
            subprocess.Popen([sys.executable, os.path.join(HERE, "mt.py"), DA], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            app.quit()
    return Ritorno(app)


def run(qml, api=None, layer=False, props=None, web=False, fine=None, da_sola=False):
    """Mostra qml/<qml>.qml. `api` diventa la proprieta' di contesto `api`.
    layer=True: finestra layer-shell (sovrapposta, posizionata dal QML).
    Gli strumenti di ospite.PAGINE vanno nella finestra «Strumenti»: se è già aperta qui, si monta e si torna subito;
    se è aperta in un altro processo, la richiesta passa a quello (da_sola=True: mai). `fine` si fa alla chiusura."""
    import ospite
    strumento = qml in ospite.PAGINE
    if strumento and getattr(run, "ospite", None):
        return 0 if run.ospite.monta(qml, api, props, fine) else 1
    prova = bool(os.environ.get("MT_SHOT"))
    if strumento and not da_sola and not prova and ospite.passa(ospite.PAGINE[qml], sys.argv[2:]):
        return 0
    if layer:
        os.environ["QT_WAYLAND_SHELL_INTEGRATION"] = "layer-shell"
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QIcon, QFontDatabase, QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickImageProvider
    from PySide6.QtWidgets import QApplication

    class Icons(QQuickImageProvider):
        def __init__(self):
            super().__init__(QQuickImageProvider.Pixmap)

        def requestPixmap(self, ident, size, requested):
            s = requested if requested.width() > 0 else QSize(64, 64)
            name = ident.split("?")[0]
            ic = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name, QIcon.fromTheme("application-x-executable"))
            return ic.pixmap(s)

    class Round(QQuickImageProvider):
        """image://round/<percorso>: immagine ritagliata a riempire e con gli angoli arrotondati."""
        def __init__(self):
            super().__init__(QQuickImageProvider.Image)

        def requestImage(self, ident, size, requested):
            from PySide6.QtGui import QImage, QPainter, QPainterPath
            from PySide6.QtCore import QRectF
            path, _, query = ident.rpartition("?") if "?r=" in ident else (ident, "", "")      # un «?» può stare nel nome
            from urllib.parse import parse_qs
            ratio = float(parse_qs(query).get("r", ["0.09"])[0])      # raggio degli angoli / lato (0.5 = cerchio)
            w = requested.width() if requested.width() > 0 else 400
            h = requested.height() if requested.height() > 0 else int(w * 1.5)
            src = QImage(path)
            out = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
            out.fill(0)
            if not src.isNull():
                src = src.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                p = QPainter(out)
                p.setRenderHint(QPainter.Antialiasing)
                clip = QPainterPath()
                clip.addRoundedRect(QRectF(0, 0, w, h), w * ratio, w * ratio)
                p.setClipPath(clip)
                p.drawImage((w - src.width()) // 2, (h - src.height()) // 2, src)
                p.end()
            return out

    class Blur(QQuickImageProvider):
        """image://blur/<percorso>: sfocata e scurita (sfondi a tutto schermo), in cache."""
        def __init__(self):
            super().__init__(QQuickImageProvider.Image)

        def requestImage(self, ident, size, requested):
            from PySide6.QtGui import QImage
            import hashlib
            path = ident.split("?")[0]
            cache = os.path.join(HOME, ".cache/mochaglass-tools/blur", hashlib.sha1(path.encode()).hexdigest() + ".jpg")
            if not os.path.exists(cache):
                try:
                    from PIL import Image, ImageEnhance, ImageFilter
                    im = Image.open(path).convert("RGB")
                    im.thumbnail((960, 960))
                    im = im.filter(ImageFilter.GaussianBlur(18))
                    im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.6)).enhance(0.55)
                    os.makedirs(os.path.dirname(cache), exist_ok=True)
                    im.save(cache, quality=85)
                except Exception:
                    return QImage(path)
            return QImage(cache)

    QGuiApplication.setDesktopFileName("mochaglass-tools")
    if web:                                     # pagine web dentro la finestra (Mocha TV)
        QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
        from PySide6.QtWebEngineQuick import QtWebEngineQuick
        QtWebEngineQuick.initialize()
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("Mocha OS")
    if not QIcon.themeName() or QIcon.themeName() == "hicolor":     # senza tema di piattaforma (prove)
        th = subprocess.run(["kreadconfig6", "--group", "Icons", "--key", "Theme"], capture_output=True, text=True).stdout.strip()
        QIcon.setThemeName(th or "breeze-dark")
    QIcon.setFallbackThemeName("breeze-dark")
    paths = QIcon.themeSearchPaths()
    for extra in (os.path.join(HOME, ".local/share/icons"), "/usr/share/icons",
                  os.path.join(HOME, ".local/share/flatpak/exports/share/icons"), "/var/lib/flatpak/exports/share/icons"):
        if extra not in paths:
            paths.append(extra)
    QIcon.setThemeSearchPaths(paths)
    app.setDesktopFileName("mochaglass-tools")
    eng = QQmlApplicationEngine()
    eng.addImageProvider("icon", Icons())
    eng.addImageProvider("round", Round())
    eng.addImageProvider("blur", Blur())
    eng.addImportPath(os.path.join(HERE, "qml"))
    ctx = eng.rootContext()
    ctx.setContextProperty("accentHex", accent())
    ctx.setContextProperty("iconeForma", forma_icone())
    ctx.setContextProperty("animFactor", anim_factor())
    ctx.setContextProperty("testoFactor", testo_factor())
    from sfocato import Vetri
    run.vetri = Vetri(app)
    ctx.setContextProperty("vetri", run.vetri)                  # sfocatura di KWin dietro le finestre
    ctx.setContextProperty("mtShot", bool(os.environ.get("MT_SHOT")))   # catture fuori schermo: niente ombre MultiEffect
    ritorno = _ritorno(app)
    ctx.setContextProperty("tornaA", ritorno)
    if strumento:
        run.ospite = ospite.crea(app, eng)
        ctx.setContextProperty("ospite", run.ospite)
    elif api is not None:
        api.setParent(app)
        ctx.setContextProperty("api", api)
    for k, v in ({} if strumento else props or {}).items():
        ctx.setContextProperty(k, v)
    eng.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    eng.load(os.path.join(HERE, "qml", ("Strumenti" if strumento else qml) + ".qml"))
    if not eng.rootObjects():
        sys.exit(1)
    run.engine = eng
    from viva import Viva
    Viva(eng, (run.ospite if strumento else api).lingua_cambiata if hasattr(run.ospite if strumento else api, "lingua_cambiata") else None)
    if strumento:
        run.ospite.win = eng.rootObjects()[0]
        if not run.ospite.monta(qml, api, props, fine):
            sys.exit(1)
        run.ospite.mostra_se_vuole()
        if not prova:
            run.ospite.ascolta()
    restore_env()       # finestre create: i link e i file aperti dal QML non devono ereditare layer-shell & co.
    shot = os.environ.get("MT_SHOT")         # prova: salva la finestra in un PNG ed esce
    if shot:
        from PySide6.QtCore import QTimer
        def grab():
            root = eng.rootObjects()[0]
            if not hasattr(root, "grabWindow"):             # radice Item con finestre dentro: la prima visibile
                title = os.environ.get("MT_SHOT_TITLE", "")
                root = [w for w in app.topLevelWindows() if w.isVisible() and w.width() > 0
                        and (not title or w.title() == title)][0]
            img = root.grabWindow()
            img.save(shot)
            app.quit()
        QTimer.singleShot(int(os.environ.get("MT_SHOT_MS", "1500")), grab)
    rc = app.exec()
    if strumento:
        for f in run.ospite.fini:
            f(rc)
    return rc


def aspetta_desktop(limite=20):
    """Prima finestra dopo l'accesso: aspetta che sfondo e barre siano al loro posto, altrimenti compare sul nero."""
    import time
    fine = time.monotonic() + limite
    while time.monotonic() < fine:
        try:                                        # risponde solo quando Plasma ha finito di comporre la scrivania
            r = subprocess.run(["busctl", "--user", "--timeout=2", "call", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell",
                                "evaluateScript", "s", "print(panels().length)"], capture_output=True, text=True, timeout=4)
            if r.returncode == 0 and r.stdout.strip() not in ("", 's ""', 's "0"'):
                time.sleep(2.5)                     # il tempo di dissolvere lo sfondo e far salire il dock
                return True
        except (OSError, subprocess.SubprocessError):
            pass
        time.sleep(0.4)
    return False


def versione():
    """Versione di Mocha OS."""
    try:
        return open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSIONE")).read().strip()
    except OSError:
        return ""
