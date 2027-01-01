#!/usr/bin/env python3
"""Mocha OS: genera la pagina interattiva «Funzioni e novità» (un solo file HTML, senza internet).

Fonti:
  funzioni.json                       il catalogo delle funzioni (questa cartella)
  ~/Documenti/Mocha Glass/Novità.md   il registro delle modifiche, giro per giro
Uscite (predefinite):
  ~/Documenti/Mocha Glass/Mocha OS - Funzioni e novità.html
  e, con --repo CARTELLA, anche docs/index.html e CHANGELOG.en.md in inglese, docs/index.it.html e CHANGELOG.it.md in italiano
In inglese: le funzioni da funzioni.en.json, le novità dalle note di ogni versione (archivio/versioni/*.en.md).
Il diario in inglese, CHANGELOG.md, si traduce a mano da CHANGELOG.it.md: se manca un giorno o una voce lo dice alla fine.

Uso: genera.py [--repo CARTELLA] [--accento #rrggbb]
"""
import datetime
import html
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
QUI = os.path.dirname(os.path.abspath(__file__))
NOVITA = os.path.join(HOME, "Documenti/Mocha Glass/Novità.md")
USCITA = os.path.join(HOME, "Documenti/Mocha Glass/Mocha OS - Funzioni e novità.html")
VERSIONI = os.path.join(HOME, "Documenti/Mocha Glass/Archivio GitHub/versioni")
MESI = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7,
        "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}


# ------------------------------------------------------------------ markdown minimo
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    return t


def md(testo):
    """Paragrafi, elenchi (anche annidati di un livello), tabelle, codice: quanto basta per Novità.md."""
    out, righe, i = [], testo.split("\n"), 0
    while i < len(righe):
        r = righe[i]
        if not r.strip():
            i += 1
            continue
        if r.strip().startswith("```"):
            blocco = []
            i += 1
            while i < len(righe) and not righe[i].strip().startswith("```"):
                blocco.append(righe[i])
                i += 1
            out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(blocco)))
            i += 1
            continue
        if r.lstrip().startswith("|"):
            tab = []
            while i < len(righe) and righe[i].lstrip().startswith("|"):
                celle = [c.strip() for c in righe[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in celle if c):
                    tab.append(celle)
                i += 1
            if tab:
                h = "".join("<th>%s</th>" % inline(c) for c in tab[0])
                b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in rr) for rr in tab[1:])
                out.append("<div class='tab'><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>" % (h, b))
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", r)
        if m:
            tag = "ol" if m.group(2)[0].isdigit() else "ul"
            items = []
            while i < len(righe):
                m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", righe[i])
                if m and len(m.group(1)) < 2:
                    items.append([m.group(3), []])
                elif m and items:
                    items[-1][1].append(m.group(3))
                elif righe[i].startswith("  ") and righe[i].strip() and items:
                    items[-1][0] += " " + righe[i].strip()
                else:
                    break
                i += 1
            li = []
            for testo_li, sotto in items:
                s = "<ul>%s</ul>" % "".join("<li>%s</li>" % inline(x) for x in sotto) if sotto else ""
                li.append("<li>%s%s</li>" % (inline(testo_li), s))
            out.append("<%s>%s</%s>" % (tag, "".join(li), tag))
            continue
        if r.startswith("#### "):
            out.append("<h5>%s</h5>" % inline(r[5:]))
            i += 1
            continue
        par = [r.strip()]
        i += 1
        while i < len(righe) and righe[i].strip() and not re.match(r"^(\s*)([-*]|\d+\.)\s+|^\||^#|^```", righe[i].lstrip()):
            par.append(righe[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(par)))
    return "\n".join(out)


# ------------------------------------------------------------------ registro
def data_da(titolo):
    m = re.search(r"(\d{1,2})\s+(" + "|".join(MESI) + r")\s+(\d{4})", titolo.lower())
    if not m:
        return None
    return datetime.date(int(m.group(3)), MESI[m.group(2)], int(m.group(1)))


