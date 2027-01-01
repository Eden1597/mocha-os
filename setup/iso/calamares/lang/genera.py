#!/usr/bin/python3
"""Le traduzioni dell'installatore, una per lingua di Mocha OS. Da rilanciare quando cambiano le frasi qui o in testi.py:

  python3 genera.py               riscrive i file
  python3 genera.py --controlla   dice soltanto se sono da rifare

Parte dalla traduzione ufficiale (calamares_LINGUA-3.3.14.ts, la stessa versione di Calamares della ISO), ci mette sopra
le nostre frasi e scrive calamares_LINGUA.qm: Calamares la preferisce alla propria. Le frasi del nostro aspetto vanno in
../branding/mocha/lang/calamares-mocha_LINGUA.qm. Qui sotto c'è l'italiano, in testi.py le altre lingue.
"""
import json
import os
import struct
import sys
import xml.etree.ElementTree as ET

import testi

VERSIONE = "3.3.14"

FRASI = {
    "calamares-sidebar": [("About", "Informazioni", ""), ("current step", "passo attuale", ""), ("done", "fatto", "")],
    "Config": [("Keyboard model has been set to %1.", "Modello di tastiera: %1.", "@label, %1 is keyboard model, as in Apple Magic Keyboard"),
               ("Set timezone to %1.", "Fuso orario: %1.", "@action")],
    "PartitionViewStep": [
        ("<strong>Erase</strong> disk <strong>%2</strong> (%3) and install %1", "<strong>Cancella</strong> il disco <strong>%2</strong> (%3) e installa %1", "@info"),
        ("<strong>Replace</strong> a partition on disk <strong>%2</strong> (%3) with %1", "<strong>Sostituisce</strong> una partizione del disco <strong>%2</strong> (%3) con %1", "@info"),
        ("<strong>Manual</strong> partitioning on disk <strong>%1</strong> (%2)", "Partizioni scelte <strong>a mano</strong> sul disco <strong>%1</strong> (%2)", "@info")],
    "CreatePartitionTableJob": [("Creating new <strong>%1</strong> partition table on <strong>%2</strong> (%3)…", "Nuova tabella <strong>%1</strong> su <strong>%2</strong> (%3)", "@status")],
    "CreatePartitionJob": [
        ("Create new <strong>%1MiB</strong> partition on <strong>%3</strong> (%2) with entries <em>%4</em>", "Nuova partizione da <strong>%1 MiB</strong> su <strong>%3</strong> (%2), tipo <em>%4</em>", "@info"),
        ("Create new %1MiB partition on %3 (%2) with entries %4", "Nuova partizione da %1 MiB su %3 (%2), tipo %4", "@title"),
        ("Create new %1MiB partition on %3 (%2)", "Nuova partizione da %1 MiB su %3 (%2)", "@title"),
        ("Create new %2MiB partition on %4 (%3) with file system %1", "Nuova partizione %1 da %2 MiB su %4 (%3)", "@title"),
        ("Create new <strong>%1MiB</strong> partition on <strong>%3</strong> (%2)", "Nuova partizione da <strong>%1 MiB</strong> su <strong>%3</strong> (%2)", "@info"),
        ("Create new <strong>%2MiB</strong> partition on <strong>%4</strong> (%3) with file system <strong>%1</strong>", "Nuova partizione <strong>%1</strong> da <strong>%2 MiB</strong> su <strong>%4</strong> (%3)", "@info")],
    "ChangeFilesystemLabelJob": [
        ("Set filesystem label <strong>%1</strong> to partition <strong>%2</strong>", "Etichetta <strong>%1</strong> alla partizione <strong>%2</strong>", "@info"),
        ("Setting filesystem label <strong>%1</strong> to partition <strong>%2</strong>…", "Etichetta <strong>%1</strong> alla partizione <strong>%2</strong>…", "@status")],
    "FormatPartitionJob": [
        ("Format partition %1 (file system: %2, size: %3 MiB) on %4", "Formatta la partizione %1 (%2, %3 MiB) su %4", "@title"),
        ("Format <strong>%3MiB</strong> partition <strong>%1</strong> with file system <strong>%2</strong>", "Formatta in <strong>%2</strong> la partizione <strong>%1</strong> da <strong>%3 MiB</strong>", "@info")],
    "ResizePartitionJob": [("Resize <strong>%2MiB</strong> partition <strong>%1</strong> to <strong>%3MiB</strong>", "Porta la partizione <strong>%1</strong> da <strong>%2 MiB</strong> a <strong>%3 MiB</strong>", "@info")],
    "FillGlobalStorageJob": [
        ("Install %1 on <strong>new</strong> %2 system partition", "Installa %1 su una <strong>nuova</strong> partizione %2", "@info"),
        ("Set up <strong>new</strong> %2 partition with mount point <strong>%1</strong> and features <em>%3</em>", "<strong>Nuova</strong> partizione %2 per <strong>%1</strong> (<em>%3</em>)", "@info"),
        ("Set up <strong>new</strong> %2 partition with mount point <strong>%1</strong>%3", "<strong>Nuova</strong> partizione %2 per <strong>%1</strong>%3", "@info"),
        ("Install %2 on %3 system partition <strong>%1</strong> with features <em>%4</em>", "Installa %2 sulla partizione %3 <strong>%1</strong> (<em>%4</em>)", "@info"),
        ("Install %2 on %3 system partition <strong>%1</strong>", "Installa %2 sulla partizione %3 <strong>%1</strong>", "@info"),
        ("Set up %3 partition <strong>%1</strong> with mount point <strong>%2</strong> and features <em>%4</em>", "Partizione %3 <strong>%1</strong> per <strong>%2</strong> (<em>%4</em>)", "@info"),
        ("Set up %3 partition <strong>%1</strong> with mount point <strong>%2</strong>%4…", "Partizione %3 <strong>%1</strong> per <strong>%2</strong>%4", "@info")],
    "SetPartFlagsJob": [
        ("Set flags on partition %1", "Contrassegni della partizione %1", "@title"),
        ("Set flags on %1MiB %2 partition", "Contrassegni della partizione %2 da %1 MiB", "@title"),
        ("Set flags on new partition", "Contrassegni della nuova partizione", "@title"),
        ("Set flags on partition <strong>%1</strong> to <strong>%2</strong>", "Partizione <strong>%1</strong>: contrassegno <strong>%2</strong>", "@info"),
        ("Set flags on %1MiB <strong>%2</strong> partition to <strong>%3</strong>", "Partizione <strong>%2</strong> da %1 MiB: contrassegno <strong>%3</strong>", "@info"),
        ("Set flags on new partition to <strong>%1</strong>", "Nuova partizione: contrassegno <strong>%1</strong>", "@info"),
        ("Setting flags <strong>%2</strong> on partition <strong>%1</strong>…", "Contrassegno <strong>%2</strong> alla partizione <strong>%1</strong>…", "@status"),
        ("Setting flags <strong>%3</strong> on %1MiB <strong>%2</strong> partition…", "Contrassegno <strong>%3</strong> alla partizione <strong>%2</strong> da %1 MiB…", "@status"),
        ("Setting flags <strong>%1</strong> on new partition…", "Contrassegno <strong>%1</strong> alla nuova partizione…", "@status")],
}


