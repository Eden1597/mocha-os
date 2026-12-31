"""Pannelli in alto e dock: geometria (script Plasma) e vetro (Panel Colorizer).

I pannelli si riconoscono dai widget che contengono, non dagli id. Il vetro si modifica dentro la
configurazione JSON di Panel Colorizer di ogni pannello, toccando solo le voci gestite qui."""
import json

from .common import Skip, js_str, plasma
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

TOP_TYPES = ("org.cristiano.mochamenu", "org.kde.plasma.digitalclock", "org.cristiano.quicktoggles")
DOCK_TYPE = "io.github.daydve.fancytasksng"
COLORIZER = "luisbocanegra.panel.colorizer"


def colorizer_patch(v, p, foreground=False):
    """Coppie (percorso dentro panel.normal, valore) per il prefisso p ('top.' o 'dock.')."""
    out = []
    mode = v[p + "bgMode"]
    bg = "backgroundColor."
    out.append((bg + "enabled", mode != "none"))
    if mode in ("system", "accent"):
        out += [(bg + "sourceType", 1), (bg + "systemColorSet", "View"),
                (bg + "systemColor", "highlightColor" if mode == "accent" else "backgroundColor")]
    elif mode == "custom":
        out += [(bg + "sourceType", 0), (bg + "custom", v[p + "bgColor"])]
    elif mode == "gradient":
        out += [(bg + "sourceType", 5), (bg + "gradient.orientation", v[p + "gradDir"]),
                (bg + "gradient.stops", [{"color": v[p + "gradFrom"], "position": 0},
                                         {"color": v[p + "gradTo"], "position": 1}])]
    out.append((bg + "alpha", v[p + "bgAlpha"]))
    out.append(("blurBehind", v[p + "blur"]))
    r = v[p + "radius"]
    out += [("radius.enabled", r > 0)] + [("radius.corner." + c, r) for c in
                                          ("topLeft", "topRight", "bottomRight", "bottomLeft")]
    b = v[p + "border"]
    out += [("border.enabled", b > 0), ("border.width", b), ("border.customSides", False),
            ("border.color.enabled", True), ("border.color.alpha", v[p + "borderAlpha"])]
    if v[p + "borderMode"] == "accent":
        out += [("border.color.sourceType", 1), ("border.color.systemColor", "highlightColor"),
                ("border.color.systemColorSet", "View")]
    else:
        out += [("border.color.sourceType", 0), ("border.color.custom", v[p + "borderColor"])]
    sh = "shadow.background."
    if v.get(p + "glow"):  # bagliore = ombra colorata, centrata e più ampia
        out += [(sh + "enabled", True), (sh + "size", v[p + "glowSize"]), (sh + "xOffset", 0), (sh + "yOffset", 0),
                (sh + "color.enabled", True), (sh + "color.alpha", v[p + "glowAlpha"])]
        if v[p + "glowMode"] == "accent":
            out += [(sh + "color.sourceType", 1), (sh + "color.systemColor", "highlightColor"),
                    (sh + "color.systemColorSet", "View")]
        else:
            out += [(sh + "color.sourceType", 0), (sh + "color.custom", v[p + "glowColor"])]
    else:
        out += [(sh + "enabled", v[p + "shadow"]), (sh + "size", v[p + "shadowSize"]), (sh + "xOffset", 0),
                (sh + "yOffset", v[p + "shadowY"]), (sh + "color.enabled", True), (sh + "color.sourceType", 0),
                (sh + "color.custom", v[p + "shadowColor"]), (sh + "color.alpha", 1)]
    m = v[p + "margin"]
    out += [("margin.enabled", m > 0)] + [("margin.side." + s, m) for s in ("left", "top", "right", "bottom")]
    px, py = v[p + "paddingX"], v[p + "paddingY"]
    out += [("padding.enabled", px > 0 or py > 0), ("padding.side.left", px), ("padding.side.right", px),
            ("padding.side.top", py), ("padding.side.bottom", py)]
    if foreground:
        fg = "foregroundColor."
        out.append((fg + "enabled", v[p + "fgCustom"]))
        if v[p + "fgMode"] == "accent":
            out += [(fg + "sourceType", 1), (fg + "systemColor", "highlightColor"), (fg + "systemColorSet", "View")]
        else:
            out += [(fg + "sourceType", 0), (fg + "custom", v[p + "fgColor"])]
        out.append((fg + "alpha", 1))
    return out


def islands_patch(v, p):
    """Coppie (percorso dentro widgets.normal, valore): sfondo separato per ogni widget del pannello."""
    on = bool(v.get(p + "islands", False))
    out = [("enabled", on)]
    if on:
        r = v[p + "islandRadius"]
        out += [("backgroundColor.enabled", True), ("backgroundColor.sourceType", 0),
                ("backgroundColor.custom", "#ffffff"), ("backgroundColor.alpha", v[p + "islandAlpha"]),
                ("radius.enabled", True)] + [("radius.corner." + c, r) for c in
                                             ("topLeft", "topRight", "bottomRight", "bottomLeft")]
        out += [("border.enabled", True), ("border.width", 1), ("border.color.enabled", True),
                ("border.color.sourceType", 0), ("border.color.custom", "#ffffff"), ("border.color.alpha", 0.08)]
    return out


def script(v):
    top = {"height": v["top.height"], "floating": v["top.floating"], "hiding": v["top.hiding"]}
    dock = {"height": v["dock.height"], "floating": v["dock.floating"], "hiding": v["dock.hiding"],
            "alignment": v["dock.align"]}
    data = {"top": {"geo": top, "patch": colorizer_patch(v, "top.", True), "wpatch": islands_patch(v, "top.")},
            "dock": {"geo": dock, "patch": colorizer_patch(v, "dock.")},
            "topTypes": list(TOP_TYPES), "dockType": DOCK_TYPE, "colorizer": COLORIZER}
    return ("var D=JSON.parse(%s),done=[];"
            "function setp(o,path,val){var k=path.split('.');for(var i=0;i<k.length-1;i++){"
            "if(!o[k[i]]||typeof o[k[i]]!='object')o[k[i]]={};o=o[k[i]]}o[k[k.length-1]]=val}"
            "panels().forEach(function(p){var ws=p.widgets(),role=null,cz=null;"
            "ws.forEach(function(w){if(w.type==D.dockType)role='dock';"
            "else if(!role&&D.topTypes.indexOf(w.type)>=0)role='top';if(w.type==D.colorizer)cz=w});"
            "if(!role)return;var R=D[role];"
            "for(var g in R.geo){try{p[g]=R.geo[g]}catch(e){}}"
            "if(cz){cz.currentConfigGroup=['General'];var s={};"
            "try{s=JSON.parse(cz.readConfig('globalSettings','{}'))}catch(e){s={}}"
            "if(!s.panel)s.panel={};if(!s.panel.normal)s.panel.normal={};"
            "R.patch.forEach(function(x){setp(s.panel.normal,x[0],x[1])});"
            "if(R.wpatch){if(!s.widgets)s.widgets={};if(!s.widgets.normal)s.widgets.normal={};"
            "R.wpatch.forEach(function(x){setp(s.widgets.normal,x[0],x[1])})}"
            "cz.writeConfig('globalSettings',JSON.stringify(s))}"
            "done.push(role+(cz?'+vetro':''))});print(done.join(','))"
            % js_str(json.dumps(data, separators=(",", ":"))))


def apply(values, run=plasma):
    try:
        out = run(script(values))
    except Skip as e:
        return trad("saltato: %s") % e
    return "ok" if out else trad("saltato: nessun pannello Mocha OS trovato")