USCITE = {"2026-12-30": "1.3", "2027-01-01": "1.4"}      # i giorni in cui è uscita una versione: nel diario tengono il suo numero


def leggi_novita(path=NOVITA):
    """[{data, titolo_giorno, voci:[{titolo, html, testo}]}], dal più recente."""
    giorni, g, v = [], None, None
    for riga in open(path, encoding="utf-8").read().split("\n"):
        if riga.startswith("## "):
            d = data_da(riga)
            g = {"data": d.isoformat() if d else "", "titolo": riga[3:].strip(), "voci": [], "_testo": []}
            giorni.append(g)
            v = None
        elif riga.startswith("### ") and g is not None:
            v = {"titolo": riga[4:].strip(), "righe": []}
            g["voci"].append(v)
        elif g is not None:
            (v["righe"] if v else g["_testo"]).append(riga)
    for g in giorni:
        intro = "\n".join(g.pop("_testo")).strip()
        if intro and not g["voci"]:
            g["voci"].append({"titolo": g["titolo"], "righe": intro.split("\n")})
        for v in g["voci"]:
            corpo = "\n".join(v.pop("righe")).strip()
            v["html"] = md(corpo)
            v["md"] = corpo
            v["testo"] = re.sub(r"[`*#|]", "", corpo)[:4000]
    # giorni con la stessa data (il file ha anche sezioni aggiunte dopo): uniti
    uniti = {}
    for g in giorni:
        k = g["data"] or g["titolo"]
        if k in uniti:
            uniti[k]["voci"].extend(g["voci"])
        else:
            uniti[k] = g
    out = sorted(uniti.values(), key=lambda g: g["data"], reverse=True)
    # versioni: una per giorno, in ordine
    for n, g in enumerate(reversed(out), start=1):
        g["versione"] = USCITE.get(g["data"], "0.%d" % n)
    if out:      # la più recente è quella che uscirà
        out[0]["versione"] = open(os.path.expanduser("~/.local/share/mochaglass-tools/VERSIONE")).read().strip()
    return out


def changelog_md(giorni):
    righe = ["# Changelog", "", "Tutte le modifiche di Mocha OS, dalla più recente. Ogni giorno di lavoro è una versione. English: [CHANGELOG.md](CHANGELOG.md).", ""]
    for g in giorni:
        righe.append("## %s — %s" % (g["versione"], g["titolo"]))
        righe.append("")
        for v in g["voci"]:
            righe.append("### " + v["titolo"])
            righe.append("")
            righe.append(v["md"])          # il testo originale di Novità.md: elenchi annidati compresi
            righe.append("")
    return "\n".join(righe)


def da_tradurre(repo):
    """Le versioni che nel diario inglese mancano, o che hanno un numero di voci diverso da quello italiano."""
    conti = []
    for nome in ("CHANGELOG.it.md", "CHANGELOG.md"):
        p = os.path.join(repo, nome)
        pezzi = re.split(r"^## ([\d.]+) .*$", open(p, encoding="utf-8").read() if os.path.exists(p) else "", flags=re.M)
        conti.append({v: len(re.findall(r"^(?:### |\s*- )", t, flags=re.M)) for v, t in zip(pezzi[1::2], pezzi[2::2])})
    it, en = conti
    return [v for v in it if en.get(v) != it[v]]


# ------------------------------------------------------------------ pagina
def accento():
    try:
        a = open(os.path.join(HOME, ".local/share/mochaglass-accent/current")).read().strip()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", a):
            return a
    except OSError:
        pass
    return "#b4befe"


