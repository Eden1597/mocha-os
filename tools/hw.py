"""Mocha OS: schede video, uso e temperature, per qualsiasi marca (AMD, Intel, NVIDIA).

Prima Mocha leggeva solo i dati di AMD: su Intel e NVIDIA l'uso della grafica risultava 0%
e le temperature mancavano. Qui ogni lettura dice «non disponibile» (None) invece di inventare.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

MARCHE = {"0x1002": "amd", "0x8086": "intel", "0x10de": "nvidia"}
NOMI_MARCA = {"amd": "AMD", "intel": "Intel", "nvidia": "NVIDIA"}


def _leggi(p):
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return ""


def _esegui(*cmd, timeout=4):
    if not shutil.which(cmd[0]):
        return ""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def pulisci_nome(riga):
    """«Advanced Micro Devices, Inc. [AMD/ATI] HawkPoint1 [Radeon 760M / 780M Graphics] (rev c5)» → «AMD Radeon 760M / 780M Graphics»."""
    g = re.sub(r"^.*?: ", "", riga)
    g = re.sub(r"\s*\(rev [^)]*\)$", "", g)
    marca = ""
    if re.match(r"Advanced Micro Devices|AMD", g):
        marca = "AMD"
    elif g.startswith("NVIDIA"):
        marca = "NVIDIA"
    elif g.startswith("Intel"):
        marca = "Intel"
    g = re.sub(r"Advanced Micro Devices, Inc\. \[AMD/ATI\]\s*|NVIDIA Corporation\s*|Intel Corporation\s*", "", g)
    tra = re.findall(r"\[([^\]]+)\]", g)
    nome = tra[-1] if tra else g
    return ("%s %s" % (marca, nome)).strip() if marca and not nome.startswith(marca) else nome.strip()


def schede():
    """Le schede video: [{marca, nome, driver, slot, card}], prima quella che disegna lo schermo."""
    out = []
    viste = set()
    for card in sorted(glob.glob("/sys/class/drm/card[0-9]*")):
        if "-" in os.path.basename(card):
            continue
        dev = os.path.realpath(os.path.join(card, "device"))
        if dev in viste:
            continue
        viste.add(dev)
        slot = os.path.basename(dev)
        marca = MARCHE.get(_leggi(os.path.join(dev, "vendor")), "altro")
        drv = os.path.basename(os.path.realpath(os.path.join(dev, "driver"))) if os.path.exists(os.path.join(dev, "driver")) else ""
        riga = _esegui("lspci", "-s", slot).strip()
        out.append({"marca": marca, "nome": pulisci_nome(riga) if riga else NOMI_MARCA.get(marca, trad("Scheda video")),
                    "driver": drv, "slot": slot, "card": os.path.basename(card),
                    "avvio": _leggi(os.path.join(dev, "boot_vga")) == "1"})
    out.sort(key=lambda s: not s["avvio"])
    return out


def nomi_schede():
    return " + ".join(s["nome"] for s in schede()) or ""


def uso_grafica():
    """Percentuale di lavoro della scheda video, o None se il driver non lo dice."""
    for s in schede():
        v = _leggi("/sys/class/drm/%s/device/gpu_busy_percent" % s["card"])      # AMD
        if v.isdigit():
            return int(v)
        if s["driver"] == "nvidia":
            v = _esegui("nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits").strip().split("\n")[0]
            if v.strip().isdigit():
                return int(v)
    return None


CHIP_CPU = ("k10temp", "zenpower", "coretemp", "cpu_thermal", "acpitz")
CHIP_GPU = ("amdgpu", "nouveau", "radeon", "i915", "xe")


def temperature():
    """{"Processore": 52.0, "Scheda video": 48.0} con quello che si riesce a leggere."""
    t = {}
    try:
        dati = json.loads(_esegui("sensors", "-A", "-j") or "{}")
    except ValueError:
        dati = {}
    for chip, vals in dati.items():
        nome = chip.split("-")[0]
        dove = trad("Processore") if nome in CHIP_CPU else trad("Scheda video") if nome in CHIP_GPU else None
        if not dove or dove in t:
            continue
        for v in vals.values():
            if not isinstance(v, dict):
                continue
            for k, x in v.items():
                if k.startswith("temp") and k.endswith("_input") and isinstance(x, (int, float)) and 0 < x < 130:
                    t[dove] = float(x)
                    break
            if dove in t:
                break
    if trad("Scheda video") not in t and any(s["driver"] == "nvidia" for s in schede()):
        v = _esegui("nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits").strip().split("\n")[0]
        if v.strip().isdigit():
            t[trad("Scheda video")] = float(v)
    return t


AIUTANTE_GRAFICA = "/usr/local/sbin/mochaos-grafica"
GIB = 1024 ** 3


def _cmdline_pagine(testo=None):
    """Il limite scelto all'avvio (ttm.pages_limit, in pagine da 4 KB), o None se è quello del kernel."""
    if testo is None:
        testo = _leggi("/proc/cmdline")
    m = re.search(r"(?:^|\s)ttm\.pages_limit=(\d+)", testo)
    return int(m.group(1)) if m else None


def memoria_grafica():
    """Come la grafica usa la RAM, e se il limite si può regolare.
    tipo: «integrata» (AMD: riserva fissa dal BIOS + condivisa fino al limite, regolabile),
          «integrata-intel» (usa la RAM quanto serve, niente da regolare), «dedicata» (ha memoria sua), «" (sconosciuta)."""
    ram = 0
    for l in _leggi("/proc/meminfo").splitlines():
        if l.startswith("MemTotal"):
            ram = int(l.split()[1]) * 1024
    out = {"tipo": "", "ram": ram, "riservata": 0, "condivisa": 0, "inUso": 0, "nome": "",
           "personalizzato": _cmdline_pagine() is not None, "regolabile": False, "attivo": os.path.exists(AIUTANTE_GRAFICA),
           "minimo": 2, "massimo": max(2, int(ram / GIB) - 4), "meta": int(ram / GIB / 2)}
    for s in schede():
        d = "/sys/class/drm/%s/device/" % s["card"]
        vram = _leggi(d + "mem_info_vram_total")
        if s["driver"] == "amdgpu" and vram.isdigit():
            vram = int(vram)
            uso = sum(int(_leggi(d + f) or 0) for f in ("mem_info_vram_used", "mem_info_gtt_used"))
            gtt = int(_leggi(d + "mem_info_gtt_total") or 0)
            if vram <= 4 * GIB:              # APU: la «VRAM» è solo la riserva del BIOS
                out.update(tipo="integrata", riservata=vram, condivisa=gtt, inUso=uso, nome=s["nome"], regolabile=True)
                return out
            out.update(tipo="dedicata", riservata=vram, nome=s["nome"])
            return out
        if s["marca"] == "nvidia":
            v = _esegui("nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits").strip().split("\n")[0].strip()
            out.update(tipo="dedicata", riservata=int(v) * 1024 * 1024 if v.isdigit() else 0, nome=s["nome"])
            return out
        if s["marca"] == "intel":
            out.update(tipo="integrata-intel", nome=s["nome"])
            return out
    return out
