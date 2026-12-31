"""Mocha OS: Driver. Trova e installa i driver per i dispositivi collegati o per uno descritto a parole.

  mt.py driver               apre la finestra
  mt.py driver --controlla   controllo silenzioso (all'accesso): avvisa solo se manca qualcosa d'importante
  mt.py driver --elenco      stampa i dispositivi e i consigli (prova)
  mt.py driver --cerca TESTO stampa i risultati della ricerca (prova)

I risultati sono divisi per tipo:
  funziona   il dispositivo ha già il suo driver
  ufficiale  pacchetti di Fedora
  rpmfusion  RPM Fusion (driver NVIDIA, Wi-Fi Broadcom, accelerazione video, codec)
  firmware   aggiornamenti firmware dei produttori (LVFS, fwupd)
  comunita   repository della comunità (Terra, Copr): non verificati da Fedora
  app        programmi per configurare il dispositivo
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HOME = os.path.expanduser("~")
CACHE = os.path.join(HOME, ".cache/mochaos/driver-pacchetti.json")
STATO = os.path.join(HOME, ".local/state/mochaos/driver.json")
RELEASE = subprocess.run(["rpm", "-E", "%fedora"], capture_output=True, text=True).stdout.strip() or "45"

TIPI = [("funziona", trad("Funziona già")), ("ufficiale", trad("Driver ufficiali Fedora")), ("rpmfusion", trad("Driver RPM Fusion")),
        ("firmware", trad("Aggiornamenti firmware")), ("comunita", trad("Driver della comunità (non verificati)")),
        ("app", trad("App di configurazione"))]

# --------------------------------------------------------------------------- fonti
FONTI = {
    "rpmfusion-free": {
        "nome": "RPM Fusion Free", "repo": "rpmfusion-free",
        "attiva": "dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-%s.noarch.rpm" % RELEASE},
    "rpmfusion-nonfree": {
        "nome": "RPM Fusion Nonfree", "repo": "rpmfusion-nonfree",
        "attiva": "dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-%s.noarch.rpm "
                  "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-%s.noarch.rpm" % (RELEASE, RELEASE)},
    "terra": {
        "nome": "Terra (Fyra Labs)", "repo": "terra",
        "attiva": "dnf install -y --nogpgcheck --repofrompath 'terra,https://repos.fyralabs.com/terra$releasever' terra-release\n"
                  # Terra divide Darkly in pacchetti diversi da quelli in uso: senza questo si bloccano tutti gli aggiornamenti
                  "dnf5 config-manager setopt 'terra.excludepkgs=darkly*'"},
}


def tipo_da_repo(repo):
    r = repo or ""
    if r.startswith("rpmfusion"):
        return "rpmfusion"
    if r in ("fedora", "updates", "updates-testing", "@System", "anaconda") or r.startswith("fedora"):
        return "ufficiale"
    return "comunita"


# --------------------------------------------------------------------------- regole (le marche e i casi più comuni)
# quando: pci/usb = codice produttore (e facoltativo prodotto o classe), parole = per la ricerca a parole
# fonte: dove sta il pacchetto se il suo repository non è ancora attivo
REGOLE = [
    {"id": "nvidia", "titolo": trad("Driver ufficiale NVIDIA"), "tipo": "rpmfusion", "fonte": "rpmfusion-nonfree",
     "pacchetti": ["akmod-nvidia", "xorg-x11-drv-nvidia-cuda"],
     "quando": {"pci": "10de", "classe": "03"}, "parole": ["nvidia", "geforce", "rtx", "gtx", "quadro"],
     "spiega": trad("Prestazioni piene nei giochi, meno consumi e CUDA. Il driver libero già incluso funziona, ma è più lento."),
     "nota": trad("Dopo l'installazione aspetta 5 minuti (il driver si prepara da solo) e riavvia. Con l'avvio sicuro attivo "
             "al riavvio compare una schermata blu: scegli «Enroll MOK» e inserisci la password che ti verrà chiesta.")},
    {"id": "nvidia-580", "titolo": trad("Driver NVIDIA per schede 2014-2018 (serie 900, 10, Titan V)"), "tipo": "rpmfusion",
     "fonte": "rpmfusion-nonfree", "pacchetti": ["akmod-nvidia-580xx", "xorg-x11-drv-nvidia-580xx-cuda"],
     "quando": {"pci": "10de", "classe": "03", "chip": r"^G[MPV]\d"}, "parole": ["gtx 9", "gtx 10", "pascal", "maxwell"],
     "spiega": trad("Le schede GeForce GTX 900/1000 non sono più seguite dal driver più recente: questo è il ramo che le supporta."),
     "sostituisce": "nvidia"},
    {"id": "nvidia-470", "titolo": trad("Driver NVIDIA per schede 2012-2014 (serie 600 e 700)"), "tipo": "rpmfusion",
     "fonte": "rpmfusion-nonfree", "pacchetti": ["akmod-nvidia-470xx", "xorg-x11-drv-nvidia-470xx-cuda"],
     "quando": {"pci": "10de", "classe": "03", "chip": r"^GK\d"}, "parole": ["gtx 6", "gtx 7", "kepler"],
     "spiega": trad("Ramo vecchio per le schede Kepler."), "sostituisce": "nvidia"},
    {"id": "broadcom-wl", "titolo": trad("Wi-Fi Broadcom"), "tipo": "rpmfusion", "fonte": "rpmfusion-nonfree",
     "pacchetti": ["broadcom-wl"], "quando": {"pci": "14e4", "classe": "0280", "senza_driver": True},
     "parole": ["broadcom", "bcm43"], "spiega": trad("Molte schede Wi-Fi Broadcom funzionano solo con questo driver.")},
    {"id": "video-intel", "titolo": trad("Video accelerato (Intel)"), "tipo": "rpmfusion", "fonte": "rpmfusion-nonfree",
     "pacchetti": ["intel-media-driver"], "quando": {"pci": "8086", "classe": "03"}, "parole": ["intel", "iris", "uhd graphics"],
     "spiega": trad("La scheda video decodifica i video (YouTube, film) al posto del processore: meno calore e più batteria.")},
    {"id": "video-amd", "titolo": trad("Video accelerato completo (AMD)"), "tipo": "rpmfusion", "fonte": "rpmfusion-free",
     "pacchetti": ["mesa-va-drivers-freeworld"], "scambia": "mesa-va-drivers", "quando": {"pci": "1002", "classe": "03"}, "parole": ["radeon", "amd"],
     "spiega": trad("Aggiunge la decodifica hardware di H.264 e H.265, esclusa dal Fedora standard per motivi di brevetti.")},
    {"id": "codec", "titolo": trad("Altri formati video e foto"), "tipo": "rpmfusion", "fonte": "rpmfusion-free",
     "pacchetti": ["libavcodec-freeworld", "gstreamer1-plugins-bad-freeworld", "gstreamer1-plugins-ugly", "libheif-freeworld"],
     "quando": {"classe": "03"}, "parole": ["codec", "h264", "h.264", "h265", "h.265", "hevc", "heic", "formati video"],
     "spiega": trad("Apre i video H.264 e H.265 e le foto HEIC dell'iPhone. Fedora non li include per via dei brevetti.")},
    {"id": "steam-devices", "titolo": trad("Controller e visori per Steam"), "tipo": "ufficiale", "pacchetti": ["steam-devices"],
     "quando": {"usb": ["2dc8", "045e", "054c", "057e", "28de", "0f0d", "20d6", "0e6f", "24c6", "1532:0", "2563", "3537"],
                "categoria": trad("Controller")},
     "parole": ["controller", "gamepad", "joypad", "joystick", "8bitdo", "xbox", "dualsense", "dualshock", "playstation", "ps4", "ps5",
                "switch", "pro controller", "steam controller", "gulikit", "gamesir", "hori", "powera", "pdp"],
     "spiega": trad("Regole che permettono a Steam e ai giochi di usare controller e visori senza permessi speciali.")},
    {"id": "xone", "titolo": trad("Adattatore wireless Xbox (dongle)"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["akmod-xone", "xone-firmware"], "quando": {"usb": ["045e:02e6", "045e:02fe", "045e:02f9", "045e:091e"]},
     "parole": ["xbox wireless adapter", "dongle xbox", "adattatore xbox", "xone"],
     "spiega": trad("Il driver per il dongle USB dei controller Xbox, che Linux da solo non riconosce.")},
    {"id": "xpadneo", "titolo": trad("Controller Xbox via Bluetooth"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["akmod-xpadneo"], "quando": {}, "parole": ["xbox bluetooth", "xbox series", "xbox one", "xpadneo"],
     "spiega": trad("Vibrazione, batteria e tasti corretti per i controller Xbox collegati in Bluetooth.")},
    {"id": "solaar", "titolo": trad("Solaar: ricevitori e periferiche Logitech"), "tipo": "app", "pacchetti": ["solaar"],
     "quando": {"usb": ["046d:c52b", "046d:c534", "046d:c539", "046d:c547", "046d:c548", "046d:c53f"]},
     "parole": ["logitech", "unifying", "bolt", "mx master", "mx keys", "lightspeed"],
     "spiega": trad("Abbina mouse e tastiere al ricevitore, mostra la batteria e regola i tasti.")},
    {"id": "piper", "titolo": trad("Piper: mouse da gioco"), "tipo": "app", "pacchetti": ["piper"],
     "quando": {"usb": ["046d:c08", "046d:c09", "1038", "1e7d"]}, "parole": ["mouse gaming", "mouse da gioco", "dpi", "steelseries", "roccat"],
     "spiega": trad("DPI, tasti e luci dei mouse da gioco (Logitech G, SteelSeries, Roccat…).")},
    {"id": "openrazer", "titolo": trad("OpenRazer: periferiche Razer"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["openrazer-meta"], "quando": {"usb": ["1532"]}, "parole": ["razer", "chroma", "deathadder", "blackwidow"],
     "spiega": trad("Luci, DPI e batteria delle periferiche Razer.")},
    {"id": "openrgb", "titolo": trad("OpenRGB: luci RGB"), "tipo": "app", "pacchetti": ["openrgb"], "quando": {},
     "parole": ["rgb", "led", "corsair", "aura", "asus rgb", "luci"], "spiega": trad("Controlla le luci di tastiere, ventole e schede madri.")},
    {"id": "volanti", "titolo": trad("Volanti Logitech e Thrustmaster"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["oversteer", "akmod-new-lg4ff"], "quando": {"usb": ["046d:c24f", "046d:c260", "046d:c266", "046d:c262", "044f"]},
     "parole": ["volante", "wheel", "g29", "g920", "g923", "thrustmaster", "fanatec", "pedaliera"],
     "spiega": trad("Force feedback completo e regolazione di rotazione e pedali.")},
    {"id": "hplip", "titolo": trad("Stampanti e scanner HP"), "tipo": "ufficiale", "pacchetti": ["hplip", "hplip-gui"],
     "quando": {"usb": ["03f0"]}, "parole": ["hp", "deskjet", "laserjet", "officejet", "envy", "stampante hp"],
     "spiega": trad("Driver completi e strumenti HP (livelli d'inchiostro, scanner).")},
    {"id": "brother", "titolo": trad("Stampanti laser Brother"), "tipo": "ufficiale", "pacchetti": ["printer-driver-brlaser"],
     "quando": {"usb": ["04f9"]}, "parole": ["brother", "hl-", "dcp-", "mfc-"], "spiega": trad("Driver libero per molte laser Brother.")},
    {"id": "gutenprint", "titolo": trad("Stampanti Canon, Epson e altre"), "tipo": "ufficiale", "pacchetti": ["gutenprint-cups"],
     "quando": {"usb": ["04a9", "04b8"]}, "parole": ["canon", "epson", "pixma", "ecotank", "stampante", "printer"],
     "spiega": trad("Centinaia di stampanti a getto d'inchiostro. Molte stampanti recenti funzionano anche senza driver (IPP Everywhere).")},
    {"id": "scanner", "titolo": trad("Scanner"), "tipo": "ufficiale", "pacchetti": ["sane-backends", "skanpage"], "quando": {"categoria": trad("Scanner")},
     "parole": ["scanner", "scansione", "scansionare"], "spiega": trad("Driver degli scanner e Skanpage per acquisire documenti.")},
    {"id": "impronte", "titolo": trad("Lettore di impronte"), "tipo": "ufficiale", "pacchetti": ["fprintd", "fprintd-pam"],
     "quando": {"usb": ["06cb", "27c6", "138a", "1c7a", "04f3:0c", "10a5"]}, "parole": ["impronta", "impronte", "fingerprint", "lettore impronte"],
     "spiega": trad("Accesso e sblocco con il dito, da Impostazioni › Account e privacy › Utenti.")},
    {"id": "v4l2loopback", "titolo": trad("Webcam virtuale (OBS, telefono come webcam)"), "tipo": "rpmfusion", "fonte": "rpmfusion-free",
     "pacchetti": ["akmod-v4l2loopback"], "quando": {}, "parole": ["webcam virtuale", "obs", "virtual camera", "droidcam"],
     "spiega": trad("Permette a OBS e alle app del telefono di comparire come webcam.")},
    {"id": "input-remapper", "titolo": trad("Input Remapper: tasti personalizzati"), "tipo": "app", "pacchetti": ["input-remapper"], "quando": {},
     "parole": ["rimappare", "remap", "macro", "tasti personalizzati"], "spiega": trad("Cambia la funzione di tasti di mouse, tastiere e controller.")},
]

GENERICHE = {"usbhid", "hub", "usb", "usbfs", "pcieport", "shpchp"}


# --------------------------------------------------------------------------- utilità
def _leggi(p):
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return ""


def _esegui(*cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def installati(nomi):
    if not nomi:
        return set()
    out = _esegui("rpm", "-q", "--qf", "%{NAME}\n", *nomi)
    return {x.strip() for x in out.splitlines() if x.strip() and " " not in x}


def repo_attivi():
    out = _esegui("dnf", "repolist", "--enabled", "--quiet")
    return {l.split()[0] for l in out.splitlines()[1:] if l.strip()} if out else set()


# --------------------------------------------------------------------------- rilevamento
CLASSI_PCI = [("0300", trad("Scheda video")), ("0302", trad("Scheda video")), ("0380", trad("Scheda video")), ("0280", "Wi-Fi"),
              ("0200", trad("Rete")), ("0403", trad("Audio")), ("0401", trad("Audio")), ("0d11", "Bluetooth"), ("0d", trad("Wireless")),
              ("0108", trad("Archiviazione")), ("0106", trad("Archiviazione")), ("0c09", trad("Altro")),
              ("0780", trad("Altro")), ("1180", trad("Sensori"))]
NASCOSTE_PCI = ("06", "08", "0c03", "0c05", "0c80", "05", "1101", "0c0b", "0700", "10", "13")   # ponti, sistema, crittografia, funzioni fittizie
PAROLE_CONTROLLER = re.compile(r"controller|gamepad|joy|pad\b|xbox|dualsense|dualshock|8bitdo|wireless receiver.*game", re.I)


def _categoria_usb(dev, nome):
    classi = set()
    for itf in glob.glob(os.path.join(dev, "*:*")):
        classi.add(_leggi(os.path.join(itf, "bInterfaceClass")))
    n = nome.lower()
    if PAROLE_CONTROLLER.search(nome) or _leggi(os.path.join(dev, "idVendor")) in ("2dc8", "28de"):
        return trad("Controller")
    if "e0" in classi:
        return "Bluetooth"
    if "0e" in classi:
        return "Webcam"
    if "07" in classi:
        return trad("Stampante")
    if "scan" in n:
        return trad("Scanner")
    if "01" in classi:
        return trad("Audio")
    if "08" in classi:
        return trad("Archiviazione")
    if "03" in classi:
        return trad("Tastiere e mouse") if re.search(r"keyboard|mouse|receiver|tastiera", n) or True else trad("Altro")
    if "02" in classi or "0a" in classi:
        return trad("Rete")
    if "fe" in classi or "ff" in classi:
        return trad("Altro")
    return trad("Altro")


def _nomi_pci():
    nomi = {}
    for l in _esegui("lspci", "-mm", "-D").splitlines():
        p = re.findall(r'"([^"]*)"', l)
        slot = l.split()[0] if l.strip() else ""
        if len(p) >= 3:
            nomi[slot] = (p[1], p[2])
    return nomi


def rileva():
    """I dispositivi collegati: [{bus, id, nome, categoria, driver, funziona, chip}]."""
    out = []
    nomi = _nomi_pci()
    for dev in sorted(glob.glob("/sys/bus/pci/devices/*")):
        cls = _leggi(os.path.join(dev, "class"))[2:6]
        if not cls or cls.startswith(NASCOSTE_PCI):
            continue
        cat = next((c for pre, c in CLASSI_PCI if cls.startswith(pre)), trad("Altro"))
        ven, prod = _leggi(os.path.join(dev, "vendor"))[2:], _leggi(os.path.join(dev, "device"))[2:]
        slot = os.path.basename(dev)
        produttore, modello = nomi.get(slot, ("", ""))
        drv = os.path.basename(os.path.realpath(os.path.join(dev, "driver"))) if os.path.exists(os.path.join(dev, "driver")) else ""
        tra = re.findall(r"\[([^\]]+)\]", modello)
        chip = modello.split("[")[0].strip()
        nome = (tra[-1] if tra else modello) or trad("Dispositivo %s:%s") % (ven, prod)
        amd = produttore.startswith("Advanced Micro")
        marca = re.sub(r"(Advanced Micro Devices, Inc\. \[AMD/ATI\]|Advanced Micro Devices, Inc\. \[AMD\]|Corporation|Inc\.|Co\., Ltd\.?|Semiconductor)", "", produttore)
        marca = re.sub(r"\s+", " ", marca).strip(" ,")
        if amd:
            marca = "AMD"
        out.append({"bus": "pci", "id": "%s:%s" % (ven, prod), "classe": cls, "categoria": cat,
                    "nome": ("%s %s" % (marca, nome)).strip() if marca and marca.split()[0] not in nome else nome,
                    "chip": chip, "driver": [drv] if drv else [], "funziona": bool(drv)})
    for dev in sorted(glob.glob("/sys/bus/usb/devices/[0-9]*-*")):
        if ":" in os.path.basename(dev):
            continue
        if _leggi(os.path.join(dev, "bDeviceClass")) == "09":
            continue
        ven, prod = _leggi(os.path.join(dev, "idVendor")), _leggi(os.path.join(dev, "idProduct"))
        if not ven:
            continue
        fab, pro = _leggi(os.path.join(dev, "manufacturer")), _leggi(os.path.join(dev, "product"))
        nome = (" ".join(x for x in (fab, pro) if x) or trad("Dispositivo USB %s:%s") % (ven, prod)).strip()
        drv = sorted({os.path.basename(os.path.realpath(os.path.join(i, "driver")))
                      for i in glob.glob(os.path.join(dev, "*:*")) if os.path.exists(os.path.join(i, "driver"))})
        out.append({"bus": "usb", "id": "%s:%s" % (ven, prod), "classe": "", "categoria": _categoria_usb(dev, nome),
                    "nome": nome, "chip": "", "driver": drv, "funziona": bool(drv)})
    return out


# --------------------------------------------------------------------------- abbinamento
def _corrisponde(regola, d):
    q = regola.get("quando") or {}
    if not q:
        return False
    ven, prod = d["id"].split(":")
    if "pci" in q and (d["bus"] != "pci" or q["pci"] != ven):
        return False
    if "classe" in q and not d.get("classe", "").startswith(q["classe"]):
        return False
    if "chip" in q and not re.search(q["chip"], d.get("chip", "")):
        return False
    if q.get("senza_driver") and d["funziona"]:
        return False
    if "usb" in q:
        if d["bus"] != "usb":
            return False
        if not any(d["id"].startswith(x) for x in q["usb"]):
            if "categoria" not in q or d["categoria"] != q["categoria"]:
                return False
    elif "categoria" in q and d["categoria"] != q["categoria"]:
        return False
    return True


def regole_per(d):
    trovate = [r for r in REGOLE if _corrisponde(r, d)]
    # i rami vecchi NVIDIA sostituiscono quello nuovo
    tolte = {r["sostituisce"] for r in trovate if r.get("sostituisce")}
    return [r for r in trovate if r["id"] not in tolte]


def _cache_pacchetti(nomi, forza=False):
    """{nome: repo} per i pacchetti delle regole, dai repository attivi (in cache per un giorno)."""
    try:
        c = json.load(open(CACHE))
        if not forza and time.time() - c.get("t", 0) < 86400 and set(nomi) <= set(c.get("visti", [])):
            return c["repo"]
    except (OSError, ValueError, KeyError):
        pass
    repo = {}
    out = _esegui("dnf", "repoquery", "--quiet", "--latest-limit", "1", "--qf", "%{name}|%{repoid}\n", *nomi, timeout=120)
    for l in out.splitlines():
        if "|" in l:
            n, r = l.split("|", 1)
            repo.setdefault(n.strip(), r.strip())
    if not repo:                                  # senza rete: non lo si ricorda, o per un giorno non si proporrebbe niente
        return repo
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump({"t": time.time(), "visti": sorted(set(nomi)), "repo": repo}, open(CACHE, "w"))
    return repo


def proposta(regola, repo_pacchetti, gia, attivi):
    """La regola diventa una voce installabile: dove sta, se serve attivare una fonte, se è già installata."""
    pk = regola["pacchetti"]
    repo = next((repo_pacchetti[p] for p in pk if p in repo_pacchetti), "")
    fonte = None
    if not repo and regola.get("fonte"):
        f = FONTI[regola["fonte"]]
        if f["repo"] not in attivi:
            fonte = regola["fonte"]
    # fonte attiva ma elenchi non leggibili (primo avvio senza rete): si propone lo stesso
    disponibile = bool(repo) or bool(fonte) or (not repo_pacchetti and bool(regola.get("fonte")))
    tipo = regola["tipo"] if regola["tipo"] == "app" else (tipo_da_repo(repo) if repo else regola["tipo"])
    return {"id": regola["id"], "titolo": regola["titolo"], "tipo": tipo, "pacchetti": pk, "scambia": regola.get("scambia", ""), "spiega": regola.get("spiega", ""),
            "nota": regola.get("nota", ""), "repo": repo, "attivaFonte": fonte or "",
            "nomeFonte": FONTI[fonte]["nome"] if fonte else "", "installato": all(p in gia for p in pk),
            "disponibile": disponibile}


def panoramica():
    """Dispositivi con i loro consigli, per la finestra e per il controllo all'accesso."""
    disp = rileva()
    per = [(d, regole_per(d)) for d in disp]
    tutte = {r["id"]: r for _, rr in per for r in rr}
    nomi = sorted({p for r in tutte.values() for p in r["pacchetti"]})
    repo = _cache_pacchetti(nomi)
    gia = installati(nomi)
    attivi = repo_attivi()
    prop = {k: proposta(r, repo, gia, attivi) for k, r in tutte.items()}
    out = []
    for d, rr in per:
        d = dict(d)
        d["consigli"] = [prop[r["id"]] for r in rr]
        out.append(d)
    ordine = [trad("Scheda video"), "Wi-Fi", trad("Rete"), "Bluetooth", trad("Audio"), trad("Controller"), trad("Tastiere e mouse"), "Webcam",
              trad("Fotocamera"), trad("Stampante"), trad("Scanner"), trad("Archiviazione"), trad("Wireless"), trad("Sensori"), trad("Altro")]
    out.sort(key=lambda d: (ordine.index(d["categoria"]) if d["categoria"] in ordine else 99, d["nome"]))
    return out


