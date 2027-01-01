"""Mocha OS: Driver. Trova e installa i driver per i dispositivi collegati o per uno descritto a parole.

  mt.py driver               apre la finestra
  mt.py driver --controlla   controllo silenzioso (all'accesso): avvisa solo se manca qualcosa d'importante
  mt.py driver --elenco      stampa i dispositivi e i consigli (prova)
  mt.py driver --cerca TESTO stampa i risultati della ricerca (prova)
  mt.py driver --catalogo    conta tutti i driver disponibili, per fonte e categoria (prova)

I risultati sono divisi per tipo:
  funziona   il dispositivo ha già il suo driver
  ufficiale  pacchetti di Fedora
  rpmfusion  RPM Fusion (driver NVIDIA, Wi-Fi Broadcom, accelerazione video, codec)
  firmware   aggiornamenti firmware dei produttori (LVFS, fwupd)
  comunita   repository della comunità (Terra, Copr): non verificati da Fedora
  app        programmi per configurare il dispositivo
  kernel     driver già dentro il sistema: si attivano da soli quando colleghi il dispositivo

La finestra ha tre viste: i dispositivi di questo PC, il catalogo di tutti i driver (anche delle fonti non ancora
attive) e le alternative della comunità, che dicono che cosa sono, perché sono nate e a che cosa stare attenti.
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
        ("app", trad("App di configurazione")), ("kernel", trad("Già inclusi nel sistema"))]

# --------------------------------------------------------------------------- fonti
FONTI = {
    "rpmfusion-free": {
        "nome": "RPM Fusion Free", "repo": "rpmfusion-free",
        "elenco": ["https://download1.rpmfusion.org/free/fedora/%s/Everything/$basearch/os/", "https://download1.rpmfusion.org/free/fedora/updates/$releasever/$basearch/"],
        "attiva": "dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-%s.noarch.rpm" % RELEASE},
    "rpmfusion-nonfree": {
        "nome": "RPM Fusion Nonfree", "repo": "rpmfusion-nonfree",
        "elenco": ["https://download1.rpmfusion.org/nonfree/fedora/%s/Everything/$basearch/os/", "https://download1.rpmfusion.org/nonfree/fedora/updates/$releasever/$basearch/"],
        "attiva": "dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-%s.noarch.rpm "
                  "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-%s.noarch.rpm" % (RELEASE, RELEASE)},
    "terra": {
        "nome": "Terra (Fyra Labs)", "repo": "terra", "elenco": ["https://repos.fyralabs.com/terra$releasever"],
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
     "spiega": trad("Il driver per il dongle USB dei controller Xbox, che Linux da solo non riconosce."),
     "perche": trad("Il driver incluso in Linux (xpad) non gestisce il ricevitore wireless e non conosce tutti gli accessori Xbox One e Series. Un gruppo di appassionati ne ha scritto uno che segue il protocollo di Microsoft."),
     "attenzione": trad("Spegne il driver xpad: i controller Xbox 360 smettono di funzionare finché non aggiungi il pacchetto xpad-noone."),
     "link": "https://github.com/dlundqvist/xone"},
    {"id": "xpadneo", "titolo": trad("Controller Xbox via Bluetooth"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["akmod-xpadneo"], "quando": {}, "parole": ["xbox bluetooth", "xbox series", "xbox one", "xpadneo"],
     "spiega": trad("Vibrazione, batteria e tasti corretti per i controller Xbox collegati in Bluetooth."),
     "perche": trad("Il driver incluso segue i controller Xbox soprattutto via cavo. Questo è nato come progetto universitario per farli funzionare bene in Bluetooth, grilletti che vibrano compresi."),
     "attenzione": trad("Serve solo in Bluetooth. I controller Series X e S vogliono un Bluetooth con BLE e possono avere ritardi."),
     "link": "https://github.com/atar-axis/xpadneo"},
    {"id": "solaar", "titolo": trad("Solaar: ricevitori e periferiche Logitech"), "tipo": "app", "pacchetti": ["solaar"],
     "quando": {"usb": ["046d:c52b", "046d:c534", "046d:c539", "046d:c547", "046d:c548", "046d:c53f"]},
     "parole": ["logitech", "unifying", "bolt", "mx master", "mx keys", "lightspeed"],
     "spiega": trad("Abbina mouse e tastiere al ricevitore, mostra la batteria e regola i tasti.")},
    {"id": "piper", "titolo": trad("Piper: mouse da gioco"), "tipo": "app", "pacchetti": ["piper"],
     "quando": {"usb": ["046d:c08", "046d:c09", "1038", "1e7d"]}, "parole": ["mouse gaming", "mouse da gioco", "dpi", "steelseries", "roccat"],
     "spiega": trad("DPI, tasti e luci dei mouse da gioco (Logitech G, SteelSeries, Roccat…).")},
    {"id": "openrazer", "titolo": trad("OpenRazer: periferiche Razer"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["openrazer-meta"], "quando": {"usb": ["1532"]}, "parole": ["razer", "chroma", "deathadder", "blackwidow"],
     "spiega": trad("Luci, DPI e batteria delle periferiche Razer."),
     "perche": trad("Razer pubblica il suo programma solo per Windows e Mac. Gli appassionati hanno ricostruito il modo in cui parlano le periferiche, per regolarle anche da Linux."),
     "attenzione": trad("Mouse e tastiera funzionano anche senza: serve per luci, DPI e batteria. I modelli appena usciti possono mancare."),
     "link": "https://openrazer.github.io"},
    {"id": "openrgb", "titolo": trad("OpenRGB: luci RGB"), "tipo": "app", "pacchetti": ["openrgb"], "quando": {},
     "parole": ["rgb", "led", "corsair", "aura", "asus rgb", "luci"], "spiega": trad("Controlla le luci di tastiere, ventole e schede madri.")},
    {"id": "volanti", "titolo": trad("Volanti Logitech (new-lg4ff)"), "tipo": "comunita", "fonte": "terra",
     "pacchetti": ["oversteer", "akmod-new-lg4ff"], "quando": {"usb": ["046d:c24f", "046d:c260", "046d:c266", "046d:c267", "046d:c29b", "046d:c299", "046d:c29a", "046d:c298"]},
     "parole": ["volante", "wheel", "g25", "g27", "g29", "g923", "driving force", "pedaliera"],
     "spiega": trad("Force feedback completo e regolazione di rotazione e pedali."),
     "perche": trad("Il driver incluso riproduce solo la forza costante. Questo aggiunge quasi tutti gli altri effetti, come molle, attriti e vibrazioni, che molti simulatori usano."),
     "attenzione": trad("È sperimentale. Non serve al G920 e al G923 per Xbox, che usano già il driver incluso."),
     "link": "https://github.com/berarma/new-lg4ff"},
    {"id": "hplip", "titolo": trad("Stampanti e scanner HP"), "tipo": "ufficiale", "pacchetti": ["hplip", "hplip-gui"],
     "quando": {"usb": ["03f0"]}, "parole": ["hp", "deskjet", "laserjet", "officejet", "envy", "stampante hp"],
     "spiega": trad("Driver completi e strumenti HP (livelli d'inchiostro, scanner).")},
    {"id": "brother", "titolo": trad("Stampanti laser Brother"), "tipo": "ufficiale", "pacchetti": ["printer-driver-brlaser"],
     "quando": {"usb": ["04f9"]}, "parole": ["brother", "hl-", "dcp-", "mfc-"], "spiega": trad("Driver libero per molte laser Brother."),
     "perche": trad("Molte laser Brother economiche non capiscono i linguaggi di stampa comuni, e i driver aperti che c'erano non bastavano. Questo è stato scritto per loro e arriva con gli aggiornamenti di Fedora."),
     "attenzione": trad("Copre molte laser in bianco e nero, non tutti i modelli. Scanner e fax restano fuori."),
     "link": "https://github.com/pdewacht/brlaser"},
    {"id": "gutenprint", "titolo": trad("Stampanti Canon, Epson e altre"), "tipo": "ufficiale", "pacchetti": ["gutenprint-cups"],
     "quando": {"usb": ["04a9", "04b8"]}, "parole": ["canon", "epson", "pixma", "ecotank", "stampante", "printer"],
     "spiega": trad("Centinaia di stampanti a getto d'inchiostro. Molte stampanti recenti funzionano anche senza driver (IPP Everywhere)."),
     "perche": trad("Molti produttori non facevano driver per Linux, o stampavano male le foto. Gutenprint è nato per avere stampe di qualità su centinaia di modelli."),
     "attenzione": trad("Se la stampante è recente, prova prima senza: spesso funziona già da sola."),
     "link": "https://gimp-print.sourceforge.io"},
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

# --------------------------------------------------------------------------- alternative della comunità
# Driver che qualcuno ha scritto al posto di quello incluso o di quello del produttore. Stessi campi delle regole, più:
# perche     perché esiste: che cosa mancava
# attenzione che cosa può andare storto
# link       la pagina del progetto
# verifica   si può installare solo se il pacchetto si trova davvero in una fonte; altrimenti resta la pagina
# Non entrano nei consigli automatici: si vedono sotto al dispositivo e nella loro vista.
ALTERNATIVE = [
    {"id": "alt-nvk", "titolo": trad("Nouveau e NVK: driver NVIDIA libero"), "tipo": "ufficiale", "categoria": trad("Scheda video"),
     "pacchetti": ["mesa-vulkan-drivers"], "quando": {"pci": "10de", "classe": "03"}, "parole": ["nvidia", "geforce", "nouveau", "nvk"],
     "spiega": trad("Il driver aperto per le schede NVIDIA, già incluso in Fedora: lo usi finché non installi quello ufficiale."),
     "perche": trad("Quello di NVIDIA è chiuso e va ricostruito a ogni aggiornamento del sistema. Questo lo sviluppa la comunità dentro Linux, quindi funziona da subito e non si rompe con gli aggiornamenti."),
     "attenzione": trad("Nei giochi è più lento di quello ufficiale e non ha CUDA."), "link": "https://docs.mesa3d.org/drivers/nvk.html"},
    {"id": "alt-mesa-git", "titolo": trad("Mesa in anteprima (mesa-git)"), "tipo": "comunita", "categoria": trad("Scheda video"),
     "pacchetti": [], "quando": {"pci": ["1002", "8086"], "classe": "03"}, "parole": ["mesa", "radeon", "amd", "intel"],
     "spiega": trad("La versione in sviluppo dei driver grafici AMD e Intel, ricostruita a ogni modifica da un volontario."),
     "perche": trad("Serve a chi ha una scheda appena uscita, o un gioco corretto da poco, e non vuole aspettare la versione stabile."),
     "attenzione": trad("Sostituisce la grafica di tutto il sistema: se una versione è difettosa, lo schermo può restare nero. Per questo non lo installo io."),
     "link": "https://copr.fedorainfracloud.org/coprs/xxmitsu/mesa-git/"},
    {"id": "alt-lact", "titolo": trad("LACT: regola la scheda video"), "tipo": "comunita", "fonte": "terra", "categoria": trad("Scheda video"),
     "pacchetti": ["lact"], "verifica": True, "quando": {"pci": ["1002", "10de"], "classe": "03"}, "parole": ["radeon", "amd", "nvidia", "ventole", "overclock", "lact"],
     "spiega": trad("Un pannello per ventole, consumi e frequenze della scheda video."),
     "perche": trad("Il pannello di AMD esiste solo per Windows. Le regolazioni però ci sono anche nel driver di Linux: mancava una finestra per usarle."),
     "attenzione": trad("Alzare frequenze e tensioni può bloccare il PC. Ventole e consumi si toccano con meno rischi."), "link": "https://github.com/ilya-zlobintsev/LACT"},
    {"id": "alt-tmff2", "titolo": trad("Volanti Thrustmaster (hid-tmff2)"), "tipo": "comunita", "fonte": "terra", "categoria": trad("Controller"),
     "pacchetti": ["akmod-hid-tmff2"], "verifica": True, "quando": {"usb": ["044f:b66e", "044f:b66d", "044f:b66f", "044f:b696", "044f:b669"]},
     "parole": ["thrustmaster", "t300", "t248", "volante", "wheel"],
     "spiega": trad("Force feedback per i volanti T300RS e T248. Altri modelli, come TX e T128, sono in prova."),
     "perche": trad("Thrustmaster non fa driver per Linux e quello incluso non muove questi volanti."),
     "attenzione": trad("Il volante deve avere il firmware 31 o più nuovo, che si aggiorna solo da Windows."), "link": "https://github.com/Kimplul/hid-tmff2"},
    {"id": "alt-fanatec", "titolo": trad("Volanti Fanatec (hid-fanatecff)"), "tipo": "comunita", "fonte": "terra", "categoria": trad("Controller"),
     "pacchetti": ["akmod-hid-fanatecff"], "verifica": True, "quando": {"usb": ["0eb7"]}, "parole": ["fanatec", "csl", "podium", "volante", "wheel"],
     "spiega": trad("Force feedback, luci e display delle basi Fanatec, come CSL Elite e CSL DD."),
     "perche": trad("Fanatec non fa un driver per Linux: lo hanno scritto i giocatori di simulatori."),
     "attenzione": trad("La base deve essere in modalità PC. Le basi Podium e ClubSport sono ancora in prova."), "link": "https://github.com/gotzl/hid-fanatecff"},
    {"id": "alt-joycond", "titolo": trad("joycond: Joy-Con in coppia"), "tipo": "comunita", "fonte": "terra", "categoria": trad("Controller"),
     "pacchetti": ["joycond"], "verifica": True, "quando": {"usb": ["057e:2009", "057e:2006", "057e:2007", "057e:200e"]},
     "parole": ["joycon", "joy-con", "nintendo", "switch"],
     "spiega": trad("Unisce due Joy-Con in un solo controller, oppure li tiene separati."),
     "perche": trad("Il driver incluso vede ogni Joy-Con come un controller a parte: mancava chi li mettesse insieme."),
     "attenzione": trad("Con Steam spesso non serve: li unisce già da solo."), "link": "https://github.com/DanielOgorchock/joycond"},
    {"id": "alt-otd", "titolo": trad("OpenTabletDriver: tavolette grafiche"), "tipo": "comunita", "fonte": "terra", "categoria": trad("Tastiere e mouse"),
     "pacchetti": ["opentabletdriver"], "verifica": True, "quando": {"usb": ["256c", "28bd", "056a", "5543"]},
     "parole": ["tavoletta", "tablet", "huion", "xp-pen", "xppen", "wacom", "gaomon"],
     "spiega": trad("Un solo programma per tavolette di molte marche, con area attiva, pressione e tasti regolabili."),
     "perche": trad("Ogni marca ha il suo programma, spesso solo per Windows, e quello incluso in Linux ha poche regolazioni."),
     "attenzione": trad("Prende il posto del driver incluso: se la tavoletta va già bene, non ti serve."), "link": "https://opentabletdriver.net"},
    {"id": "alt-logiops", "titolo": trad("LogiOps: mouse Logitech MX"), "tipo": "app", "categoria": trad("Tastiere e mouse"),
     "pacchetti": ["logiops"], "verifica": True, "quando": {"usb": ["046d:c52b", "046d:c548"]}, "parole": ["logitech", "mx master", "logiops"],
     "spiega": trad("Gesti, rotella e tasti dei mouse MX, scritti in un file di configurazione."),
     "perche": trad("Logi Options+ esiste solo per Windows e Mac. Questo fa le stesse cose da Linux."),
     "attenzione": trad("Non ha una finestra: si regola scrivendo un file. Se non ti va, usa Solaar."), "link": "https://github.com/PixlOne/logiops"},
    {"id": "alt-ckb", "titolo": trad("ckb-next: tastiere e mouse Corsair"), "tipo": "app", "categoria": trad("Tastiere e mouse"),
     "pacchetti": ["ckb-next"], "verifica": True, "quando": {"usb": ["1b1c"]}, "parole": ["corsair", "icue", "k70", "k95"],
     "spiega": trad("Luci, macro e profili delle periferiche Corsair."),
     "perche": trad("Il programma di Corsair, iCUE, esiste solo per Windows e Mac."),
     "attenzione": trad("I modelli più recenti possono non comparire."), "link": "https://github.com/ckb-next/ckb-next"},
    {"id": "alt-rtl8821cu", "titolo": trad("Wi-Fi USB Realtek 8821CU"), "tipo": "comunita", "fonte": "terra", "categoria": "Wi-Fi",
     "pacchetti": ["akmod-rtl8821cu"], "verifica": True, "quando": {"usb": ["0bda:c811", "0bda:c820", "0bda:c821", "0bda:b820", "0bda:c82b"]},
     "parole": ["realtek", "rtl8821", "rtl8811", "8821cu", "8811cu"],
     "spiega": trad("Il driver di Realtek per gli adattatori Wi-Fi con chip 8811CU e 8821CU, tenuto in vita dalla comunità."),
     "perche": trad("Per anni Linux non ha avuto un driver per questi chip, e Realtek non aggiorna il suo per i sistemi nuovi."),
     "attenzione": trad("Oggi quello incluso di solito basta: provalo solo se la connessione cade o è molto lenta."), "link": "https://github.com/morrownr/8821cu-20210916"},
    {"id": "alt-facetimehd", "titolo": trad("Webcam dei MacBook (facetimehd)"), "tipo": "comunita", "categoria": "Webcam",
     "pacchetti": ["akmod-facetimehd", "facetimehd-firmware"], "copr": "mulderje/facetimehd-kmod", "verifica": True, "quando": {"pci": "14e4:1570"}, "parole": ["facetime", "macbook", "webcam mac"],
     "spiega": trad("Fa funzionare la webcam FaceTime HD dei MacBook con processore Intel."),
     "perche": trad("Apple non ha mai pubblicato le specifiche di questa webcam: il driver è stato ricostruito studiando quello del Mac."),
     "attenzione": trad("Installa anche il firmware di Apple. La sospensione può dare problemi."), "link": "https://github.com/patjak/facetimehd"},
    {"id": "alt-validity", "titolo": trad("Impronte Validity e Synaptics (python-validity)"), "tipo": "comunita", "categoria": trad("Altro"),
     "pacchetti": [], "quando": {"usb": ["138a:0090", "138a:0097", "138a:009d", "06cb:009a"]}, "parole": ["impronta", "impronte", "fingerprint", "validity", "synaptics", "thinkpad"],
     "spiega": trad("Fa funzionare i lettori di impronte di alcuni ThinkPad, come il T480."),
     "perche": trad("Il produttore non ha mai fatto un driver per Linux: questo è stato ricostruito osservando quello di Windows."),
     "attenzione": trad("È un prototipo e prende il posto del servizio impronte di Fedora: i passaggi sono sulla pagina."), "link": "https://github.com/uunicorn/python-validity"},
    {"id": "alt-displaylink", "titolo": trad("DisplayLink: schermi e dock via USB"), "tipo": "comunita", "categoria": trad("Scheda video"),
     "pacchetti": [], "quando": {"usb": ["17e9"]}, "parole": ["displaylink", "dock", "docking", "schermo usb", "evdi"],
     "spiega": trad("Accende gli schermi collegati a dock e adattatori USB con chip DisplayLink."),
     "perche": trad("Il produttore prepara il driver solo per Ubuntu: la comunità lo riconfeziona per Fedora."),
     "attenzione": trad("Contiene una parte chiusa del produttore e dopo un aggiornamento del sistema può fermarsi per qualche giorno."), "link": "https://github.com/displaylink-rpm/displaylink-rpm"},
    {"id": "alt-zenpower", "titolo": trad("zenpower: sensori dei processori Ryzen"), "tipo": "comunita", "fonte": "terra", "categoria": trad("Sensori"),
     "pacchetti": ["akmod-zenpower3"], "verifica": True, "quando": {}, "parole": ["ryzen", "zenpower", "temperatura", "sensori"],
     "spiega": trad("Mostra temperatura, tensione e consumo dei processori AMD Ryzen."),
     "perche": trad("Il driver incluso (k10temp) dice solo la temperatura: chi regola il PC voleva anche tensioni e consumi."),
     "attenzione": trad("Prende il posto di k10temp e non conosce i Ryzen più recenti."), "link": "https://github.com/DeeDeeRanged/zenpower3"},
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
    if "pci" in q:
        codici = [q["pci"]] if isinstance(q["pci"], str) else q["pci"]
        if d["bus"] != "pci" or not any(d["id"] == c if ":" in c else ven == c for c in codici):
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


def alternative_per(d):
    return [r for r in ALTERNATIVE if _corrisponde(r, d)]


def _adatte(disp):
    """Gli id delle regole e delle alternative che riguardano i dispositivi di questo PC."""
    return {r["id"] for d in disp for r in regole_per(d) + alternative_per(d)}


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


def proposta(regola, repo_pacchetti, gia, attivi, adatto=None):
    """La regola diventa una voce installabile: dove sta, se serve attivare una fonte, se è già installata."""
    pk = regola["pacchetti"]
    if "fonti" in regola:                          # riga del catalogo: la fonte si conosce già
        repo_pacchetti = regola["fonti"]
    repo = next((repo_pacchetti[p] for p in pk if p in repo_pacchetti), "")
    fonte = None
    if not repo and regola.get("fonte"):
        f = FONTI[regola["fonte"]]
        if f["repo"] not in attivi:
            fonte = regola["fonte"]
    if repo in FONTI and FONTI[repo]["repo"] not in attivi:      # letta nell'elenco di una fonte non ancora attiva
        fonte = repo
    # fonte attiva ma elenchi non leggibili (primo avvio senza rete): si propone lo stesso
    disponibile = bool(repo) or bool(fonte) or (not repo_pacchetti and bool(regola.get("fonte")))
    if regola.get("verifica"):
        disponibile = bool(repo) or bool(regola.get("copr"))
    if not pk:
        disponibile = False
    tipo = regola["tipo"] if regola["tipo"] == "app" else (tipo_da_repo(repo) if repo else regola["tipo"])
    return {"id": regola["id"], "titolo": regola["titolo"], "tipo": tipo, "pacchetti": pk, "scambia": regola.get("scambia", ""), "spiega": regola.get("spiega", ""),
            "nota": regola.get("nota", ""), "repo": repo, "attivaFonte": fonte or "",
            "nomeFonte": FONTI[fonte]["nome"] if fonte else "", "installato": bool(pk) and all(p in gia for p in pk),
            "disponibile": disponibile, "adatto": adatto, "categoria": regola.get("categoria", ""),
            "copr": regola.get("copr", ""), "perche": regola.get("perche", ""), "attenzione": regola.get("attenzione", ""),
            "link": regola.get("link", "")}


def _ordine():
    return [trad("Scheda video"), "Wi-Fi", trad("Rete"), "Bluetooth", trad("Audio"), trad("Controller"), trad("Tastiere e mouse"), "Webcam",
            trad("Fotocamera"), trad("Stampante"), trad("Scanner"), trad("Archiviazione"), trad("Wireless"), trad("Sensori"), trad("Altro")]


def panoramica():
    """Dispositivi con i loro consigli, per la finestra e per il controllo all'accesso."""
    disp = rileva()
    per = [(d, regole_per(d), alternative_per(d)) for d in disp]
    tutte = {r["id"]: r for _, rr, aa in per for r in rr + aa}
    nomi = sorted({p for r in tutte.values() for p in r["pacchetti"]})
    repo = _cache_pacchetti(nomi)
    gia = installati(nomi)
    attivi = repo_attivi()
    prop = {k: proposta(r, {**_noti(), **repo}, gia, attivi, True) for k, r in tutte.items()}
    out = []
    for d, rr, aa in per:
        d = dict(d)
        d["alternative"] = [prop[r["id"]] for r in aa]
        d["consigli"] = [prop[r["id"]] for r in rr]
        out.append(d)
    ordine = _ordine()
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


