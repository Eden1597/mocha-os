"""Widget del desktop (mochaglass-widgets): quali mostrare, aspetto, citta' e unita' del meteo.

Tutti i widget di Mocha si accendono o si spengono uno per uno. Si tocca solo quello che hai cambiato
dall'ultima volta (~/.config/mochaglass/widget-scelte.json): un widget acceso finisce in un posto libero
del monitor principale, uno spento sparisce; gli altri restano dove li hai messi.
L'aspetto (stile, trasparenza, angoli, ombra) va in ~/.config/mochaglass/widget-stile.json:
"*" per tutti, poi le regole del singolo widget (clic destro sul widget › Personalizza)."""
import json
import os

from .common import Skip, js_str, plasma, run as run_cmd
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

# (chiave, plugin, nome, larghezza, altezza)
WIDGETS = [("weather", "org.cristiano.mgweather", trad("Meteo"), 384, 256),
           ("music", "org.cristiano.mgmusic", trad("Musica"), 384, 384),
           ("system", "org.cristiano.mgsystem", trad("Sistema"), 384, 192),
           ("calendar", "org.cristiano.mgcalendar", trad("Calendario"), 512, 576),
           ("clock", "org.cristiano.mgclock", trad("Orologio grande"), 640, 320),
           ("screentime", "org.cristiano.mgscreentime", trad("Tempo d'uso"), 384, 192),
           ("battery", "org.cristiano.mgbattery", trad("Batterie"), 384, 192),
           ("photos", "org.cristiano.mgphotos", trad("Foto"), 384, 384),
           ("focus", "org.cristiano.mgfocus", trad("Concentrazione"), 384, 192),
           ("games", "org.cristiano.mggames", trad("Giochi recenti"), 384, 192),
           ("notes", "org.cristiano.mgnotes", trad("Note veloci"), 384, 384),
           ("reminders", "org.cristiano.mgreminders", trad("Promemoria"), 384, 384),
           ("net", "org.cristiano.mgnet", trad("Rete"), 384, 192),
           ("countdown", "org.cristiano.mgcountdown", trad("Conto alla rovescia"), 384, 192)]
# accesi quando lo Studio li ha conosciuti (quelli gia' sul desktop il 16/12/2026)
DEFAULT_ON = {"weather", "music", "system", "calendar", "clock", "screentime", "battery", "photos"}

WEATHER = os.path.expanduser("~/.local/share/mochaglass-widgets/code/weather.py")
GRID = os.path.expanduser("~/.local/share/mochaglass-widgets/desktopgrid/grid.py")
GRID_STAMP = os.path.expanduser("~/.local/share/plasma/plasmoids/org.kde.desktopcontainment/.mochaglass-grid.json")
CHOICES = os.path.expanduser("~/.config/mochaglass/widget-scelte.json")
STYLE = os.path.expanduser("~/.config/mochaglass/widget-stile.json")
MUSIC = os.path.expanduser("~/.config/mochaglass/widget-musica.json")


def wanted(values):
    return [t for key, t, *_ in WIDGETS if values.get("wid.show." + key, key in DEFAULT_ON)]


def script_present():
    return ('var o=[];desktops().forEach(function(d){d.widgets().forEach(function(w){'
            'if(w.type.indexOf("org.cristiano.mg")==0)o.push(w.type)})});print(o.join(","))')


def script_remove(plugin):
    return ('var n=0;desktops().forEach(function(d){d.widgets().forEach(function(w){'
            'if(w.type==%s){w.remove();n++}})});print(n)' % js_str(plugin))