# Frasi ufficiali riscritte come parla Mocha OS: dirette, col «tu», una cosa per frase. Valgono in ogni punto in cui compaiono.
VOCE = {
    "%1 Installer": "Installa %1",
    "This program will ask you some questions and set up %2 on your computer.": "Poche domande, poi %2 si installa da solo.",
    "Requirements checking for module '%1' is complete.": "Guardo se il PC va bene…",
    "System-requirements checking is complete.": "Controllo finito.",
    "Partitions": "Disco",
    "Users": "Account",
    "Welcome": "Benvenuto",
    "Finish": "Fine",
    "Select storage de&vice:": "Installa s&u:",
    "Current:": "Adesso:",
    "Unpartitioned space or unknown partition table": "Spazio vuoto o non riconosciuto",  # mai solo «vuoto»: Calamares lo scrive anche per un disco pieno che non sa leggere
    '<strong>Erase disk</strong><br/>This will <font color="red">delete</font> all data currently present on the selected storage device.':
        '<strong>Usa tutto il disco</strong><br/><font color="#f38ba8">Cancella tutto</font> quello che c\'è sul disco: file, programmi e altri sistemi.',
    "<strong>Install alongside</strong><br/>The installer will shrink a partition to make room for %1.":
        "<strong>Affianca al sistema che c'è</strong><br/>Riduce una partizione per fare posto a %1. Prima copia altrove i file importanti.",
    "<strong>Replace a partition</strong><br/>Replaces a partition with %1.":
        "<strong>Sostituisci una partizione</strong><br/><font color=\"#f38ba8\">Cancella</font> la partizione che scegli e ci mette %1. Le altre restano come sono.",
    "<strong>Manual partitioning</strong><br/>You can create or resize partitions yourself.":
        "<strong>Scegli tu le partizioni</strong><br/>Per chi sa già come dividere il disco.",
    "Type here to test your keyboard": "Prova la tastiera qui",
    "Type here to test your keyboard…": "Prova la tastiera qui",
    "Switch Keyboard:": "Cambia tastiera:",
    "What is your name?": "Come ti chiami?",
    "Your Full Name": "Nome e cognome",
    "What name do you want to use to log in?": "Nome per entrare nel PC",
    "login": "minuscole, senza spazi",
    "En&crypt system": "&Cripta il disco. Se perdi la password, perdi i dati.",
    "Passphrase": "Password del disco",
    "Confirm passphrase": "Ripeti la password",
    "Password is too short": "Almeno 6 caratteri",
    "What is the name of this computer?": "Come si chiama questo PC?",
    "<small>This name will be used if you make the computer visible to others on a network.</small>": "<small>Lo vedono gli altri dispositivi della tua rete.</small>",
    "Computer Name": "Nome del PC",
    "Choose a password to keep your account safe.": "Scegli una password",
    "Repeat Password": "Ripeti la password",
    "Log in automatically without asking for the password.": "Entra senza chiedere la password",
    "<small>If more than one person will use this computer, you can create multiple accounts after installation.</small>":
        "<small>Se il PC lo usano in più persone, aggiungi gli altri account dopo.</small>",
    "The %1 installer is about to make changes to your disk in order to install %2.<br/><strong>You will not be able to undo these changes.</strong>":
        "Modifico il disco come scritto nel riepilogo.<br/><strong>I dati cancellati non si recuperano.</strong>",
    "This is an overview of what will happen once you start the install procedure.": "Ecco che cosa succede quando premi «Installa».",
    "Go &Back": "Torna al &riepilogo",
    "This computer does not satisfy some of the recommended requirements for installing %1.<br/>Installation can continue, but some features might be disabled.":
        "Puoi installare %1 anche così, ma prima leggi qui:",
    "There is not enough drive space. At least %1 GiB is required.": "Poco spazio sul disco: servono almeno %1 GB",
    "Please enter the same passphrase in both boxes.": "Le due password non sono uguali",
    "Install %1 <strong>alongside</strong> another operating system": "Installa %1 <strong>accanto</strong> al sistema che c'è",
    "Install %1 <strong>alongside</strong> another operating system on disk <strong>%2</strong> (%3)":
        "Installa %1 <strong>accanto</strong> al sistema che c'è sul disco <strong>%2</strong> (%3)",
    "Continue with Installation?": "Installo Mocha OS?",
    "Cancel Installation?": "Annullo l'installazione?",
    "Do you really want to cancel the current install process?\nThe installer will quit and all changes will be lost.": "L'installazione si ferma e le scelte fatte si perdono.",
    "Cancel the installation process without changing the system.": "Esci senza cambiare niente.",
    "&Yes": "&Sì",
    "<h1>All done.</h1><br/>%1 has been installed on your computer.<br/>You may now restart into your new system, or continue using the %2 Live environment.":
        "<h1>Fatto</h1><br/>%1 è installato.<br/>Riavvia per cominciare. Togli la chiavetta quando il PC si riaccende.",
    "&Restart now": "&Riavvia quando premo «Fatto»",
    "<h1>Installation Failed</h1><br/>%1 has not been installed on your computer.<br/>The error message was: %2.":
        "<h1>L'installazione si è fermata</h1><br/>%1 non è stato installato.<br/>Messaggio: %2.",
    "Installation Failed": "L'installazione si è fermata",
    "This computer does not satisfy the minimum requirements for installing %1.<br/>Installation cannot continue.": "Su questo PC %1 non si può installare. Ecco che cosa manca:",
    "The system does not have enough working memory. At least %1 GiB is required.": "Poca memoria: servono almeno %1 GB",
    "The system is not plugged in to a power source.": "Collega l'alimentatore: se la batteria finisce, l'installazione si rovina",
    "The system is not connected to the Internet.": "Senza Internet: puoi installare lo stesso, gli aggiornamenti li fai dopo",
    # quelle che la traduzione ufficiale non ha ancora e che si possono vedere
    "Waiting for %n module(s)…": ["Un momento…", "Un momento…"],
    "Running %1 operation…": "%1…",
    "Create a swap file.": "Crea un file di scambio.",
    "Unpack filesystems": "Copio Mocha OS",
    "Configuring <pre>sudo</pre> users…": "Preparo gli amministratori…",
    "Clear flags on partition <strong>%1</strong>": "Partizione <strong>%1</strong>: nessun contrassegno",
    "Clear flags on %1MiB <strong>%2</strong> partition": "Partizione <strong>%2</strong> da %1 MiB: nessun contrassegno",
    "Clear flags on new partition": "Nuova partizione: nessun contrassegno",
    "Clearing flags on partition <strong>%1</strong>…": "Tolgo i contrassegni alla partizione <strong>%1</strong>…",
    "Clearing flags on %1MiB <strong>%2</strong> partition…": "Tolgo i contrassegni alla partizione <strong>%2</strong> da %1 MiB…",
    "Clearing flags on new partition…": "Tolgo i contrassegni alla nuova partizione…",
    "Creating new volume group named %1…": "Nuovo gruppo di volumi %1…",
    "Creating new volume group named <strong>%1</strong>…": "Nuovo gruppo di volumi <strong>%1</strong>…",
    "Deactivating volume group named %1…": "Spengo il gruppo di volumi %1…",
    "Deactivating volume group named <strong>%1</strong>…": "Spengo il gruppo di volumi <strong>%1</strong>…",
    "Removing Volume Group named %1…": "Tolgo il gruppo di volumi %1…",
    "Removing Volume Group named <strong>%1</strong>…": "Tolgo il gruppo di volumi <strong>%1</strong>…",
    "Resize volume group named <strong>%1</strong> from <strong>%2</strong> to <strong>%3</strong>": "Porta il gruppo di volumi <strong>%1</strong> da <strong>%2</strong> a <strong>%3</strong>",
    "Resizing volume group named %1 from %2 to %3…": "Porto il gruppo di volumi %1 da %2 a %3…",
    "Select your preferred region, or use the default settings": "Scegli la regione, o lascia quella proposta",
    "Select your preferred zone within your region": "Scegli la zona",
    "You can fine-tune language and locale settings below": "Qui sotto puoi cambiare lingua e formati",
}


