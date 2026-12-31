"""Mocha Studio: valori correnti, profili, annulla/ripeti, raggruppamento delle scritture."""
import json, os, re, time

import schema_def
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

ROOT = os.environ.get("MGSTUDIO_ROOT") or os.path.expanduser("~/.config/mochaglass/studio")
_COLOR = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


class Schema:
    def __init__(self, params):
        self.list = params
        self.params = {p["id"]: p for p in params}

    @classmethod
    def load(cls):
        return cls(schema_def.build())

    def defaults(self):
        return {pid: p["default"] for pid, p in self.params.items()}

    def coerce(self, pid, value):
        """Valore valido per il parametro: tipi convertiti, numeri nei limiti, altrimenti il predefinito."""
        p = self.params[pid]
        t, d = p["type"], p["default"]
        try:
            if t in ("int", "number"):
                v = float(value)
                if v != v:  # NaN
                    return d
                v = max(p["min"], min(p["max"], v))
                return int(round(v)) if t == "int" else round(v, 4)
            if t == "bool":
                if isinstance(value, str):
                    return value.strip().lower() in ("1", "true", "on", "yes", "sì", "si")
                return bool(value)
            if t == "color":
                return value.lower() if isinstance(value, str) and _COLOR.match(value) else d
            if t == "choice":
                for c in p["choices"]:
                    if c[0] == value or str(c[0]) == str(value):
                        return c[0]
                return d
            if t in ("font", "text", "place"):
                return str(value)[:300] if value is not None else d
        except (TypeError, ValueError):
            return d
        return d


def _load(path):
    with open(path) as fh:
        return json.load(fh)


def _safe_name(name):
    name = re.sub(r"[/\\\x00]", "-", str(name)).strip().strip(".")
    return name[:80] or trad("Profilo")


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


