"""Rende avviabile il disco: kernel, menu di avvio, voce nel firmware. Poi toglie ciò che serviva solo alla ISO.

Sostituisce i passaggi «dracut», «grubcfg» e «bootloader» di Calamares, che su Fedora 45 non bastano:
il menu resterebbe quello dell'immagine di costruzione, con gli UUID di un disco che non esiste più.
"""
import glob
import os
import shutil
import subprocess

import libcalamares
from libcalamares.utils import debug, target_env_process_output, warning

VIDEO = {"amdgpu", "i915", "xe", "nouveau"}
SOLO_ISO = (("calamares", "calamares-libs"), ("livesys-scripts",), ("dracut-live",))
FILE_ISO = ("usr/libexec/mocha-live", "usr/libexec/mocha-installa", "etc/systemd/system/mocha-live.service",
            "etc/systemd/system/multi-user.target.wants/mocha-live.service", "etc/sysconfig/livesys")
CARTELLE_ISO = ("usr/share/calamares", "etc/calamares", "usr/lib64/calamares")


# italiano, inglese, spagnolo, tedesco, francese, portoghese
CODICI = ("it", "en", "es", "de", "fr", "pt")
FRASI = (
    ("Preparo l'avvio: ci vuole circa un minuto", "Preparing startup: it takes about a minute", "Preparando el arranque: tarda un minuto más o menos",
     "Der Start wird vorbereitet: Das dauert etwa eine Minute", "Préparation du démarrage : environ une minute", "Preparando a inicialização: leva cerca de um minuto"),
    ("Avvio non preparato", "Startup not prepared", "Arranque no preparado",
     "Start nicht vorbereitet", "Démarrage non préparé", "Inicialização não preparada"),
    ("nessuna voce nel menu di avvio", "there are no entries in the boot menu", "no hay ninguna entrada en el menú de arranque",
     "das Startmenü hat keine Einträge", "aucune entrée dans le menu de démarrage", "não há entradas no menu de inicialização"),
    ("{} punta al disco sbagliato", "{} points to the wrong disk", "{} apunta al disco equivocado",
     "{} zeigt auf das falsche Laufwerk", "{} pointe vers le mauvais disque", "{} aponta para o disco errado"),
    ("manca {}", "{} is missing", "falta {}", "{} fehlt", "il manque {}", "falta {}"),
    ("menu di avvio vuoto", "the boot menu is empty", "el menú de arranque está vacío",
     "das Startmenü ist leer", "le menu de démarrage est vide", "o menu de inicialização está vazio"),
    ("il firmware cerca il menu sul disco sbagliato", "the firmware looks for the menu on the wrong disk", "el firmware busca el menú en el disco equivocado",
     "die Firmware sucht das Menü auf dem falschen Laufwerk", "le firmware cherche le menu sur le mauvais disque", "o firmware procura o menu no disco errado"),
)


def trad(testo):
    """La frase nella lingua scelta nell'installatore; per le lingue che Mocha OS non ha, in inglese."""
    n = next((CODICI.index(c) for c in libcalamares.utils.gettext_languages() if c in CODICI), 1)
    return next(r[n] for r in FRASI if r[0] == testo)


def pretty_name():
    return trad("Preparo l'avvio: ci vuole circa un minuto")


def leggi(*comando):
    return subprocess.run(comando, capture_output=True, text=True, check=True).stdout.strip()


def scrivi(radice, percorso, testo):
    p = os.path.join(radice, percorso)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(testo)


def opzioni_kernel(radice, partizioni):
    voci = ["root=UUID=" + leggi("findmnt", "-no", "UUID", radice), "ro"]
    sotto = leggi("findmnt", "-no", "FSROOT", radice).strip("/")
    if sotto:
        voci.append("rootflags=subvol=" + sotto)
    for p in partizioni:
        if p.get("luksUuid") and p.get("mountPoint") == "/":
            voci.append("rd.luks.uuid=luks-" + p["luksUuid"])
    return " ".join(voci + ["rhgb", "quiet"])


