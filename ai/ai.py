#!/usr/bin/env python3
"""Mocha AI: l'assistente di Mocha OS (Claude via API).

Capisce le richieste in italiano e, quando serve, usa gli strumenti di Mocha OS
(modalita', non disturbare, luminosita', volume, promemoria, concentrazione, app, file...).
Niente parte senza una richiesta: gli appunti o lo schermo arrivano a Claude solo se li chiedi tu.

  ai.py "domanda"            risposta nel terminale (prova veloce)
  ai.py stato                configurato? (chiave, libreria)

Credenziali: ~/.config/mochaglass/ai.json {"key": "..."} (permessi 600, scritto dalle Impostazioni),
altrimenti ANTHROPIC_API_KEY o il profilo di `ant auth login`.
"""
import base64
import glob
import json
import os
import re
import shutil
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import nome_giorno, trad  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/mochaglass/ai.json")
TOOLS_DIR = os.path.join(HOME, ".local/share/mochaglass-tools")
MODES = os.path.join(HOME, ".local/share/mochaglass-modes/modes.py")
HUB = os.path.join(HOME, ".local/share/mochaglass-widgets/code/hub.py")
MODEL = "claude-opus-5-5"

SYSTEM = trad("""Sei Mocha AI, l'assistente integrato in Mocha OS (Fedora Linux con KDE Plasma, tema a vetro Mocha).
Rispondi sempre in italiano, in modo breve e caldo: due o tre frasi bastano quasi sempre, niente elenchi lunghi.
Quando la richiesta è un'azione sul computer (modalità, non disturbare, luminosità, volume, luce notturna,
promemoria, sessione di concentrazione, aprire un'app o una pagina delle impostazioni, cercare file, stato del PC)
usa gli strumenti, poi conferma in una frase cosa hai fatto. Se uno strumento fallisce dillo chiaramente.
Non inventare impostazioni che non esistono. Gli appunti leggili solo se la richiesta parla degli appunti,
del testo copiato o di "questo" senza altro contesto.
L'orologio di Mocha OS è l'isola in alto al centro dello schermo (cliccandola si apre il calendario).
Ogni messaggio dell'utente inizia con data e ora attuali tra parentesi quadre: usale, ma non ripeterle se non servono.
Scorciatoie utili da suggerire se pertinenti: Alt+Spazio Hover, Windows+Z Dove eravamo, Windows+I Impostazioni,
Windows+Esc Perché è lento, Windows+/ tutte le scorciatoie.""")