# --------------------------------------------------------------------------- catalogo di tutti i driver
CATALOGO = os.path.join(HOME, ".cache/mochaos/driver-catalogo.json")
KERNEL = os.path.join(HOME, ".cache/mochaos/driver-kernel.json")
# i nomi dei pacchetti che portano un driver, un firmware o il programma che regola un dispositivo
NOMI_DRIVER = """akmod-* kmod-* dkms-* *-dkms xorg-x11-drv-* *-firmware *-firmware-* *-microcode* microcode_ctl b43-* broadcom-wl*
mesa-*-drivers* libva-*-driver* intel-media-driver intel-compute-runtime intel-opencl rocm-opencl nvidia-driver* nvidia-settings*
libfprint* fprintd printer-driver-* gutenprint-cups hplip hplip-gui splix ptouch-driver pnm2ppa foomatic-db* epson-inkjet-printer-* c2esp
sane-backends sane-backends-drivers-* sane-airscan libsane-* iscan* epsonscan2* libwacom opentabletdriver* input-remapper
steam-devices xone* xpadneo* xpad-noone* joycond* openrazer* oversteer new-lg4ff* ckb-next piper solaar logiops openrgb* liquidctl
coolercontrol lact* asusctl* supergfxctl* system76-power* nbfc-linux iio-sensor-proxy displaylink* evdi* v4l2loopback*
ipu6-* usbio-* surface-dtx-daemon iptsd libratbag-ratbagd bolt fwupd alsa-firmware""".split()
NON_DRIVER = re.compile(r"-(devel|debuginfo|debugsource|docs?|static|tests?|libs|javadoc|selinux|filesystem|kmodsrc|akmod-modules|kmod-common|power)$|^kmod-(libs|devel-matched)$")
CATEGORIE_NOMI = [
    (r"fprint|fingerprint|libfprint", "Altro"),
    (r"printer|gutenprint|hplip|foomatic|splix|ptouch|pnm2ppa|\bcups\b|c2esp", "Stampante"),
    (r"scanner|\bsane|iscan|epsonscan", "Scanner"),
    (r"webcam|camera|ipu[67]|v4l2|uvc|facetime|ivsc", "Webcam"),
    (r"xbox|gamepad|joystick|joycon|joy-con|\bwheel|xone|xpad|lg4ff|tmff|fanatec|oversteer|steam-devices|game ?controller", "Controller"),
    (r"wi-?fi|wireless|wlan|802\.11|iwlwifi|iwlegacy|broadcom-wl|b43|ath\d+k|atheros|brcmfmac|rtl8\d|rtw8|mt7\d|libertas|zd1211|ipw2", "Wi-Fi"),
    (r"bluetooth|\bbt\b|bluez|btusb", "Bluetooth"),
    (r"nvidia|nouveau|mesa|vulkan|opencl|libva|vaapi|amdgpu|radeon|\bgpu|intel-media|drv-(intel|amd|ati|vesa|fbdev|qxl|vmware|dummy|openchrome)|displaylink|evdi|lact|supergfx|graphics", "Scheda video"),
    (r"audio|sound|\balsa|\bsof\b|speaker|amplifier|cirrus|tas2", "Audio"),
    (r"mouse|keyboard|touchpad|touchscreen|tablet|wacom|libratbag|piper|solaar|logiops|razer|ckb|input|libinput|synaptics|evdev", "Tastiere e mouse"),
    (r"ethernet|\bnic\b|network|netronome|mellanox|mlxsw|liquidio|qed|bnx|r8125|r8168", "Rete"),
    (r"raid|storage|\bssd\b|nvme|scsi|fibre channel|ql2", "Archiviazione"),
    (r"sensor|zenpower|zenergy|hwmon|temperature|\bfan|cooler|liquidctl|nbfc|asusctl", "Sensori"),
]
PERCORSI_KERNEL = [
    ("drivers/net/wireless/", "Wi-Fi"), ("drivers/bluetooth/", "Bluetooth"), ("drivers/gpu/", "Scheda video"), ("drivers/video/", "Scheda video"),
    ("sound/", "Audio"), ("drivers/soundwire/", "Audio"), ("drivers/input/joystick/", "Controller"), ("drivers/input/", "Tastiere e mouse"),
    ("drivers/media/", "Webcam"), ("drivers/net/", "Rete"), ("drivers/nvme/", "Archiviazione"), ("drivers/ata/", "Archiviazione"),
    ("drivers/scsi/", "Archiviazione"), ("drivers/mmc/", "Archiviazione"), ("drivers/usb/storage/", "Archiviazione"), ("drivers/md/", "Archiviazione"),
    ("drivers/hwmon/", "Sensori"), ("drivers/iio/", "Sensori"), ("drivers/hid/", "Tastiere e mouse"),
]
HID_CONTROLLER = re.compile(r"playstation|sony|nintendo|steam|microsoft|gamepad|joystick|wheel|\bff\b|force.?feedback|wiimote|shield|thrustmaster|betop|megaworld", re.I)