def tastiera_console(radice):
    """La console di Fedora 45 legge la tastiera da qui: KEYMAP da solo non le basta."""
    tasti = libcalamares.globalstorage.value("keyboardLayout")
    p = os.path.join(radice, "etc/vconsole.conf")
    righe = [r for r in open(p).read().splitlines() if not r.startswith("XKB")] if os.path.exists(p) else []
    if tasti:
        righe.append('XKBLAYOUT="{}"'.format(tasti))
        if libcalamares.globalstorage.value("keyboardVariant"):
            righe.append('XKBVARIANT="{}"'.format(libcalamares.globalstorage.value("keyboardVariant")))
    scrivi(radice, "etc/vconsole.conf", "\n".join(righe) + "\n")


def driver_video():
    trovati = {os.path.basename(os.path.realpath(d)) for d in glob.glob("/sys/class/drm/card[0-9]*/device/driver")}
    return sorted(trovati & VIDEO)


def menu(radice):
    """Impostazioni del menu, tema compreso."""
    tema = os.path.join(radice, "usr/share/mochaos/avvio/grub/mochaglass")
    righe = ['GRUB_TIMEOUT=5', 'GRUB_TIMEOUT_STYLE="menu"', 'GRUB_DISTRIBUTOR="Mocha OS"', 'GRUB_DEFAULT=saved',
             'GRUB_DISABLE_SUBMENU=true', 'GRUB_DISABLE_RECOVERY="true"', 'GRUB_DISABLE_OS_PROBER=false',
             'GRUB_CMDLINE_LINUX="rhgb quiet"', 'GRUB_ENABLE_BLSCFG=true']
    if os.path.isdir(tema):
        shutil.copytree(tema, os.path.join(radice, "boot/grub2/themes/mochaglass"), dirs_exist_ok=True)
        righe += ['GRUB_THEME="/boot/grub2/themes/mochaglass/theme.txt"', 'GRUB_TERMINAL_OUTPUT="gfxterm"',
                  'GRUB_GFXMODE="2560x1440,1920x1080,auto"', 'GRUB_GFXPAYLOAD_LINUX="keep"']
    scrivi(radice, "etc/default/grub", "\n".join(righe) + "\n")


def voce_firmware(radice):
    dispositivo = leggi("findmnt", "-no", "SOURCE", os.path.join(radice, "boot/efi"))
    disco, numero = leggi("lsblk", "-dnro", "PKNAME,PARTN", dispositivo).split()
    for riga in leggi("efibootmgr").splitlines():          # una installazione precedente
        if riga.startswith("Boot0") and " Mocha OS" in riga:
            subprocess.run(["efibootmgr", "-q", "-b", riga[4:8], "-B"], check=False)
    # se il firmware non accetta la voce, si parte lo stesso da EFI/BOOT
    r = subprocess.run(["efibootmgr", "-q", "-c", "-d", "/dev/" + disco, "-p", numero, "-L", "Mocha OS",
                        "-l", r"\EFI\fedora\shimx64.efi"], capture_output=True, text=True)
    if r.returncode:
        warning("efibootmgr: " + r.stderr)


def togli_iso(radice):
    for pacchetti in SOLO_ISO:
        try:
            target_env_process_output(["rpm", "-e", *pacchetti])
        except subprocess.CalledProcessError as e:
            warning("{} resta installato: {}".format(" ".join(pacchetti), e.output))
    for f in FILE_ISO:
        p = os.path.join(radice, f)
        if os.path.lexists(p):
            os.remove(p)
    for d in CARTELLE_ISO:
        shutil.rmtree(os.path.join(radice, d), ignore_errors=True)


