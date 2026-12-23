"""Schermi e luce notturna."""
import json
import os
import subprocess
import sys

from .base import Conf, Errore, bus, fai, kwin, metti, pagina, proprieta, scrivi, sh


def stato_schermi():
    try:
        return [o for o in json.loads(sh("kscreen-doctor", "-j") or "{}").get("outputs", []) if o.get("connected")]
    except ValueError:
        return []


def modo_attuale(o):
    return next((m for m in o.get("modes", []) if m.get("id") == o.get("currentModeId")), {})


def comandi_ritorno(tutti):
    """Gli argomenti di kscreen-doctor che rimettono tutto com'è adesso."""
    out = []
    for o in tutti:
        n = "output." + o["name"] + "."
        if not o.get("enabled"):
            out.append(n + "disable")
            continue
        out += [n + "enable", n + "mode." + str(o["currentModeId"]), n + "scale.%g" % o.get("scale", 1), n + "position.%d,%d" % (o["pos"]["x"], o["pos"]["y"]),
                n + "rotation." + {1: "none", 2: "left", 4: "inverted", 8: "right"}.get(o.get("rotation", 1), "none"), n + "priority.%d" % max(1, o.get("priority", 1))]
        if "wcg" in o:
            out.append(n + ("wcg.enable" if o["wcg"] else "wcg.disable"))
        if "hdr" in o:
            out.append(n + ("hdr.enable" if o["hdr"] else "hdr.disable"))
    return out


def larghezza(o, scala=None, modo=None, rot=None):
    m = modo or modo_attuale(o)
    w, h = m.get("size", {}).get("width", 0), m.get("size", {}).get("height", 0)
    return round((h if (rot or o.get("rotation", 1)) in (2, 8) else w) / (scala or o.get("scale", 1)))


def riaccosta(tutti, cambiato, nuova):
    """Se uno schermo si allarga o si stringe, sposta quelli alla sua destra: niente buchi e niente sovrapposizioni."""
    delta = nuova - larghezza(cambiato)
    fine = cambiato["pos"]["x"] + larghezza(cambiato)
    return ["output.%s.position.%d,%d" % (o["name"], o["pos"]["x"] + delta, o["pos"]["y"]) for o in tutti
            if delta and o is not cambiato and o.get("enabled") and o["pos"]["x"] >= fine]


@pagina("kcm_kscreen", "Schermi", "Risoluzione, scala, posizione e colori", ogni=10)
def schermi(b):
    tutti = stato_schermi()
    accesi = [o for o in tutti if o.get("enabled")]

    def applica(*arg):
        fai("kscreen-doctor", *arg, errore="Lo schermo non accetta questa regolazione")
        # la pagina chiede «Va bene così?»: senza risposta si torna com'era, anche se lo schermo resta nero
        return ("ritorno", comandi_ritorno(tutti), 15)
    if len(accesi) > 1:
        b.sezione("Disposizione")
        ordine = sorted(accesi, key=lambda o: o["pos"]["x"])
        nomi = {o["name"]: "Schermo %d · %s" % (i + 1, o["name"]) for i, o in enumerate(ordine)}
        prim = min(accesi, key=lambda o: o.get("priority") or 99)["name"]
        b.scelta("prim", "Schermo principale", "Qui stanno la barra e i widget", prim, [(o["name"], nomi[o["name"]]) for o in ordine],
                 lambda v: applica("output.%s.priority.1" % v, *["output.%s.priority.%d" % (o["name"], i + 2) for i, o in enumerate([x for x in ordine if x["name"] != v])]))
        if len(accesi) == 2:
            def scambia(_):
                a, z = ordine
                return applica("output.%s.position.0,%d" % (z["name"], z["pos"]["y"]), "output.%s.position.%d,%d" % (a["name"], larghezza(z), a["pos"]["y"]))
            b.voce("scambia", "Scambia sinistra e destra", "Se il puntatore passa dalla parte sbagliata", "object-flip-horizontal-symbolic", [("vai", "Scambia", scambia)])
        b.voce("disp", "Duplica, estendi o un solo schermo", "", "video-display-symbolic", [("vai", "Apri", lambda _: ("mocha", "schermi"))])
    for o in tutti:
        n = "output." + o["name"] + "."
        b.sezione("Schermo %d · %s" % (sorted(tutti, key=lambda x: (not x.get("enabled"), x["pos"]["x"])).index(o) + 1, o["name"]))
        if len(tutti) > 1:
            b.interruttore(n + "on", "Acceso", "", o.get("enabled"), lambda v, n=n: applica(n + ("enable" if v else "disable")), fermo=bool(o.get("enabled") and len(accesi) == 1))
        if not o.get("enabled"):
            continue
        m = modo_attuale(o)
        w, h, hz = m.get("size", {}).get("width", 0), m.get("size", {}).get("height", 0), m.get("refreshRate", 60)
        ris = {}
        for x in o.get("modes", []):
            ris.setdefault((x["size"]["width"], x["size"]["height"]), []).append(x)
        pref = next((x["size"] for x in o.get("modes", []) if x["id"] in o.get("preferredModes", [])), {})

        def risol(v, o=o, n=n, ris=ris, hz=hz):
            k = tuple(int(x) for x in v.split("x"))
            x = min(ris[k], key=lambda i: abs(i["refreshRate"] - hz))
            return applica(n + "mode." + x["id"], *riaccosta(tutti, o, larghezza(o, modo=x)))
        b.scelta(n + "ris", "Risoluzione", "", "%dx%d" % (w, h),
                 [("%dx%d" % k, "%d × %d%s" % (k[0], k[1], " (consigliata)" if (k[0], k[1]) == (pref.get("width"), pref.get("height")) else "")) for k in sorted(ris, reverse=True)], risol)
        freq = {}
        for x in sorted(ris.get((w, h), []), key=lambda i: -i["refreshRate"]):
            freq.setdefault(round(x["refreshRate"]), x["id"])
        if len(freq) > 1:
            b.scelta(n + "hz", "Frequenza", "Più alta, più fluida", freq.get(round(hz), m.get("id")), [(i, "%d Hz" % f) for f, i in freq.items()], lambda v, n=n: applica(n + "mode." + v))
        b.scelta(n + "sca", "Grandezza di testi e icone", "", "%g" % o.get("scale", 1), [("%g" % s, "%d%%" % round(s * 100)) for s in (1, 1.25, 1.5, 1.75, 2, 2.5, 3)],
                 lambda v, n=n, o=o: applica(n + "scale." + v, *riaccosta(tutti, o, larghezza(o, scala=float(v)))), ignoto="%d%%" % round(o.get("scale", 1) * 100))
        b.scelta(n + "rot", "Orientamento", "", {1: "none", 2: "left", 4: "inverted", 8: "right"}.get(o.get("rotation", 1), "none"),
                 [("none", "Orizzontale"), ("left", "Verticale, verso sinistra"), ("right", "Verticale, verso destra"), ("inverted", "Capovolto")],
                 lambda v, n=n, o=o: applica(n + "rotation." + v, *riaccosta(tutti, o, larghezza(o, rot={"none": 1, "left": 2, "inverted": 4, "right": 8}[v]))))
        if "vrrPolicy" in o:
            b.scelta(n + "vrr", "Frequenza variabile", "Immagini più fluide nei giochi (FreeSync, G-Sync)", o["vrrPolicy"], [(2, "Quando serve"), (1, "Sempre"), (0, "Mai")],
                     lambda v, n=n: fai("kscreen-doctor", n + "vrrpolicy." + {"0": "never", "1": "always", "2": "automatic"}[v]) and None)
        if "hdr" in o:
            hdr = bool(o["hdr"])
            b.interruttore(n + "hdr", "HDR", "Più luce e colori più ampi, se lo schermo lo regge", hdr, lambda v, n=n: applica(n + ("wcg.enable" if v else "wcg.disable"), n + ("hdr.enable" if v else "hdr.disable")))
            if hdr:
                b.cursore(n + "sdr", "Luminosità di ciò che non è HDR", "", o.get("sdr-brightness", 200), 100, 500, 10, lambda v, n=n: fai("kscreen-doctor", n + "sdr-brightness.%d" % v) and None, unita=" nit")
    if not tutti:
        b.sezione("", "Non riesco a leggere gli schermi. Riprova fra poco.")