def _categoria_nome(testo):
    t = testo.lower()
    return next((c for esp, c in CATEGORIE_NOMI if re.search(esp, t)), "Altro")


def _scrivi_cache(percorso, dati):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    with open(percorso + ".nuovo", "w") as f:
        json.dump(dati, f)
    os.replace(percorso + ".nuovo", percorso)


def _leggi_cache(percorso):
    try:
        with open(percorso) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def driver_del_kernel():
    """I driver già dentro il sistema in uso: [[nome, descrizione, categoria]]. In cache finché non cambia il kernel."""
    rel = os.uname().release
    c = _leggi_cache(KERNEL)
    if c.get("kernel") == rel and c.get("v") == 1:
        return c["driver"]
    base = "/lib/modules/" + rel
    descr, percorso = {}, {}
    for f in ("modules.builtin", "modules.order"):
        for l in _leggi(os.path.join(base, f)).splitlines():
            m = re.match(r"(?:kernel/)?((?:drivers|sound)/.*/)([^/]+)\.(?:ko|o)\S*$", l)
            if m:
                percorso[m.group(2).replace("-", "_")] = m.group(1)
    try:
        with open(os.path.join(base, "modules.builtin.modinfo"), "rb") as f:
            for x in f.read().split(b"\0"):
                m = re.match(rb"([^.]+)\.description=(.*)", x, re.S)
                if m:
                    descr.setdefault(m.group(1).decode(errors="replace").replace("-", "_"), m.group(2).decode(errors="replace"))
    except OSError:
        pass
    nomi = sorted(n for n in percorso if n not in descr)
    for i in range(0, len(nomi), 300):
        ora = ""
        for l in _esegui("/usr/sbin/modinfo", "-k", rel, *nomi[i:i + 300], timeout=60).splitlines():
            if l.startswith("filename:"):
                ora = re.sub(r"\.ko.*$", "", os.path.basename(l[9:].strip())).replace("-", "_")
            elif l.startswith("description:") and ora:
                descr.setdefault(ora, l[12:].strip())
    out = []
    for n, p in sorted(percorso.items()):
        testo = re.sub(r"\s+", " ", descr.get(n, "")).strip()
        cat = next((c for pre, c in PERCORSI_KERNEL if p.startswith(pre)), "Altro")
        if p.startswith("drivers/hid/") and HID_CONTROLLER.search(n + " " + testo):
            cat = "Controller"
        out.append([n, testo, cat])
    if descr:                                       # senza descrizioni qualcosa è andato storto: la prossima volta si riprova
        _scrivi_cache(KERNEL, {"kernel": rel, "v": 1, "driver": out})
    return out