def video_mancanti(pan):
    """Quello che serve per aprire ogni video su questo PC e non c'è ancora: lo installa il Benvenuto, tutto insieme."""
    visti = {c["id"]: c for d in pan for c in d["consigli"]
             if c["id"] in ("codec", "video-amd", "video-intel") and c["disponibile"] and not c["installato"]}
    return [visti[k] for k in sorted(visti)]


def importanti(pan):
    """Consigli che vale la pena segnalare da soli (all'accesso): driver mancanti, NVIDIA, Wi-Fi."""
    out = []
    for d in pan:
        for c in d["consigli"]:
            if c["installato"] or not c["disponibile"] or c["tipo"] == "app":
                continue
            if c["id"].startswith("nvidia") or c["id"] in ("broadcom-wl", "xone", "video-amd", "video-intel", "codec") or not d["funziona"]:
                out.append({"dispositivo": d["nome"], **c})
    return out


# --------------------------------------------------------------------------- ricerca a parole
# parole che non distinguono un dispositivo: servono alle regole (categorie), non per cercare pacchetti o dispositivi
GENERICHE_PAROLE = set("""il la lo le gli di da per con del della una uno un e o the and for with of
controller controllers wireless wifi wi-fi usb device dispositivo adapter adattatore ultimate pro mini plus max edition
gamepad joypad mouse tastiera keyboard audio stampante printer scanner bluetooth cuffie headset webcam camera driver
nuovo nuova modello serie series version versione gaming gioco giochi wired cavo dongle ricevitore receiver xyz""".split())
PAROLE_HW = re.compile(r"driver|udev|firmware|kmod|akmod|kernel|module|modul|controller|gamepad|joystick|printer|stampant|scanner|"
                       r"wifi|wireless|bluetooth|device|hardware|mouse|keyboard|tastier|headset|webcam|camera|sensor|fingerprint|"
                       r"rgb|led|wheel|tablet|razer|logitech|support for|per i |input", re.I)