def pagina(funzioni, giorni, acc, lingua="it", altra=""):
    modello = MODELLO
    if lingua == "en":
        for it, en in INGLESE:
            if it not in modello:
                sys.exit("genera.py: la pagina non ha più «%s»: correggi INGLESE" % it)
            modello = modello.replace(it, en)
    dati = json.dumps({"aree": funzioni["aree"], "funzioni": funzioni["funzioni"], "giorni": giorni},
                      ensure_ascii=False).replace("</", "<\\/")
    oggi = datetime.date.today().strftime("%d/%m/%Y" if lingua == "it" else "%Y-%m-%d")
    return modello.replace("%ACCENTO%", acc).replace("%ALTRA%", altra).replace("%DATI%", dati).replace("%OGGI%", oggi)


def in_inglese(funzioni):
    with open(os.path.join(QUI, "funzioni.en.json"), encoding="utf-8") as fh:
        en = json.load(fh)
    manca = [f["n"] for f in funzioni["funzioni"] if f["n"] not in en["funzioni"]]
    if manca:
        sys.exit("funzioni.en.json: manca " + ", ".join(manca))
    return {"aree": [dict(a, nome=en["aree"][a["id"]]) for a in funzioni["aree"]],
            "funzioni": [dict(f, **en["funzioni"][f["n"]]) for f in funzioni["funzioni"]]}


def note_inglesi(cartella):
    """[(versione, testo)] dalla più recente."""
    trovate = [n[:-6] for n in os.listdir(cartella) if re.fullmatch(r"\d+(\.\d+)+\.en\.md", n)]
    out = []
    for v in sorted(trovate, key=lambda v: [int(x) for x in v.split(".")], reverse=True):
        with open(os.path.join(cartella, v + ".en.md"), encoding="utf-8") as fh:
            out.append((v, fh.read().strip()))
    return out


def giorni_inglesi(note):
    giorni = []
    for v, testo in note:
        pezzi = re.split(r"^## +(.+)$", testo, flags=re.M)
        voci = [("Version " + v, pezzi[0])] + list(zip(pezzi[1::2], pezzi[2::2]))
        giorni.append({"data": "", "titolo": "Version " + v, "versione": v,
                       "voci": [{"titolo": n.strip(), "html": md(c.strip()), "testo": re.sub(r"[`*#|]", "", c)[:4000]} for n, c in voci if c.strip()]})
    return giorni


def changelog_en(note):
    return "\n\n".join(["# What's new", "The release notes of every version, newest first. The full diary of the work, day by day, is in [CHANGELOG.md](CHANGELOG.md)."]
                       + ["## %s\n\n%s" % (v, re.sub(r"^##", "###", t, flags=re.M)) for v, t in note])


# la pagina in inglese: ogni testo del modello con la sua traduzione
INGLESE = (
    ('<html lang="it">', '<html lang="en">'), ("Funzioni e novità</title>", "Features and what's new</title>"),
    ("Un desktop Linux di vetro, su Fedora e KDE Plasma. Tutto quello che sa fare, e cosa è cambiato.",
     "A glass Linux desktop, on Fedora and KDE Plasma. Everything it can do, and what has changed."),
    ('aria-selected="true">Funzioni<', 'aria-selected="true">Features<'), ('aria-selected="false">Novità<', 'aria-selected="false">What\'s new<'),
    ('aria-selected="false">Da attivare<', 'aria-selected="false">To turn on<'),
    ("Cerca una funzione, una scorciatoia…", "Search for a feature, a shortcut…"), (">Solo le nuove<", ">New ones only<"),
    ("Nessuna funzione trovata.", "No feature found."), ("Cerca nelle novità…", "Search what's new…"), (">Apri tutto<", ">Open all<"),
    ("Nessuna modifica trovata.", "No change found."),
    ("Queste funzioni sono pronte ma vanno accese una volta con la password, da un terminale.",
     "These features are ready, but have to be turned on once with the password, from a terminal."),
    ("Pagina generata il %OGGI% da", "Page generated on %OGGI% by"),
    ("Mocha OS è un progetto personale basato su Fedora e KDE Plasma.", "Mocha OS is a personal project based on Fedora and KDE Plasma."),
    ('toLocaleDateString("it-IT"', 'toLocaleDateString("en-GB"'),
    ('length, "funzioni"]', 'length, "features"]'), ('length, "aree"]', 'length, "areas"]'), ('"modifiche registrate"', '"notes"'),
    ('"—", "versione"]', '"—", "version"]'), ('[nuove, "nuove"]', '[nuove, "new"]'),
    ('nuovo">Nuovo<', 'nuovo">New<'), ('att">Da attivare<', 'att">To turn on<'), ("<b>Come:</b>", "<b>How:</b>"),
    ('? "modifica" : "modifiche"', '? "note" : "notes"'), ('"Chiudi tutto" : "Apri tutto"', '"Close all" : "Open all"'),
    (">Copia</button>", ">Copy</button>"), ("Tutto è già attivo.", "Everything is already on."),
    ('"Copiato"', '"Copied"'), ('"Copia", 1500', '"Copy", 1500'),
)