def _righe_pacchetti(testo):
    out = {}
    for l in testo.splitlines():
        p = l.split("|", 2)
        if len(p) == 3 and p[0] and not NON_DRIVER.search(p[0]):
            out[p[0]] = [p[1], p[2].strip()]
    return out


def _interroga(*opzioni):
    """I driver di una fonte. Gli «akmod-x» hanno tutti la stessa descrizione vuota: si prende quella di «x»."""
    def chiedi(nomi):
        return _esegui("dnf", "repoquery", "--quiet", *opzioni, "--arch", "%s,noarch" % os.uname().machine, "--latest-limit", "1",
                       "--qf", "%{name}|%{repoid}|%{summary}\n", *nomi, timeout=240)
    out = _righe_pacchetti(chiedi(NOMI_DRIVER))
    basi = {n: n.split("-", 1)[1] for n in out if n.startswith("akmod-")}
    if basi:
        testi = {}
        for l in chiedi(sorted({x for b in basi.values() for x in (b, b + "-kmod-common")})).splitlines():
            n, _, resto = l.partition("|")
            testi[n] = resto.partition("|")[2].strip()
        for n, b in basi.items():
            testo = testi.get(b) or testi.get(b + "-kmod-common")
            if testo:
                out[n][1] = testo
    return out