class Store:
    MERGE_SECONDS = 1.5

    def __init__(self, schema, root=ROOT):
        self.schema = schema
        self.root = root
        self.pdir = os.path.join(root, "profiles")
        self.cur_path = os.path.join(root, "current.json")
        self._undo, self._redo = [], []
        self.active_profile = None
        self._saved = {}
        self._vals = {}
        self._applied = {}
        try:
            data = _load(self.cur_path)
            self.active_profile = data.get("profile")
            self._vals = self._clean(data.get("values", {}))
            self._saved = self._clean(data.get("saved", self._vals))
            self._applied = self._clean(data.get("applied", self._vals))
        except (OSError, ValueError, AttributeError):
            pass

    # ---- valori
    def _clean(self, raw):
        out = {}
        if not isinstance(raw, dict):
            return out
        for k, v in raw.items():
            if k in self.schema.params:
                v = self.schema.coerce(k, v)
                if v != self.schema.params[k]["default"]:
                    out[k] = v
        return out

    def get(self, pid):
        return self._vals.get(pid, self.schema.params[pid]["default"])

    def values(self):
        v = self.schema.defaults()
        v.update(self._vals)
        return v

    def overrides(self):
        return dict(self._vals)

    @property
    def dirty(self):
        return self._vals != self._saved

    def _store(self, pid, v):
        if v == self.schema.params[pid]["default"]:
            self._vals.pop(pid, None)
        else:
            self._vals[pid] = v

    def _persist(self):
        _write_json(self.cur_path, {"profile": self.active_profile, "values": self._vals, "saved": self._saved,
                                    "applied": self._applied})

    def set(self, pid, value, record=True):
        if pid not in self.schema.params:
            return None
        new = self.schema.coerce(pid, value)
        old = self.get(pid)
        if new == old:
            return (old, new)
        self._store(pid, new)
        if record:
            now = time.monotonic()
            top = self._undo[-1] if self._undo else None
            if top and len(top["ch"]) == 1 and top["ch"][0][0] == pid and now - top["t"] < self.MERGE_SECONDS:
                top["ch"][0] = (pid, top["ch"][0][1], new)
                top["t"] = now
            else:
                self._undo.append({"t": now, "ch": [(pid, old, new)]})
            self._redo.clear()
        self._persist()
        return (old, new)

    def _bulk(self, newvals, record=True):
        """Sostituisce tutti i valori; restituisce gli id cambiati."""
        before = self.values()
        self._vals = dict(newvals)
        after = self.values()
        changed = [k for k in after if after[k] != before[k]]
        if record and changed:
            self._undo.append({"t": 0, "ch": [(k, before[k], after[k]) for k in changed]})
            self._redo.clear()
        self._persist()
        return changed

    # ---- bozza e stato applicato al desktop
    def applied(self):
        v = self.schema.defaults()
        v.update(self._applied)
        return v

    def pending_ids(self):
        cur, app = self.values(), self.applied()
        return [k for k in cur if cur[k] != app[k]]

    def mark_applied(self, ids=None, values=None):
        """Registra come applicati al desktop i valori (correnti, o quelli dati) di tutti o degli id dati."""
        src = self.values() if values is None else values
        for k in (self.schema.params if ids is None else ids):
            v = src.get(k, self.schema.params[k]["default"])
            if v == self.schema.params[k]["default"]:
                self._applied.pop(k, None)
            else:
                self._applied[k] = v
        self._persist()

    def replace(self, values):
        """Imposta tutti i valori (mappa completa o parziale); annullabile. Ritorna gli id cambiati."""
        return self._bulk(self._clean(values))

    def undo(self):
        if not self._undo:
            return []
        step = self._undo.pop()
        for pid, old, _ in step["ch"]:
            self._store(pid, old)
        self._redo.append(step)
        self._persist()
        return [c[0] for c in step["ch"]]

    def redo(self):
        if not self._redo:
            return []
        step = self._redo.pop()
        for pid, _, new in step["ch"]:
            self._store(pid, new)
        step["t"] = 0
        self._undo.append(step)
        self._persist()
        return [c[0] for c in step["ch"]]

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def reset(self, ids=None):
        """Torna ai predefiniti (tutti o solo gli id dati)."""
        vals = dict(self._vals)
        for k in (list(vals) if ids is None else ids):
            vals.pop(k, None)
        return self._bulk(vals)

    def revert(self, ids=None):
        """Torna ai valori del profilo salvato."""
        vals = dict(self._vals)
        for k in (list(set(vals) | set(self._saved)) if ids is None else ids):
            if k in self._saved:
                vals[k] = self._saved[k]
            else:
                vals.pop(k, None)
        return self._bulk(vals)

    # ---- profili
    def _ppath(self, name):
        return os.path.join(self.pdir, _safe_name(name) + ".json")

    def profile_list(self):
        try:
            return sorted(f[:-5] for f in os.listdir(self.pdir) if f.endswith(".json"))
        except OSError:
            return []

    def profile_save(self, name=None):
        name = _safe_name(name or self.active_profile or trad("Personale"))
        _write_json(self._ppath(name), {"name": name, "version": 1, "values": self._vals})
        self.active_profile = name
        self._saved = dict(self._vals)
        self._persist()
        return name

    def _read_profile(self, path):
        try:
            data = _load(path)
        except (OSError, ValueError) as e:
            raise ValueError(trad("profilo illeggibile: %s") % e)
        if not isinstance(data, dict) or not isinstance(data.get("values", {}), dict):
            raise ValueError(trad("profilo non valido"))
        return data

    def profile_load(self, name):
        data = self._read_profile(self._ppath(name))
        vals = self._clean(data.get("values", {}))
        changed = self._bulk(vals)
        self.active_profile = _safe_name(name)
        self._saved = dict(vals)
        self._persist()
        return changed

    def profile_delete(self, name):
        try:
            os.remove(self._ppath(name))
        except FileNotFoundError:
            pass
        if self.active_profile == _safe_name(name):
            self.active_profile = None
            self._persist()

    def profile_rename(self, old, new):
        new = _safe_name(new)
        os.replace(self._ppath(old), self._ppath(new))
        data = self._read_profile(self._ppath(new))
        data["name"] = new
        _write_json(self._ppath(new), data)
        if self.active_profile == _safe_name(old):
            self.active_profile = new
            self._persist()
        return new

    def profile_duplicate(self, name, new):
        data = self._read_profile(self._ppath(name))
        new = _safe_name(new)
        data["name"] = new
        _write_json(self._ppath(new), data)
        return new

    def export(self, name, path):
        data = self._read_profile(self._ppath(name))
        _write_json(path, data)

    def import_(self, path):
        data = self._read_profile(path)
        name = _safe_name(data.get("name") or os.path.splitext(os.path.basename(path))[0])
        base, i = name, 2
        while os.path.exists(self._ppath(name)):
            name = "%s (%d)" % (base, i)
            i += 1
        _write_json(self._ppath(name), {"name": name, "version": 1, "values": self._clean(data.get("values", {}))})
        return name


class Debouncer:
    """Raggruppa le destinazioni da applicare: veloci dopo fast_ms dall'ultima modifica, pesanti
    al rilascio (flush_heavy) o dopo heavy_ms di quiete."""

    def __init__(self, fast_ms=150, heavy_ms=800, clock=time.monotonic):
        self.fast, self.heavy = fast_ms / 1000, heavy_ms / 1000
        self.clock = clock
        self._fast, self._heavy = {}, {}

    def push(self, target, heavy=False):
        (self._heavy if heavy else self._fast)[target] = self.clock()

    def pop_due(self):
        now = self.clock()
        due = set()
        for bucket, wait in ((self._fast, self.fast), (self._heavy, self.heavy)):
            if bucket and now - max(bucket.values()) >= wait:
                due |= set(bucket)
                bucket.clear()
        return due

    def flush_heavy(self):
        due = set(self._heavy) | set(self._fast)
        self._heavy.clear()
        self._fast.clear()
        return due

    def pending(self):
        return bool(self._fast or self._heavy)
