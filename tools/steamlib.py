"""Libreria Steam letta dai file locali (nessuna rete): giochi installati e giocati, nomi, tempi, copertine."""
import os
import re
import struct

STEAM = os.path.realpath(os.path.expanduser("~/.steam/steam"))


# ------------------------------------------------------------------ VDF testuale
def parse_vdf(text):
    """VDF di testo -> dict annidati (chiavi in minuscolo)."""
    tok = re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text)
    root, stack, key = {}, [], None
    cur = root
    for s, br in tok:
        if br == "{":
            new = {}
            cur[key] = new
            stack.append(cur)
            cur, key = new, None
        elif br == "}":
            cur = stack.pop() if stack else root
        elif key is None:
            key = s.lower()
        else:
            cur[key] = s
            key = None
    return root


def read_vdf(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return parse_vdf(fh.read())
    except OSError:
        return {}


# ------------------------------------------------------------------ appinfo.vdf (binario)
def _read_cstr(b, i):
    j = b.index(b"\0", i)
    return b[i:j].decode("utf-8", "replace"), j + 1


def _bin_vdf(b, i, strings):
    out = {}
    while True:
        t = b[i]
        i += 1
        if t == 0x08:
            return out, i
        if strings is not None:
            k = strings[struct.unpack_from("<I", b, i)[0]]
            i += 4
        else:
            k, i = _read_cstr(b, i)
        if t == 0x00:
            out[k], i = _bin_vdf(b, i, strings)
        elif t == 0x01:
            out[k], i = _read_cstr(b, i)
        elif t in (0x02, 0x04, 0x06):
            out[k] = struct.unpack_from("<i", b, i)[0]
            i += 4
        elif t == 0x03:
            out[k] = struct.unpack_from("<f", b, i)[0]
            i += 4
        elif t in (0x07, 0x0A):
            out[k] = struct.unpack_from("<Q", b, i)[0]
            i += 8
        else:
            raise ValueError("tipo VDF sconosciuto %d" % t)


def appinfo_names(path=None):
    """{appid: (nome, tipo)} da appcache/appinfo.vdf (formati 28 e 29)."""
    path = path or os.path.join(STEAM, "appcache/appinfo.vdf")
    try:
        b = open(path, "rb").read()
    except OSError:
        return {}
    magic = struct.unpack_from("<I", b, 0)[0]
    i, strings = 8, None
    if magic == 0x07564429:
        off = struct.unpack_from("<q", b, 8)[0]
        i = 16
        n = struct.unpack_from("<I", b, off)[0]
        j, strings = off + 4, []
        for _ in range(n):
            s, j = _read_cstr(b, j)
            strings.append(s)
    elif magic != 0x07564428:
        return {}
    out = {}
    while i + 8 <= len(b):
        appid, size = struct.unpack_from("<II", b, i)
        if appid == 0:
            break
        start = i + 8 + 60
        try:
            data, _ = _bin_vdf(b, start, strings)
            common = data.get("appinfo", data).get("common", {})
            if common.get("name"):
                out[appid] = (common["name"], str(common.get("type", "")).lower())
        except (ValueError, IndexError, struct.error, KeyError):
            pass
        i += 8 + size
    return out


# ------------------------------------------------------------------ libreria
def libraries():
    lf = read_vdf(os.path.join(STEAM, "steamapps/libraryfolders.vdf")).get("libraryfolders", {})
    paths = [v.get("path") for v in lf.values() if isinstance(v, dict) and v.get("path")]
    return paths or [STEAM]


def installed():
    out = {}
    for lib in libraries():
        d = os.path.join(lib, "steamapps")
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if f.startswith("appmanifest_") and f.endswith(".acf"):
                st = read_vdf(os.path.join(d, f)).get("appstate", {})
                if st.get("appid"):
                    out[int(st["appid"])] = {"name": st.get("name", ""), "size": int(st.get("sizeondisk", 0) or 0)}
    return out


def played():
    """{appid: (ultimo avvio epoch, minuti totali)} dall'utente Steam piu' recente."""
    ud = os.path.join(STEAM, "userdata")
    best = {}
    for u in os.listdir(ud) if os.path.isdir(ud) else []:
        lc = os.path.join(ud, u, "config/localconfig.vdf")
        if not os.path.exists(lc):
            continue
        apps = (read_vdf(lc).get("userlocalconfigstore", {}).get("software", {}).get("valve", {})
                .get("steam", {}).get("apps", {}))
        cand = {int(k): (int(v.get("lastplayed", 0) or 0), int(v.get("playtime", 0) or 0))
                for k, v in apps.items() if k.isdigit() and isinstance(v, dict)}
        if len(cand) > len(best):
            best = cand
    return best


def cover(appid, kind="library_600x900"):
    d = os.path.join(STEAM, "appcache/librarycache", str(appid))
    for name in (kind + ".jpg", kind + ".png"):
        if os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    if os.path.isdir(d):                       # copertine personalizzate o nuovo formato con hash
        for sub in os.listdir(d):
            p = os.path.join(d, sub, kind + ".jpg")
            if os.path.exists(p):
                return p
    return ""


TOOLS = re.compile(r"proton|steam linux runtime|steamworks|redistributable|soundtrack|dedicated server|sdk", re.I)


def games():
    """Lista di giochi (installati o giocati) con nome, copertine, tempi. I programmi Steam esclusi."""
    names = appinfo_names()
    inst, pl = installed(), played()
    out = []
    for appid in set(inst) | {a for a, (lp, mins) in pl.items() if lp or mins}:
        name, typ = names.get(appid, (inst.get(appid, {}).get("name", ""), ""))
        if not name or TOOLS.search(name) or (typ and typ not in ("game", "demo", "mod")):
            continue
        lp, mins = pl.get(appid, (0, 0))
        out.append({"appid": appid, "name": name, "installed": appid in inst, "last": lp, "minutes": mins,
                    "cover": cover(appid), "hero": cover(appid, "library_hero"), "logo": cover(appid, "logo")})
    out.sort(key=lambda g: (-g["last"], g["name"].casefold()))
    return out