def _fonte_spenta(chiave):
    """I driver di una fonte non ancora attiva: si legge il suo elenco, senza aggiungerla al sistema."""
    out = {}
    for n, url in enumerate(FONTI[chiave]["elenco"]):
        for quale in (("releases/" + RELEASE, "development/" + RELEASE) if "%s" in url else ("",)):
            rid = "mocha-elenco-%s-%d" % (chiave, n)
            r = _interroga("--repofrompath", "%s,%s" % (rid, url % quale if quale else url), "--repo", rid)
            if r:
                out.update({nome: [chiave, v[1]] for nome, v in r.items()})
                break
    return out


def _pacchetti_catalogo(forza=False):
    """{"pacchetti": {nome: [fonte, descrizione]}, "mancano": [fonti non lette]}. In cache per un giorno."""
    attivi = repo_attivi()
    c = _leggi_cache(CATALOGO)
    if not forza and c.get("v") == 1 and c.get("release") == RELEASE and c.get("attivi") == sorted(attivi) and time.time() - c.get("t", 0) < 86400:
        return c
    pacchetti, mancano = {}, []
    for chiave, f in FONTI.items():
        if f["repo"] in attivi:
            continue
        r = _fonte_spenta(chiave)
        if not r:
            mancano.append(f["nome"])
        pacchetti.update(r)
    r = _interroga()
    if not r:
        mancano.insert(0, "Fedora")
    pacchetti.update(r)                             # se c'è in più fonti vale quella già attiva
    dati = {"v": 1, "t": time.time(), "release": RELEASE, "attivi": sorted(attivi), "pacchetti": pacchetti, "mancano": mancano}
    if r and not mancano:                           # un elenco a metà non si ricorda: la prossima volta si riprova
        _scrivi_cache(CATALOGO, dati)
    return dati


