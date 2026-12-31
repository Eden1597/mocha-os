#!/usr/bin/env python3
"""Mocha Studio da riga di comando.

  mgstudio.py get ID | set ID VALORE [ID VALORE ...] | apply [destinazione ...]
  mgstudio.py profile list | save [NOME] | load NOME | delete NOME | export NOME FILE | import FILE
  mgstudio.py reset [ID ...] | undo | redo | restore-original | schema | status
"""
import json, os, shutil, sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from store import Schema, Store  # noqa: E402
import backup, engine  # noqa: E402


def first_run(st):
    """Copia di sicurezza e profili di esempio, una volta sola."""
    backup.snapshot()
    os.makedirs(st.pdir, exist_ok=True)
    if not st.profile_list():
        pdir = os.path.join(HERE, "presets")
        for f in sorted(os.listdir(pdir)):
            if f.endswith(".json"):
                shutil.copy(os.path.join(pdir, f), os.path.join(st.pdir, f))
        if st.active_profile is None:
            st.active_profile = "Mocha OS"
            st._saved = dict(st.overrides())
            st._persist()


def show(res):
    for t, r in res.items():
        print("%-22s %s" % (engine.LABELS.get(t, t), r))


def main(a):
    schema = Schema.load()
    st = Store(schema)
    first_run(st)
    cmd = a[0] if a else "status"
    if cmd == "get":
        print(json.dumps(schema.params[a[1]]["default"] if "--default" in a[2:] else st.get(a[1]), ensure_ascii=False))
    elif cmd == "set":
        ids = []
        for pid, val in zip(a[1::2], a[2::2]):
            if pid not in schema.params:
                print("sconosciuto:", pid); continue
            try:
                parsed = json.loads(val)
            except ValueError:
                parsed = val  # testo semplice (colori, nomi)
            st.set(pid, parsed)
            ids.append(pid)
        apply_now(st, engine.targets_for(schema, ids))
    elif cmd == "apply":
        apply_now(st, set(a[1:]) or None)
    elif cmd == "profile":
        sub = a[1] if len(a) > 1 else "list"
        if sub == "list":
            for n in st.profile_list():
                print(("* " if n == st.active_profile else "  ") + n)
        elif sub == "save":
            print("salvato:", st.profile_save(a[2] if len(a) > 2 else None))
        elif sub == "load":
            changed = st.profile_load(a[2])
            apply_now(st, engine.targets_for(schema, changed))
        elif sub == "delete":
            st.profile_delete(a[2])
        elif sub == "export":
            st.export(a[2], a[3])
        elif sub == "import":
            print("importato:", st.import_(a[2]))
    elif cmd == "reset":
        changed = st.reset(a[1:] or None)
        apply_now(st, engine.targets_for(schema, changed))
    elif cmd in ("undo", "redo"):
        changed = getattr(st, cmd)()
        apply_now(st, engine.targets_for(schema, changed))
    elif cmd == "restore-original":
        restore_original(st)
    elif cmd == "schema":
        json.dump({"params": schema.list}, sys.stdout, ensure_ascii=False)
    else:
        print("profilo:", st.active_profile, trad("| modifiche non salvate") if st.dirty else "")
        print("valori diversi dal predefinito:", len(st.overrides()))
    return 0


def apply_now(st, targets):
    """Applica al desktop e segna come applicati i valori delle destinazioni riuscite."""
    res = engine.apply(st.values(), targets)
    ok = {t for t, r in res.items() if not engine.fallito(r)}
    st.mark_applied([pid for pid, p in st.schema.params.items() if p["target"] in ok])
    show(res)


def restore_original(st):
    """Valori di partenza + file com'erano al primo avvio dello Studio."""
    st.reset()
    done = backup.restore(skip=backup.RESTORE_SKIP)
    print("file ripristinati:", len(done))
    apply_now(st, None)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