def impronta(testo):
    """La funzione con cui QTranslator cerca le frasi (elfHash)."""
    h = 0
    for b in testo:
        h = ((h << 4) + b) & 0xffffffff
        g = h & 0xf0000000
        if g:
            h ^= g >> 24
        h &= ~g & 0xffffffff
    return h or 1


def campo(tipo, dati):
    return struct.pack(">BI", tipo, len(dati)) + dati


def ufficiali(ts):
    """Frasi della traduzione ufficiale: {(contesto, inglese, nota): [forme tradotte]}."""
    out = {}
    for ctx in ET.parse(ts).getroot().iter("context"):
        nome = ctx.findtext("name") or ""
        for m in ctx.iter("message"):
            t = m.find("translation")
            if t is None or t.get("type") in ("unfinished", "vanished", "obsolete"):
                if "_en-" not in ts or t is None or t.get("type") != "unfinished":     # l'inglese è tutto «da finire»: vale lo stesso
                    continue
            forme = [f.text or "" for f in t.iter("numerusform")] if m.get("numerus") == "yes" else [t.text or ""]
            if any(forme):
                out[(nome, m.findtext("source") or "", m.findtext("comment") or "")] = forme
    return out


def sorgenti(ts):
    """Tutte le chiavi, anche quelle che la traduzione ufficiale non ha ancora."""
    return [(c.findtext("name") or "", m.findtext("source") or "", m.findtext("comment") or "")
            for c in ET.parse(ts).getroot().iter("context") for m in c.iter("message")]