# ------------------------------------------------------------------ configurazione
def load_conf():
    try:
        with open(CONF) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def save_conf(data):
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    fd = os.open(CONF + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump(data, fh)
    os.replace(CONF + ".tmp", CONF)
    os.chmod(CONF, 0o600)


CLAUDE = shutil.which("claude") or os.path.join(HOME, ".local/bin/claude")


# Altre IA: tutte parlano il formato "chat completions" di OpenAI (con gli strumenti), quindi basta
# l'indirizzo giusto. Le locali (Ollama, LM Studio) non hanno chiave e restano sul PC.
PROVIDERS = {
    "openai": {"name": "ChatGPT (OpenAI)", "base": "https://api.openai.com/v1", "key": True,
               "where": "platform.openai.com › API keys", "prefer": ["gpt-5", "gpt-4.1", "gpt-4o"]},
    "gemini": {"name": "Gemini (Google)", "base": "https://generativelanguage.googleapis.com/v1beta/openai", "key": True,
               "where": "aistudio.google.com › Get API key", "prefer": ["gemini-3", "gemini-2.5-pro", "gemini-2.5-flash"]},
    "mistral": {"name": "Mistral (Le Chat)", "base": "https://api.mistral.ai/v1", "key": True,
                "where": "console.mistral.ai › API Keys", "prefer": ["mistral-large-latest", "mistral-medium-latest"]},
    "deepseek": {"name": "DeepSeek", "base": "https://api.deepseek.com/v1", "key": True,
                 "where": "platform.deepseek.com › API keys", "prefer": ["deepseek-chat"]},
    "xai": {"name": "Grok (xAI)", "base": "https://api.x.ai/v1", "key": True,
            "where": "console.x.ai › API Keys", "prefer": ["grok-4", "grok-3"]},
    "groq": {"name": "Groq", "base": "https://api.groq.com/openai/v1", "key": True,
             "where": "console.groq.com › API Keys", "prefer": ["llama-3.3-70b", "openai/gpt-oss"]},
    "openrouter": {"name": trad("OpenRouter (tutte le IA)"), "base": "https://openrouter.ai/api/v1", "key": True,
                   "where": "openrouter.ai › Keys", "prefer": ["openrouter/auto"]},
    "ollama": {"name": trad("Ollama (sul PC)"), "base": "http://localhost:11434/v1", "key": False,
               "where": "", "prefer": ["qwen3", "llama3.2", "gemma3", "mistral"]},
    "lmstudio": {"name": trad("LM Studio (sul PC)"), "base": "http://localhost:1234/v1", "key": False,
                 "where": "", "prefer": []},
    "custom": {"name": trad("Altro (indirizzo compatibile)"), "base": "", "key": True, "where": "", "prefer": []},
}
SKIP_MODELS = ("embed", "whisper", "tts", "dall-e", "image", "audio", "moderation", "realtime", "transcribe",
               "search", "davinci", "babbage", "rerank", "guard", "ocr", "veo", "imagen", "aqa")


def backend():
    """"code" = Claude Code col tuo abbonamento (predefinito se installato), "api" = chiave API di Claude,
    oppure il nome di un'altra IA (vedi PROVIDERS)."""
    want = load_conf().get("backend")
    if want in ("code", "api") or want in PROVIDERS:
        return want
    return "code" if os.path.exists(CLAUDE) else "api"


def provider_base(pid):
    conf = load_conf()
    return (conf.get("bases", {}).get(pid) or PROVIDERS[pid]["base"]).rstrip("/")


def provider_key(pid):
    return load_conf().get("keys", {}).get(pid, "")


def http_json(url, key="", data=None, timeout=20):
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "MochaAI/1.0",
                                          **({"Authorization": "Bearer " + key} if key else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def list_models(pid):
    """Modelli adatti alla chat offerti dall'IA scelta (i preferiti prima)."""
    try:
        data = http_json(provider_base(pid) + "/models", provider_key(pid), timeout=10)
    except Exception:
        return []
    ids = [str(m.get("id", "")) for m in data.get("data", data.get("models", [])) if isinstance(m, dict)]
    ids = [i.removeprefix("models/") for i in ids if i and not any(x in i.lower() for x in SKIP_MODELS)]
    pref = PROVIDERS[pid]["prefer"]

    def rank(i):
        for n, p in enumerate(pref):
            if i.startswith(p) or p in i:
                return (n, len(i), i)
        return (len(pref), len(i), i)
    return sorted(dict.fromkeys(ids), key=rank)


def provider_model(pid):
    m = load_conf().get("models", {}).get(pid)
    if m:
        return m
    found = list_models(pid)
    return found[0] if found else (PROVIDERS[pid]["prefer"] or [""])[0]


def status():
    """{'sdk': bool, 'key': bool, 'backend': str} senza mai rivelare la chiave."""
    b = backend()
    if b in PROVIDERS:
        p = PROVIDERS[b]
        return {"sdk": True, "key": (not p["key"]) or bool(provider_key(b)), "backend": b, "provider": p["name"],
                "model": load_conf().get("models", {}).get(b, ""), "local": not p["key"], "where": p["where"],
                "base": load_conf().get("bases", {}).get(b, p["base"])}
    if b == "code":
        ok = os.path.exists(CLAUDE)
        return {"sdk": ok, "key": ok, "backend": "code"}
    try:
        import anthropic  # noqa: F401
        sdk = True
    except ImportError:
        sdk = False
    key = bool(load_conf().get("key") or os.environ.get("ANTHROPIC_API_KEY")
               or os.path.isdir(os.path.join(HOME, ".config/anthropic")))
    return {"sdk": sdk, "key": key, "backend": "api", "fuori": key and not load_conf().get("key")}      # fuori: la chiave l'ha messa qualcun altro


def nome(s=None):
    """Il nome dell'IA scelta, da mostrare: «Claude», «Gemini»…"""
    s = s or status()
    return re.sub(r"\s*\(.*\)$", "", s.get("provider") or "Claude").replace(trad("Altro"), trad("Un altro servizio"))


def collegata(s=None):
    """C'è un'IA pronta? Senza, Mocha AI esegue comunque le azioni di azioni.py."""
    s = s or status()
    return bool(s["sdk"] and s["key"])


class SenzaIA(Exception):
    """La frase non è un'azione pronta e non c'è un'IA collegata."""


def client():
    import anthropic
    key = load_conf().get("key")
    return anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()


# ------------------------------------------------------------------ strumenti
def run(*cmd, timeout=10):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)


def _modes():
    sys.path.insert(0, os.path.dirname(MODES))
    import modes
    return modes


def t_modalita(mode):
    if mode == "spenta":
        run(sys.executable, MODES, "off")
        return trad("Modalità spenta.")
    run(sys.executable, MODES, mode)
    return trad("Modalità %s accesa.") % mode


def t_non_disturbare(acceso, minuti=0):
    import comandi
    minuti = min(max(int(minuti or 0), 0), 1440)
    args = ["kwriteconfig6", "--notify", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until"]
    run(*(args + ([comandi.fine_silenzio(minuti)] if acceso else ["--delete"])))
    return trad("Non disturbare ") + ((trad("acceso fino %s, poi si spegne da solo.") % comandi.fino_a(minuti) if minuti else trad("acceso.")) if acceso else trad("spento."))


def t_luminosita(percento):
    _modes().bright_set(max(1, min(100, int(percento))))
    return trad("Luminosità al %d%%.") % percento


def t_volume(percento):
    run("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%d%%" % max(0, min(150, int(percento))))
    run("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0")
    return trad("Volume al %d%%.") % percento


def t_luce_notturna(acceso):
    _modes().apply({"night": "true" if acceso else "false"})
    return trad("Luce notturna ") + (trad("accesa.") if acceso else trad("spenta."))


def t_promemoria(testo):
    code, out, err = run(sys.executable, os.path.join(TOOLS_DIR, "mt.py"), "ricordami", testo)
    return trad("Promemoria salvato.") if code == 0 else trad("Non ho capito quando: serve un'ora o un giorno (es. «domani alle 9»).")


def t_concentrazione(minuti):
    code, out, err = run(sys.executable, HUB, "concentrazione", "via", str(max(1, min(240, int(minuti)))))
    return trad("Sessione di concentrazione di %d minuti avviata (notifiche in silenzio).") % minuti if code == 0 else trad("Non sono riuscito ad avviarla: ") + err[-200:]


def desktop_apps():
    out = {}
    for d in [os.path.join(HOME, ".local/share/applications"), "/usr/share/applications",
              os.path.join(HOME, ".local/share/flatpak/exports/share/applications"), "/var/lib/flatpak/exports/share/applications"]:
        for f in glob.glob(os.path.join(d, "*.desktop")):
            name, hidden = "", False
            try:
                for line in open(f, errors="ignore"):
                    if line.startswith("[") and line.strip() != "[Desktop Entry]" and name:
                        break
                    if line.startswith("Name=") and not name:
                        name = line[5:].strip()
                    if line.strip() in ("NoDisplay=true", "Hidden=true"):
                        hidden = True
            except OSError:
                continue
            if name and not hidden:
                out.setdefault(os.path.basename(f), name)
    return out


def norm(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def t_apri_app(nome):
    q = norm(nome)
    apps = desktop_apps()
    best = None
    for fid, name in apps.items():
        n = norm(name)
        score = 3 if n == q else 2 if n.startswith(q) else 1 if q in n or q in norm(fid) else 0
        if score and (not best or score > best[0]):
            best = (score, fid, name)
    if not best:
        return trad("Non trovo un'app che si chiama «%s».") % nome
    subprocess.Popen(["setsid", "-f", "gtk-launch", best[1][:-8]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return trad("Apro %s.") % best[2]


PAGINE = ["rete", "suono", "schermi", "aspetto", "notifiche", "energia", "input", "app", "account", "sistema", "accessibilita"]


def t_impostazioni(pagina):
    subprocess.Popen(["setsid", "-f", sys.executable, os.path.join(TOOLS_DIR, "mt.py"), "impostazioni", pagina],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return trad("Apro le impostazioni: %s.") % pagina


def t_cerca_file(testo):
    code, out, err = run("baloosearch6", "-l", "15", testo, timeout=8)
    found = [p for p in out.splitlines() if p.startswith("/")][:15]
    if not found:
        code, out, err = run("find", HOME, "-maxdepth", "5", "-iname", "*%s*" % testo, "-not", "-path", "*/.*", timeout=8)
        found = out.splitlines()[:15]
    return "\n".join(found) if found else trad("Nessun file trovato per «%s».") % testo


def t_stato_sistema():
    load = open("/proc/loadavg").read().split()[:3]
    mem = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":", 1)
        mem[k] = int(v.split()[0])
    used = (mem["MemTotal"] - mem["MemAvailable"]) / 1048576
    code, top, err = run("ps", "-eo", "comm,%cpu,rss", "--sort=-%cpu", "--no-headers")
    procs = []
    for line in top.splitlines()[:6]:
        p = line.split()
        if len(p) >= 3:
            procs.append("%s %s%% CPU, %d MB" % (p[0], p[1], int(p[2]) // 1024))
    # temperature di processore e grafica, per AMD, Intel e NVIDIA (modulo comune degli strumenti)
    t = ""
    try:
        sys.path.insert(0, os.path.join(HOME, ".local/share/mochaglass-tools"))
        import hw
        t = "; ".join("%s %.0f°C" % (k, v) for k, v in hw.temperature().items())
    except Exception:
        pass
    return trad("Carico (1/5/15 min): %s. Memoria usata: %s GB su %s GB. Processi più attivi: %s. Temperature: %s") % (
        " ".join(load), ("%.1f" % used).replace(".", ","), ("%.1f" % (mem["MemTotal"] / 1048576)).replace(".", ","), "; ".join(procs), t or trad("non disponibili"))


def t_azione_pronta(frase):
    """Le azioni che il PC sa già fare da solo; quelle che non si annullano le chiede la finestra, non l'IA."""
    import comandi
    acts = comandi.parse(frase)
    if not acts:
        return trad("Frase non riconosciuta: usa le parole di uno degli esempi.")
    chieste = []
    esiti = comandi.esegui(acts, chiedi=chieste.append)
    return "\n".join([t for _, _, t in esiti] + [trad("Non eseguita: serve la scelta dell'utente (%s). Digli di scrivere «%s» in Mocha AI.") % (c["domanda"], frase) for c in chieste])


def _esempi():
    import azioni
    return "; ".join("«%s%s»" % (v[1].strip(), " …" if v[1].endswith(" ") else "") for g in azioni.GRUPPI for v in g["voci"])


def t_leggi_appunti():
    code, out, err = run("wl-paste", "--no-newline", "--type", "text")
    return out[:20000] if out else trad("Gli appunti sono vuoti (o contengono un'immagine).")


def S(props, required=None):
    return {"type": "object", "properties": props, "required": required if required is not None else list(props),
            "additionalProperties": False}


TOOLS = [
    ("imposta_modalita", trad("Accende una modalità di Mocha OS (cambia insieme notifiche, prestazioni e luci) oppure le spegne."),
     S({"mode": {"type": "string", "enum": ["concentrazione", "gioco", "presentazione", "relax", "spenta"]}}), t_modalita),
    ("non_disturbare", trad("Accende o spegne Non disturbare (notifiche in silenzio). Con minuti si spegne da solo allo scadere; 0 = finché non lo si spegne."),
     S({"acceso": {"type": "boolean"}, "minuti": {"type": "integer"}}), t_non_disturbare),
    ("luminosita", trad("Imposta la luminosità di tutti gli schermi, in percento."), S({"percento": {"type": "integer"}}), t_luminosita),
    ("volume", trad("Imposta il volume dell'uscita audio, in percento (0-100)."), S({"percento": {"type": "integer"}}), t_volume),
    ("luce_notturna", trad("Accende o spegne la luce notturna (colori caldi)."), S({"acceso": {"type": "boolean"}}), t_luce_notturna),
    ("promemoria", trad("Crea un promemoria. Il testo deve contenere quando e cosa, in italiano, es. «domani alle 9 chiama Marco» o «tra 20 minuti togli la pasta»."),
     S({"testo": {"type": "string"}}), t_promemoria),
    ("concentrazione", trad("Avvia una sessione di concentrazione cronometrata (silenzia le notifiche fino alla fine)."),
     S({"minuti": {"type": "integer"}}), t_concentrazione),
    ("apri_app", trad("Apre un'applicazione installata dato il suo nome (es. Firefox, Steam, Dolphin)."), S({"nome": {"type": "string"}}), t_apri_app),
    ("apri_impostazioni", trad("Apre le Impostazioni di Mocha OS su una pagina."), S({"pagina": {"type": "string", "enum": PAGINE}}), t_impostazioni),
    ("cerca_file", trad("Cerca file e cartelle nella home per nome o contenuto; restituisce i percorsi."), S({"testo": {"type": "string"}}), t_cerca_file),
    ("stato_sistema", trad("Carico del processore, memoria, processi più attivi e temperature del PC."), S({}), lambda: t_stato_sistema()),
    ("azione_pronta", trad("Esegue un'altra azione che Mocha OS sa fare, scritta come uno di questi esempi (i puntini si completano): ") + _esempi()
     + trad(". Per i file: «copia il file NOME in Scaricati», «sposta il file NOME in Documenti»."), S({"frase": {"type": "string"}}), t_azione_pronta),
    ("leggi_appunti", trad("Legge il testo negli appunti. Usalo solo se l'utente parla del testo copiato."), S({}), lambda: t_leggi_appunti()),
]
TYPES = {"string": str, "integer": int, "boolean": bool}


def tool_defs():
    return [{"name": n, "description": d, "input_schema": s, "strict": True, "eager_input_streaming": True}
            for n, d, s, f in TOOLS]


def call_tool(name, args):
    """Esegue lo strumento dopo aver controllato l'input contro lo schema (lo streaming non lo valida)."""
    for n, d, schema, fn in TOOLS:
        if n != name:
            continue
        if not isinstance(args, dict) or set(args) != set(schema["required"]):
            return False, json.dumps({"INVALID_JSON": args}, ensure_ascii=False, default=str)
        for k, v in args.items():
            p = schema["properties"][k]
            if not isinstance(v, TYPES[p["type"]]) or (p["type"] == "integer" and isinstance(v, bool)) \
                    or ("enum" in p and v not in p["enum"]):
                return False, json.dumps({"INVALID_JSON": args}, ensure_ascii=False, default=str)
        try:
            return True, fn(**args)
        except Exception as e:   # uno strumento rotto non deve chiudere la conversazione
            return False, trad("Errore: %s") % e
    return False, trad("Strumento sconosciuto: %s") % name


TOOL_LABEL = {"imposta_modalita": trad("Modalità"), "non_disturbare": trad("Non disturbare"), "luminosita": trad("Luminosità"),
              "volume": trad("Volume"), "luce_notturna": trad("Luce notturna"), "promemoria": trad("Promemoria"),
              "concentrazione": trad("Concentrazione"), "apri_app": trad("Apre un'app"), "apri_impostazioni": trad("Impostazioni"),
              "cerca_file": trad("Cerca file"), "azione_pronta": trad("Azione"), "stato_sistema": trad("Stato del PC"), "leggi_appunti": trad("Ha letto gli appunti")}


def tool_label(name, args=None):
    """Etichetta del chip dell'azione, col valore come nella presentazione: «Luminosità · 40%»."""
    base = TOOL_LABEL.get(name, name)
    a = args if isinstance(args, dict) else {}
    val = ""
    if "percento" in a:
        val = "%s%%" % a["percento"]
    elif "acceso" in a:
        val = "acceso" if a["acceso"] else "spento"
    elif "mode" in a:
        val = trad("spenta") if a["mode"] == "spenta" else trad(str(a["mode"]).capitalize())
    elif "minuti" in a:
        val = "%s min" % a["minuti"]
    elif name == "azione_pronta" and a.get("frase"):
        return str(a["frase"])[:60]
    elif name == "apri_app" and a.get("nome"):
        return trad("Apre ") + str(a["nome"])
    elif name == "apri_impostazioni" and a.get("pagina"):
        val = str(a["pagina"]).capitalize()
    return base + ("  ·  " + val if val else "")


# ------------------------------------------------------------------ conversazione
def image_block(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    mt = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "gif": "image/gif"}.get(ext, "image/png")
    with open(path, "rb") as fh:
        return {"type": "image", "source": {"type": "base64", "media_type": mt, "data": base64.standard_b64encode(fh.read()).decode()}}


class Chat:
    """Una conversazione. on_text(delta) riceve il testo mentre arriva, on_tool(nome, ok, esito) le azioni."""

    def __init__(self):
        self.messages = []
        self._plain_kwargs = True

    def send(self, text, image=None, on_text=None, on_tool=None, effort="medium"):
        import anthropic
        content = ([image_block(image)] if image else []) + [{"type": "text", "text": text}]
        self.messages.append({"role": "user", "content": content})
        c = client()
        answer = ""
        for _ in range(8):                                 # al massimo 8 giri di strumenti
            params = dict(model=MODEL, max_tokens=16000, system=SYSTEM, tools=tool_defs(), messages=self.messages,
                          betas=["server-side-fallback-2026-07-01"])
            extra = {"output_config": {"effort": effort}, "fallbacks": "default"}
            if not self._plain_kwargs:
                params["extra_body"] = extra       # SDK che non conoscono ancora questi parametri
            else:
                params.update(extra)
            try:
                try:
                    stream_cm = c.beta.messages.stream(**params)
                except TypeError:
                    self._plain_kwargs = False
                    for k in extra:
                        params.pop(k, None)
                    params["extra_body"] = extra
                    stream_cm = c.beta.messages.stream(**params)
                with stream_cm as stream:
                    for event in stream:
                        if event.type == "content_block_delta" and event.delta.type == "text_delta":
                            answer += event.delta.text
                            if on_text:
                                on_text(event.delta.text)
                    msg = stream.get_final_message()
            except ValueError:
                # input di uno strumento illeggibile: si riprova una volta senza rompere la cronologia
                continue
            self.messages.append({"role": "assistant", "content": msg.content})
            if msg.stop_reason == "refusal":
                return answer or trad("Su questo non posso aiutarti.")
            uses = [b for b in msg.content if b.type == "tool_use"]
            if msg.stop_reason == "max_tokens" or not uses:
                return answer
            results = []
            for b in uses:
                ok, out = call_tool(b.name, b.input)
                if on_tool:
                    on_tool(tool_label(b.name, b.input), ok, out if b.name not in ("leggi_appunti", "cerca_file") else "")
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": str(out), **({} if ok else {"is_error": True})})
            self.messages.append({"role": "user", "content": results})
            if answer and not answer.endswith("\n"):
                answer += "\n"
                if on_text:
                    on_text("\n")
        return answer


TOOL_CMD = "python3 %s tool" % os.path.abspath(__file__)
WORKDIR = os.path.join(HOME, ".cache/mochaglass-ai")


def code_system():
    """Il prompt di sistema per Claude Code: gli strumenti di Mocha sono comandi da lanciare con Bash."""
    lines = []
    for n, d, schema, fn in TOOLS:
        args = ", ".join("%s: %s%s" % (k, v["type"], (" (" + "|".join(map(str, v["enum"])) + ")") if "enum" in v else "")
                         for k, v in schema["properties"].items())
        lines.append("- %s {%s}: %s" % (n, args, d))
    return SYSTEM + trad("""

Strumenti del computer: usali con lo strumento Bash, esattamente così (un comando alla volta, JSON tra apici singoli):
  %s NOME '{"argomento": valore}'
Esempio: %s luminosita '{"percento": 40}'
Non usare Bash per nient'altro: ogni altro comando viene rifiutato.
Elenco:
%s""") % (TOOL_CMD, TOOL_CMD, "\n".join(lines))


class CodeChat:
    """Stessa interfaccia di Chat, ma passa da Claude Code (abbonamento dell'utente, niente chiave API)."""

    def __init__(self):
        self.session = None
        self._pending = {}

    def send(self, text, image=None, on_text=None, on_tool=None, effort="medium"):
        os.makedirs(WORKDIR, exist_ok=True)
        import datetime
        now = datetime.datetime.now()
        text = "[Adesso: %s %s, ore %s]\n%s" % (nome_giorno(now.weekday()), now.strftime("%d/%m/%Y"), now.strftime("%H:%M"), text)
        if image:
            text = trad("Guarda l'immagine nel file %s (leggila con lo strumento Read).\n\n%s") % (image, text)
        cmd = [CLAUDE, "-p", text, "--output-format", "stream-json", "--verbose", "--include-partial-messages",
               "--setting-sources", "", "--strict-mcp-config", "--effort", effort,
               "--tools", "Bash,Read" if image else "Bash",
               "--allowedTools", "Bash(%s:*)" % TOOL_CMD] + (["Read(/%s)" % image] if image else [])
        cmd += ["--resume", self.session] if self.session else ["--system-prompt", code_system()]
        proc = subprocess.Popen(cmd, cwd=WORKDIR, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                stdin=subprocess.DEVNULL)
        answer, error = "", ""
        for line in proc.stdout:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            if t == "system" and d.get("subtype") == "init":
                self.session = d.get("session_id") or self.session
            elif t == "stream_event":
                ev = d.get("event", {})
                if ev.get("type") == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta":
                    answer += ev["delta"]["text"]
                    if on_text:
                        on_text(ev["delta"]["text"])
                elif ev.get("type") == "message_start" and answer and not answer.endswith("\n"):
                    answer += "\n"
                    if on_text:
                        on_text("\n")
            elif t == "user":
                # esito degli strumenti: il nome viene dalla riga di comando che Claude ha lanciato
                for b in d.get("message", {}).get("content", []):
                    if isinstance(b, dict) and b.get("type") == "tool_result" and on_tool:
                        name = self._pending.pop(b.get("tool_use_id"), None)
                        if name:
                            on_tool(tool_label(*name), not b.get("is_error"), "")
            elif t == "assistant":
                for b in d.get("message", {}).get("content", []):
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        cmdline = str(b.get("input", {}).get("command", ""))
                        m = re.search(r" tool (\w+)(?:\s+'(.*)')?", cmdline)
                        if m:
                            try:
                                targs = json.loads(m.group(2)) if m.group(2) else {}
                            except ValueError:
                                targs = {}
                            self._pending[b.get("id")] = (m.group(1), targs)
            elif t == "result":
                self.session = d.get("session_id") or self.session
                if d.get("is_error"):
                    error = d.get("result") or d.get("subtype") or "errore"
        err = proc.stderr.read()
        proc.wait()
        if error or (proc.returncode and not answer):
            raise RuntimeError("claude-code: " + (error or err.strip()[-300:] or trad("uscito con %d") % proc.returncode))
        return answer


def openai_tools():
    return [{"type": "function", "function": {"name": n, "description": d, "parameters": sch}} for n, d, sch, f in TOOLS]


class CompatChat:
    """Stessa interfaccia di Chat, per le IA che usano il formato di OpenAI (ChatGPT, Gemini, Mistral, Ollama...)."""

    def __init__(self, pid):
        self.pid = pid
        import datetime
        now = datetime.datetime.now()
        self.messages = [{"role": "system", "content": SYSTEM + trad("\nOggi è %s %s.") % (nome_giorno(now.weekday()), now.strftime("%d/%m/%Y"))}]

    def _stream(self, model, on_text):
        import urllib.request
        tools = openai_tools()
        if self.pid == "gemini":     # Gemini non accetta additionalProperties negli schemi
            tools = json.loads(json.dumps(tools).replace(', "additionalProperties": false', ""))
        body = {"model": model, "messages": self.messages, "tools": tools, "stream": True}
        key = provider_key(self.pid)
        req = urllib.request.Request(provider_base(self.pid) + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "MochaAI/1.0",
                                              **({"Authorization": "Bearer " + key} if key else {})})
        text, calls, finish = "", {}, None
        with urllib.request.urlopen(req, timeout=180) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    ch = json.loads(data)["choices"][0]
                except (ValueError, KeyError, IndexError):
                    continue
                d = ch.get("delta") or {}
                if d.get("content"):
                    text += d["content"]
                    if on_text:
                        on_text(d["content"])
                for tc in d.get("tool_calls") or []:
                    c = calls.setdefault(tc.get("index", len(calls)), {"id": "", "name": "", "args": ""})
                    c["id"] = tc.get("id") or c["id"]
                    fn = tc.get("function") or {}
                    c["name"] += fn.get("name") or ""
                    c["args"] += fn.get("arguments") or ""
                finish = ch.get("finish_reason") or finish
        return text, [calls[k] for k in sorted(calls)], finish

    def send(self, text, image=None, on_text=None, on_tool=None, effort="medium"):
        content = text
        if image:
            ext = os.path.splitext(image)[1].lower().lstrip(".") or "png"
            with open(image, "rb") as fh:
                url = "data:image/%s;base64,%s" % ("jpeg" if ext == "jpg" else ext, base64.standard_b64encode(fh.read()).decode())
            content = [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": url}}]
        self.messages.append({"role": "user", "content": content})
        model = provider_model(self.pid)
        answer = ""
        for _ in range(8):
            part, calls, finish = self._stream(model, on_text)
            answer += part
            msg = {"role": "assistant", "content": part or None}
            if calls:
                for i, c in enumerate(calls):
                    c["id"] = c["id"] or "call_%d" % i
                msg["tool_calls"] = [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["args"] or "{}"}} for c in calls]
            self.messages.append(msg)
            if not calls:
                return answer
            for c in calls:
                try:
                    args = json.loads(c["args"] or "{}")
                except ValueError:
                    args = None
                ok, out = call_tool(c["name"], args)
                if on_tool:
                    on_tool(tool_label(c["name"], args), ok, "")
                self.messages.append({"role": "tool", "tool_call_id": c["id"], "content": str(out)})
            if answer and not answer.endswith("\n"):
                answer += "\n"
                if on_text:
                    on_text("\n")
        return answer


class LocalFirst:
    """Prima i comandi di sistema capiti in locale (comandi.py): niente IA, niente attesa.
    Tutto il resto (o una frase capita solo in parte) va alla chat vera, creata solo quando serve."""

    def __init__(self, make):
        self._make, self._chat = make, None

    def _real(self):
        if self._chat is None:
            self._chat = self._make()
        return self._chat

    def __getattr__(self, name):
        return getattr(self._real(), name)

    def esegui(self, acts, on_text=None, on_tool=None, on_ask=None, allegati=(), on_detto=None):
        """on_detto riceve quello che non è Markdown (testi copiati, elenchi); senza, arriva tutto a on_text."""
        import comandi
        esiti = comandi.esegui(acts, chiedi=on_ask, allegati=allegati)
        for a, ok, r in esiti:
            if on_tool and not a.get("info"):
                on_tool(comandi.nome(a), ok, r)
        reply = comandi.racconta(esiti)
        if on_detto and reply:
            fatto, _, resto = reply.partition("\n\n") if reply.startswith(trad("Fatto: ")) else ("", "", reply)
            if fatto and on_text:
                on_text(fatto)
            if resto:
                on_detto(resto)
        elif on_text and reply:
            on_text(reply)
        return reply

    def send(self, text, image=None, on_text=None, on_tool=None, effort="medium", on_ask=None, allegati=(), on_detto=None):
        if image is None:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import comandi
            # il testo puo' arrivare con «[data e ora]» davanti
            plain = re.sub(r"^\s*\[[^\]]*\]\s*", "", text or "")
            acts = comandi.parse(plain)
            if not acts and not collegata():       # senza IA si va per approssimazione, ma solo se c'è una risposta sola
                import azioni
                v = azioni.vicina(plain)
                acts = comandi.parse(v) if v else None
            if acts:
                return self.esegui(acts, on_text, on_tool, on_ask, allegati, on_detto)
        if not collegata():
            raise SenzaIA(plain if image is None else "")
        controlla_internet()                  # dopo i comandi che il PC esegue da solo
        return self._real().send(text, image=image, on_text=on_text, on_tool=on_tool, effort=effort)


def comandi_pronti(testo):
    """La frase è un'azione che il PC fa da solo?"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import comandi
    return bool(comandi.parse(testo))


def make_chat():
    """La chat della finestra e di Hover: prima le azioni pronte, poi l'IA (se è collegata)."""
    def real():
        b = backend()
        if b in PROVIDERS:
            return CompatChat(b)
        return CodeChat() if b == "code" else Chat()
    return LocalFirst(real)


class SenzaInternet(OSError):
    pass


def in_casa(indirizzo):
    """Il server sta su questo PC o nella rete di casa?"""
    import ipaddress
    from urllib.parse import urlsplit
    h = urlsplit(indirizzo).hostname or ""
    try:
        return ipaddress.ip_address(h).is_private
    except ValueError:
        return h == "localhost" or h.endswith((".local", ".lan", ".home")) or bool(h) and "." not in h


def controlla_internet():
    """Senza Internet Claude riprova per minuti in silenzio: meglio dirlo subito. Le IA che girano sul PC non ne hanno bisogno."""
    b = backend()
    if b in PROVIDERS and (not PROVIDERS[b]["key"] or in_casa(provider_base(b))):
        return
    if run("nmcli", "-t", "-f", "CONNECTIVITY", "general", timeout=3)[1].strip() == "none":
        raise SenzaInternet()


def friendly_error(e):
    """Messaggio in italiano per gli errori dell'API (mai la chiave)."""
    if isinstance(e, SenzaIA):
        import azioni
        return trad("Questa da solo non la so fare. ") + (trad("Prova con: %s.") % ", ".join("«%s»" % v[0] for v in azioni.simili(e.args[0] if e.args else "", 3)) if e.args and azioni.simili(e.args[0]) else
                                                  trad("Scrivi «cosa sai fare» per l'elenco, oppure collega un'IA in Impostazioni › Mocha AI."))
    if isinstance(e, SenzaInternet):
        return trad("Sei senza Internet: collegati e riprova.")
    msg = str(e)
    b = backend()
    if b in PROVIDERS:
        import urllib.error
        name = PROVIDERS[b]["name"]
        if isinstance(e, urllib.error.HTTPError):
            if e.code in (401, 403):
                return trad("La chiave di %s non è valida o non ha accesso: controllala in Impostazioni › Mocha AI.") % name
            if e.code == 404:
                return trad("%s non conosce il modello scelto: cambialo in Impostazioni › Mocha AI.") % name
            if e.code == 429:
                return trad("%s: troppe richieste o credito esaurito. Riprova più tardi.") % name
            return trad("%s ha risposto con un errore (%s). Riprova tra poco.") % (name, e.code)
        if isinstance(e, urllib.error.URLError):
            if not PROVIDERS[b]["key"]:
                return trad("%s non è avviato su questo PC: aprilo e riprova.") % name
            return trad("Niente connessione con %s: controlla Internet.") % name
        return trad("Qualcosa è andato storto con %s: %s") % (name, msg[:200])
    if msg.startswith("claude-code:"):
        low = msg.lower()
        if "login" in low or "auth" in low or "credential" in low:
            return trad("Claude Code non è collegato al tuo account: apri Claude e rifai l'accesso (/login), poi riprova.")
        if "limit" in low or "usage" in low:
            return trad("Hai raggiunto i limiti d'uso del tuo abbonamento per ora: riprova più tardi.")
        return trad("Claude Code ha risposto con un errore: ") + msg[12:].strip()[:200]
    try:
        import anthropic
    except ImportError:
        return trad("Manca la libreria di Claude (python3-anthropic): installala dalle Impostazioni › Mocha AI.")
    if isinstance(e, anthropic.AuthenticationError):
        return trad("La chiave di Claude non è valida: controllala in Impostazioni › Mocha AI.")
    if isinstance(e, anthropic.PermissionDeniedError):
        return trad("La chiave non ha accesso a questo modello.")
    if isinstance(e, anthropic.RateLimitError):
        return trad("Troppe richieste in poco tempo: riprova tra un minuto.")
    if isinstance(e, anthropic.APIConnectionError):
        return trad("Niente connessione con Claude: controlla Internet.")
    if isinstance(e, anthropic.APIStatusError):
        return trad("Claude ha risposto con un errore (%s). Riprova tra poco.") % e.status_code
    if isinstance(e, anthropic.AnthropicError) and "api_key" in str(e).lower():
        return trad("Manca la chiave di Claude: aggiungila in Impostazioni › Mocha AI.")
    return trad("Qualcosa è andato storto: %s") % e


def main(argv):
    if not argv or argv[0] == "stato":
        print(json.dumps(status()))
        return 0
    if argv[0] == "modelli":
        print("\n".join(list_models(argv[1] if len(argv) > 1 else backend())))
        return 0
    if argv[0] == "tool":
        # chiamato da Claude Code: ai.py tool NOME '{"arg": ...}'
        try:
            args = json.loads(argv[2]) if len(argv) > 2 else {}
        except ValueError:
            print("Argomenti non validi: serve JSON")
            return 2
        ok, out = call_tool(argv[1] if len(argv) > 1 else "", args)
        print(out)
        return 0 if ok else 1
    chat = make_chat()
    if re.fullmatch(r"(?i)\s*(?:cosa|che cosa) (?:sai|puoi) fare\s*\??|(?:aiuto|elenco)\s*\??", " ".join(argv)):
        import azioni
        for g in azioni.elenco():
            print("%s: %s" % (g["nome"], ", ".join(v[0] for v in g["voci"])))
        return 0
    try:
        chat.send(" ".join(argv), on_text=lambda t: print(t, end="", flush=True),
                  on_tool=lambda n, ok, o: print("\n[%s%s]" % (n, "" if ok else trad(": errore")), flush=True))
        print()
    except Exception as e:
        print(friendly_error(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
