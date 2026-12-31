"""Riporta i nomi dei filesystem alla forma che Calamares si aspetta e, con UEFI, segna /boot come tale.

kpmcore 26 restituisce i nomi da mostrare («Btrfs», «Linux Swap»), mentre mount, fstab, grubcfg e bootloader
confrontano quelli di sistema («btrfs», «linuxswap»): senza questo passaggio il sistema installato non si avvia.

Senza il codice di /boot, systemd mette le voci dei kernel nella partizione EFI. Vale solo per GPT: in partition.conf
finirebbe anche nelle tabelle MBR dei PC con BIOS, che non partirebbero.
"""
import subprocess

import libcalamares

BOOT = "BC13C2FF-59E6-4262-A352-B275FD6F7172"


NOME = {"it": "Controllo il disco", "en": "Checking the disk", "es": "Comprobando el disco", "de": "Laufwerk wird geprüft",
        "fr": "Vérification du disque", "pt": "Verificando o disco"}


def pretty_name():
    return next((NOME[c] for c in libcalamares.utils.gettext_languages() if c in NOME), NOME["en"])


def di_sistema(nome):
    n = nome.lower().replace(" ", "").replace("-", "")
    return "linuxswap" if "swap" in n else n


def segna_boot(dispositivo):
    r = subprocess.run(["lsblk", "-dnro", "PKNAME,PARTN,PTTYPE", dispositivo], capture_output=True, text=True)
    campi = r.stdout.split()
    if len(campi) == 3 and campi[2] == "gpt":
        r = subprocess.run(["sfdisk", "--part-type", "/dev/" + campi[0], campi[1], BOOT], capture_output=True, text=True)
        subprocess.run(["udevadm", "settle"], check=False)
    if r.returncode:
        libcalamares.utils.warning("mochafs: /boot non segnata: " + r.stderr)


def run():
    partizioni = libcalamares.globalstorage.value("partitions") or []
    for p in partizioni:
        p["fs"] = di_sistema(p.get("fs") or "")
        libcalamares.utils.debug("mochafs: {} {} {}".format(p.get("device"), p.get("mountPoint"), p["fs"]))
        if p.get("mountPoint") == "/boot":
            segna_boot(p.get("device"))
    libcalamares.globalstorage.insert("partitions", partizioni)
    return None
