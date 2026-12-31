#!/usr/bin/env python3
"""Mocha OS: appunti, emoji e timer in Hover/KRunner (runner D-Bus "mochaglass-extra").

  appunti [testo]     ultimi elementi copiati (filtrati dal testo); Invio li rimette negli appunti
  :parola / emoji parola   emoji cercate nella lingua dell'utente; Invio copia l'emoji
  timer 10 min [nome] / promemoria 1h30 [nome] / timer 90s
                      avvia un timer che a fine tempo manda una notifica con suono
  timer               mostra i timer attivi; Invio su uno lo annulla
  contratto           file e cartelle trovati per nome o per contenuto, con la frase del documento che contiene la parola
  testo / screenshot / registra   cattura una zona con Spectacle (testo riconosciuto, annotazioni, video)

La cronologia degli appunti compare solo con la parola "appunti" (o "cb"), mai nelle ricerche normali.
Il servizio parte alla prima ricerca (attivazione D-Bus) ed esce dopo qualche minuto senza ricerche.
"""
import os
import functools
import json
import re
import subprocess
import sys
import threading
import time
import unicodedata
import zipfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import LINGUA, plurale, trad  # noqa: E402

BUS = "org.cristiano.mochaglass.extra"
PATH = "/runner"
IDLE_EXIT_MS = 5 * 60 * 1000
EMOJI_DICTS = ["/usr/share/ibus/dicts/emoji-%s.dict" % l for l in dict.fromkeys((LINGUA, LINGUA.split("_")[0], "en"))]      # il primo dà i nomi, gli altri solo parole in più
UNIT_PREFIX = "mochaglass-timer-"
# le piu' usate vincono a parita' di nome ("pollice" -> 👍 prima di 👎)
POPULAR = ["❤️", "👍", "😂", "🔥", "🎉", "😊", "🙏", "😍", "👌", "😭", "🥰", "😘", "✅", "👏", "💪", "🐱",
           "😎", "🤔", "😅", "🙂", "😉", "🤣", "✨", "⭐", "☕", "🍕", "🎂", "🚀", "💡", "⚠️"]
SKIN_TONES = set(chr(c) for c in range(0x1F3FB, 0x1F400))


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").strip().lower().replace("œ", "oe").replace("æ", "ae").replace("ß", "ss"))
    return "".join(c for c in s if not unicodedata.combining(c))


# ---------------------------------------------------------------- timer
_UNITS = {"h": 3600, "ora": 3600, "ore": 3600, "m": 60, "min": 60, "minuto": 60, "minuti": 60,
          "s": 1, "sec": 1, "secondo": 1, "secondi": 1}
_DUR = re.compile(r"(\d+(?:[.,]\d+)?)\s*(ore|ora|h|minuti|minuto|min|m|secondi|secondo|sec|s)?(?![a-z])")


def parse_timer(query):
    """'timer 10 min tè' -> (600, 'tè'); 'promemoria 1h30 chiama' -> (5400, 'chiama'); altrimenti None."""
    q = norm(query)
    m = re.match(r"^(timer|promemoria|tra|fra)\s+(.*)$", q)
    if not m:
        return None
    rest = query.strip().split(None, 1)[1] if len(query.strip().split(None, 1)) > 1 else ""
    rest = re.sub(r"(?i)^d[ia]\s+(?=\d|un|mezz|tre)", "", rest)      # «timer di 5 minuti»: così lo scrive anche frasi.hover() dalle altre lingue
    for p, v in (("un['’]ora e mezza", "1h30"), ("un['’]ora e un quarto", "1h15"), (r"(\d+) ore e mezza", r"\1h30"), ("un['’]ora", "1h"),
                 ("mezz['’]ora", "30 min"), ("un quarto d['’]ora", "15 min"), ("tre quarti d['’]ora", "45 min"), ("un minuto", "1 min")):
        rest = re.sub(r"(?i)\b" + p + r"\b", v, rest, count=1)
    total, pos, last_unit = 0, 0, None
    rn = norm(rest)
    while True:
        d = _DUR.match(rn, pos)
        if not d or d.end() == pos:
            break
        num = float(d.group(1).replace(",", "."))
        unit = d.group(2)
        if unit is None:
            # "1h30" -> 30 minuti; "10" da solo -> minuti
            unit = "min" if last_unit in (None, "h", "ora", "ore") else "s"
        total += num * _UNITS[unit]
        last_unit = unit
        pos = d.end()
        while pos < len(rn) and rn[pos] in " e":   # "1 ora e 20 min"
            if rn[pos] == "e" and (pos + 1 < len(rn) and rn[pos + 1] != " "):
                break
            pos += 1
    if total <= 0 or total > 24 * 3600:
        return None
    label = rest[pos:].strip(" ,:-") if pos < len(rest) else ""
    return int(round(total)), label


def human(secs):
    h, r = divmod(int(secs), 3600)
    m, s = divmod(r, 60)
    parts = []
    if h:
        parts.append(plurale(h, "%d ora", "%d ore"))
    if m:
        parts.append(plurale(m, "%d minuto", "%d minuti"))
    if s:
        parts.append(plurale(s, "%d secondo", "%d secondi"))
    return trad(" e ").join(parts) or trad("0 secondi")