def _parole(testo):
    t = testo.lower()
    return t, [w for w in re.findall(r"[a-z0-9][a-z0-9\-+]{1,}", t) if w not in GENERICHE_PAROLE and not re.fullmatch(r"v?\d{1,2}", w)]


def cerca_copr(parola, timeout=20):
    try:
        u = "https://copr.fedorainfracloud.org/api_3/project/search?" + urllib.parse.urlencode({"query": parola})
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "MochaOS-Driver"}), timeout=timeout) as r:
            dati = json.load(r)
    except Exception:
        return []
    out = []
    for i in (dati.get("items") or [])[:6]:
        nome = i.get("full_name") or ""
        if not nome or "/" not in nome:
            continue
        out.append({"id": "copr:" + nome, "titolo": nome.split("/", 1)[1], "tipo": "comunita",
                    "spiega": re.sub(r"\s+", " ", (i.get("description") or "").strip())[:220],
                    "nota": trad("Progetto Copr di %s: nessuno lo controlla per te. Installalo solo se ti fidi.") % nome.split("/")[0].lstrip("@"),
                    "copr": nome, "pacchetti": [], "repo": "copr:" + nome, "attivaFonte": "", "nomeFonte": "",
                    "installato": False, "disponibile": True,
                    "link": "https://copr.fedorainfracloud.org/coprs/%s/" % nome.lstrip("@").replace("@", "g/")})
    return out