def _noti():
    """{pacchetto: fonte} dall'ultimo catalogo letto: dice se un'alternativa si trova davvero, anche in una fonte spenta."""
    c = _leggi_cache(CATALOGO)
    return {n: v[0] for n, v in c.get("pacchetti", {}).items()} if c.get("release") == RELEASE else {}


def catalogo(rete=True, forza=False):
    """Tutti i driver: {"voci": [...], "categorie": [...], "mancano": [...], "completo": bool}.
    rete=False: solo quello che si sa subito (regole, kernel e ultimo elenco), per non lasciare la finestra vuota."""
    if rete:
        c = _pacchetti_catalogo(forza)
    else:
        c = _leggi_cache(CATALOGO)
        if c.get("release") != RELEASE:
            c = {}
    pacchetti = c.get("pacchetti", {})
    attivi, disp = repo_attivi(), rileva()
    adatte = _adatte(disp)
    fonti = {n: v[0] for n, v in pacchetti.items()}
    curate = REGOLE + ALTERNATIVE
    gia = installati(sorted(set(pacchetti) | {p for r in curate for p in r["pacchetti"]}))
    voci, visti = [], set()
    for r in curate:
        v = proposta(r, fonti, gia, attivi, r["id"] in adatte)
        v["categoria"] = v["categoria"] or trad(CATEGORIA_REGOLE.get(r["id"], "Altro"))
        voci.append(v)
        visti.update(r["pacchetti"])
    voci.sort(key=lambda v: not v["adatto"])       # prima quelli per questo PC
    for n, (fonte, testo) in sorted(pacchetti.items()):
        # di «x» contano «akmod-x» (si ricostruisce a ogni kernel), non «kmod-x», «dkms-x» e il pacchetto comune «x»
        base = re.sub(r"^(kmod|dkms)-", "", n)
        if n in visti or "akmod-" + base in pacchetti or re.match(r"kmod-.*\d+\.\d+\.\d+-", n):
            continue
        voci.append(proposta({"id": "pk:" + n, "titolo": n, "tipo": tipo_da_repo(fonte), "pacchetti": [n], "spiega": testo,
                              "categoria": trad(_categoria_nome(n + " " + testo)), "fonti": {n: fonte}}, {}, gia, attivi))
    usati = {l.split()[0] for l in _leggi("/proc/modules").splitlines() if l.strip()} | {x.replace("-", "_") for d in disp for x in d["driver"]}
    for n, testo, cat in driver_del_kernel():
        voci.append({"id": "kn:" + n, "titolo": testo or n, "tipo": "kernel", "pacchetti": [n], "spiega": "", "nota": "", "repo": "",
                     "attivaFonte": "", "nomeFonte": "", "installato": False, "disponibile": False, "inUso": n in usati,
                     "adatto": n in usati, "categoria": trad(cat), "perche": "", "attenzione": "", "link": "", "copr": ""})
    presenti = {v["categoria"] for v in voci}
    return {"voci": voci, "categorie": [c for c in _ordine() if c in presenti], "mancano": c.get("mancano", []), "completo": rete}