MODELLO = r"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mocha OS — Funzioni e novità</title>
<style>
:root{--acc:%ACCENTO%;--bg:#0b0b12;--card:rgba(30,30,46,.62);--card2:rgba(49,50,68,.45);--line:rgba(255,255,255,.08);
--text:#cdd6f4;--sub:#a6adc8;--dim:#7f849c;--green:#a6e3a1;--peach:#fab387;--r:22px}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 Inter,"Inter Display",system-ui,-apple-system,"Segoe UI",sans-serif;
-webkit-font-smoothing:antialiased;min-height:100vh;overflow-x:hidden}
.fondo{position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none}
.fondo i{position:absolute;border-radius:50%;filter:blur(90px);opacity:.30}
.fondo i:nth-child(1){width:52vw;height:52vw;left:-12vw;top:-18vw;background:var(--acc)}
.fondo i:nth-child(2){width:40vw;height:40vw;right:-10vw;top:22vh;background:#cba6f7;opacity:.16}
.fondo i:nth-child(3){width:46vw;height:46vw;left:24vw;bottom:-30vw;background:#89dceb;opacity:.10}
.wrap{max-width:1180px;margin:0 auto;padding:40px 24px 80px}
header{display:flex;align-items:center;gap:22px;margin:8px 0 28px}
.logo{width:68px;height:68px;border-radius:22px;display:grid;place-items:center;flex:none;
background:color-mix(in srgb,var(--acc) 18%,#1e1e2e);border:2px solid var(--acc)}
.logo svg{width:36px;height:36px}
h1{font-size:40px;line-height:1.05;margin:0;letter-spacing:-.02em;font-weight:800}
h1 span{background:linear-gradient(100deg,#cdd6f4 20%,var(--acc));-webkit-background-clip:text;background-clip:text;color:transparent}
.sott{color:var(--sub);margin:6px 0 0;font-size:16px}
.stat{display:flex;gap:12px;flex-wrap:wrap;margin:0 0 26px}
.stat div{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:12px 18px;backdrop-filter:blur(18px)}
.stat b{display:block;font-size:24px;line-height:1.1;color:#fff}
.stat small{color:var(--dim);font-size:12px;text-transform:uppercase;letter-spacing:.08em}
nav{position:sticky;top:12px;z-index:5;display:flex;gap:6px;padding:6px;margin:0 0 22px;width:max-content;max-width:100%;
background:rgba(6,6,10,.82);border:1px solid color-mix(in srgb,var(--acc) 35%,transparent);border-radius:999px;backdrop-filter:blur(20px)}
nav button{all:unset;cursor:pointer;padding:9px 18px;border-radius:999px;color:var(--sub);font-weight:600;font-size:14px;transition:.15s}
nav button:hover{color:#fff;background:rgba(255,255,255,.06)}
nav button[aria-selected=true]{background:var(--acc);color:#11111b}
nav .n{font-size:11px;opacity:.7;margin-left:6px}
.barra{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:0 0 16px}
.cerca{flex:1 1 280px;display:flex;align-items:center;gap:10px;background:var(--card);border:1px solid var(--line);
border-radius:999px;padding:0 18px;height:46px;backdrop-filter:blur(18px)}
.cerca:focus-within{border-color:var(--acc)}
.cerca input{all:unset;flex:1;color:var(--text);font-size:15px}
.cerca svg{width:18px;height:18px;opacity:.55;flex:none}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 20px}
.chip{all:unset;cursor:pointer;padding:7px 14px;border-radius:999px;font-size:13px;font-weight:600;color:var(--sub);
background:var(--card2);border:1px solid var(--line);transition:.15s}
.chip:hover{color:#fff}
.chip[aria-pressed=true]{background:color-mix(in srgb,var(--acc) 24%,transparent);border-color:var(--acc);color:#fff}
.griglia{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.f{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:18px 20px;backdrop-filter:blur(18px);
display:flex;flex-direction:column;gap:8px;transition:transform .18s,border-color .18s;animation:entra .35s both}
.f:hover{transform:translateY(-2px);border-color:color-mix(in srgb,var(--acc) 50%,transparent)}
@keyframes entra{from{transform:translateY(8px)}}
.f h3{margin:0;font-size:17px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.f p{margin:0;color:var(--sub);font-size:14px}
.f .come{margin-top:auto;padding-top:6px;font-size:13px;color:var(--dim)}
.f .come b{color:var(--text);font-weight:600}
.area{font-size:11px;text-transform:uppercase;letter-spacing:.09em;color:var(--acc);font-weight:700}
.b{font-size:11px;font-weight:700;padding:3px 9px;border-radius:999px;letter-spacing:.02em}
.b.nuovo{background:color-mix(in srgb,var(--green) 22%,transparent);color:var(--green)}
.b.att{background:color-mix(in srgb,var(--peach) 22%,transparent);color:var(--peach)}
kbd{font:600 12px/1 Inter,system-ui,sans-serif;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);
border-bottom-width:2px;border-radius:7px;padding:3px 7px;color:#fff;white-space:nowrap}
code{font:13px/1.4 "JetBrains Mono","Fira Code",ui-monospace,monospace;background:rgba(255,255,255,.07);padding:2px 6px;border-radius:6px;color:#f5e0dc;word-break:break-word}
pre{background:rgba(0,0,0,.35);border:1px solid var(--line);border-radius:14px;padding:12px 14px;overflow:auto}
pre code{background:none;padding:0}
.vuoto{color:var(--dim);text-align:center;padding:50px 0}
.giorno{margin:0 0 30px}
.giorno>h2{display:flex;align-items:baseline;gap:12px;margin:0 0 12px;font-size:22px}
.giorno>h2 .ver{font-size:12px;font-weight:700;color:#11111b;background:var(--acc);padding:3px 10px;border-radius:999px}
.giorno>h2 small{color:var(--dim);font-size:13px;font-weight:500}
.linea{border-left:2px solid color-mix(in srgb,var(--acc) 40%,transparent);margin-left:8px;padding-left:20px;display:flex;flex-direction:column;gap:10px}
details.v{background:var(--card);border:1px solid var(--line);border-radius:18px;backdrop-filter:blur(18px);position:relative}
details.v::before{content:"";position:absolute;left:-27px;top:20px;width:12px;height:12px;border-radius:50%;background:var(--bg);border:2px solid var(--acc)}
details.v[open]{border-color:color-mix(in srgb,var(--acc) 35%,transparent)}
details.v summary{cursor:pointer;list-style:none;padding:14px 18px;font-weight:650;display:flex;align-items:center;gap:10px}
details.v summary::-webkit-details-marker{display:none}
details.v summary::after{content:"";margin-left:auto;width:9px;height:9px;border-right:2px solid var(--dim);border-bottom:2px solid var(--dim);transform:rotate(45deg);transition:.2s}
details.v[open] summary::after{transform:rotate(225deg)}
.corpo{padding:0 20px 16px;color:var(--sub);font-size:14px}
.corpo strong{color:var(--text)}
.corpo ul,.corpo ol{padding-left:20px;margin:8px 0}
.corpo li{margin:4px 0}
.tab{overflow:auto}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--text)}
mark{background:color-mix(in srgb,var(--acc) 40%,transparent);color:#fff;border-radius:4px;padding:0 2px}
.att-lista{display:flex;flex-direction:column;gap:12px}
.att-lista .f{flex-direction:row;align-items:center;gap:16px}
.att-lista .f div{flex:1}
.copia{all:unset;cursor:pointer;font-size:13px;font-weight:700;padding:9px 16px;border-radius:999px;background:var(--acc);color:#11111b;flex:none}
.copia:active{transform:scale(.96)}
footer{margin-top:60px;color:var(--dim);font-size:13px;text-align:center}
[hidden]{display:none!important}
@media (max-width:640px){h1{font-size:30px}.wrap{padding:24px 14px 60px}.att-lista .f{flex-direction:column;align-items:flex-start}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<div class="fondo"><i></i><i></i><i></i></div>
<div class="wrap">
<header>
 <div class="logo" aria-hidden="true"><svg viewBox="0 0 64 64"><path d="M18 46 V19 h6.5 L32 33 L39.5 19 H46 V46 h-6.4 V30.5 L33.6 42 h-3.2 L24.4 30.5 V46 Z" fill="%ACCENTO%"/></svg></div>
 <div><h1><span>Mocha OS</span></h1><p class="sott">Un desktop Linux di vetro, su Fedora e KDE Plasma. Tutto quello che sa fare, e cosa è cambiato.</p>%ALTRA%</div>
</header>
<div class="stat" id="stat"></div>
<nav role="tablist">
 <button role="tab" data-t="funzioni" aria-selected="true">Funzioni<span class="n" id="nf"></span></button>
 <button role="tab" data-t="novita" aria-selected="false">Novità<span class="n" id="nn"></span></button>
 <button role="tab" data-t="attiva" aria-selected="false">Da attivare<span class="n" id="na"></span></button>
</nav>

<section id="t-funzioni">
 <div class="barra"><label class="cerca"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>
  <input id="q" placeholder="Cerca una funzione, una scorciatoia…" autocomplete="off"></label>
  <button class="chip" id="solo-nuove" aria-pressed="false">Solo le nuove</button></div>
 <div class="chips" id="aree"></div>
 <div class="griglia" id="griglia"></div>
 <p class="vuoto" id="vuoto" hidden>Nessuna funzione trovata.</p>
</section>

<section id="t-novita" hidden>
 <div class="barra"><label class="cerca"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>
  <input id="qn" placeholder="Cerca nelle novità…" autocomplete="off"></label>
  <button class="chip" id="apri-tutto" aria-pressed="false">Apri tutto</button></div>
 <div id="registro"></div>
 <p class="vuoto" id="vuoton" hidden>Nessuna modifica trovata.</p>
</section>

<section id="t-attiva" hidden>
 <p class="sott" style="margin:0 0 16px">Queste funzioni sono pronte ma vanno accese una volta con la password, da un terminale.</p>
 <div class="att-lista" id="attiva"></div>
</section>

<footer>Pagina generata il %OGGI% da <code>mochaglass-docs/genera.py</code> · Mocha OS è un progetto personale basato su Fedora e KDE Plasma.</footer>
</div>
<script id="dati" type="application/json">%DATI%</script>
<script>
const D = JSON.parse(document.getElementById("dati").textContent);
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const area = Object.fromEntries(D.aree.map(a => [a.id, a.nome]));
const norm = s => String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const dataIt = d => d ? new Date(d + "T12:00").toLocaleDateString("it-IT", {day: "numeric", month: "long", year: "numeric"}) : "";

// scorciatoie come tasti: «Meta+Shift+C» -> <kbd>
function tasti(t) {
  return esc(t).replace(/\b((?:Meta|Alt|Ctrl|Shift|Super)(?:\+[A-Za-zÀ-ú0-9\/]+)+|Alt\+Tab|Alt\+Spazio|Alt\+Space|Alt\+F1)\b/g,
    m => m.split("+").map(k => "<kbd>" + k + "</kbd>").join("+"));
}
function evidenzia(html, q) {
  if (!q) return html;
  const re = new RegExp("(" + q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi");
  return html.replace(/>([^<]+)</g, (m, t) => ">" + t.replace(re, "<mark>$1</mark>") + "<");
}

// --- statistiche
const nuove = D.funzioni.filter(f => f.nuovo).length;
const daAtt = D.funzioni.filter(f => f.s === "da-attivare");
const nVoci = D.giorni.reduce((n, g) => n + g.voci.length, 0);
$("#stat").innerHTML = [
  [D.funzioni.length, "funzioni"], [D.aree.length, "aree"], [nVoci, "modifiche registrate"],
  [D.giorni.length ? "v" + D.giorni[0].versione : "—", "versione"], [nuove, "nuove"]
].map(([b, s]) => `<div><b>${b}</b><small>${s}</small></div>`).join("");
$("#nf").textContent = D.funzioni.length; $("#nn").textContent = nVoci; $("#na").textContent = daAtt.length;

// --- schede
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button").forEach(x => x.setAttribute("aria-selected", x === b));
  ["funzioni", "novita", "attiva"].forEach(t => $("#t-" + t).hidden = t !== b.dataset.t);
  history.replaceState(null, "", "#" + b.dataset.t);
});
const h = location.hash.slice(1); if (h) { const b = document.querySelector(`nav button[data-t="${h}"]`); if (b) b.click(); }

// --- funzioni
let scelte = new Set();
$("#aree").innerHTML = D.aree.map(a => `<button class="chip" aria-pressed="false" data-a="${a.id}">${esc(a.nome)}</button>`).join("");
$("#aree").onclick = e => { const b = e.target.closest(".chip"); if (!b) return;
  const on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on);
  on ? scelte.add(b.dataset.a) : scelte.delete(b.dataset.a); disegna(); };
$("#solo-nuove").onclick = e => { const b = e.currentTarget; b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); disegna(); };
$("#q").oninput = disegna;
function disegna() {
  const q = norm($("#q").value.trim()), soloNuove = $("#solo-nuove").getAttribute("aria-pressed") === "true";
  const vis = D.funzioni.filter(f => (!scelte.size || scelte.has(f.a)) && (!soloNuove || f.nuovo)
    && (!q || norm([f.n, f.d, f.c, area[f.a]].join(" ")).includes(q)));
  $("#griglia").innerHTML = vis.map((f, i) => `<article class="f" style="animation-delay:${Math.min(i, 20) * 18}ms">
    <span class="area">${esc(area[f.a] || "")}</span>
    <h3>${esc(f.n)}${f.nuovo ? '<span class="b nuovo">Nuovo</span>' : ""}${f.s === "da-attivare" ? '<span class="b att">Da attivare</span>' : ""}</h3>
    <p>${esc(f.d)}</p>
    <div class="come"><b>Come:</b> ${tasti(f.c)}</div></article>`).join("");
  $("#vuoto").hidden = vis.length > 0;
}
disegna();

// --- novità
function registro() {
  const q = norm($("#qn").value.trim()), tutto = $("#apri-tutto").getAttribute("aria-pressed") === "true";
  let n = 0;
  $("#registro").innerHTML = D.giorni.map((g, gi) => {
    const voci = g.voci.filter(v => !q || norm(v.titolo + " " + v.testo).includes(q));
    if (!voci.length) return "";
    n += voci.length;
    return `<section class="giorno"><h2><span class="ver">v${g.versione}</span>${esc(dataIt(g.data) || g.titolo)}<small>${voci.length} ${voci.length === 1 ? "modifica" : "modifiche"}</small></h2>
      <div class="linea">${voci.map((v, vi) => `<details class="v" ${tutto || q || (gi === 0 && vi < 3) ? "open" : ""}>
        <summary>${evidenzia(esc(v.titolo), q && $("#qn").value.trim())}</summary><div class="corpo">${evidenzia(v.html, q && $("#qn").value.trim())}</div></details>`).join("")}</div></section>`;
  }).join("");
  $("#vuoton").hidden = n > 0;
}
$("#qn").oninput = registro;
$("#apri-tutto").onclick = e => { const b = e.currentTarget, on = b.getAttribute("aria-pressed") !== "true";
  b.setAttribute("aria-pressed", on); b.textContent = on ? "Chiudi tutto" : "Apri tutto"; registro(); };
registro();

// --- da attivare
const cmd = {};
daAtt.forEach(f => { const m = f.c.match(/(sudo .+|bash .+)$/); const k = m ? m[1] : f.c; (cmd[k] = cmd[k] || []).push(f.n); });
$("#attiva").innerHTML = Object.entries(cmd).map(([c, nomi]) => `<div class="f"><div><h3>${esc(nomi.join(" · "))}</h3>
  <p style="margin-top:6px"><code>${esc(c)}</code></p></div><button class="copia" data-c="${esc(c)}">Copia</button></div>`).join("")
  || '<p class="vuoto">Tutto è già attivo.</p>';
$("#attiva").onclick = e => { const b = e.target.closest(".copia"); if (!b) return;
  navigator.clipboard.writeText(b.dataset.c).then(() => { b.textContent = "Copiato"; setTimeout(() => b.textContent = "Copia", 1500); }); };
</script>
</body>
</html>
"""


def scrivi_repo(repo, funzioni, giorni):
    note = note_inglesi(next(d for d in (os.path.join(repo, "archivio/versioni"), VERSIONI) if os.path.isdir(d)))
    salto = '<p class="sott"><a href="%s" style="color:var(--acc)">%s</a></p>'
    for nome, testo in (("docs/index.html", pagina(in_inglese(funzioni), giorni_inglesi(note), "#b4befe", "en", salto % ("index.it.html", "Italiano"))),
                        ("docs/index.it.html", pagina(funzioni, giorni, "#b4befe", "it", salto % ("index.html", "English"))),
                        ("CHANGELOG.en.md", changelog_en(note) + "\n")):
        with open(os.path.join(repo, nome), "w", encoding="utf-8") as fh:
            fh.write(testo)


def main():
    args = sys.argv[1:]
    repo = args[args.index("--repo") + 1] if "--repo" in args else None
    acc = args[args.index("--accento") + 1] if "--accento" in args else accento()
    funzioni = json.load(open(os.path.join(QUI, "funzioni.json"), encoding="utf-8"))
    giorni = leggi_novita()
    with open(USCITA, "w", encoding="utf-8") as fh:
        fh.write(pagina(funzioni, giorni, acc))
    print("pagina:", USCITA)
    if repo:
        os.makedirs(os.path.join(repo, "docs"), exist_ok=True)
        scrivi_repo(repo, funzioni, giorni)
        with open(os.path.join(repo, "CHANGELOG.it.md"), "w", encoding="utf-8") as fh:
            fh.write(changelog_md(giorni) + "\n")
        for m in da_tradurre(repo):
            print("DA TRADURRE in CHANGELOG.md:", m)
        print("repo:", repo)


if __name__ == "__main__":
    main()