def cerca_pacchetti(parole):
    """Pacchetti dei repository attivi con la parola nel nome (niente -devel, -debuginfo…)."""
    trovati = {}
    pat = ["*%s*" % w for w in parole if len(w) >= 3][:4]
    if not pat:
        return []
    out = _esegui("dnf", "repoquery", "--quiet", "--latest-limit", "1", "--qf", "%{name}|%{repoid}|%{summary}\n", *pat, timeout=90)
    for l in out.splitlines():
        p = l.split("|", 2)
        if len(p) < 3 or re.search(r"-(devel|debuginfo|debugsource|doc|docs|static|tests?|libs)$", p[0]):
            continue
        if not PAROLE_HW.search(p[0] + " " + p[2]):        # solo pacchetti che parlano di hardware
            continue
        if not any(re.search(r"(^|[-_.])%s" % re.escape(w), p[0].lower()) for w in parole):
            continue                                        # «rtx» non deve trovare «kpartx»
        trovati.setdefault(p[0], p)
    gia = installati(list(trovati))
    res = []
    for n, r, s in list(trovati.values())[:12]:
        res.append({"id": "pk:" + n, "titolo": n, "tipo": tipo_da_repo(r), "spiega": s, "nota": "", "pacchetti": [n],
                    "repo": r, "attivaFonte": "", "nomeFonte": "", "installato": n in gia, "disponibile": True})
    return res


