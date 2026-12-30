#!/usr/bin/env python3
"""Mocha OS: macchina virtuale di prova (qemu), senza permessi di amministratore e senza toccare i dischi veri.

  vm.py installa [--finestra] [--sicuro|--bios]   disco finto nuovo da 40 GB e avvio dalla ISO di prova
  vm.py avvia    [--finestra] [--sicuro|--bios]   avvio dal disco finto già installato
  vm.py foto FILE.png                      cattura lo schermo della macchina virtuale
  vm.py tasti TASTO...                     preme tasti nella macchina virtuale (es. ret, tab, ctrl-alt-f3)
  vm.py scrivi TESTO                       scrive un testo (tastiera italiana; americana con MOCHA_TASTIERA=us)
  vm.py copia FILE DOVE                    copia un file nella macchina, dalla stessa console
  vm.py shell COMANDO                      esegue un comando nella console seriale già aperta e ne mostra l'uscita
  vm.py clic X Y                           clic, in frazioni dello schermo da 0 a 1
  vm.py stato | spegni | stacca
"""
import base64
import json, os, socket, subprocess, sys, time
from pathlib import Path

CASA = Path(os.environ.get("MOCHA_VM", Path.home() / ".local/share/mocha-prova-vm"))
ISO, DISCO, VARS = CASA / "Mocha-OS-prova.iso", CASA / "disco.qcow2", CASA / "uefi.fd"
QMP, SERIALE, REGISTRO = CASA / "qmp.sock", CASA / "seriale.sock", CASA / "seriale.log"
SEGNI = {"[": "alt_r-bracket_left", "]": "alt_r-bracket_right", " ": "spc", ".": "dot", ",": "comma", "-": "slash", "'": "minus", "+": "bracket_right", "<": "less", "\\": "grave_accent",
         "/": "shift-7", "_": "shift-slash", ":": "shift-dot", ";": "shift-comma", ">": "shift-less", "|": "shift-grave_accent",
         "=": "shift-0", "(": "shift-8", ")": "shift-9", '"': "shift-2", "$": "shift-4", "&": "shift-6", "*": "shift-bracket_right",
         "!": "shift-1", "%": "shift-5", "?": "shift-minus", "@": "alt_r-semicolon", "#": "alt_r-apostrophe", "{": "alt_r-shift-bracket_left", "}": "alt_r-shift-bracket_right"}
FW = Path("/usr/share/edk2/ovmf")

if os.environ.get("MOCHA_TASTIERA") == "us":
    SEGNI = {" ": "spc", ".": "dot", ",": "comma", "-": "minus", "'": "apostrophe", "/": "slash", "=": "equal", ";": "semicolon",
             "\\": "backslash", "_": "shift-minus", ":": "shift-semicolon", ">": "shift-dot", "<": "shift-comma", "|": "shift-backslash",
             "(": "shift-9", ")": "shift-0", '"': "shift-apostrophe", "$": "shift-4", "&": "shift-7", "*": "shift-8", "!": "shift-1",
             "%": "shift-5", "?": "shift-slash", "@": "shift-2", "#": "shift-3", "+": "shift-equal"}


def comando(dalla_iso, finestra=False, sicuro=False, bios=False):
    s = ".secboot" if sicuro else ""
    c = ["qemu-system-x86_64", "-name", "guest=mocha-prova", "-enable-kvm", "-cpu", "host", "-smp", "6", "-m", os.environ.get("MOCHA_VM_RAM", "3072"),
         "-machine", "q35,smm=on" if sicuro else "q35",
         "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={FW}/OVMF_CODE{s}.fd",
         "-drive", f"if=pflash,format=raw,unit=1,file={VARS}",
         "-drive", f"file={DISCO},format=qcow2,if=virtio,discard=unmap",
         "-device", "virtio-vga,xres=1600,yres=900", "-device", "qemu-xhci", "-device", "usb-tablet", "-device", "usb-kbd",
         "-nic", "user,model=virtio-net-pci", 
         "-chardev", f"socket,id=seriale,path={SERIALE},server=on,wait=off,logfile={REGISTRO}", "-serial", "chardev:seriale",
         "-display", "gtk" if finestra else "none", "-qmp", f"unix:{QMP},server=on,wait=off"]
    if bios:                                                # PC vecchi: niente firmware UEFI
        i = c.index("-drive")
        del c[i:i + 4]
    if sicuro:
        c += ["-global", "driver=cfi.pflash01,property=secure,value=on"]
    if dalla_iso:
        c += ["-drive", f"file={ISO},media=cdrom,readonly=on,if=none,id=iso", "-device", "ide-cd,drive=iso,bootindex=0"]
    return c