def start_timer(secs, label):
    unit = UNIT_PREFIX + str(int(time.time()))
    title = label or trad("Timer")
    body = trad("Sono passati ") + human(secs)
    script = ('notify-send -a "Mocha Hover" -i alarm-symbolic -u critical "%s" "%s"; '
              'canberra-gtk-play -i alarm-clock-elapsed 2>/dev/null || '
              'paplay /usr/share/sounds/freedesktop/stereo/complete.oga 2>/dev/null') % (
        title.replace('"', "'"), body)
    subprocess.Popen(["systemd-run", "--user", "--quiet", "--unit", unit, "--on-active=%ds" % secs,
                      "--description", "Mocha timer: " + title + " (" + human(secs) + ")",
                      "/bin/sh", "-c", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.Popen(["notify-send", "-a", "Mocha Hover", "-i", "alarm-symbolic", "-t", "2500",
                      trad("Timer avviato"), title + ": " + human(secs)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def active_timers():
    """[(unit, descrizione, secondi rimanenti)] dai timer systemd dell'utente."""
    try:       # systemd tiene qui i timer creati al volo: se non ce n'è nessuno dei nostri non serve chiederglielo
        if not any(x.startswith(UNIT_PREFIX) for x in os.listdir(os.path.join(
                os.environ.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid(), "systemd/transient"))):
            return []
    except FileNotFoundError:
        return []
    except OSError:
        pass
    try:
        out = subprocess.run(["systemctl", "--user", "list-timers", "--all", "--no-legend", "--output=json"],
                             capture_output=True, text=True, timeout=3).stdout
        import json
        items = json.loads(out or "[]")
    except Exception:
        return []
    res = []
    now = time.time()
    for it in items:
        unit = it.get("unit", "")
        if not unit.startswith(UNIT_PREFIX):
            continue
        nxt = it.get("next") or 0
        left = max(0, nxt / 1e6 - now) if nxt else 0
        desc = subprocess.run(["systemctl", "--user", "show", "-P", "Description", unit],
                              capture_output=True, text=True, timeout=3).stdout.strip()
        res.append((unit, desc.replace("Mocha timer: ", ""), left))
    return res


# ---------------------------------------------------------------- emoji
_EMOJI = None


def emoji_index():
    global _EMOJI
    if _EMOJI is None:
        _EMOJI = []
        seen = set()
        try:
            import gi
            gi.require_version("IBus", "1.0")
            from gi.repository import IBus
            for path in EMOJI_DICTS:
                if not os.path.exists(path):
                    continue
                for e in IBus.EmojiData.load(path):
                    ch = e.get_emoji()
                    if any(c in SKIN_TONES for c in ch):
                        continue   # le varianti del colore della pelle affollerebbero la lista
                    words = [norm(e.get_description())] + [norm(a) for a in e.get_annotations()]
                    if ch in seen:
                        for x in _EMOJI:
                            if x[0] == ch:
                                x[2].extend(words)
                                break
                        continue
                    seen.add(ch)
                    _EMOJI.append((ch, e.get_description(), words))
        except Exception:
            pass
    return _EMOJI


def search_emoji(term, index=None, limit=8):
    t = norm(term)
    if not t:
        return []
    scored = []
    for i, (ch, desc, words) in enumerate(index if index is not None else emoji_index()):
        best = 0
        for w in words:
            if w == t:
                best = max(best, 3)
            elif w.startswith(t):
                best = max(best, 2)
            elif t in w:
                best = max(best, 1)
        if best:
            d = norm(desc)
            # a parita': prima l'emoji che si chiama proprio cosi' ("cuore rosso" prima di "faccina ... a cuore")
            bonus = 2 if d == t else 1 if d.startswith(t) else 0
            pop = len(POPULAR) - POPULAR.index(ch) if ch in POPULAR else 0
            scored.append((-min(best, 2), -pop, -best, -bonus, len(desc), i, ch, desc))
    scored.sort()
    return [(ch, desc) for *_, ch, desc in scored[:limit]]


# ---------------------------------------------------------------- appunti
def klipper(method, *args):
    cmd = ["gdbus", "call", "--session", "--dest", "org.kde.klipper", "--object-path", "/klipper",
           "--method", "org.kde.klipper.klipper." + method] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout


def clipboard_history():
    import ast
    out = klipper("getClipboardHistoryMenu").strip()
    try:
        val = ast.literal_eval(out)
        return [x for x in (val[0] if isinstance(val, tuple) else val) if x and x.strip()]
    except Exception:
        return []


def filter_clips(items, term, limit=8):
    t = norm(term)
    res = [x for x in items if not t or t in norm(x)]
    return res[:limit]


def one_line(s, n=70):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n - 1] + "…"


# ---------------------------------------------------------------- ricerca
# ---------------------------------------------------------------- Mocha Tools (mt.py)
MT = os.path.expanduser("~/.local/share/mochaglass-tools/mt.py")
TOOLS = [  # (parole, comando mt, testo, sottotesto, icona)
    (("colore", "contagocce", "prendi colore", "color picker"), "colore", trad("Prendi un colore dallo schermo"),
     trad("Clic su un punto: il codice va negli appunti"), "mochaglass-colore"),
    (("giochi", "mocha giochi", "libreria giochi"), "giochi", trad("Mocha Giochi"), trad("La libreria Steam a tutto schermo"),
     "mochaglass-giochi"),
    (("audio", "uscita audio", "mixer", "volume app"), "audio", trad("Mixer audio"), trad("Uscita e volume di ogni app"),
     "mochaglass-mixer"),
    (("cambia uscita", "prossima uscita", "cuffie", "casse"), "audio prossima", trad("Passa alla prossima uscita audio"),
     trad("Anche con Windows + Alt + A"), "mochaglass-audio-prossima"),
    (("schermi", "monitor", "duplica schermo", "proiettore"), "schermi", trad("Schermi in un tocco"),
     trad("Entrambi, solo uno, duplica"), "mochaglass-schermi"),
    (("giornata", "oggi", "buongiorno", "riepilogo di oggi", "riprendi"), "oggi", trad("Giornata"), trad("Riprendi da dove eri, impegni, cose da fare e musica"),
     "mochaglass-oggi"),
    (("riepilogo settimana", "settimana"), "riepilogo", trad("Riepilogo della settimana"), trad("Tempo d'uso e app preferite"),
     "mochaglass-riepilogo"),
    (("tempo d'uso", "tempo uso", "screen time"), "tempo", trad("Tempo d'uso"), trad("Ultimi 7 giorni"), "mochaglass-tempo"),
    (("il tuo mocha", "anno in numeri", "il mio anno"), "iltuomocha", trad("Il tuo Mocha"), trad("L'anno in numeri"), "mochaglass-iltuomocha"),
    (("acqua", "acqua e pause", "pause", "ricordami di bere"), "benessere", trad("Acqua e pause"), trad("Due promemoria gentili"), "mochaglass-benessere"),
    (("note", "note veloci", "post-it"), "note", trad("Note veloci"), trad("Le tue note e liste"), "mochaglass-note"),
    (("lavoro", "studio", "serata", "attivita"), "attivita", trad("Avvia un'attività"), trad("Lavoro, Studio o Serata"),
     "mochaglass-attivita"),
    (("dove eravamo", "dove ero", "linea del tempo", "cronologia giornata", "cosa ho fatto"), "dove", trad("Dove eravamo"),
     trad("La giornata su una linea del tempo · Windows + Z"), "mochaglass-dove"),
    (("perche e lento", "perche lento", "lento", "rallenta", "cosa consuma", "chi usa la cpu"), "lento", trad("Perché è lento?"),
     trad("Chi usa processore, memoria e disco · Windows + Esc"), "mochaglass-lento"),
    (("salute", "check-up", "checkup", "come sta il pc", "controlla il pc", "problemi del pc"), "salute", trad("Salute"),
     trad("Come sta il PC e cosa sistemare"), "mochaglass-salute"),
    (("driver", "manca un driver", "scheda video", "dispositivo non funziona"), "driver", trad("Driver"),
     trad("Trova e installa quello che serve ai dispositivi"), "mochaglass-driver"),
    (("ripristina", "ripara mocha os", "torna indietro", "punto di ripristino", "salva il mio mocha", "esporta impostazioni", "il tuo mocha in un file"), "ripristina", trad("Ripristina Mocha OS"),
     trad("Ripara Mocha OS o torna a prima di un aggiornamento"), "mochaglass-ripristina"),
    (("pulizia", "pulisci", "spazio disco", "libera spazio", "disco pieno"), "pulizia", trad("Pulizia"),
     trad("Cosa occupa spazio e quanto si recupera"), "mochaglass-pulizia"),
    (("programmi windows", "exe", "disinstalla programma windows", "wine"), "windows", trad("Programmi Windows"),
     trad("Apri, disinstalla e installa i file .exe e .msi"), "mochaglass-windows"),
    (("apri appunti", "cronologia appunti", "frasi pronte"), "appunti", trad("Appunti"),
     trad("Quello che hai copiato, in ogni forma, e le frasi pronte"), "mochaglass-appunti"),
    (("incolla come", "incolla senza formattazione", "incolla speciale"), "incolla", trad("Incolla come…"),
     trad("Le forme utili di quello che hai copiato · Windows + Maiusc + V"), "mochaglass-incolla"),
    (("custodia", "backup", "copia di sicurezza", "salva i file", "file cancellato"), "custodia", trad("Custodia"),
     trad("Copie cifrate dei tuoi file su un disco esterno"), "mochaglass-custodia"),
    (("foto iphone", "importa foto", "foto dal telefono"), "foto-iphone", trad("Foto dell'iPhone"),
     trad("Importa col cavo solo le foto nuove"), "mochaglass-foto-iphone"),
    (("chi usa la rete", "chi scarica", "rete lenta", "internet lento"), "lento rete", trad("Chi usa la rete"),
     trad("Quale programma sta scaricando, e quanto"), "network-wired"),
    (("cosa occupa spazio", "mappa del disco", "cartelle grandi"), "pulizia mappa", trad("Cosa occupa spazio"),
     trad("Una mappa: più grande è il riquadro, più spazio occupa"), "folder"),
    (("sottotitoli", "sottotitoli dal vivo", "trascrivi audio"), "sottotitoli", trad("Sottotitoli dal vivo"),
     trad("Scrive quello che si sente dal PC. Di nuovo per spegnere"), "mochaglass-sottotitoli"),
    (("detta", "detta ovunque", "dettatura", "scrivi con la voce"), "detta", trad("Detta ovunque"),
     trad("Parli e il testo compare dove stai scrivendo · Windows + Alt + D"), "mochaglass-detta"),
    (("cattura", "catturare", "cattura schermo"), "cattura", trad("Cattura"),
     trad("Foto, video, testo o colore dallo schermo"), "mochaglass-cattura"),
    (("cattura lunga", "pagina intera", "schermata lunga"), "cattura-lunga", trad("Cattura lunga"),
     trad("La pagina scorre da sola e diventa una sola immagine"), "mochaglass-cattura-lunga"),
    (("trasmetti", "trasmetti alla tv", "miracast", "smart view"), "trasmetti", trad("Trasmetti alla TV"),
     trad("Lo schermo del PC sulla TV, senza cavo"), "mochaglass-trasmetti"),
    (("ponte rapido", "ponte", "telefono", "iphone", "manda al telefono", "abbina telefono", "collega telefono"), "telefono", trad("Telefono"),
     trad("Foto, link, testo e file fra il telefono e questo PC"), "mochaglass-ponte"),
    (("perche non si apre", "non si apre", "app che si chiude"), "perche", trad("Perché non si apre"),
     trad("Il motivo dell'ultima app che si è chiusa da sola"), "dialog-question"),
    (("testo rapido", "testi rapidi", "frasi rapide", "frasi pronte"), "testo", trad("Frasi pronte"),
     trad("Le frasi che scrivi spesso · Windows + Alt + T · oppure ;codice"), "mochaglass-testo"),
]


def session_matches(q, nq):
    """«salva sessione <nome>» e «sessione <nome>» (riapre una sessione salvata)."""
    m = re.match(r"^salva (?:la )?sessione\s*(.*)$", q, re.I)
    if m:
        name = m.group(1).strip()
        return [{"id": "mt:sessione\tsalva\t" + name, "text": trad("Salva questo momento") + (": " + name if name else ""),
                 "subtext": trad("Finestre, posizioni, file recenti e modalità"), "icon": "document-save",
                 "relevance": 1.0, "exact": True}]
    m = re.match(r"^session[ei]\b\s*(.*)$", nq)
    if not m:
        return []
    want = m.group(1).strip()
    d = os.path.expanduser("~/.config/mochaglass/sessioni")
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith(".json"):
            continue
        try:
            data = json.load(open(os.path.join(d, f)))
        except (OSError, ValueError):
            continue
        name = data.get("name", f[:-5])
        if want and want not in norm(name):
            continue
        out.append({"id": "mt:sessione\tapri\t" + f[:-5], "text": trad("Riapri la sessione: ") + name,
                    "subtext": trad("%d finestre · rimesse al loro posto") % len(data.get("windows", [])),
                    "icon": "window-duplicate", "relevance": 0.97, "exact": bool(want)})
    return out


def snippet_matches(q):
    """«;codice»: i testi rapidi (Invio = incolla nell'app di prima)."""
    if not q.startswith(";"):
        return []
    sys.path.insert(0, os.path.dirname(MT))
    try:
        from tools import snippets
        items = snippets.search(snippets.load(), q)[:6]
    except Exception:
        return []
    return [{"id": "mt:testo\tinserisci\t" + i["code"], "text": i["code"] + "  " + (one_line(snippets.expand(i["text"]), 60) or trad("— vuoto —")),
             "subtext": i.get("note") or trad("Invio: incolla il testo"), "icon": "edit-paste",
             "relevance": 1.0 if n == 0 else 0.95, "exact": True} for n, i in enumerate(items)]


def reminder_matches(q, nq):
    """«ricordami ...» / «promemoria ...»: mostra quando e cosa, Invio lo salva."""
    if not re.match(r"^(ricordami|promemoria|ricordarmi|mi ricordi)\b", nq):
        return []
    sys.path.insert(0, os.path.dirname(MT))
    try:
        from tools import reminders
        r = reminders.parse_ogni(q)
    except Exception:
        return []
    if not r:
        return [{"id": "noop:", "text": trad("Promemoria: quando?"), "icon": "appointment-new", "relevance": 0.9, "exact": True,
                 "subtext": trad("Es. «ricordami domani alle 9 di chiamare Luca» o «ogni lunedì alle 8 …»")}]
    when, what, ogni = r
    import datetime
    d = when.date() - datetime.date.today()
    day = trad("oggi") if d.days == 0 else trad("domani") if d.days == 1 else when.strftime(trad("%d/%m"))
    return [{"id": "mt:promemoria\t" + q, "text": trad("Promemoria: ") + what, "icon": "appointment-new",
             "subtext": (trad("%s alle %s, da %s") % (ogni["detto"][:1].upper() + ogni["detto"][1:], when.strftime("%H:%M"), day) if ogni else
                         trad("%s alle %s · Invio per salvarlo nel calendario") % (day.capitalize(), when.strftime("%H:%M"))),
             "relevance": 1.0, "exact": True}]


def tool_matches(q, nq, scritta=""):
    out = snippet_matches(q) or session_matches(q, nq) or reminder_matches(q, nq)
    if out:
        return out
    m = re.match(r"^(nota|ricorda)\s+(.+)$", q, re.I)
    if m:
        return [{"id": "mt:nota\t" + m.group(2), "text": trad("Nuova nota: ") + one_line(m.group(2), 60),
                 "subtext": trad("Invio: salvala nelle note veloci"), "icon": "knotes", "relevance": 1.0, "exact": True}]
    m = re.match(r"^(spegni|sospendi|riavvia)\b(.*)$", nq) or re.match(r"^(annulla) spegnimento$", nq)
    if m and (re.search(r"\b(tra|fra|alle|all'una|mezzanotte)\b", nq) or nq.startswith("annulla")):
        sys.path.insert(0, os.path.dirname(MT))
        try:
            from tools import shutdown
            r = shutdown.parse(q)
        except Exception:
            r = None
        if r and r[0] == "annulla":
            out.append({"id": "mt:spegni\tannulla", "text": trad("Annulla lo spegnimento programmato"), "subtext": "",
                        "icon": "dialog-cancel", "relevance": 1.0, "exact": True})
        elif r:
            label = {"spegni": trad("Spegni"), "sospendi": trad("Sospendi"), "riavvia": trad("Riavvia")}[r[0]]
            out.append({"id": "mt:spegni\t" + q, "text": trad("%s alle %s") % (label, r[1].strftime("%H:%M")),
                        "subtext": trad("Invio: programma · avviso 5 minuti prima, si può annullare"),
                        "icon": "system-shutdown", "relevance": 1.0, "exact": True})
        return out
    m = re.match(r"^attivita\s+(lavoro|studio|serata)$", nq) or re.match(r"^(lavoro|studio|serata)$", nq)
    if m:
        out.append({"id": "mt:attivita\t" + m.group(1), "text": trad("Avvia attività: ") + m.group(1).capitalize(),
                    "subtext": trad("Apre le app e la modalità di questa attività"), "icon": "preferences-activities",
                    "relevance": 0.95, "exact": True})
    if nq in ("accento musica", "colore musica", "accento dalla musica"):
        out.append({"id": "mt:accento\tmusica", "text": trad("Accento dalla musica: attiva/disattiva"),
                    "subtext": trad("Il colore segue la copertina del brano"), "icon": "media-album-cover",
                    "relevance": 0.95, "exact": True})
    if nq in ("accento respira", "accento calore", "accento caldo", "respiro accento"):
        out.append({"id": "mt:accento\trespira", "text": trad("Accento che respira: attiva/disattiva"),
                    "subtext": trad("Il colore si scalda quando il PC lavora sodo"), "icon": "temperature-warm",
                    "relevance": 0.95, "exact": True})
    if len(nq) >= 3:
        for words, cmd, text, sub, icon in TOOLS:
            altre = frasi.parole_hover(cmd)
            if any(w.startswith(nq) or nq == w for w in words) or any(len(scritta) >= 3 and w.startswith(scritta) for w in altre):
                out.append({"id": "mt:" + cmd.replace(" ", "\t"), "text": text, "subtext": sub, "icon": icon,
                            "relevance": 0.85, "exact": nq in words or scritta in altre})
    return out


_superata = lambda: False      # serve() la sostituisce: True se intanto e' stato premuto un altro tasto


def content_search(text, limit=8):
    try:
        r = subprocess.run(["baloosearch6", "-l", str(limit), "--", text], capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return []
    return [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("/") and os.path.exists(l.strip())][:limit]


def content_matches(text, search=content_search):
    found = search(text)
    if not found:
        return [{"id": "noop:", "text": trad("Nessun file contiene «%s»") % text, "subtext": trad("Cerco in Documenti, Scaricati, Scrivania, Immagini, Musica, Video"),
                 "icon": "edit-find", "relevance": 0.5, "exact": False}]
    home = os.path.expanduser("~")
    fino = time.monotonic() + ATTESA
    dove = lambda p: frase(testo_di(p, fino) or "", text) or text
    return [{"id": "file:" + p, "text": os.path.basename(p), "subtext": trad("Dentro il documento: «%s»  ·  %s") % (dove(p), " › ".join(os.path.relpath(os.path.dirname(p), home).split(os.sep)) if os.path.dirname(p).startswith(home) else os.path.dirname(p)),
             "icon": icona_di(p), "relevance": 1.0 - i * 0.01, "exact": True, "urls": ["file://" + quote(p)]} for i, p in enumerate(found)]


# ---------------------------------------------------------------- la frase trovata dentro il documento
PACCHETTI = {".docx": r"word/document\.xml", ".odt": r"content\.xml", ".ods": r"content\.xml", ".odp": r"content\.xml",
             ".pptx": r"ppt/slides/slide\d+\.xml", ".epub": r".*\.x?html?"}
TESTI = {".txt", ".md", ".csv", ".log", ".tex", ".org", ".rst", ".ini", ".json", ".html", ".htm", ".srt", ".py", ".sh", ".qml", ".js", ".css"}
MAX_TESTO = 600_000
ATTESA = 0.6                 # quanto puo' tardare una ricerca per leggere i documenti: il resto si legge intanto, per il tasto dopo
_letti = {}                  # percorso -> (data di modifica, testo)
_in_corso = set()
_lucchetto = threading.Lock()


def leggi_documento(path):
    """Il testo di un documento ("" se non si puo' leggere)."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            return subprocess.run(["pdftotext", "-q", "-l", "80", path, "-"], capture_output=True, timeout=8).stdout.decode("utf-8", "replace")[:MAX_TESTO]
        if ext in PACCHETTI:
            import html
            out = []
            with zipfile.ZipFile(path) as z:
                for i in z.infolist():
                    if re.fullmatch(PACCHETTI[ext], i.filename) and i.file_size < 20_000_000:
                        x = z.read(i).decode("utf-8", "replace")
                        out.append(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</(?:w:p|text:p|text:h|a:p|p|h\d|li|div)>", "\n", x))))
                        if sum(map(len, out)) > MAX_TESTO:
                            break
            return "\n".join(out)[:MAX_TESTO]
        if ext in TESTI:
            with open(path, encoding="utf-8", errors="replace") as fh:
                return fh.read(MAX_TESTO)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError, zipfile.BadZipFile):
        pass
    return ""


_due_alla_volta = threading.BoundedSemaphore(2)


def _leggi_in_fondo(path, data):
    with _due_alla_volta:
        t = " ".join(leggi_documento(path).split())
        _piano(t)                                        # pronto per i prossimi tasti
    with _lucchetto:
        while len(_letti) >= 40:
            _letti.pop(next(iter(_letti)))
        _letti[path] = (data, t)
        _in_corso.discard(path)


def testo_di(path, fino):
    """Testo gia' letto, oppure letto entro `fino` (time.monotonic); None se non fa in tempo."""
    try:
        data = os.path.getmtime(path)
    except OSError:
        return ""
    with _lucchetto:
        x = _letti.get(path)
        if x and x[0] == data:
            return x[1]
        nuovo = path not in _in_corso
        _in_corso.add(path)
    if nuovo:
        threading.Thread(target=_leggi_in_fondo, args=(path, data), daemon=True).start()
    while time.monotonic() < fino and not _superata():
        with _lucchetto:
            x = _letti.get(path)
        if x and x[0] == data:
            return x[1]
        time.sleep(0.01)
    return None


@functools.lru_cache(maxsize=48)
def _piano(s):
    """Minuscole e senza accenti, ma lungo quanto l'originale: le posizioni valgono in tutti e due."""
    return s.translate({ord(c): unicodedata.normalize("NFKD", c)[:1].lower()[:1] or c for c in set(s)})


def frase(testo, cerca, prima=24, dopo=52):
    """«…il contratto si rinnova ogni anno…»: il pezzo di testo intorno alla parola cercata ("" se non c'e')."""
    t = " ".join(testo.split())
    piano, c = _piano(t), _piano(" ".join(cerca.split()))
    i = -1
    for p in [c] + sorted((x for x in c.split() if len(x) >= 3), key=len, reverse=True):
        m = re.search(r"(?<!\w)" + re.escape(p), piano) or re.search(re.escape(p), piano)
        if m:
            i, n = m.start(), len(p)
            break
    if i < 0:
        return ""
    a, b = max(0, i - prima), min(len(t), i + n + dopo)
    if a:                                                # si comincia da una parola intera, meglio se da inizio frase
        k = max(t.rfind(x, a, i) for x in (". ", "? ", "! ", "; "))
        s = t.find(" ", a, i)
        a = k + 2 if k >= 0 else s + 1 if s >= 0 else i
    if b < len(t):
        k = min((x for x in (t.find(y, i + n, b) for y in (". ", "? ", "! ", "; ")) if x >= 0), default=-1)
        s = t.rfind(" ", i + n, b)
        b = k + 1 if k >= 0 else s if s >= 0 else b
    return ("" if a == 0 or t[a - 2:a - 1] in ".?!" else "…") + t[a:b].strip() + ("" if b >= len(t) or t[b - 1:b] in ".?!" else "…")


_icone = {}


def icona_di(path):
    """L'icona dell'app che lo apre, come nella dock; per le cartelle quella di Dolphin."""
    dove = "inode/directory" if os.path.isdir(path) else os.path.splitext(path)[1].lower()
    if dove not in _icone:
        nome = "system-file-manager" if dove == "inode/directory" else "document-open"
        try:
            from gi.repository import Gio
            tipo = dove if "/" in dove else Gio.content_type_guess(path, None)[0]
            app = Gio.AppInfo.get_default_for_type(tipo, False)
            nome = app.get_icon().to_string() if app and app.get_icon() else Gio.content_type_get_icon(tipo).get_names()[0]
        except Exception:
            pass
        _icone[dove] = nome
    return _icone[dove]


def file_matches(q, search=content_search, limit=6):
    """File e cartelle per nome o contenuto. L'id e' il percorso, come nella ricerca di KDE: cosi' i doppioni li toglie KRunner."""
    if len(q) < 3:
        return []
    parole, fino = norm(q).split(), time.monotonic() + ATTESA
    trovati = []
    for p in search(q, 12):
        if _superata():
            return []
        nome, cartella = os.path.basename(p), os.path.isdir(p)
        nel_nome = all(w in norm(nome) for w in parole)
        f = "" if cartella else frase(testo_di(p, fino) or "", q)
        if not f and not nel_nome:                       # parola in un campo nascosto (o documento ancora da leggere)
            continue
        sotto = trad("Cartella") if cartella else trad("Dentro il documento: «%s»") % f if f else os.path.basename(os.path.dirname(p)) or "/"
        trovati.append((-(2 * bool(f) + 2 * nel_nome - cartella), len(trovati), p, nome, sotto))
    return [{"id": p, "text": nome, "subtext": sotto, "icon": icona_di(p), "relevance": 0.9 - i * 0.02, "exact": False,
             "livello": 70, "urls": ["file://" + quote(p)]} for i, (_, _, p, nome, sotto) in enumerate(sorted(trovati)[:limit])]


AI_DIR = os.path.expanduser("~/.local/share/mochaglass-ai")
CMD_ICON = {"luminosita": "brightness-high", "volume": "audio-volume-high", "muto": "audio-volume-muted",
            "power": "system-shutdown", "promemoria": "appointment-new", "nota": "knotes", "timer": "chronometer-start",
            "notturna": "redshift-status-on", "dnd": "notifications-disabled", "modalita": "games-config-options",
            "concentrazione": "view-calendar-day", "cerca": "system-search", "apri_percorso": "folder-open", "app": "system-run"}


SUBITO = ("detto", "ora", "giorno", "mancano")


def near_matches(q):
    """Quando la frase non si capisce: le azioni più vicine, sotto agli altri risultati."""
    if len(q.split()) < 2:
        return []
    try:
        if AI_DIR not in sys.path:
            sys.path.insert(0, AI_DIR)
        import azioni
        voci = [v for v in azioni.simili(q, 6, 0.5) if not v[1].endswith(" ") and not re.match(r"Riavvia|Spegni il PC|Svuota|Blocca", v[1])][:2]      # mai proporre per sbaglio ciò che interrompe o cancella
    except Exception:
        return []
    return [{"id": "cmd:" + v[1], "text": v[0], "subtext": trad("Forse cercavi questa azione. Invio: la faccio"), "icon": "system-run", "relevance": 0.4 - i * 0.05, "exact": False}
            for i, v in enumerate(voci)]


def command_match(q):
    """Comandi di sistema capiti in locale (comandi.py): niente IA."""
    if len(q) < 3:
        return None
    try:
        if AI_DIR not in sys.path:
            sys.path.insert(0, AI_DIR)
        import comandi
        acts = comandi.parse(q)
    except Exception:
        return None
    if not acts or (len(acts) == 1 and acts[0]["kind"] in ("app", "timer")):   # app e timer singoli: ci pensano gia' le altre ricerche
        return None
    if len(acts) == 1 and (acts[0]["kind"] == "promemoria" or acts[0].get("id") == "spegni-poi") and tool_matches(q, norm(q)):
        return None                          # la stessa cosa è già nell'elenco
    text = "  ·  ".join(a["label"] for a in acts)
    sub = trad("Invio: lo faccio subito") + ("" if len(acts) == 1 else trad(" (%d azioni)") % len(acts))
    ids = [a.get("id") for a in acts if a["kind"] == "azione"]
    if any("conferma" in a or a.get("id") == "file-cestina" for a in acts):
        sub = trad("Invio: prima ti chiedo conferma")
    elif len(acts) == 1 and acts[0].get("info"):
        sub = trad("Invio: ti rispondo")
        if ids[0] in SUBITO:                 # conti, ora e date: la risposta si legge già qui
            try:
                import azioni
                text, sub = azioni.fai(acts[0]), acts[0]["label"]
            except Exception:
                pass
    elif any(i in ("file", "file-apri") for i in ids):
        sub = trad("Invio: lo faccio. Se non sono sicuro del file, te lo chiedo")
    return {"id": "cmd:" + q, "text": text, "subtext": sub, "icon": CMD_ICON.get(acts[0]["kind"], "system-run"),
            "relevance": 1.0, "exact": True}


def matches(query, history=None, timers=None, search=content_search):
    """Gli strumenti di Mocha, poi i file: questi solo se non hai chiesto qualcosa di preciso."""
    out = strumenti(query, history, timers)
    q = query.strip()
    preciso = any(m["exact"] for m in out)
    if not re.match(r"^(?:[?:;=/]|(?:emoji|timer|appunti|cb|dentro|contiene|nei file)\b)", norm(q)) and not (out and out[0]["relevance"] >= 1.0):
        out = out + impostazioni(q, [m["text"] for m in out])
    if preciso or re.match(r"^(?:[?:;=]|(?:emoji|timer|appunti|cb)\b)", norm(q)):
        return out
    return out + file_matches(q, search) or near_matches(q)          # i suggerimenti solo se non c'è nient'altro


KCM = os.path.join(os.path.dirname(MT), "kcm.py")


@functools.lru_cache(1)
def _voci():
    """Le voci di Impostazioni presenti su questo PC; senza Mocha Tools se ne fa a meno."""
    if os.path.dirname(MT) not in sys.path:
        sys.path.insert(0, os.path.dirname(MT))
    from tools import voci
    have = voci.installed_kcms()
    return voci, [dict(c, items=voci.available(c["items"], have)) for c in voci.CATEGORIES]


def impostazioni(q, gia=(), limite=3):
    """Le stesse risposte della ricerca di Impostazioni: «stampante», «cambiare password», «tema scuro»."""
    if len(norm(q)) < 3:
        return []
    try:
        voci, cats = _voci()
        trovate = voci.search(q, cats, precisa=True)
    except Exception as e:                       # una voce in meno, non una ricerca rotta
        print("mochaglass-extra: impostazioni:", type(e).__name__, e, file=sys.stderr, flush=True)
        return []
    out, visti = [], {norm(x) for x in gia}
    for v in trovate:
        if norm(v["title"]) in visti:
            continue
        visti.add(norm(v["title"]))
        cosa = "%s:%s" % ({"kcm": "imp", "page": "cat"}.get(v["kind"], "voce"), v["id"])
        out.append({"id": cosa, "text": v["title"], "subtext": v["cat"] if v["kind"] == "page" else v["sub"], "icon": v["icon"],
                    "relevance": 0.8 - len(out) * 0.05, "exact": False, "livello": 70})
        if len(out) == limite:
            break
    return out


def strumenti(query, history=None, timers=None):
    """Lista di dict {id, text, subtext, icon, relevance, exact} per la query."""
    scritta = norm(query)
    q = frasi.hover(query.strip())               # da qui in poi si ragiona in italiano, qualunque sia la lingua
    nq = norm(q)
    # «? domanda» (o «chiedi …»): Mocha AI
    m = re.match(r"^(?:\?|chiedi\s+a\s+mocha\s+|chiedi\s+)\s*(.+)$", q, re.I)
    if m and len(m.group(1).strip()) >= 2:
        ask = m.group(1).strip()
        return [{"id": "mt:chiedi\t" + ask, "text": trad("Chiedi a Mocha AI: ") + ask, "subtext": trad("Invio: risponde o lo fa per te"),
                 "icon": "help-hint", "relevance": 1.0, "exact": True}]
    # «dentro parola» / «contiene parola»: cerca nel contenuto dei file (indice di Baloo)
    m = re.match(r"^(?:dentro|contiene|nei file)\s+(.{2,})$", q, re.I)
    if m:
        return content_matches(m.group(1).strip())
    cmd = command_match(q)
    out = tool_matches(q, nq, scritta)
    if cmd:
        out = [cmd] + out
    if out and out[0]["relevance"] >= 1.0:
        return out
    # emoji
    em = None
    if q.startswith(":") and len(q) >= 3:
        em = q[1:]
    elif nq.startswith("emoji "):
        em = q.split(None, 1)[1]
    if em:
        for ch, desc in search_emoji(em):
            out.append({"id": "emoji:" + ch, "text": ch + "  " + desc, "subtext": trad("Invio: copia l'emoji"),
                        "icon": "face-smile", "relevance": 0.9, "exact": True})
        return out
    # appunti
    m = re.match(r"^(appunti|cb)(?:\s+(.*))?$", nq)
    if m:
        items = clipboard_history() if history is None else history
        for i, x in enumerate(filter_clips(items, m.group(2) or "")):
            out.append({"id": "clip:%d" % items.index(x), "text": one_line(x),
                        "subtext": trad("Invio: rimetti negli appunti"), "icon": "edit-paste",
                        "relevance": 0.95 - i * 0.01, "exact": True})
        if not out:
            out.append({"id": "none", "text": trad("Nessun elemento negli appunti"), "subtext": "",
                        "icon": "edit-paste", "relevance": 0.5, "exact": True})
        return out
    # cattura dello schermo (Spectacle: testo riconosciuto, annotazioni, registrazione)
    for words, mid, text, sub, icon in SHOTS:
        if nq in words:
            return [{"id": mid, "text": text, "subtext": sub, "icon": icon, "relevance": 1.0, "exact": True}]
    # timer
    p = parse_timer(q)
    if p:
        secs, label = p
        out.append({"id": "timer:%d:%s" % (secs, label), "text": trad("Avvia timer: ") + human(secs),
                    "subtext": (label + " · " if label else "") + trad("Invio: parte subito, ti avviso con una notifica"),
                    "icon": "chronometer-start", "relevance": 1.0, "exact": True})
        return out
    if nq in ("timer", "timers", "promemoria"):
        for unit, desc, left in (active_timers() if timers is None else timers):
            out.append({"id": "cancel:" + unit, "text": desc or trad("Timer"),
                        "subtext": trad("Mancano %s · Invio: annulla") % human(round(left)),
                        "icon": "chronometer", "relevance": 0.9, "exact": True})
        if not out:
            out.append({"id": "none", "text": trad("Scrivi per esempio: timer 10 min tè"),
                        "subtext": trad("Nessun timer attivo"), "icon": "chronometer", "relevance": 0.6, "exact": True})
    return out


SHOTS = [
    (("testo", "ocr", "copia testo", "leggi testo", "testo schermo"), "shot:text",
     trad("Copia il testo da una zona dello schermo"), trad("Seleziona la zona, poi in Spectacle: Estrai testo"),
     "edit-select-text"),
    (("screenshot", "schermata", "screen"), "shot:region",
     trad("Cattura una zona dello schermo"), trad("Poi puoi annotarla, copiarla o salvarla"), "spectacle"),
    (("registra", "registra schermo", "registrazione", "video schermo"), "shot:record",
     trad("Registra una zona dello schermo"), trad("Invio: scegli la zona e parte la registrazione"), "media-record"),
]


WIN = os.path.expanduser("~/.local/share/mochaglass-windows/win.py")


def apri(path):
    """I file di Windows passano da «Programmi Windows», come da Dolphin: xdg-open li rifiuta («avvio di eseguibili
    non permesso»). È win.py a chiedere conferma la prima volta. Gli altri programmi restano rifiutati apposta."""
    windows = path.lower().endswith((".exe", ".msi", ".lnk")) and os.path.isfile(path) and os.path.exists(WIN)
    subprocess.Popen([sys.executable, WIN, "run", path] if windows else ["xdg-open", path],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def run(match_id):
    if match_id.startswith("/"):
        apri(match_id)
        return
    kind, _, rest = match_id.partition(":")
    if kind == "mt":
        subprocess.Popen([sys.executable, MT] + rest.split("\t"), stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        return
    if kind in ("imp", "cat", "voce"):
        cmd = [sys.executable, KCM, rest] if kind == "imp" else [sys.executable, MT, "impostazioni", rest]
        if kind == "voce":
            cmd = _voci()[0].TOOLS.get(rest)
            cmd = cmd and [sys.executable] + cmd
        if cmd:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return
    if kind == "shot":
        args = {"text": ["-r"], "region": ["-r"], "record": ["-R", "region"]}.get(rest)
        if args:
            subprocess.Popen(["spectacle"] + args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        return
    if kind == "noop":
        return
    if kind == "cmd":
        import comandi
        acts = comandi.parse(rest)
        if acts:
            esiti = comandi.esegui(acts)
            zitti = ("luminosita", "volume", "muto", "power", "nota", "timer", "promemoria")       # si vedono o si sentono da soli
            dire = [x for x in esiti if not x[1] or len(acts) > 1 or x[0]["kind"] not in zitti]
            dire = [x for x in dire if x[2] != trad("Te lo chiedo in Mocha AI.")]
            if dire:
                info = all(x[0].get("info") for x in dire)
                male = any(not x[1] for x in dire)
                subprocess.Popen(["notify-send", "-a", "Mocha Hover", "-i", "dialog-warning" if male else "dialog-information" if info else "dialog-ok",
                                  "-h", "string:x-mocha-segno:" + ("attenzione" if male else "info" if info else "successo"), "-t", "8000" if info or male else "3000", trad("Non riuscito") if male else dire[0][0]["label"] if info else trad("Fatto"),
                                  "\n".join(x[2] if info else x[2].split("\n")[0] for x in dire)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    if kind == "file":
        apri(rest)
        return
    if kind == "emoji":
        klipper("setClipboardContents", rest)
    elif kind == "clip":
        items = clipboard_history()
        i = int(rest)
        if 0 <= i < len(items):
            klipper("setClipboardContents", items[i])
    elif kind == "timer":
        secs, _, label = rest.partition(":")
        start_timer(int(secs), label)
    elif kind == "cancel" and rest.startswith(UNIT_PREFIX):
        base = rest[:-6] if rest.endswith(".timer") else rest
        subprocess.run(["systemctl", "--user", "stop", base + ".timer", base + ".service"],
                       capture_output=True, timeout=5)


def serve():
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    DBusGMainLoop(set_as_default=True)
    loop = GLib.MainLoop()
    idle = {"id": None}
    ultima, una = {"n": 0, "ora": 0}, ThreadPoolExecutor(1)
    global _superata
    _superata = lambda: ultima["ora"] != ultima["n"]

    def touch():
        if idle["id"]:
            GLib.source_remove(idle["id"])
        idle["id"] = GLib.timeout_add(IDLE_EXIT_MS, loop.quit)

    class Runner(dbus.service.Object):
        # le ricerche girano a parte, una alla volta: leggere i documenti non ferma timer e comandi, e se intanto
        # si preme un altro tasto quella vecchia si lascia perdere
        @dbus.service.method("org.kde.krunner1", in_signature="s", out_signature="a(sssida{sv})", async_callbacks=("rispondi", "errore"))
        def Match(self, query, rispondi, errore):
            touch()
            ultima["n"] += 1
            mia = ultima["n"]

            def lavora():
                ultima["ora"] = mia
                try:
                    res = [] if mia != ultima["n"] else self.risultati(query)
                except Exception as e:
                    GLib.idle_add(lambda e=e: errore(e) and False)
                    return
                GLib.idle_add(lambda: rispondi(res) and False)
            una.submit(lavora)

        def risultati(self, query):
            res = []
            for m in matches(query):
                altro = {"subtext": m["subtext"]}
                if m.get("urls"):                        # serve a «Mostra nella cartella» e a trascinare il file
                    altro["urls"] = dbus.Array(m["urls"], signature="s")
                altro["actions"] = dbus.Array(["cartella"] if m["id"].startswith("/") else [], signature="s")
                res.append((m["id"], m["text"], m["icon"], m.get("livello") or (100 if m["exact"] else 30), m["relevance"],
                            dbus.Dictionary(altro, signature="sv")))
            return res

        @dbus.service.method("org.kde.krunner1", in_signature="", out_signature="a(sss)")
        def Actions(self):
            return [("cartella", trad("Mostra nella cartella"), "document-open-folder")]

        @dbus.service.method("org.kde.krunner1", in_signature="ss", out_signature="")
        def Run(self, match_id, action_id):
            touch()
            if action_id == "cartella" and match_id.startswith("/"):
                subprocess.Popen(["dolphin", "--select", match_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            else:
                run(match_id)

        @dbus.service.method("org.kde.krunner1", in_signature="", out_signature="")
        def Teardown(self):
            touch()

    name = dbus.service.BusName(BUS, dbus.SessionBus())  # noqa: F841
    Runner(dbus.SessionBus(), PATH)
    emoji_index()   # carica le emoji subito, cosi' la prima ricerca e' gia' pronta
    touch()
    loop.run()


if __name__ == "__main__":
    serve()