def cerca(testo, copr=True):
    """Ricerca a parole: {"gruppi": [{tipo, titolo, voci}], "dispositivi": [...]} ."""
    t, parole = _parole(testo)
    if not parole:
        return {"gruppi": [], "dispositivi": []}
    voci = []
    # 1. regole che parlano di questo (marche, categorie)
    regole = [r for r in REGOLE if any(k in t for k in r["parole"])]
    tolte = {r["sostituisce"] for r in regole if r.get("sostituisce")} if any(
        k in t for r in regole if r.get("sostituisce") for k in r["parole"]) else set()
    regole = [r for r in regole if r["id"] not in tolte]
    nomi = sorted({p for r in regole for p in r["pacchetti"]})
    repo = _cache_pacchetti(nomi) if nomi else {}
    gia, attivi = installati(nomi), repo_attivi()
    voci += [proposta(r, repo, gia, attivi) for r in regole]
    # 2. dispositivi collegati che corrispondono: ti dico se funzionano già
    disp = [d for d in rileva() if any(w in d["nome"].lower() for w in parole if len(w) >= 3)]
    for d in disp:
        if d["funziona"]:
            voci.insert(0, {"id": "ok:" + d["id"], "titolo": d["nome"], "tipo": "funziona",
                            "spiega": trad("Collegato e già riconosciuto (driver: %s).") % ", ".join(d["driver"]),
                            "nota": "", "pacchetti": [], "installato": True, "disponibile": False})
    # 3. pacchetti col nome giusto, 4. firmware, 5. Copr
    visti = {p for v in voci for p in v.get("pacchetti", [])}
    famiglie = [re.sub(r"^(akmod|kmod)-|-cuda$", "", p) for p in visti]
    for v in cerca_pacchetti(parole):
        n = v["pacchetti"][0]
        if n in visti or n.startswith("kmod-"):
            continue
        if any(re.match(r"^(a?kmod-|xorg-x11-drv-)?%s" % re.escape(f), n) for f in famiglie if f):
            continue                    # varianti tecniche di un driver già proposto dalle regole
        voci.append(v)
    voci += firmware(parole)
    if copr:
        if parole:
            voci += cerca_copr(parole[0])         # la prima parola distintiva: di solito la marca
    gruppi = []
    for tipo, titolo in TIPI:
        g = [v for v in voci if v["tipo"] == tipo]
        if g:
            gruppi.append({"tipo": tipo, "titolo": titolo, "voci": g})
    return {"gruppi": gruppi, "dispositivi": disp}


