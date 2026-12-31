"""Trasmetti alla TV: lo schermo del PC su una TV vicina, senza cavo (Miracast: Smart View, Screen Share, Anyview…).

  mt.py trasmetti

Lo fa «Schermi di rete» di GNOME (gnome-network-displays, pacchetto di Fedora), che trova la TV da solo. Qui si controlla che
ci sia, che il Wi-Fi sappia parlare direttamente con la TV, e si apre. Lo schermo da mandare lo si sceglie nella finestra di Plasma.
"""
import re
import shutil
import subprocess

import core
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

PROG = "gnome-network-displays"
ICONA = "mochaglass-trasmetti"


def wifi_diretto(testo=None):
    """La scheda Wi-Fi sa collegarsi direttamente a una TV? (serve un dispositivo wifi-p2p di NetworkManager)"""
    if testo is None:
        testo = subprocess.run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "dev"], capture_output=True, text=True).stdout
    return bool(re.search(r":wifi-p2p:(?!unavailable|non disponibile|unmanaged|non gestito)", testo))


def main(cmd, args):
    if not wifi_diretto():
        core.notify(trad("Trasmetti alla TV"), trad("Serve il Wi-Fi acceso, e una scheda che sappia collegarsi direttamente alla TV."), ICONA)
        return 1
    if not shutil.which(PROG):
        r = core.notify(trad("Trasmetti alla TV"), trad("Manca il programma che parla con la TV. Lo installo da Fedora: ti chiede la password."), ICONA,
                        {"installa": trad("Installa")}, wait=True)
        if r == "installa":
            subprocess.Popen(["mocha-terminale", "bash", "-c", trad("sudo dnf install -y %s && echo && echo 'Pronto: riapri Trasmetti alla TV.'; "
                              "echo; read -p 'Invio per chiudere…'") % PROG], start_new_session=True)
        return 0
    core.notify(trad("Trasmetti alla TV"), trad("Sulla TV apri Smart View, Screen Share o Mirroring. Poi scegli il suo nome nella finestra."), ICONA)
    subprocess.Popen([PROG], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0
