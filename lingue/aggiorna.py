"""Rigenera i Lingua.js: le traduzioni per QML e JavaScript.

Da lanciare nella cartella del progetto dopo aver cambiato un testo o un catalogo:
    python3 lingue/aggiorna.py             riscrive i Lingua.js, i .desktop e i metadata.json
    python3 lingue/aggiorna.py --controlla dice che cosa manca o è vecchio, senza scrivere

Ogni cartella ha il suo Lingua.js, con le sole frasi che le servono: i widget, il blocco e l'accesso
vengono installati in posti diversi e non possono leggere un file comune.
"""
import ast
import json
import os
import re
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(QUI)
LINGUE = ["en", "es", "de", "fr", "pt_BR"]
SALTA = ("fancytasksng", "/prove/", "/tests/")
FRASE = re.compile(r'Lingua\.t\(\s*("(?:[^"\\]|\\.)*")')

MODELLO = """.pragma library
// Le traduzioni di questa cartella. Generato da lingue/aggiorna.py: non modificare a mano.
var nomi = {en: "en_US", es: "es_ES", de: "de_DE", fr: "fr_FR", pt_BR: "pt_BR", it: "it_IT"}
var cataloghi = {
%s
}
var _scelta = null, _viva = null, _testi = {}

// [lingua, paese per date e numeri]: il paese è quello del sistema se coincide, così restano i suoi formati
function _scegli(viva) {
    const s = Qt.locale()
    const viste = viva ? [viva] : s.uiLanguages || []
    for (let i = 0; i < viste.length; i++) {
        const base = String(viste[i]).split(/[-_]/)[0]
        const l = base === "pt" ? "pt_BR" : base
        if (nomi[l]) return [l, viva || (s.name.split("_")[0] === base ? s.name : nomi[l])]
    }
    return ["en", "en_US"]
}

// Si rilegge a ogni testo: quando la lingua cambia, cambia Qt.uiLanguage e i testi aperti si riscrivono da soli.
// Mocha OS ci scrive «de_DE»; senza un cambio c'è il valore di Qt («de-DE») e vale la lingua del sistema.
function _guarda() {
    const q = String(Qt.uiLanguage || "")
    if (q === _viva) return
    _viva = q
    _scelta = _scegli(/^[a-z]{2,3}_[A-Z]{2}$/.test(q) ? q : "")
    _testi = _scelta[0] === "it" ? {} : JSON.parse(cataloghi[_scelta[0]])
}

// Per la scrivania: la lingua scelta dopo l'accesso sta nel file che scrive lingua.annota() («de de_DE.UTF-8 it_IT.UTF-8»).
function segui(cartella) {
    try {
        const x = new XMLHttpRequest()
        x.open("GET", cartella + "/mocha-lingua/scelta", false); x.send()
        const a = (x.responseText || "").trim().split(/\\s+/).map(c => c.split(/[.@]/)[0])
        if (a.length !== 3 || a.indexOf(Qt.locale().name) < 1 || !/^[a-z]{2,3}_[A-Z]{2}$/.test(a[1])) return
        if (Qt.uiLanguage !== a[1]) Qt.uiLanguage = a[1]
    } catch (e) { }
}

function lingua() { _guarda(); return _scelta[0] }
function regione() { _guarda(); return _scelta[1] }

// un numero scritto col punto, con o senza unità («1.5 MB»), come si scrive in quella lingua
function misura(s) {
    s = String(s).replace(/(\\d)\\.(?=\\d)/g, "$1" + Qt.locale(regione()).decimalPoint)
    return lingua() === "fr" ? s.replace(/\\b([kKMGT]?)B\\b/g, "$1o") : s
}

// la frase nella lingua dell'utente; %%1, %%2… sono i valori
function t(frase) {
    _guarda()
    const s = _testi[frase] || frase
    if (arguments.length < 2) return s
    const v = arguments
    return s.replace(/%%(\\d+)/g, function (tutto, n) { return n > 0 && n < v.length ? v[n] : tutto })
}
"""


def leggi(percorso):
    with open(percorso, encoding="utf-8") as f:
        return f.read()


def cataloghi():
    return {l: json.loads(leggi(os.path.join(QUI, l + ".json"))) for l in LINGUE}


def c_e_prova(rel):
    return rel.startswith("lingue" + os.sep) or os.path.basename(rel).startswith("test_")


def cartelle_qml():
    """Le cartelle con del QML che usa Lingua, e le frasi di ognuna."""
    trovate = {}
    for radice, cartelle, file in os.walk(REPO):
        cartelle[:] = sorted(c for c in cartelle if not c.startswith(".") and c not in ("archivio", "mochaglass-lingue"))
        for nome in sorted(file):
            p = os.path.join(radice, nome)
            rel = os.path.relpath(p, REPO)
            # nei .py c'è il QML che un programma scrive nei file di KDE (lockscreen/lockui.py)
            if nome == "Lingua.js" or not nome.endswith((".qml", ".js", ".py", ".patch")) or c_e_prova(rel) or any(s in "/" + rel for s in SALTA):
                continue
            testo = leggi(p)
            if "Lingua.js" in testo and (not nome.endswith(".py") or "Lingua.t(" in testo):
                # la patch di KDE prende le frasi dal Lingua.js del blocco schermo
                trovate.setdefault("lockscreen" if nome.endswith(".patch") else os.path.dirname(rel), set()).update(json.loads(x) for x in FRASE.findall(testo))
    dinamici = json.loads(leggi(os.path.join(QUI, "dinamici.json")))
    for c, frasi in dinamici.items():
        if c in trovate:
            trovate[c].update(frasi)
    return trovate