def scrivi_qm(percorso, frasi, lingua):
    """frasi: {(contesto, inglese, nota): [forme]}; la forma 0 vale per 1 (in francese e portoghese anche per 0), la 1 per gli altri."""
    messaggi, indice = b"", []
    for (contesto, en, nota), forme in frasi.items():
        en, nota = en.encode(), nota.encode()
        indice.append((impronta(en + nota), len(messaggi)))
        messaggi += b"".join(campo(3, f.encode("utf-16-be")) for f in forme)
        messaggi += campo(8, nota) + campo(6, en) + campo(7, contesto.encode()) + b"\x01"
    tavola = b"".join(struct.pack(">II", *x) for x in sorted(indice))
    qm = (bytes.fromhex("3cb86418caef9c95cd211cbf60a1bddd") + campo(0xa7, lingua.encode())
          + campo(0x88, b"\x03\x01" if lingua in ("fr", "pt_BR") else b"\x01\x01")
          + campo(0x42, tavola) + campo(0x69, messaggi))
    if "--controlla" in sys.argv[1:]:
        with open(percorso, "rb") as f:
            if f.read() != qm:
                sys.exit("da rifare: " + percorso)
        return
    with open(percorso, "wb") as f:
        f.write(qm)


def avviso(lingua):
    titolo, frase, originale = testi.AVVISO[lingua]
    return ('<h1>%s</h1><p>%s<br/>%s: <a href="https://fedoraproject.org/" style="color:#f2b48c">fedoraproject.org</a></p>'
            % (titolo, frase, originale))