def firmware(parole=None):
    """Aggiornamenti firmware disponibili (fwupd), facoltativamente filtrati per parola."""
    try:
        dati = json.loads(_esegui("fwupdmgr", "get-updates", "--json", timeout=40) or "{}")
    except ValueError:
        return []
    out = []
    for d in dati.get("Devices", []):
        nome = d.get("Name") or ""
        if parole and not any(w in nome.lower() for w in parole):
            continue
        rel = (d.get("Releases") or [{}])[0]
        out.append({"id": "fw:" + (d.get("DeviceId") or nome), "titolo": nome, "tipo": "firmware",
                    "spiega": trad("Versione %s → %s. %s") % (d.get("Version", "?"), rel.get("Version", "?"), (rel.get("Summary") or "")),
                    "nota": trad("Non scollegare il dispositivo durante l'aggiornamento."), "pacchetti": [], "fw": d.get("DeviceId", ""),
                    "installato": False, "disponibile": True})
    return out


# --------------------------------------------------------------------------- installazione
def comando_installa(voce, codice_mok=""):
    """Lo script da eseguire con pkexec (passa dalla finestra password di Mocha).
    codice_mok: con l'avvio sicuro, il codice (solo cifre) da riscrivere al riavvio per autorizzare il driver."""
    passi = ["set -e"]
    if voce.get("attivaFonte"):
        passi.append(FONTI[voce["attivaFonte"]]["attiva"])
    if voce.get("copr"):
        proprietario, progetto = voce["copr"].split("/", 1)
        if proprietario.startswith("@"):
            proprietario = "group_" + proprietario[1:]
        rid = "copr:copr.fedorainfracloud.org:%s:%s" % (proprietario, progetto)
        passi.append("dnf copr enable -y %s" % _q(voce["copr"]))
        # i nomi dei pacchetti non si sanno prima: si installano quelli del progetto (senza -devel, -debug…)
        passi.append("pk=$(dnf repoquery --quiet --repo %s --qf '%%{name}\\n' | grep -vE -- '-(devel|debuginfo|debugsource|doc|docs|static)$' | sort -u)"
                     % _q(rid))
        passi.append('[ -n "$pk" ] || { echo %s; exit 3; }' % _q(trad("Il progetto non ha pacchetti per questa versione di Fedora")))
        passi.append("dnf install -y $pk")
    if voce.get("scambia") and voce.get("pacchetti"):
        # sostituisce la versione di Fedora (es. mesa-va-drivers → …-freeworld), come indica RPM Fusion
        passi.append("if rpm -q %s >/dev/null 2>&1; then dnf swap -y %s %s; else dnf install -y %s; fi"
                     % (_q(voce["scambia"]), _q(voce["scambia"]), _q(voce["pacchetti"][0]), _q(voce["pacchetti"][0])))
    elif voce.get("pacchetti"):
        passi.append("dnf install -y %s" % " ".join(_q(p) for p in voce["pacchetti"]))
    if voce.get("id", "").startswith("nvidia"):
        # con l'avvio sicuro serve una chiave registrata: il codice si riscrive nella schermata blu al riavvio
        if codice_mok:
            k = "/etc/pki/akmods/certs/public_key.der"
            passi.append(
                "if mokutil --sb-state 2>/dev/null | grep -qi enabled; then\n"
                "  kmodgenca -a >/dev/null 2>&1 || true\n"
                "  if ! mokutil --test-key %s 2>&1 | grep -qi 'already enrolled'; then\n"
                "    h=$(mktemp); mokutil --generate-hash=%s > \"$h\" && mokutil --import %s --hash-file \"$h\"; rm -f \"$h\"\n"
                "    echo MOCHAOS_MOK_DA_CONFERMARE\n"
                "  fi\n"
                "fi" % (k, _q(codice_mok), k))
        # il modulo si prepara dopo la chiave, così nasce già firmato
        passi.append("akmods --force >/dev/null 2>&1 || true")
    return "\n".join(passi)