# ------------------------------------------------------------------ luce notturna
def ora_valida(v):
    import re
    m = re.fullmatch(r"\s*(\d{1,2})[:.](\d{2})\s*", v)
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise Errore("Scrivi un'ora come 21:30.")
    return "%02d:%s:00" % (int(m.group(1)), m.group(2))


@pagina("kcm_nightlight", "Luce notturna", "Colori più caldi la sera")
def notturna(b):
    w, t = Conf("kwinrc"), Conf("knighttimerc")
    G = "NightColor"

    def set_(k):
        def f(v):
            scrivi("kwinrc", G, k, v)
            kwin()
        return f

    def orari(gruppo, k):
        def f(v):
            scrivi("knighttimerc", gruppo, k, v)
        return f
    on = w.si(G, "Active")
    b.sezione("", "Meno luce blu, occhi più riposati.")
    b.interruttore("on", "Luce notturna", "", on, set_("Active"))
    if not on:
        return
    fissa = w.leggi(G, "Mode", "DarkLight") == "Constant"
    b.scelta("mod", "Quando", "", "Constant" if fissa else "DarkLight", [("DarkLight", "La sera e la notte"), ("Constant", "Sempre")], set_("Mode"))
    K = ("org.kde.KWin.NightLight", "/org/kde/KWin/NightLight", "org.kde.KWin.NightLight")

    def temp(v):
        set_("NightTemperature")(int(v))
        bus(*K, "preview", "u", (int(v),))            # si vede subito per qualche secondo

        def basta():
            bus(*K, "stopPreview")
        import threading
        threading.Timer(4, basta).start()
    b.cursore("tem", "Calore", "Più a sinistra, più arancione", w.intero(G, "NightTemperature", 4500), 1500, 6500, 100, temp, unita=" K")
    if not fissa:
        sole = t.leggi("General", "Source", "Location") == "Location"
        b.sezione("Orari", "Gli stessi orari valgono per tutto ciò che in Mocha OS segue il giorno e la notte." )
        b.scelta("chi", "Segui", "", "Location" if sole else "Times", [("Location", "Il tramonto dove sei"), ("Times", "Orari scelti da me")], orari("General", "Source"))
        if not sole:
            b.testo("ini", "Comincia a scaldare", "", t.leggi("Times", "SunsetStart", "18:00:00")[:5], lambda v: orari("Times", "SunsetStart")(ora_valida(v)))
            b.testo("fin", "Torna normale", "", t.leggi("Times", "SunriseStart", "06:00:00")[:5], lambda v: orari("Times", "SunriseStart")(ora_valida(v)))
