#!/usr/bin/python3
"""Il menu di avvio della chiavetta. Prima si sceglie la lingua, poi che cosa fare: la lingua vale anche per la sessione
di prova e per l'installatore (la legge mocha-live.sh dalla riga di avvio). Scrive grub2-efi.cfg, grub2-bios.cfg e i temi.

  python3 genera.py               riscrive i file (si fa a mano, poi si salvano)
  python3 genera.py --temi DEST   costruisci.sh: un tema per lingua accanto a quello di partenza
"""
import os
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
TEMA = os.path.join(QUI, "../avvio/grub/mochaglass/theme.txt")
CONTO = "Si avvia da solo tra %d s"
SCEGLI = "Scegli cosa avviare"
TASTI = "↑ ↓  scegli    ·    Invio  avvia    ·    E  modifica    ·    C  console"
# la prima è quella che parte da sola. Codice, nome, lingua del sistema, poi le frasi
LINGUE = (
    ("en", "English", "en_US", "Try or install @PRODUCT@", "Black screen? Use basic graphics", "Check the USB stick, then start",
     "Firmware settings (UEFI)", "Shut down", "Starts by itself in %d s", "Choose what to start",
     "↑ ↓  choose    ·    Enter  start    ·    E  edit    ·    C  console"),
    ("it", "Italiano", "it_IT", "Prova o installa @PRODUCT@", "Schermo nero? Usa la grafica semplice", "Controlla la chiavetta, poi avvia",
     "Impostazioni del firmware (UEFI)", "Spegni", CONTO, SCEGLI, TASTI),
    ("es", "Español", "es_ES", "Probar o instalar @PRODUCT@", "¿Pantalla en negro? Usa gráficos básicos", "Comprobar la memoria USB e iniciar",
     "Ajustes del firmware (UEFI)", "Apagar", "Se inicia solo en %d s", "Elige qué iniciar",
     "↑ ↓  elegir    ·    Intro  iniciar    ·    E  editar    ·    C  consola"),
    ("de", "Deutsch", "de_DE", "@PRODUCT@ testen oder installieren", "Schwarzer Bildschirm? Einfache Grafik", "USB-Stick prüfen, dann starten",
     "Firmware-Einstellungen (UEFI)", "Herunterfahren", "Startet von selbst in %d s", "Wähle, was gestartet wird",
     "↑ ↓  wählen    ·    Enter  starten    ·    E  bearbeiten    ·    C  Konsole"),
    ("fr", "Français", "fr_FR", "Essayer ou installer @PRODUCT@", "Écran noir ? Graphismes simples", "Vérifier la clé USB, puis démarrer",
     "Réglages du firmware (UEFI)", "Éteindre", "Démarre tout seul dans %d s", "Choisissez quoi démarrer",
     "↑ ↓  choisir    ·    Entrée  démarrer    ·    E  modifier    ·    C  console"),
    ("pt", "Português (Brasil)", "pt_BR", "Testar ou instalar o @PRODUCT@", "Tela preta? Use gráficos simples", "Verificar o pendrive e iniciar",
     "Configurações do firmware (UEFI)", "Desligar", "Inicia sozinho em %d s", "Escolha o que iniciar",
     "↑ ↓  escolher    ·    Enter  iniciar    ·    E  editar    ·    C  console"),
)

TESTA = """# Menu di avvio della ISO: sostituisce quello di Fedora (vedi costruisci.sh). Scritto da genera.py: non si cambia a mano.
set default="0"

function load_video {
%s  insmod all_video
}

load_video
set gfxpayload=keep
export gfxpayload
insmod gzio
insmod part_gpt
insmod ext2
%s
set timeout=20
### END /etc/grub.d/00_header ###

search --no-floppy --set=root -l '@ISOLABEL@'

# Aspetto di Mocha OS. Con l'avvio protetto GRUB rifiuta i caratteri non firmati: in quel caso resta il menu di solo testo.
set tema=($root)/boot/grub2/mocha
export tema
insmod gfxterm
insmod gfxmenu
insmod png
if [ -f $tema/theme.txt ]; then
  if loadfont $tema/inter-30.pf2; then
    loadfont $tema/inter-20.pf2
    loadfont $tema/inter-24.pf2
    loadfont $tema/inter-bold-30.pf2
    set gfxmode=1920x1080,auto
    terminal_output gfxterm
    set theme=$tema/theme-lingue.txt
    export theme
  fi
fi

### BEGIN /etc/grub.d/10_linux ###
"""


def voce(nome, classi, lingua, opzioni):
    return """  menuentry '%s' --class %s --class gnu-linux --class gnu --class os {
    linux @KERNELPATH@ @ROOT@ @EXTRA@ rd.live.image %s %s
    initrd @INITRDPATH@
  }
""" % (nome, classi, lingua, opzioni)


def menu(efi):
    t = TESTA % (("  insmod efi_gop\n  insmod efi_uga\n  insmod video_bochs\n  insmod video_cirrus\n", "") if efi else ("", "insmod chain\n"))
    for codice, nome, sistema, prova, semplice, controlla, firmware, spegni, *_ in LINGUE:
        t += "submenu '%s' --class lingua {\n" % nome
        lingua = "locale.LANG=%s.UTF-8 mocha.lingua=%s" % (sistema, codice)
        t += "  if [ -n \"$theme\" ]; then set theme=$tema/theme-%s.txt; fi\n" % codice
        t += voce(prova, "mochaos", lingua, "quiet rhgb")
        t += voce(semplice, "recovery", lingua, "nomodeset quiet rhgb" if efi else "nomodeset vga=791 quiet rhgb")
        t += voce(controlla, "verifica", lingua, "rd.live.check quiet")
        if efi:
            t += "  menuentry '%s' --class efi {\n    fwsetup\n  }\n" % firmware
        t += "  menuentry '%s' --class shutdown {\n    halt\n  }\n}\n" % spegni
    return t


def temi():
    """{nome del file: testo}: il tema di Mocha OS con le sue frasi in ogni lingua."""
    with open(TEMA, encoding="utf-8") as f:
        base = f.read()
    fatti = {}
    for v in LINGUE:
        t = base
        for prima, dopo in zip((CONTO, SCEGLI, TASTI), v[-3:]):
            assert base.count('"%s"' % prima) == 1, "il tema del menu è cambiato: " + prima
            t = t.replace(prima, dopo)
        fatti["theme-%s.txt" % v[0]] = t
    # la prima schermata, quando la lingua non si sa ancora: le voci un po' più vicine, così si vedono tutte e sei
    assert base.count("item_spacing = 34") == 1, "il tema del menu è cambiato: item_spacing"
    fatti["theme-lingue.txt"] = fatti["theme-en.txt"].replace(LINGUE[0][-2], "Choose your language").replace("item_spacing = 34", "item_spacing = 16")
    return fatti


def main():
    if sys.argv[1:2] == ["--temi"]:
        fatti = {os.path.join(sys.argv[2], n): t for n, t in temi().items()}
    else:
        fatti = {os.path.join(QUI, "grub2-efi.cfg"): menu(True), os.path.join(QUI, "grub2-bios.cfg"): menu(False)}
    if sys.argv[1:2] == ["--controlla"]:
        temi()
        sys.exit(any(open(p, encoding="utf-8").read() != t for p, t in fatti.items()))
    for p, t in fatti.items():
        with open(p, "w", encoding="utf-8") as f:
            f.write(t)


if __name__ == "__main__":
    main()