def lingua_mocha(lingua):
    """Le nostre frasi in una lingua: (quelle con contesto e nota, quelle che valgono ovunque)."""
    if lingua == "it_IT":
        precise, voce = {(c, en, nota): [it] for c, fr in FRASI.items() for en, it, nota in fr}, VOCE
    else:
        n = testi.LINGUE.index(lingua)
        precise = {k: [v[n]] for k, v in testi.MOCHA.items()}
        voce = {k: v[n] for k, v in testi.VOCE.items() if v[n]} | testi.SOLO.get(lingua, {})
    precise[("show", testi.AVVISO["en"][1], "")] = [testi.AVVISO[lingua][1]]        # mentre si installa (show.qml)
    precise[("show", testi.AVVISO["en"][2], "")] = [testi.AVVISO[lingua][2]]
    precise[("Config", "<h1>Welcome to the %1 installer</h1>", "")] = [avviso(lingua)]
    return precise, voce


def luoghi_e_tastiere(qui):
    """tz_LINGUA.qm e kb_LINGUA.qm: Calamares ha i nomi delle città e delle tastiere solo in inglese. In luoghi-tastiere.json
    quelli di Unicode CLDR e di xkeyboard-config."""
    with open(os.path.join(qui, "luoghi-tastiere.json"), encoding="utf-8") as f:
        dati = json.load(f)
    for lingua, d in dati.items():
        for tipo, gruppi in d.items():
            scrivi_qm(os.path.join(qui, "%s_%s.qm" % (tipo, lingua)),
                      {(("QObject", en, g) if tipo == "tz" else (g, en, "")): [v] for g, frasi in gruppi.items() for en, v in frasi.items()}, lingua)


def main():
    qui = os.path.dirname(os.path.abspath(__file__))
    aspetto = os.path.join(qui, "../branding/mocha/lang")
    os.makedirs(aspetto, exist_ok=True)
    for lingua in ("it_IT",) + testi.LINGUE:
        precise, voce = lingua_mocha(lingua)
        scrivi_qm(os.path.join(aspetto, "calamares-mocha_%s.qm" % lingua), precise, lingua)
        ts = os.path.join(qui, "calamares_%s-%s.ts" % (lingua, VERSIONE))
        tutte, chiavi = ufficiali(ts), sorgenti(ts)
        assenti = set(voce) - {en for _, en, _ in chiavi}
        if assenti:
            print(lingua, "frasi cambiate in Calamares, da riguardare:", *sorted(assenti), sep="\n  ")
        tutte.update({k: voce[k[1]] if isinstance(voce[k[1]], list) else [voce[k[1]]] for k in chiavi if k[1] in voce})
        tutte.update(precise)
        scrivi_qm(os.path.join(qui, "calamares_%s.qm" % lingua), tutte, lingua)
        print("%s: %d frasi" % (lingua, len(tutte)))
    luoghi_e_tastiere(qui)


if __name__ == "__main__":
    main()
