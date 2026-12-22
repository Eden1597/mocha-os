"""Strumenti comuni alle destinazioni: script Plasma, kwriteconfig, colori, scrittura atomica."""
import json, os, re, subprocess

H = os.path.expanduser("~")


class Skip(Exception):
    """La destinazione non è applicabile adesso (Plasma spento, widget assente...)."""


def plasma(js):
    """Esegue uno script nella shell di Plasma; restituisce ciò che lo script stampa.
    Usa D-Bus di Qt: il testo arriva com'è (gdbus lo interpreterebbe come GVariant)."""
    if "\n" in js:
        raise ValueError("gli script Plasma non possono contenere a capo")
    from PySide6.QtDBus import QDBusConnection, QDBusMessage
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        raise Skip("sessione D-Bus non disponibile")
    msg = QDBusMessage.createMethodCall("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript")
    msg.setArguments([js])
    rep = bus.call(msg, timeout=20000)
    if rep.type() == QDBusMessage.MessageType.ErrorMessage:
        raise Skip("Plasma: " + (rep.errorMessage() or rep.errorName()))
    args = rep.arguments()
    return str(args[0]).strip() if args else ""


def js_str(v):
    """Stringa JS sicura e su una riga."""
    return json.dumps(v, ensure_ascii=True)


def kwrite(file, groups, key, value):
    cmd = ["kwriteconfig6", "--file", file]
    for g in groups:
        cmd += ["--group", g]
    if isinstance(value, bool):
        cmd += ["--type", "bool"]
        value = "true" if value else "false"
    cmd += ["--key", key, str(value)]
    subprocess.run(cmd, check=False, capture_output=True)


def kread(file, groups, key, default=""):
    cmd = ["kreadconfig6", "--file", file]
    for g in groups:
        cmd += ["--group", g]
    cmd += ["--key", key, "--default", str(default)]
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    except OSError:
        return str(default)


def dbus_signal(path, iface, member, *args):
    subprocess.run(["dbus-send", "--session", "--type=signal", path, "%s.%s" % (iface, member), *args],
                   check=False, capture_output=True)


def run(*cmd, timeout=60):
    try:
        return subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


def rgb(hexcol):
    """'#rrggbb' o '#aarrggbb' -> (r, g, b, a) con a in 0..1"""
    h = hexcol.lstrip("#")
    a = 1.0
    if len(h) == 8:
        a, h = int(h[:2], 16) / 255, h[2:]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a


def accent():
    try:
        with open(H + "/.local/share/mochaglass-accent/current") as fh:
            v = fh.read().strip()
            if len(v) == 7 and v.startswith("#"):
                return v
    except OSError:
        pass
    return "#80d7f0"


def sub(values, prefix):
    """{'lock.clock.size': 1} con prefisso 'lock.' -> {'clock_size': 1}"""
    n = len(prefix)
    return {k[n:].replace(".", "_"): v for k, v in values.items() if k.startswith(prefix)}


def wall_file(path):
    """Sfondo di Plasma -> file immagine da mostrare. I pacchetti KDE (cartelle con
    contents/images) diventano la loro immagine migliore, come fa mochaglass-accent."""
    import importlib.util
    path = re.sub(r"^file://", "", path or "")
    if not path:
        return ""
    helper = H + "/.local/share/mochaglass-accent/resolve-wallpaper.py"
    if os.path.exists(helper):
        spec = importlib.util.spec_from_file_location("resolve_wallpaper", helper)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod.resolve(path) or ""
    return path if os.path.isfile(path) else ""