CATEGORIA_REGOLE = {
    "nvidia": "Scheda video", "nvidia-580": "Scheda video", "nvidia-470": "Scheda video", "broadcom-wl": "Wi-Fi", "video-intel": "Scheda video",
    "video-amd": "Scheda video", "codec": "Scheda video", "steam-devices": "Controller", "xone": "Controller", "xpadneo": "Controller",
    "solaar": "Tastiere e mouse", "piper": "Tastiere e mouse", "openrazer": "Tastiere e mouse", "volanti": "Controller", "hplip": "Stampante",
    "brother": "Stampante", "gutenprint": "Stampante", "scanner": "Scanner", "v4l2loopback": "Webcam", "input-remapper": "Tastiere e mouse"}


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
    regole = [r for r in REGOLE + ALTERNATIVE if any(k in t for k in r["parole"]) or any(re.search(r"\b" + re.escape(w), k) for w in parole if len(w) >= 3 for k in r["parole"])]
    tolte = {r["sostituisce"] for r in regole if r.get("sostituisce")} if any(
        k in t for r in regole if r.get("sostituisce") for k in r["parole"]) else set()
    regole = [r for r in regole if r["id"] not in tolte]
    nomi = sorted({p for r in regole for p in r["pacchetti"]})
    repo = _cache_pacchetti(nomi) if nomi else {}
    gia, attivi, collegati = installati(nomi), repo_attivi(), rileva()
    adatte = _adatte(collegati)
    voci += [proposta(r, {**_noti(), **repo}, gia, attivi, r["id"] in adatte) for r in regole]
    # 2. dispositivi collegati che corrispondono: ti dico se funzionano già
    disp = [d for d in collegati if any(w in d["nome"].lower() for w in parole if len(w) >= 3)]
    for d in disp:
        if d["funziona"]:
            voci.insert(0, {"id": "ok:" + d["id"], "titolo": d["nome"], "tipo": "funziona",
                            "spiega": trad("Collegato e già riconosciuto (driver: %s).") % ", ".join(d["driver"]),
                            "nota": "", "pacchetti": [], "installato": True, "disponibile": False, "adatto": True})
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
    # quello che riguarda i dispositivi collegati sta per primo e da solo; il resto è diviso per tipo
    mie = [v for v in voci if v.get("adatto") or v["tipo"] == "firmware"]
    gruppi = [{"tipo": "mio", "titolo": trad("Per il tuo PC"), "voci": mie}] if mie else []
    for tipo, titolo in TIPI:
        g = [v for v in voci if v["tipo"] == tipo and v not in mie]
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
    if voce.get("copr") and not voce.get("pacchetti"):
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
    if any(p.startswith("akmod-") for p in voce.get("pacchetti") or []):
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

    if "--catalogo" in args:
        from collections import Counter
        c = catalogo(forza="--forza" in args)
        print("%d driver; fonti non lette: %s" % (len(c["voci"]), ", ".join(c["mancano"]) or "nessuna"))
        for chiave in ("tipo", "categoria"):
            print("  " + ", ".join("%s %d" % x for x in Counter(v[chiave] for v in c["voci"]).most_common()))
        for v in c["voci"]:
            if v["perche"]:
                print("  %-52s %-10s %s%s" % (v["titolo"][:52], v["repo"] or "-", "si installa" if v["disponibile"] else "solo la pagina",
                                             " (per questo PC)" if v["adatto"] else ""))
        return 0

    import threading
    from PySide6.QtCore import QObject, Signal, Slot
    import core

    class Api(QObject):
        pronto = Signal("QVariantList")
        risultati = Signal(str, "QVariantMap")
        tutti = Signal("QVariantMap")
        riga = Signal(str)
        finito = Signal(bool, str)

        @Slot()
        def carica(self):
            threading.Thread(target=lambda: self.pronto.emit(panoramica()), daemon=True).start()

        @Slot(bool)
        def catalogo(self, forza):
            def lavora():
                if not forza:
                    self.tutti.emit(catalogo(rete=False))                 # subito quello che si sa già
                self.tutti.emit(catalogo(forza=forza))                    # poi gli elenchi aggiornati delle fonti
            threading.Thread(target=lavora, daemon=True).start()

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
                mok, p = False, None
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
                elif p and p.returncode in (126, 127):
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