def genera(frasi, tutti):
    righe = []
    for l in LINGUE:
        d = {k: tutti[l].get(k) or tutti["en"].get(k) for k in sorted(frasi)}
        d = {k: v for k, v in d.items() if v and v != k}
        righe.append("    %s: %s" % (l, json.dumps(json.dumps(d, ensure_ascii=False, separators=(",", ":")), ensure_ascii=False)))
    return MODELLO % ",\n".join(righe)


def frasi_python():
    """Le frasi scritte dentro trad() e plurale() nei file Python."""
    out = {}
    for radice, cartelle, file in os.walk(REPO):
        cartelle[:] = [c for c in cartelle if not c.startswith(".") and c not in ("archivio", "mochaglass-lingue", "plasmoids", "calamares")]     # l'installatore ha i suoi testi
        for nome in file:
            if not nome.endswith(".py") or nome.startswith("test_"):
                continue
            p = os.path.join(radice, nome)
            testo = leggi(p)
            if "trad(" not in testo and "plurale(" not in testo:
                continue
            for n in ast.walk(ast.parse(testo)):
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("trad", "plurale"):
                    for a in n.args[:1] if n.func.id == "trad" else n.args[1:3]:
                        if isinstance(a, ast.Constant) and isinstance(a.value, str):
                            out.setdefault(a.value, os.path.relpath(p, REPO))
    return out


VOCI = re.compile(r"^(Name|GenericName|Comment|Keywords|X-KDE-Submenu)(?:\[(\w+)\])?=(.*)$")


def nelle_lingue(testo, tutti):
    """{"": inglese, "it": …}: senza lingua c'è l'inglese, che KDE usa quando non trova di meglio."""
    out = {"": tutti["en"].get(testo, testo), "it": testo}
    out.update((l, tutti[l][testo]) for l in LINGUE[1:] if testo in tutti[l])
    return {"": testo} if set(out.values()) == {testo} else out


def lanciatore(testo, tutti, usate, dove):
    """Il contenuto di un .desktop con i nomi in tutte le lingue."""
    righe, italiano, out = testo.split("\n"), {}, []
    gruppo = 0
    for r in righe:
        gruppo += r.startswith("[")
        m = VOCI.match(r)
        if m and (m.group(2) == "it" or not m.group(2)):
            if m.group(2) or (gruppo, m.group(1)) not in italiano:
                italiano[gruppo, m.group(1)] = m.group(3)
    gruppo = 0
    for r in righe:
        gruppo += r.startswith("[")
        m = VOCI.match(r)
        if not m:
            out.append(r)
        elif not m.group(2):
            frase = italiano[gruppo, m.group(1)]
            usate.setdefault(frase, dove)
            out += ["%s%s=%s" % (m.group(1), "[%s]" % l if l else "", v) for l, v in nelle_lingue(frase, tutti).items()]
    return "\n".join(out)


def descrizione(testo, tutti, usate, dove):
    """Il metadata.json di un widget o di un effetto, con nome e descrizione in tutte le lingue."""
    d = json.loads(testo)
    p = d.get("KPlugin", {})
    nuovo = {}
    for k, v in p.items():
        if "[" in k:
            continue
        nuovo[k] = v
        if k in ("Name", "Description"):
            frase = p.get(k + "[it]", v)
            usate.setdefault(frase, dove)
            nuovo.update({k + ("[%s]" % l if l else ""): x for l, x in nelle_lingue(frase, tutti).items()})
    if nuovo == p:
        return testo
    d["KPlugin"] = nuovo
    return json.dumps(d, ensure_ascii=False, indent=4) + "\n"


def lanciatori(tutti, usate):
    """(percorso, contenuto nuovo) dei .desktop, dei metadata.json e dei temi di suoni di Mocha OS."""
    for radice, cartelle, file in os.walk(REPO):
        cartelle[:] = sorted(c for c in cartelle if not c.startswith(".") and
                             c not in ("archivio", "mochaglass-lingue", "luisbocanegra.panel.colorizer", "io.github.daydve.fancytasksng"))
        for nome in file:
            if nome.endswith(".desktop") or nome == "metadata.json" or nome == "index.theme" and "/sounds/" in radice + "/":
                p = os.path.join(radice, nome)
                yield p, (descrizione if nome == "metadata.json" else lanciatore)(leggi(p), tutti, usate, os.path.relpath(p, REPO))


def main(argv):
    controlla = "--controlla" in argv
    tutti = cataloghi()
    usate, problemi = frasi_python(), 0
    file = list(lanciatori(tutti, usate))
    for cartella, frasi in cartelle_qml().items():
        for f in frasi:
            usate.setdefault(f, cartella)
        file.append((os.path.join(REPO, cartella, "Lingua.js"), genera(frasi, tutti)))
    for p, nuovo in file:
        if not os.path.exists(p) or leggi(p) != nuovo:
            if controlla:
                problemi += 1
                print("da rigenerare:", os.path.relpath(p, REPO))
            else:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(nuovo)
    segni = re.compile(r"%\d+(?!%)|%(?:\d+\$)?[-0-9.]*[sdf]|\{\d+[^}]*\}")
    conta = lambda t: sorted(segni.findall(re.sub(r"%0\d+d", "%d", t)))   # «%02d» vale come «%d»
    for l in LINGUE:
        mancano = [k for k in usate if k not in tutti[l]]
        problemi += len(mancano)
        for k in mancano:
            print("manca in %s: %r (%s)" % (l, k[:90], usate[k]))
        for k, v in tutti[l].items():
            if "%d/%m" in k:
                continue                       # date per strftime: l'ordine cambia con il paese
            if conta(k) != conta(v):
                problemi += 1
                print("segnaposto diversi in %s: %r / %r" % (l, k[:70], v[:70]))
    return 1 if controlla and problemi else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