def comando_installa_tutti(voci):
    """Più voci con una sola richiesta di password."""
    return "\n".join(comando_installa(v) for v in voci)


def _q(s):
    return "'" + str(s).replace("'", "'\\''") + "'"


# --------------------------------------------------------------------------- controllo all'accesso
def controlla():
    """All'accesso: avvisa una volta sola per ogni consiglio importante non ancora visto."""
    try:
        visti = set(json.load(open(STATO)).get("avvisati", []))
    except (OSError, ValueError):
        visti = set()
    nuovi = [c for c in importanti(panoramica()) if c["id"] not in visti]
    if not nuovi:
        return 0
    titolo = trad("Driver consigliato") if len(nuovi) == 1 else trad("%d driver consigliati") % len(nuovi)
    corpo = "; ".join("%s: %s" % (c["dispositivo"], c["titolo"]) for c in nuovi[:3])
    if len(nuovi) == 1:                        # uno solo: prima che cosa, poi per quale dispositivo
        titolo, corpo = nuovi[0]["titolo"], trad("Consigliato per ") + nuovi[0]["dispositivo"]
    p = subprocess.Popen(["notify-send", "-a", "Mocha OS", "-i", "mochaglass-driver", "-A", "apri=" + trad("Apri Driver"), titolo, corpo],
                         stdout=subprocess.PIPE, text=True)
    # l'avviso è partito: non lo ripeto ai prossimi accessi (Driver resta nel menu per rivederlo)
    os.makedirs(os.path.dirname(STATO), exist_ok=True)
    json.dump({"avvisati": sorted(visti | {c["id"] for c in nuovi})}, open(STATO, "w"))
    try:
        scelta = (p.communicate(timeout=600)[0] or "").strip()
    except subprocess.TimeoutExpired:            # nessuna risposta (es. Non disturbare): resta nello storico
        p.kill()
        scelta = ""
    if scelta == "apri":
        subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mt.py"), "driver"],
                         start_new_session=True)
    return 0