def script_add(plugin, w, h):
    """Nel monitor principale, nel primo posto libero (passo di 64 px come la griglia magnetica),
    da destra verso sinistra e dall'alto in basso."""
    return ('var t=%s,W=%d,H=%d,box=null;desktops().forEach(function(d){if(d.screen==0)box=d});'
            'if(!box)box=desktops()[0];var r=screenGeometry(box.screen),occ=box.widgets().map(function(x){return x.geometry});'
            'function free(x,y){for(var i=0;i<occ.length;i++){var g=occ[i];'
            'if(x<g.x+g.width&&x+W>g.x&&y<g.y+g.height&&y+H>g.y)return false}return true}'
            'var done=false;for(var y=64;y+H<=r.height-64&&!done;y+=64)for(var x=r.width-W-64;x>=64&&!done;x-=64)'
            'if(free(x,y)){box.addWidget(t,x,y,W,H);done=true}'
            'if(!done)box.addWidget(t,r.width-W-64,64,W,H);print("ok")' % (js_str(plugin), w, h))


def style_conf(values):
    """widget-stile.json dai valori dello Studio: "*" per tutti, poi lo stile del singolo widget."""
    every = {"stile": values.get("wid.stile", "vetro"), "trasparenza": values.get("wid.trasparenza", 13) / 100.0,
             "raggio": values.get("wid.angoli", 26), "ombra": bool(values.get("wid.ombra", True))}
    out = {"*": every}
    # opzioni dei singoli widget (le legge la Card come card.opt): "wid.<chiave>.<nome>" -> opt[chiave][nome]
    opt = {}
    for key, *_ in WIDGETS:
        pre = "wid.%s." % key
        for pid, v in values.items():
            if pid.startswith(pre) and pid != pre + "stile":
                opt.setdefault(key, {})[pid[len(pre):]] = v
    if opt:
        out["opt"] = opt
    for key, plugin, *_ in WIDGETS:
        v = values.get("wid.%s.stile" % key, "tutti")
        if v and v != "tutti":
            out[plugin] = {"stile": v}
    return out


def _load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(data, f, indent=1)
    os.replace(path + ".tmp", path)


def apply(values, run=plasma, cmd=run_cmd, choices_path=CHOICES, style_path=STYLE, music_path=None):
    msgs = []
    r = cmd("python3", WEATHER, "city", values.get("wid.city", "") or "", timeout=30)
    out = (r.stdout.strip() if r else "") or trad("errore: meteo non raggiungibile")
    if out.lower().startswith(("errore", trad("errore: ").split(":")[0].strip())):
        msgs.append(trad("città: ") + out.split(":", 1)[1].strip())
    cmd("python3", WEATHER, "units", values.get("wid.units", "celsius"), timeout=15)
    cmd("python3", WEATHER, "mode", values.get("wid.locMode", "city"), timeout=15)
    # griglia: si tocca (e si riavvia Plasma) solo se cambia davvero
    want_grid = bool(values.get("wid.grid", True))
    if want_grid != os.path.exists(GRID_STAMP):
        cmd("python3", GRID, "apply" if want_grid else "remove", timeout=60)
    # app musicale del widget Musica (la legge code/musica_app.py)
    mus = {"app": values.get("wid.music.app", "") or ""}
    music_path = music_path or (os.path.join(os.path.dirname(style_path), "widget-musica.json") if style_path != STYLE else MUSIC)
    if mus != _load(music_path, None):
        _save(music_path, mus)
    # aspetto: i widget rileggono il file da soli
    st = style_conf(values)
    if st != _load(style_path, None):
        _save(style_path, st)
    # quali widget: solo quelli cambiati dall'ultima volta
    try:
        present = set(x for x in run(script_present()).strip().split(",") if x)
        last = _load(choices_path, None)
        if not isinstance(last, dict):      # prima volta: conta solo cio' che hai cambiato rispetto al predefinito
            last = {key: key in DEFAULT_ON for key, *_ in WIDGETS}
        now = {}
        for key, plugin, name, w, h in WIDGETS:
            want = bool(values.get("wid.show." + key, key in DEFAULT_ON))
            now[key] = want
            if want == last.get(key, plugin in present):
                continue
            if want and plugin not in present:
                run(script_add(plugin, w, h))
            elif not want and plugin in present:
                run(script_remove(plugin))
        _save(choices_path, now)
    except Skip as e:
        msgs.append(trad("saltato: %s") % e)
    return "ok" if not msgs else "; ".join(msgs)