def controlla(radice, efi):
    """Meglio dirlo adesso che al riavvio."""
    uuid = "root=UUID=" + leggi("findmnt", "-no", "UUID", radice)
    voci = glob.glob(os.path.join(radice, "boot/loader/entries/*.conf"))
    if not voci:
        return trad("nessuna voce nel menu di avvio")
    for v in voci:
        testo = open(v).read()
        if uuid not in testo:
            return trad("{} punta al disco sbagliato").format(os.path.basename(v))
        for riga in testo.splitlines():
            if riga.startswith(("linux ", "initrd ")):
                nome = os.path.basename(riga.split()[1])
                if not os.path.exists(os.path.join(radice, "boot", nome)):
                    return trad("manca {}").format("/boot/" + nome)
    if os.path.getsize(os.path.join(radice, "boot/grub2/grub.cfg")) < 1000:
        return trad("menu di avvio vuoto")
    if efi:
        boot = leggi("findmnt", "-no", "UUID", "-T", os.path.join(radice, "boot"))
        if boot not in open(os.path.join(radice, "boot/efi/EFI/fedora/grub.cfg")).read():
            return trad("il firmware cerca il menu sul disco sbagliato")
    return None


def run():
    radice = libcalamares.globalstorage.value("rootMountPoint")
    partizioni = libcalamares.globalstorage.value("partitions") or []
    efi = libcalamares.globalstorage.value("firmwareType") == "efi"
    avanza = libcalamares.job.setprogress
    try:
        # via le voci e le immagini create quando si costruiva la ISO
        for modello in ("loader/entries/*.conf", "initramfs-*", "vmlinuz-0-rescue-*", "grub2/grub.cfg"):
            for f in glob.glob(os.path.join(radice, "boot", modello)):
                os.remove(f)
        menu(radice)
        tastiera_console(radice)
        opzioni = opzioni_kernel(radice, partizioni)
        debug("mochaboot: " + opzioni)
        scrivi(radice, "etc/kernel/cmdline", opzioni + "\n")
        video = driver_video()
        if video:
            scrivi(radice, "etc/dracut.conf.d/mochaos-grafica.conf",
                   '# Mocha OS: driver video subito, così la schermata di avvio non si interrompe\nadd_drivers+=" {} "\n'.format(" ".join(video)))
        avanza(0.05)
        togli_iso(radice)
        avanza(0.15)

        if efi:
            target_env_process_output(["gen_grub_cfgstub", "/boot/grub2", "/boot/efi/EFI/fedora"])
            voce_firmware(radice)
        else:
            disco = libcalamares.globalstorage.value("bootLoader")["installPath"]
            target_env_process_output(["grub2-install", "--target=i386-pc", "--recheck", disco])

        # menu di avvio e schermate nella lingua scelta: prima delle voci e dell'immagine di avvio
        lingua = "/usr/libexec/mochaos-login-sync"
        if os.path.exists(radice + lingua):
            try:
                target_env_process_output([lingua])
            except subprocess.CalledProcessError as e:
                warning("la lingua dell'avvio resta quella di partenza: {}".format(e.output))
        kernel = sorted(os.path.dirname(k) for k in glob.glob(os.path.join(radice, "usr/lib/modules/*/vmlinuz")))
        for n, k in enumerate(kernel):
            avanza(0.2 + 0.6 * n / len(kernel))
            versione = os.path.basename(k)
            target_env_process_output(["kernel-install", "add", versione, "/lib/modules/{}/vmlinuz".format(versione)])
        avanza(0.85)
        nomi = "/etc/kernel/install.d/99-mochaos.install"      # «Mocha OS (ripristino)» al posto del codice lungo
        if os.path.exists(radice + nomi):
            target_env_process_output([nomi, "add", "0-rescue"])
        target_env_process_output(["grub2-mkconfig", "-o", "/boot/grub2/grub.cfg"])
        avanza(0.95)
        # i file scritti dall'installatore non hanno ancora le etichette di SELinux
        target_env_process_output(["setfiles", "-F", "-e", "/boot/efi", "/etc/selinux/targeted/contexts/files/file_contexts",
                                   "/etc", "/boot", "/home", "/root", "/var"])
        problema = controlla(radice, efi)
    except subprocess.CalledProcessError as e:
        return (trad("Avvio non preparato"), "{}\n{}\n{}".format(e.cmd, e.output or "", e.stderr or ""))
    except (OSError, ValueError, TypeError, KeyError) as e:
        return (trad("Avvio non preparato"), repr(e))
    if problema:
        return (trad("Avvio non preparato"), problema)
    return None