def qmp(*ordini):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(20)
        try:
            s.connect(str(QMP))
        except OSError:
            sys.exit("La macchina virtuale è spenta.")
        f = s.makefile("rw")
        f.readline()
        esito = None
        for o in ({"execute": "qmp_capabilities"}, *ordini):
            f.write(json.dumps(o) + "\n")
            f.flush()
            while "event" in (esito := json.loads(f.readline())):
                pass
            if "error" in esito:
                sys.exit(esito["error"]["desc"])
        return esito["return"]


def accesa():
    with socket.socket(socket.AF_UNIX) as s:
        return s.connect_ex(str(QMP)) == 0


def tasti(combinazioni):
    for c in combinazioni:
        qmp({"execute": "send-key", "arguments": {"keys": [{"type": "qcode", "data": k} for k in c.split("-")]}})
        time.sleep(0.08)


def clic(x, y, tasto="left"):
    pos = [{"type": "abs", "data": {"axis": a, "value": int(v * 32767)}} for a, v in (("x", x), ("y", y))]
    qmp({"execute": "input-send-event", "arguments": {"events": pos}})
    time.sleep(0.15)
    for giu in (True, False):
        qmp({"execute": "input-send-event", "arguments": {"events": [{"type": "btn", "data": {"button": tasto, "down": giu}}]}})
        time.sleep(0.08)


def shell(c, attesa=120):
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(str(SERIALE))
        s.settimeout(attesa)
        # il segnale di fine è spezzato nel comando, così non si confonde con la sua eco
        s.sendall(f"stty -echo cols 250; echo IN''IZIO; {c}; echo FI''NE\n".encode())
        testo = ""
        while "FINE" not in testo:
            testo += s.recv(65536).decode(errors="replace")
        return testo.partition("INIZIO")[2].rpartition("FINE")[0].replace("\r", "").strip()


def copia(file, dove):
    b = base64.b64encode(Path(file).read_bytes()).decode()
    shell("rm -f /tmp/mandato")
    for i in range(0, len(b), 2000):
        shell(f"echo -n {b[i:i + 2000]} >> /tmp/mandato")
    return shell(f"base64 -d /tmp/mandato > {dove}; ls -l {dove}")


def accendi(dalla_iso, opzioni):
    if accesa():
        sys.exit("La macchina virtuale è già accesa.")
    sicuro = "--sicuro" in opzioni
    CASA.mkdir(parents=True, exist_ok=True)
    if dalla_iso:
        if not ISO.exists():
            sys.exit(f"Manca {ISO}: prima va creata la ISO di prova.")
        DISCO.unlink(missing_ok=True)
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", DISCO, "40G"], check=True)
        VARS.write_bytes((FW / f"OVMF_VARS{'.secboot' if sicuro else ''}.fd").read_bytes())
    elif not DISCO.exists():
        sys.exit("Il disco finto non c'è: prima «installa».")
    QMP.unlink(missing_ok=True)
    SERIALE.unlink(missing_ok=True)
    with open(CASA / "qemu.log", "w") as log:
        p = subprocess.Popen(comando(dalla_iso, "--finestra" in opzioni, sicuro, "--bios" in opzioni), stdout=log, stderr=log, start_new_session=True)
    for _ in range(50):
        if p.poll() is not None:
            sys.exit((CASA / "qemu.log").read_text() or "qemu si è chiuso subito.")
        if accesa():
            return print("Accesa.")
        time.sleep(0.2)
    sys.exit("Non risponde.")


def main(a):
    match a:
        case ["installa", *o]: accendi(True, o)
        case ["avvia", *o]: accendi(False, o)
        case ["foto", f]:
            qmp({"execute": "screendump", "arguments": {"filename": os.path.abspath(f), "format": "png"}})
        case ["tasti", *t] if t: tasti(t)
        case ["scrivi", t]: tasti(SEGNI.get(c) or (f"shift-{c.lower()}" if c.isupper() else c) for c in t)
        case ["shell", c]: print(shell(c))
        case ["copia", f, dove]: print(copia(f, dove))
        case ["clic", x, y]: clic(float(x), float(y))
        case ["destro", x, y]: clic(float(x), float(y), "right")
        case ["stato"]: print(qmp({"execute": "query-status"})["status"] if accesa() else "spenta")
        case ["spegni"]: qmp({"execute": "system_powerdown"})
        case ["stacca"]: qmp({"execute": "quit"})
        case _: sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