# --------------------------------------------------------------------------- finestra
def main(cmd, args):
    if "--controlla" in args:
        return controlla()
    if "--elenco" in args:
        for d in panoramica():
            print("%-16s %-9s %-45s %s" % (d["categoria"], d["id"], d["nome"][:45], ", ".join(d["driver"]) or trad("SENZA DRIVER")))
            for c in d["consigli"]:
                print("    → [%s] %s %s%s" % (c["tipo"], c["titolo"], trad("(installato)") if c["installato"] else "",
                                             trad(" (serve %s)") % c["nomeFonte"] if c["attivaFonte"] else ""))
        return 0
    if "--cerca" in args:
        r = cerca(" ".join(a for a in args if a != "--cerca"), copr="--senza-copr" not in args)
        for g in r["gruppi"]:
            print("== " + g["titolo"])
            for v in g["voci"]:
                print("   %s%s — %s" % (v["titolo"], " (installato)" if v.get("installato") else "", v["spiega"][:90]))
        return 0

    import threading
    from PySide6.QtCore import QObject, Signal, Slot
    import core

    class Api(QObject):
        pronto = Signal("QVariantList")
        risultati = Signal(str, "QVariantMap")
        riga = Signal(str)
        finito = Signal(bool, str)

        @Slot()
        def carica(self):
            threading.Thread(target=lambda: self.pronto.emit(panoramica()), daemon=True).start()

        @Slot(str)
        def cerca(self, testo):
            def lavora():
                self.risultati.emit(testo, cerca(testo, copr=False))      # subito, senza la rete
                self.risultati.emit(testo, cerca(testo, copr=True))       # poi anche Copr (più lento)
            threading.Thread(target=lavora, daemon=True).start()

        @Slot("QVariantMap")
        def installa(self, voce):
            def lavora():
                if voce.get("fw"):
                    cmdl = ["fwupdmgr", "update", "-y", "--no-reboot-check", voce["fw"]]
                else:
                    import secrets
                    codice = "".join(secrets.choice("0123456789") for _ in range(8))
                    cmdl = ["pkexec", "/bin/bash", "-c", comando_installa(voce, codice)]
                mok = False
                try:
                    p = subprocess.Popen(cmdl, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    for l in p.stdout:
                        l = l.strip()
                        if l == "MOCHAOS_MOK_DA_CONFERMARE":
                            mok = True
                        elif l:
                            self.riga.emit(l[:160])
                    ok = p.wait() == 0
                except OSError as e:
                    ok = False
                    self.riga.emit(str(e))
                if ok and mok:
                    msg = (trad("Installato. Aspetta 5 minuti e riavvia. Al riavvio compare una schermata blu: scegli «Enroll MOK», "
                           "poi «Continue», «Yes» e scrivi questo codice: %s (segnatelo ora). Infine «Reboot».") % codice)
                elif ok:
                    msg = voce.get("nota") or trad("Installato. Se il dispositivo non risponde, scollegalo e ricollegalo.")
                elif p.returncode in (126, 127):
                    msg = trad("Annullato: serve la password.")
                else:
                    msg = trad("Non è andata: guarda le righe qui sopra.")
                self.finito.emit(ok, msg)
            threading.Thread(target=lavora, daemon=True).start()

        @Slot(str)
        def apri(self, url):
            subprocess.Popen(["xdg-open", url], start_new_session=True)

        @Slot(result=str)
        def accento(self):
            return core.accent()

    testo = " ".join(a for a in args if not a.startswith("--")).strip()
    return core.run("Driver", Api(), props={"cercaIniziale": testo})


if __name__ == "__main__":
    sys.exit(main("driver", sys.argv[1:]))
