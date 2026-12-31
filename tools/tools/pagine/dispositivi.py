"""Dischi rimovibili, dispositivi audio, stato dei dischi, stampanti."""
import json
import os
import re

from .base import Conf, Errore, bus, dimensione, fai, pagina, proprieta, scrivi, sh
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

UD = "org.freedesktop.UDisks2"


def udisks():
    r = bus(UD, "/org/freedesktop/UDisks2", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", sistema=True)
    return r[0] if r else {}


def testo_byte(v):
    return bytes(v or []).rstrip(b"\0").decode("utf-8", "replace")


@pagina("kcm_device_automounter", trad("Dischi rimovibili"), trad("Chiavette e dischi esterni"), ogni=5)
def rimovibili(b):
    c = Conf("kded_device_automounterrc")

    def auto(v):
        for k in ("AutomountEnabled", "AutomountOnPlugin", "AutomountUnknownDevices"):
            scrivi("kded_device_automounterrc", "General", k, bool(v))
        if not v:
            scrivi("kded_device_automounterrc", "General", "AutomountOnLogin", False)
        bus("org.kde.kded6", "/kded", "org.kde.kded6", "setModuleAutoloading", "sb", ("device_automounter", bool(v)))
        for m in ["unloadModule"] + (["loadModule"] if v else []):      # così rilegge le preferenze
            bus("org.kde.kded6", "/kded", "org.kde.kded6", m, "s", ("device_automounter",))
    su = c.si("General", "AutomountEnabled")
    b.sezione(trad("Quando li colleghi"))
    b.interruttore("auto", trad("Apri da soli"), trad("Il disco è subito pronto in Dolphin, senza doverlo aprire a mano"), su and c.si("General", "AutomountOnPlugin", True), auto)
    if su:
        b.interruttore("acc", trad("Anche quelli già collegati all'accesso"), "", c.si("General", "AutomountOnLogin", True),
                       lambda v: scrivi("kded_device_automounterrc", "General", "AutomountOnLogin", bool(v)))
    ogg = udisks()
    voci = []
    for p, i in ogg.items():
        bl, fs = i.get(UD + ".Block"), i.get(UD + ".Filesystem")
        dr = ogg.get((bl or {}).get("Drive", ""), {}).get(UD + ".Drive", {})
        if bl and fs is not None and not bl.get("HintIgnore") and (dr.get("Removable") or dr.get("ConnectionBus") in ("usb", "sdio")):
            voci.append((p, bl, fs, dr))
    b.sezione(trad("Collegati adesso"), "" if voci else trad("Nessuno. Collega una chiavetta: comparirà qui."))
    for p, bl, fs, dr in voci:
        dove = [testo_byte(m) for m in fs.get("MountPoints", [])]
        nome = bl.get("IdLabel") or ("%s %s" % (dr.get("Vendor", ""), dr.get("Model", ""))).strip() or trad("Disco")

        def apri(_, p=p):
            r = bus(UD, p, UD + ".Filesystem", "Mount", "a{sv}", ({},), sistema=True, attesa=60000, risposta=True)
            sh("xdg-open", r[0])

        def smonta(_, p=p, bl=bl, dr=dr, nome=nome):
            try:
                bus(UD, p, UD + ".Filesystem", "Unmount", "a{sv}", ({},), sistema=True, attesa=120000, risposta=True)
            except Errore as e:
                raise Errore(trad("«%s» è in uso: chiudi i file e le cartelle aperte, poi riprova.") % nome if "busy" in str(e) else str(e))
            # si spegne solo se è l'ultima parte del disco ancora aperta
            altri = [1 for q, x, f, _ in voci if q != p and x.get("Drive") == bl.get("Drive") and f.get("MountPoints")]
            if dr.get("CanPowerOff") and not altri:
                try:
                    bus(UD, bl["Drive"], UD + ".Drive", "PowerOff", "a{sv}", ({},), sistema=True, attesa=60000, risposta=True)
                except Errore:
                    pass
            return trad("Puoi staccare «%s».") % nome
        sotto = dimensione(bl.get("Size", 0)) + " · " + (trad("aperto") if dove else trad("chiuso"))
        b.voce("d" + p, nome, sotto, "drive-removable-media-symbolic",
               [("apri", trad("Apri"), (lambda _, d=dove: sh("xdg-open", d[0]) and None) if dove else apri)] + ([("via", trad("Rimuovi"), smonta)] if dove else []))


# ------------------------------------------------------------------ audio
def pactl(cosa):
    """Nel JSON di pactl i nomi con le «» diventano «(null)»: si riprendono dall'elenco scritto."""
    try:
        el = json.loads(sh("pactl", "--format=json", "list", cosa) or "[]")
    except ValueError:
        return []
    if "(null)" in json.dumps(el):
        nomi = nomi_scritti(sh("pactl", "list", cosa))
        for d in el:
            miei = nomi.get(d.get("name"), {})
            for x in d.get("ports", []) if isinstance(d.get("ports"), list) else []:
                if x.get("description") == "(null)":
                    x["description"] = miei.get(x["name"], x["name"])
            for k, v in d.get("profiles", {}).items():
                if v.get("description") == "(null)":
                    v["description"] = miei.get(k, k)
    return el


def nomi_scritti(testo):
    out, ora = {}, {}
    for r in testo.splitlines():
        m = re.match(r"\tName: (.+)", r)
        if m:
            ora = out.setdefault(m.group(1), {})
        m = re.match(r"\t\t(\S+): (.+) \((?:sinks|type): ", r)
        if m:
            ora[m.group(1)] = m.group(2)
    return out


def nome_audio(d):
    p = d.get("properties", {})
    return p.get("device.description") or d.get("description") or d.get("name", "")


PORTE = {"unknown": "", "available": "", "not available": trad(" (non collegata)")}


@pagina("kcm_pulseaudio", trad("Dispositivi audio"), trad("Casse, cuffie, microfoni e profili"), ogni=5)
def audio(b):
    for cosa, titolo, uno, mio in (("sinks", trad("Dove si sente"), "sink", "get-default-sink"), ("sources", trad("Da dove parli"), "source", "get-default-source")):
        pred = sh("pactl", mio)
        el = [d for d in pactl(cosa) if d.get("properties", {}).get("device.class") != "monitor" and not d.get("name", "").endswith(".monitor")]
        b.sezione(titolo, "" if el else trad("Nessun dispositivo."))
        for d in el:
            n = d["name"]
            porte = [x for x in d.get("ports", []) if x.get("availability") != "not available"]
            vol = max([int(re.sub(r"\D", "", v.get("value_percent", "0")) or 0) for v in d.get("volume", {}).values()] or [0])

            def det(c, d=d, n=n, porte=porte, vol=vol, uno=uno):
                c.cursore("vol", trad("Volume"), "", vol, 0, 100, 1, lambda v: fai("pactl", "set-%s-volume" % uno, n, "%d%%" % v) and None, unita="%")
                c.interruttore("muto", trad("Muto"), "", d.get("mute"), lambda v: fai("pactl", "set-%s-mute" % uno, n, "1" if v else "0") and None)
                if len(porte) > 1:
                    c.scelta("porta", trad("Uscita") if uno == "sink" else trad("Ingresso"), "", d.get("active_port", ""), [(x["name"], x["description"]) for x in porte],
                             lambda v: fai("pactl", "set-%s-port" % uno, n, v) and None)
                ch = list(d.get("volume", {}))
                if uno == "sink" and len(ch) == 2:
                    c.cursore("bil", trad("Bilanciamento"), trad("0 è al centro, a sinistra i valori negativi"), round(d.get("balance", 0) * 100), -100, 100, 10,
                              lambda v: fai("pactl", "set-sink-volume", n, "%d%%" % (vol * min(1, 1 - v / 100)), "%d%%" % (vol * min(1, 1 + v / 100))) and None)
            b.voce(uno + n, nome_audio(d), " · ".join(x for x in (trad("In uso") if n == pred else "", trad("muto") if d.get("mute") else "") if x), "audio-speakers-symbolic" if uno == "sink" else "audio-input-microphone-symbolic",
                   [] if n == pred else [("usa", trad("Usa"), lambda _, n=n, uno=uno: fai("pactl", "set-default-" + uno, n) and None)], det, forte=n == pred)
    schede = pactl("cards")
    b.sezione(trad("Schede"), trad("Il profilo decide come lavora la scheda: per le cuffie Bluetooth, musica di qualità oppure microfono acceso."))
    for s in schede:
        pr = s.get("profiles", {})
        op = [(k, v.get("description", k)) for k, v in sorted(pr.items(), key=lambda x: -x[1].get("priority", 0)) if v.get("available", True) or k == s.get("active_profile")]
        b.scelta("s" + s["name"], nome_audio(s), "", s.get("active_profile", ""), [(k, trad("Spenta") if k == "off" else t) for k, t in op],
                 lambda v, n=s["name"]: fai("pactl", "set-card-profile", n, v) and None)


# ------------------------------------------------------------------ salute dei dischi
@pagina("kcm_disks", trad("Dischi"), trad("Salute e spazio"), completa=True)
def dischi(b):
    ogg = udisks()
    n = 0
    for p, i in ogg.items():
        d = i.get(UD + ".Drive")
        if not d or not d.get("Size") or d.get("Optical"):
            continue
        n += 1
        nv, ata = i.get(UD + ".NVMe.Controller"), i.get(UD + ".Drive.Ata")
        b.sezione(("%s %s" % (d.get("Vendor", ""), d.get("Model", ""))).strip() or trad("Disco"))
        temp = ore = None
        if nv and nv.get("SmartUpdated"):
            guai = nv.get("SmartCriticalWarning", [])
            stato, temp, ore = (trad("In salute") if not guai else trad("Ha segnalato un problema: fai subito una copia dei tuoi file")), nv.get("SmartTemperature"), nv.get("SmartPowerOnHours")
        elif ata and ata.get("SmartEnabled") and ata.get("SmartUpdated"):
            stato = trad("In salute") if not ata.get("SmartFailing") else trad("Sta per guastarsi: fai subito una copia dei tuoi file")
            temp, ore = ata.get("SmartTemperature"), (ata.get("SmartPowerOnSeconds") or 0) / 3600
        else:
            stato = trad("Questo disco non dice come sta")
        b.info(trad("Salute"), stato, allarme=stato.startswith((trad("Ha"), trad("Sta"))), buono=stato == trad("In salute"))
        b.info(trad("Dimensione"), dimensione(d["Size"]))
        if temp and temp > 200:
            b.info(trad("Temperatura"), "%d °C" % round(temp - 273.15))
        if ore:
            b.info(trad("Acceso in tutto"), trad("%s ore") % "{:,.0f}".format(ore).replace(",", "."))
    b.sezione(trad("Spazio"))
    visti = set()
    for r in sh("df", "-B1", "--output=source,size,avail,target", "-x", "tmpfs", "-x", "devtmpfs", "-x", "efivarfs", "-x", "overlay", "-x", "squashfs").splitlines()[1:]:
        c = r.split(None, 3)
        if len(c) == 4 and c[0].startswith("/dev/") and c[0] not in visti and not c[3].startswith(("/boot", "/var/lib/snapd")):
            visti.add(c[0])
            b.info(trad("Sistema e file tuoi") if c[3] in ("/", "/home") else os.path.basename(c[3]), trad("%s liberi su %s") % (dimensione(c[2]), dimensione(c[1])))
    if not n:
        b.sezione("", trad("Il servizio dei dischi non risponde."))


# ------------------------------------------------------------------ stampanti
@pagina("kcm_printer_manager", trad("Stampanti"), trad("Predefinita, coda e prova di stampa"), ogni=6)
def stampanti(b):
    pred = re.sub(r"^.*: ", "", sh("lpstat", "-d")) if ": " in sh("lpstat", "-d") else ""
    nomi = [r.split()[0] for r in sh("lpstat", "-e").splitlines() if r.strip()]
    lavori = [r.split() for r in sh("lpstat", "-o").splitlines() if r.strip()]
    b.sezione("", "" if nomi else trad("Nessuna stampante. Se è accesa e nella stessa rete, di solito compare da sola entro un minuto."))
    for n in nomi:
        miei = [x for x in lavori if x[0].rsplit("-", 1)[0] == n]
        ferma = "disabled" in sh("lpstat", "-p", n)
        az = [] if n == pred else [("pred", trad("Predefinita"), lambda _, n=n: fai("lpoptions", "-d", n) and None)]
        if miei:
            az.append(("svuota", trad("Annulla le stampe"), lambda _, n=n: (fai("cancel", "-a", n), trad("Stampe annullate."))[1], {"conferma": trad("I documenti in coda non verranno stampati.")}))
        az.append(("prova", trad("Pagina di prova"), lambda _, n=n: fai("lp", "-d", n, "/usr/share/cups/data/testprint", errore=trad("La stampante non ha accettato la prova")) and trad("Prova inviata.")))
        b.voce("p" + n, n.replace("_", " "), " · ".join(x for x in (trad("Predefinita") if n == pred else "", trad("ferma") if ferma else "", trad("%d in coda") % len(miei) if miei else "") if x),
               "printer-symbolic", az, forte=n == pred)
    b.voce("agg", trad("Aggiungi una stampante"), trad("La procedura guidata di KDE cerca i driver giusti"), "list-add-symbolic", [("vai", trad("Aggiungi…"), lambda _: ("kde", "kcm_printer_manager"))])
