#!/usr/bin/env python3
"""Le azioni pronte di Mocha AI: si eseguono sul PC, senza IA e senza chiavi.

comandi.py chiama riconosci() per ogni pezzo di frase e fai() per eseguirlo. L'elenco che si vede nella finestra è GRUPPI:
ogni frase che c'è lì deve essere capita (lo controlla test_comandi.py).

Un'azione è un dizionario {kind: "azione", id, label, …}. In più può avere:
  info      è una domanda: conta la risposta, non c'è niente da segnare come fatto
  conferma  non si annulla: prepara() chiede prima, con questa frase
"""
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

HOME = os.path.expanduser("~")
SHARE = os.path.join(HOME, ".local/share")
TOOLS = os.path.join(SHARE, "mochaglass-tools")
MT = os.path.join(TOOLS, "mt.py")
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


class NonRiuscito(Exception):
    """L'azione non è andata; il testo dice perché e che cosa fare."""


# ------------------------------------------------------------------ l'elenco che si vede
# (etichetta, frase): la frase che finisce con uno spazio si completa a mano. «net» = serve Internet.
GRUPPI = [
    {"nome": "Audio e musica", "voci": [
        ("Alza il volume", "Alza il volume"), ("Volume al 30%", "Volume al 30%"), ("Togli l'audio", "Togli l'audio"),
        ("Spegni il microfono", "Spegni il microfono"), ("Cambia uscita audio", "Cambia uscita audio"),
        ("Metti in pausa", "Metti in pausa la musica"), ("Prossima canzone", "Prossima canzone"),
        ("Che canzone è?", "Che canzone è?")]},
    {"nome": "Schermo", "voci": [
        ("Abbassa la luminosità", "Abbassa la luminosità al 40%"), ("Luce notturna", "Accendi la luce notturna"),
        ("Spegni lo schermo", "Spegni lo schermo"), ("Disponi gli schermi", "Disponi gli schermi"),
        ("Mostra la scrivania", "Mostra la scrivania"), ("Fai uno screenshot", "Fai uno screenshot"),
        ("Registra lo schermo", "Registra lo schermo"), ("Copia il testo dallo schermo", "Copia il testo dallo schermo")]},
    {"nome": "Promemoria e tempo", "voci": [
        ("Ricordami domani alle 9…", "Ricordami domani alle 9 di "), ("Che promemoria ho?", "Che promemoria ho?"),
        ("Timer di 10 minuti", "Timer di 10 minuti"), ("Quanto manca al timer?", "Quanto manca al timer?"),
        ("Scrivi una nota…", "Nota: "), ("Che giorno è?", "Che giorno è?"),
        ("Quanto manca a Natale?", "Quanto manca a Natale?")]},
    {"nome": "Concentrazione", "voci": [
        ("Non disturbare per un'ora", "Metti non disturbare per un'ora"), ("Concentrazione 50 min", "Avvia una sessione di concentrazione di 50 minuti"),
        ("Modalità gioco", "Attiva la modalità gioco"), ("Modalità relax", "Attiva la modalità relax"), ("Prepara il lavoro", "Inizia l'attività lavoro")]},
    {"nome": "File", "voci": [
        ("Cerca un file…", "Cerca il file "), ("Copia un file in Scaricati…", "Copia in Scaricati il file "),
        ("Copia l'allegato in Documenti", "Copia il file in allegato in Documenti"), ("Crea una cartella…", "Crea la cartella "), ("Apri Scaricati", "Apri la cartella Scaricati"),
        ("L'ultimo file scaricato", "Mostra l'ultimo file scaricato"), ("Quanto spazio ho?", "Quanto spazio ho sul disco?"),
        ("Libera spazio", "Libera spazio sul disco"), ("Svuota il Cestino", "Svuota il cestino")]},
    {"nome": "App", "voci": [
        ("Apri un'app…", "Apri "), ("Chiudi un'app…", "Chiudi "), ("Installa un'app…", "Installa "),
        ("Aggiorna il sistema", "Aggiorna il sistema"), ("Perché un'app non si apre?", "Perché un'app non si apre?")]},
    {"nome": "Rete e dispositivi", "voci": [
        ("Sono connesso a Internet?", "Sono connesso a Internet?"), ("Accendi il Wi-Fi", "Accendi il Wi-Fi"), ("Accendi il Bluetooth", "Accendi il Bluetooth"),
        ("Collega il telefono", "Collega il telefono"), ("Stampanti", "Apri le impostazioni della stampante"), ("Trasmetti alla TV", "Trasmetti alla TV")]},
    {"nome": "Internet", "net": True, "voci": [
        ("Che tempo fa domani?", "Che tempo fa domani?"), ("Cerca sul web…", "Cerca su Internet "), ("Cerca su YouTube…", "Cerca su YouTube "),
        ("Apri un sito…", "Apri il sito ")]},
    {"nome": "Conti e misure", "voci": [
        ("Quanto fa 15% di 80?", "Quanto fa 15% di 80?"), ("Quanti km sono 5 miglia?", "Quanti km sono 5 miglia?")]},
    {"nome": "Il PC", "voci": [
        ("Perché il PC è lento?", "Perché il PC è lento?"), ("Quanta batteria ho?", "Quanta batteria ho?"),
        ("Cambia lo sfondo", "Cambia lo sfondo"), ("Mostra le scorciatoie", "Mostra le scorciatoie"),
        ("Blocca lo schermo", "Blocca lo schermo"), ("Spegni tra 30 minuti", "Spegni il PC tra 30 minuti"), ("Riavvia il PC", "Riavvia il PC")]},
]


# ------------------------------------------------------------------ parole che cambiano da persona a persona
INFINITI = {"aprire": "apri", "chiudere": "chiudi", "mettere": "metti", "alzare": "alza", "abbassare": "abbassa", "spegnere": "spegni",
            "accendere": "accendi", "attivare": "attiva", "disattivare": "disattiva", "togliere": "togli", "cercare": "cerca", "trovare": "trova",
            "ricordarmi": "ricordami", "impostare": "imposta", "avviare": "avvia", "mostrarmi": "mostrami", "mostrare": "mostra", "dirmi": "dimmi",
            "svuotare": "svuota", "installare": "installa", "riavviare": "riavvia", "bloccare": "blocca", "fare": "fai", "farmi": "fammi",
            "cambiare": "cambia", "registrare": "registra", "aumentare": "aumenta", "diminuire": "diminuisci", "copiare": "copia",
            "aggiornare": "aggiorna", "liberare": "libera", "annullare": "annulla", "collegare": "collega", "sospendere": "sospendi", "creare": "crea"}


def semplifica(seg):
    """«Per favore, puoi aprire Firefox?» -> «apri Firefox». Il resto della frase non cambia."""
    s = seg.strip()
    s = re.sub(r"^(?:(?:ehi|hey|ciao|ok|senti|scusa)\b[ ,]*)?(?:mocha(?: ai)?\b[ ,]*)?", "", s, flags=re.I) or s
    s = re.sub(r"^per (?:favore|piacere|cortesia)[ ,]*", "", s, flags=re.I)
    m = re.match(r"^(?:mi |ti va di )?(?:puoi|potresti|riesci a|sapresti|vorrei|voglio|devo)\s+(\w+)\b", s, re.I)
    if m and m.group(1).lower() in INFINITI:
        s = INFINITI[m.group(1).lower()] + s[m.end():]
    s = re.sub(r"[ ,]*\b(?:per (?:favore|piacere|cortesia)|grazie)[ .!?]*$", "", s, flags=re.I)
    return re.sub(r"\s*[.!?]+$", "", s).strip()


CARTELLE = {"scaricati": "DOWNLOAD", "download": "DOWNLOAD", "downloads": "DOWNLOAD", "documenti": "DOCUMENTS", "immagini": "PICTURES",
            "foto": "PICTURES", "video": "VIDEOS", "musica": "MUSIC", "scrivania": "DESKTOP", "desktop": "DESKTOP"}
NOMI_CARTELLE = {"DOWNLOAD": "Scaricati", "DOCUMENTS": "Documenti", "PICTURES": "Immagini", "VIDEOS": "Video", "MUSIC": "Musica", "DESKTOP": "Scrivania"}
SITI = {"youtube": "youtube.com", "gmail": "mail.google.com", "google": "google.com", "google maps": "maps.google.com", "maps": "maps.google.com",
        "whatsapp": "web.whatsapp.com", "whatsapp web": "web.whatsapp.com", "facebook": "facebook.com", "instagram": "instagram.com",
        "wikipedia": "it.wikipedia.org", "amazon": "amazon.it", "netflix": "netflix.com", "google drive": "drive.google.com", "outlook": "outlook.com"}
MOTORI = {"youtube": ("YouTube", "https://www.youtube.com/results?search_query="), "google": ("Google", "https://www.google.com/search?q="),
          "wikipedia": ("Wikipedia", "https://it.wikipedia.org/w/index.php?search="), "maps": ("Google Maps", "https://www.google.com/maps/search/?api=1&query="),
          "google maps": ("Google Maps", "https://www.google.com/maps/search/?api=1&query="), "amazon": ("Amazon", "https://www.amazon.it/s?k=")}
WEB = ("Internet", "https://duckduckgo.com/?q=")
# chi arriva da Windows o dal Mac le chiama così: (programma, nomi possibili dei .desktop)
SINONIMI = {"blocco note": ("un editor di testo", ["org.kde.kwrite", "org.kde.kate", "org.gnome.TextEditor"]),
            "notepad": ("un editor di testo", ["org.kde.kwrite", "org.kde.kate", "org.gnome.TextEditor"]),
            "word": ("LibreOffice Writer", ["libreoffice-writer"]), "excel": ("LibreOffice Calc", ["libreoffice-calc"]),
            "powerpoint": ("LibreOffice Impress", ["libreoffice-impress"]), "paint": ("KolourPaint", ["org.kde.kolourpaint"]),
            "esplora file": ("Dolphin", ["org.kde.dolphin"]), "esplora risorse": ("Dolphin", ["org.kde.dolphin"]), "finder": ("Dolphin", ["org.kde.dolphin"]),
            "gestore file": ("Dolphin", ["org.kde.dolphin"]), "i file": ("Dolphin", ["org.kde.dolphin"]),
            "terminale": ("il terminale", ["kitty", "com.mitchellh.ghostty", "org.kde.konsole"]),
            "prompt dei comandi": ("il terminale", ["kitty", "com.mitchellh.ghostty", "org.kde.konsole"]),
            "calcolatrice": ("la calcolatrice", ["org.kde.kcalc", "org.gnome.Calculator", "org.kde.kalk"]),
            "calendario": ("il calendario", ["org.kde.merkuro.calendar", "org.kde.korganizer"]),
            "browser": ("il browser", []), "internet": ("il browser", []), "posta": ("la posta", []), "email": ("la posta", [])}
# strumenti di Mocha OS: parole dette -> (argomenti di mt.py, che cosa si apre)
STRUMENTI = [
    (r"(?:apri |mostra )?(?:il |la )?(?:task manager|gestione attivita|monitor di sistema)", ["lento"], "«Perché è lento?»"),
    (r"(?:libera|recupera|fai) (?:un po' di )?spazio(?: (?:sul|nel) (?:disco|pc|computer))?|(?:pulisci|fai pulizia) ?(?:(?:il|del|nel) (?:pc|computer|disco))?|apri (?:la )?pulizia", ["pulizia"], "Pulizia"),
    (r"(?:disponi|cambia|configura|gestisci) (?:gli |lo )?scherm[oi]|duplica lo schermo|estendi lo schermo", ["schermi"], "la scelta degli schermi"),
    (r"(?:apri |mostra )(?:il )?mixer|(?:volume|regola il volume) delle app", ["audio"], "il mixer delle app"),
    (r"(?:apri|mostra|leggi)(?:mi)? (?:le )?(?:mie )?note|che note ho", ["note"], "le note"),
    (r"(?:mostra|dimmi|apri)(?:mi)? (?:la )?(?:giornata|la mia giornata|schermata oggi)|cosa (?:ho|c'e) (?:da fare )?oggi", ["oggi"], "Oggi"),
    (r"(?:dove eravamo|cosa stavo facendo|riapri quello che stavo facendo)", ["dove"], "«Dove eravamo»"),
    (r"(?:collega|connetti|abbina|apri) (?:il |l'|un )?(?:mio )?(?:telefono|cellulare|smartphone|iphone|android)|manda (?:una foto|un file) al telefono", ["telefono"], "Telefono"),
    (r"trasmetti(?: lo schermo)? (?:alla|sulla) (?:tv|televisione)|collega(?: la| alla)? (?:tv|televisione)", ["trasmetti"], "Trasmetti alla TV"),
    (r"(?:attiva|accendi|apri|metti|spegni|disattiva|togli) (?:i )?sottotitoli(?: dal vivo)?", ["sottotitoli"], "i sottotitoli dal vivo"),
    (r"(?:fai|fammi|avvia) (?:una |il )?(?:copia|backup)(?: di sicurezza)?(?: de(?:i|gli) (?:miei )?(?:file|documenti)| del (?:pc|computer))?|apri (?:la )?custodia", ["custodia"], "Custodia"),
    (r"(?:prendi|copia|scegli) un colore(?: dallo schermo)?|(?:apri )?(?:il )?contagocce", ["colore"], "il contagocce"),
    (r"detta(?:re|tura)?(?: ovunque)?|(?:avvia|inizia|apri) (?:la )?dettatura", ["detta"], "Detta ovunque"),
    (r"(?:fai |avvia )?(?:una )?cattura lunga|(?:fai |cattura )(?:uno screenshot di )?tutta la pagina", ["cattura-lunga"], "Cattura lunga"),
    (r"(?:apri |mostra )(?:il )?tempo (?:d'uso|di utilizzo)|quanto tempo (?:ho passato|passo) al (?:pc|computer)", ["tempo"], "il tempo d'uso"),
    (r"(?:attiva|imposta|metti)? ?(?:il )?promemoria (?:per bere|dell'acqua|delle pause)|(?:apri )?acqua e pause", ["benessere"], "Acqua e pause"),
    (r"(?:apri |avvia )?mocha tv", ["tv"], "Mocha TV"),
    (r"(?:apri|mostra)(?:mi)? (?:i )?(?:miei )?giochi", ["giochi"], "Mocha Giochi"),
    (r"(?:apri|mostra|rifai) (?:la )?(?:guida(?: di benvenuto)?|benvenuto)|come si usa (?:mocha os|il pc|questo pc)", ["benvenuto"], "la guida di benvenuto"),
    (r"perche (?:un'app|l'app|un programma|l'ultima app|il programma|questa app)? ?non si (?:apre|avvia)|un'app non si apre", ["perche"], "«Perché non si apre»"),
    (r"(?:ripara|ripristina) mocha os|(?:salva|esporta|riprendi|importa) (?:il )?(?:mio |tuo )?mocha(?: in un file| da un file)?|(?:salva|esporta) (?:tutte )?le (?:mie )?impostazioni", ["ripristina"], "Ripristina"),
    (r"(?:chi usa|chi sta usando) (?:il )?(?:microfono|la webcam|la fotocamera)|(?:apri|mostra) (?:la )?privacy", ["privacy"], "Privacy"),
]
# pagine delle Impostazioni: parole dette -> pagina di mt.py impostazioni
PAGINE = [
    (r"stampant[ei]", "sistema:kcm_printer_manager", "Stampanti"), (r"(?:wi-?fi|rete|internet|connession[ei])", "rete", "Rete e Internet"),
    (r"bluetooth", "rete:kcm_bluetooth", "Bluetooth"), (r"(?:suono|audio|casse|cuffie|microfono)", "suono", "Suono"),
    (r"(?:scherm[oi]|monitor|risoluzione)", "schermi", "Schermi"), (r"(?:aspetto|tema|temi|colori|icone|caratteri)", "aspetto", "Aspetto"),
    (r"notifiche", "notifiche", "Notifiche"), (r"(?:energia|batteria|sospensione|risparmio energetico)", "energia", "Energia"),
    (r"(?:tastiera|mouse|touchpad|puntatore|scorciatoie)", "input", "Tastiera e mouse"), (r"(?:app|app predefinite|programmi)", "app", "App"),
    (r"(?:account|utente|password)", "account", "Account e privacy"), (r"(?:sistema|lingua|data|ora|data e ora)", "sistema", "Sistema"),
    (r"accessibilita", "accessibilita", "Accessibilità"), (r"mocha ai", "ai", "Mocha AI"),
]


def _a(ident, label, **altro):
    return dict({"kind": "azione", "id": ident, "label": label}, **altro)


def _spegni_quando(t):
    """La stessa lettura dell'orario di «mt.py spegni»: «alle 23 e mezza», «a mezzanotte»."""
    tools = os.path.join(SHARE, "mochaglass-tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    try:
        from tools import shutdown
        r = shutdown.parse("spegni " + t)
    except Exception:
        return None
    return r and r[1]


# ------------------------------------------------------------------ riconoscere
def riconosci(t, seg):
    """t = frase senza accenti e minuscola, seg = com'è scritta. -> azione oppure None. Non fa e non cambia niente."""
    import comandi
    f = lambda p: re.fullmatch(p, t)
    # --- spegnimento programmato: prima degli altri, così «alle 23» non si perde
    if f(r"(?:annulla|ferma|togli) (?:lo )?(?:spegnimento|riavvio)(?: programmato)?|non spegnere piu(?: il pc)?"):
        return _a("annulla-spegni", "Annulla lo spegnimento programmato")
    m = f(r"(spegni|sospendi|riavvia)(?:mi)?(?: (?:il )?(?:pc|computer|sistema))? ((?:tra|fra|alle|all'|all|a mezzanotte) ?.*)")
    if m:
        quando = _spegni_quando(m.group(2)) or _quando(m.group(2))
        if quando:
            return _a("spegni-poi", "%s alle %s" % ({"spegni": "Spegni il PC", "sospendi": "Sospendi il PC", "riavvia": "Riavvia il PC"}[m.group(1)],
                                                   quando.strftime("%H:%M")), testo="%s alle %s" % (m.group(1), quando.strftime("%H:%M")))
        return None
    # --- musica
    if f(r"(?:metti (?:in )?pausa|ferma|pausa|interrompi|stoppa)(?: (?:la |il |alla )?(?:musica|canzone|brano|video))?") and (t.startswith("metti") or " " in t):
        return _a("musica", "Metti in pausa", cosa="pause")
    if f(r"(?:riprendi|fai ripartire|riavvia|continua|fai partire|metti|avvia|riproduci) (?:la |il )?(?:musica|canzone|brano)"):
        return _a("musica", "Fai partire la musica", cosa="play")
    if f(r"(?:(?:metti |passa alla |vai alla |salta alla )?(?:la )?(?:prossima|successiva) (?:canzone|traccia)|(?:prossimo|successivo) brano|"
         r"(?:metti |passa alla |vai alla )?(?:la )?canzone (?:successiva|dopo)|(?:salta|cambia) (?:questa |la )?(?:canzone|traccia|brano)|salta (?:il |questo )?brano)"):
        return _a("musica", "Prossima canzone", cosa="next")
    if f(r"(?:(?:metti |torna alla |rimetti )?(?:la )?canzone (?:precedente|di prima)|(?:metti |rimetti )?(?:il )?brano precedente|canzone prima)"):
        return _a("musica", "Canzone precedente", cosa="previous")
    if f(r"(?:dimmi )?(?:che|quale|cos'e|cosa e) ?(?:canzone|brano|musica)?(?: e| sta suonando| c'e| e questa| e questo| sto ascoltando)") and re.search(r"canzone|brano|musica|suonando|ascoltando", t):
        return _a("canzone", "Che canzone è", info=True)
    # --- audio
    if f(r"(?:cambia|passa all'altra|passa alla prossima) (?:l')?uscita(?: audio)?|cambia (?:casse|cuffie)|passa (?:alle|a) (?:cuffie|casse)"):
        return _a("mt", "Cambia uscita audio", args=["audio", "prossima"], fatto="Ho cambiato uscita audio.")
    m = f(r"(spegni|disattiva|silenzia|muta|togli|accendi|attiva|riattiva) (?:il )?(?:mio )?microfono")
    if m:
        on = m.group(1) in ("accendi", "attiva", "riattiva")
        return _a("microfono", "Microfono " + ("acceso" if on else "spento"), acceso=on)
    # --- schermo e catture
    if f(r"spegni (?:lo schermo|gli schermi|il monitor)(?: adesso| ora)?"):
        return _a("schermo-spento", "Spegni lo schermo")
    if f(r"(?:mostra(?:mi)?|vai (?:alla|sulla)|torna (?:alla|sul)) (?:la |il )?(?:scrivania|desktop)|(?:riduci|minimizza|nascondi) (?:tutto|tutte le finestre|tutte le app)"):
        return _a("scrivania", "Mostra la scrivania")
    if f(r"(?:fai|fammi|scatta|cattura) (?:uno? |una )?(?:screenshot|schermata|foto (?:dello|allo) schermo|cattura(?: dello schermo)?)|cattura (?:lo schermo|una zona(?: dello schermo)?)"):
        return _a("avvia", "Cattura una zona dello schermo", cmd=["spectacle", "-r"], fatto="Scegli la zona da catturare. Poi puoi salvarla o copiarla.")
    if f(r"(?:fai |cattura )(?:uno screenshot )?(?:di )?tutto lo schermo|(?:fai )?(?:uno )?screenshot (?:intero|a schermo intero|di tutto lo schermo)"):
        return _a("avvia", "Cattura tutto lo schermo", cmd=["spectacle", "-f"], fatto="Catturo tutto lo schermo.")
    if f(r"(?:registra|fai un video de(?:llo|l)|riprendi) (?:lo )?(?:schermo|video dello schermo|una zona dello schermo)"):
        return _a("avvia", "Registra lo schermo", cmd=["spectacle", "-R", "region"], fatto="Scegli la zona e parte la registrazione.")
    if f(r"(?:copia|leggi|estrai|prendi) (?:il )?testo (?:da(?:llo|l| una)?|nello) ?(?:schermo|immagine|zona(?: dello schermo)?)"):
        return _a("testo-schermo", "Copia il testo dallo schermo")
    # --- Wi-Fi, Bluetooth, rete
    m = f(r"(accendi|attiva|abilita|spegni|disattiva|disabilita|togli) (?:il |la )?(wi-?fi|bluetooth|rete senza fili)")
    if m:
        on = m.group(1) in ("accendi", "attiva", "abilita")
        if m.group(2) == "bluetooth":
            a = _a("bluetooth", "Bluetooth " + ("acceso" if on else "spento"), acceso=on)
            if not on:
                a["conferma"] = "Spengo il Bluetooth? Mouse, tastiera e cuffie Bluetooth smettono di funzionare finché non lo riaccendi."
                a["pulsante"] = "Spegni il Bluetooth"
            return a
        return _a("wifi", "Wi-Fi " + ("acceso" if on else "spento"), acceso=on)
    if f(r"(?:sono|siamo|e|il pc e|c'e|funziona) (?:connesso|collegato|connessa|collegata|connessione|internet|l'internet)(?: (?:a|ad|alla) ?(?:internet|rete))?|(?:ho|c'e) (?:internet|la connessione|connessione)|(?:perche )?internet non (?:va|funziona)|non (?:va|funziona) (?:internet|il wi-?fi)"):
        return _a("rete", "Controlla la connessione", info=True)
    if f(r"(?:a )?(?:che|quale) (?:rete|wi-?fi) (?:sono (?:connesso|collegato|connessa|collegata)|sto usando|uso)"):
        return _a("rete", "Controlla la connessione", info=True)
    if f(r"(?:dimmi |mostra(?:mi)? )?(?:qual e )?(?:il )?(?:mio )?(?:indirizzo )?ip(?: del pc| di questo pc)?"):
        return _a("ip", "Indirizzo IP del PC", info=True)
    # --- file detti a parole
    import file_pronti
    a = file_pronti.riconosci(t, seg)
    if a:
        return a
    if f(r"svuota(?:re)? (?:il )?(?:cestino|cestino del pc)"):
        return _a("cestino", "Svuota il Cestino", conferma="", pulsante="Svuota il Cestino")
    if f(r"(?:apri|mostra(?:mi)?|guarda) (?:il )?cestino"):
        return _a("avvia", "Apri il Cestino", cmd=["dolphin", "trash:/"], fatto="Apro il Cestino.")
    if f(r"(?:mostra(?:mi)?|trova|cerca|dov'e|apri) (?:l'|il mio )?ultimo (?:file )?(?:scaricato|download)|(?:l')?ultimo (?:file )?scaricato|dov'e (?:il file|quello) che ho (?:appena )?scaricato"):
        return _a("ultimo-scaricato", "Mostra l'ultimo file scaricato")
    m = f(r"(?:apri|mostra(?:mi)?|vai (?:in|a|alla|nella|nei|negli)|portami (?:in|a|nei)) (la cartella |cartella |le |la |i |gli |il )?(?:dei |delle |degli |mie |miei )?(" + "|".join(CARTELLE) + r")")
    if m and (m.group(2) not in ("musica", "video", "foto") or "cartella" in (m.group(1) or "")):
        c = CARTELLE[m.group(2)]
        return _a("cartella", "Apri " + NOMI_CARTELLE[c], cartella=c)
    if f(r"(?:quanto spazio (?:ho|c'e|mi resta|resta|e rimasto)(?: libero)?|spazio libero|quanto e pieno il disco)(?: (?:ancora|libero))?(?: (?:sul|nel|su) (?:disco|pc|computer))?"):
        return _a("spazio", "Spazio libero sul disco", info=True)
    # --- appunti
    if f(r"(?:cosa ho|cos'ho|che cosa ho) copiato|(?:leggi|dimmi) (?:gli appunti|cosa ho copiato)"):
        return _a("appunti", "Leggi gli appunti", info=True)
    if f(r"(?:svuota|cancella|pulisci) (?:gli )?appunti|(?:svuota|cancella) (?:la )?cronologia degli appunti"):
        return _a("svuota-appunti", "Svuota gli appunti", pulsante="Svuota gli appunti",
                  conferma="Cancello tutto quello che hai copiato finora? Non si può recuperare.")
    # --- promemoria, timer, calendario
    if f(r"(?:che|quali) promemoria (?:ho|ci sono)|(?:mostra(?:mi)?|leggi|dimmi|elenca) (?:i )?(?:miei )?promemoria"):
        return _a("promemoria-elenco", "Leggi i promemoria", info=True)
    if f(r"quanto manca(?: (?:al|alla fine del|per il))? timer|(?:che|quali) timer (?:ho|ci sono)|mostra (?:i )?timer"):
        return _a("timer-elenco", "Quanto manca al timer", info=True)
    if f(r"(?:annulla|ferma|cancella|togli|spegni) (?:il |i |tutti i )?timer"):
        return _a("timer-annulla", "Annulla il timer")
    if f(r"(?:dimmi )?(?:che or[ae] (?:sono|e)|che ora fai|l'ora)"):
        return _a("ora", "Che ore sono", info=True)
    m = f(r"(?:dimmi )?che giorno (?:e|sara|era)(?: (oggi|domani|dopodomani|ieri))?|(?:dimmi )?(?:la )?data di oggi|(?:quanti|quanto) ne abbiamo(?: oggi)?")
    if m:
        return _a("giorno", "Che giorno è", info=True, scarto={"domani": 1, "dopodomani": 2, "ieri": -1}.get(m.group(1), 0))
    m = f(r"quant[oi] (?:giorni )?manca(?:no)? (?:a|al|all'|alla) ?(natale|capodanno|pasqua|ferragosto|epifania|befana|(?:primo|\d{1,2}) (?:" + "|".join(MESI) + r"))")
    if m:
        return _a("mancano", "Quanto manca", info=True, a=m.group(1))
    # --- attività
    m = f(r"(?:inizia|avvia|apri|prepara|attiva|comincia)(?: (?:l'attivita|il|lo|la|attivita))? ?(lavoro|studio|serata)")
    if m and "mocha studio" not in t and ("attivita" in t or t.split()[0] in ("inizia", "prepara", "comincia")):
        return _a("mt", "Attività " + m.group(1), args=["attivita", m.group(1)], fatto="Preparo l'attività %s." % m.group(1).capitalize())
    # --- PC
    if f(r"perche (?:il |questo )?(?:pc|computer|sistema)? ?(?:e|va) (?:cosi )?(?:lento|piano)(?: adesso| ora| oggi)?|(?:il |questo )?(?:pc|computer) (?:e|va) (?:molto |troppo )?lento"):
        return _a("lento", "Perché il PC è lento", info=True)
    if f(r"(?:quanta|a quanto e la|come sta la|livello della) batteria(?: (?:ho|resta|mi resta|c'e))?|(?:a )?quanto e carica la batteria"):
        return _a("batteria", "Quanta batteria c'è", info=True)
    if f(r"(?:quanta (?:memoria|ram) (?:ho|uso|e libera|sto usando)|memoria libera)"):
        return _a("memoria", "Memoria del PC", info=True)
    if f(r"(?:che|quanto e|a che) (?:temperatura|caldo)(?: (?:ha|e|fa))? (?:il )?(?:pc|computer|processore)|temperatura del (?:pc|computer|processore)"):
        return _a("temperatura", "Temperatura del PC", info=True)
    if f(r"da quanto (?:tempo )?(?:e acceso|sta acceso) (?:il |questo )?(?:pc|computer)|da quanto (?:il )?(?:pc|computer) e acceso"):
        return _a("acceso", "Da quanto è acceso il PC", info=True)
    if f(r"(?:che|quale) versione (?:di mocha os )?(?:ho|uso|e|sto usando)(?: di mocha os)?|versione di mocha os"):
        return _a("versione", "Versione di Mocha OS", info=True)
    m = f(r"(?:metti|attiva|accendi|imposta|usa) (?:il |la |le )?(?:modalita |profilo )?(risparmio energetico|prestazioni(?: (?:massime|al massimo|elevate))?|bilanciato|bilanciata)")
    if m:
        p = "power-saver" if m.group(1).startswith("risp") else "performance" if m.group(1).startswith("prest") else "balanced"
        return _a("profilo", {"power-saver": "Risparmio energetico", "performance": "Prestazioni al massimo", "balanced": "Profilo bilanciato"}[p], profilo=p)
    if f(r"(?:aggiorna|fai gli aggiornamenti|installa gli aggiornamenti|cerca aggiornamenti|ci sono aggiornamenti|controlla gli aggiornamenti)(?: (?:il |del |le |tutte le |di )?(?:pc|computer|sistema|mocha os|app|programmi))?"):
        return _a("store", "Apri gli aggiornamenti", app="", fatto="Apro Mocha Store: gli aggiornamenti sono nella pagina «Aggiornamenti».")
    if f(r"(?:installa|scarica)(?:mi)? (?:un'app|un programma|una app|app|programmi)|come (?:si )?install[oa] (?:un'app|un programma|le app|i programmi)|(?:apri )?(?:il |lo )?(?:store|negozio)(?: delle app)?"):
        return _a("store", "Apri Mocha Store", app="", fatto="Apro Mocha Store: cerca l'app e premi Installa. Non servono file scaricati dai siti.")
    m = re.fullmatch(r"(installa|scarica|disinstalla|rimuovi|togli)(?:mi)? (?:l'app |il programma |l'applicazione |il gioco )?([\w][\w .+\-']{1,40})", t)
    if m and (m.group(1) in ("installa", "disinstalla") or re.search(r"\b(?:app|programma|applicazione|gioco) ", t)):
        nome = re.split(r"(?i)^\S+ (?:l'app |il programma |l'applicazione |il gioco )?", seg, maxsplit=1)[-1].strip()
        via = m.group(1) not in ("installa", "scarica")
        return _a("store", ("Disinstalla " if via else "Installa ") + nome, app=nome,
                  fatto="Apro Mocha Store: cerca «%s», apri la sua scheda e premi %s." % (nome, "Rimuovi" if via else "Installa"))
    if f(r"(?:cambia|scegli|metti|imposta) (?:lo |uno |un altro |un nuovo )?sfondo|cambia (?:il )?tema|(?:apri )?mocha studio|personalizza (?:il pc|il desktop|mocha os|la scrivania)"):
        return _a("avvia", "Apri Mocha Studio", cmd=[sys.executable, os.path.join(SHARE, "mochaglass-studio/studio.py")], fatto="Apro Mocha Studio: qui cambi sfondo, tema e colori.")
    if f(r"(?:mostra(?:mi)?|apri|quali sono|elenca) (?:tutte )?(?:le )?(?:scorciatoie|combinazioni di tasti)(?: da tastiera)?"):
        return _a("scorciatoie", "Mostra le scorciatoie")
    if f(r"(?:apri |mostra )?(?:il )?pannello di controllo|(?:apri|mostra) (?:le )?impostazioni(?: (?:del|di) (?:pc|sistema|mocha os))?"):
        return _a("mt", "Apri le Impostazioni", args=["impostazioni"], fatto="Apro le Impostazioni.")
    m = f(r"(?:apri|mostra|vai (?:alle|nelle)) (?:le )?impostazioni (?:del(?:la|lo|le|l')?|dei|degli|di)? ?(?:l')?(.+)") or \
        f(r"(?:aggiungi|configura|installa|collega) (?:una |la |il |un )?(stampante|mouse|tastiera|cuffie bluetooth|cuffie)")
    if m:
        for pat, pagina, nome in PAGINE:
            if re.fullmatch(pat, m.group(1).strip()) or (m.group(1) == "cuffie bluetooth" and pagina == "rete:kcm_bluetooth"):
                return _a("mt", "Impostazioni: " + nome, args=["impostazioni", pagina], fatto="Apro le Impostazioni: %s." % nome)
        return None
    for pat, args, nome in STRUMENTI:
        if f(pat):
            return _a("mt", "Apri " + nome, args=args, fatto="Apro " + nome + ".")
    # --- Internet
    m = f(r"(?:dimmi )?(?:che tempo (?:fa|fara|c'e)|com'e il (?:tempo|meteo)|(?:il )?meteo|previsioni(?: del tempo)?)(?: (?:di |per |a )?(oggi|domani|dopodomani|adesso|ora|fuori))?")
    if m and (m.group(1) or " " in t):
        return _a("meteo", "Che tempo fa", info=True, giorno={"domani": 1, "dopodomani": 2}.get(m.group(1), 0))
    motori = r"(internet|web|google|youtube|wikipedia|google maps|maps|amazon)"
    m = f(r"(?:cerca|cercami|trova) (?:su |sul |in )" + motori + r" (.+)")
    fine = None if m else f(r"(?:cerca|cercami|trova) (.+) (?:su |sul |in )" + motori)
    if m or fine:
        dove = (m.group(1) if m else fine.group(2))
        testo = re.sub(r"(?i)^\S+ (?:su |sul |in )" + motori + " ", "", seg) if m else re.sub(r"(?i) (?:su |sul |in )" + motori + "$", "", re.sub(r"^\S+ ", "", seg))
        nome, url = MOTORI.get(dove, WEB)
        return _a("sito", "Cerca «%s» su %s" % (testo, nome), url=url + urllib.parse.quote_plus(testo), fatto="Cerco «%s» su %s." % (testo, nome))
    m = f(r"(?:apri|vai (?:su|a|al)|visita|portami su) (?:il sito (?:di |della |del )?|la pagina (?:di )?|sito )?((?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,12}(?:/\S*)?)")
    if m and not os.path.splitext(m.group(1))[1][1:] in ("pdf", "txt", "doc", "docx", "odt", "jpg", "png", "zip", "mp3", "mp4", "xlsx", "py", "sh", "exe"):
        # si rilegge com'è scritto: negli indirizzi le maiuscole contano
        orig = re.search(r"(?i)(?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,12}(?:/\S*)?$", seg)
        u = orig.group(0) if orig else m.group(1)
        return _a("sito", "Apri " + re.sub(r"(?i)^https?://", "", u), url=u if re.match(r"(?i)https?://", u) else "https://" + u, fatto="Apro %s." % u)
    m = f(r"(?:apri|vai su) (il sito (?:di |della |del )?)?(" + "|".join(sorted(SITI, key=len, reverse=True)) + ")")
    if m and (m.group(1) or not _trova_app(m.group(2))):
        return _a("sito", "Apri " + SITI[m.group(2)], url="https://" + SITI[m.group(2)], fatto="Apro %s." % SITI[m.group(2)])
    # --- conti e misure
    m = f(r"(?:quanto (?:fa|e|fanno)|calcola(?:mi)?) (.+)")
    if m:
        r = conto(m.group(1))
        if r is not None:
            return _a("detto", "Conto", info=True, testo=r)
        r = _converti(m.group(1))
        return _a("detto", "Misura", info=True, testo=r) if r else None
    m = f(r"(?:quant[ieo] )(.+?) (?:sono|fanno|e|vale|valgono) (.+)") 
    if m:
        r = _converti("%s in %s" % (m.group(2), m.group(1)))
        return _a("detto", "Misura", info=True, testo=r) if r else None
    m = f(r"(?:converti|trasforma) (.+)")
    if m:
        r = _converti(m.group(1))
        return _a("detto", "Misura", info=True, testo=r) if r else None
    # --- app
    m = f(r"(?:chiudi|esci da|termina) (tutte le (?:finestre|app)|tutto)")
    if m:
        return _a("chiudi", "Chiudi tutte le finestre", app="", conferma="Chiudo tutte le finestre? Se c'è un lavoro non salvato, di solito l'app ti chiede prima se salvarlo.",
                  pulsante="Chiudi tutto")
    m = f(r"(?:chiudi|esci da) (?:l'app |il programma |l'applicazione )?(.+)")
    if m and m.group(1) not in ("la sessione", "sessione", "la finestra", "finestra"):
        a = _trova_app(m.group(1)) or _sinonimo(m.group(1))
        return _a("chiudi", "Chiudi " + a[1], app=a[0], nome=a[1]) if a else None
    m = f(r"(?:apri|avvia|lancia|mostra(?:mi)?) (?:l'app |il |la |l'|un |una |le )?(.+)")
    app = m and _trova_app(m.group(1))
    esatta = app and comandi.norm(app[1]) == m.group(1)
    if m and m.group(1) in SINONIMI and not esatta and (_sinonimo(m.group(1)) or not app):
        if m.group(1) == "calcolatrice" and not _sinonimo("calcolatrice"):
            return _a("detto", "Calcolatrice", info=True, testo="I conti li faccio io: scrivi per esempio «quanto fa 12 × 8» o «quanto fa 15% di 80».")
        a = _sinonimo(m.group(1))
        return {"kind": "app", "id": a[0], "label": "Apri " + a[1]} if a else None
    if app:
        return {"kind": "app", "id": app[0], "label": "Apri " + app[1]}
    if m and m.group(1) in CARTELLE:                 # «apri musica», se non c'è un'app che si chiama così
        c = CARTELLE[m.group(1)]
        return _a("cartella", "Apri " + NOMI_CARTELLE[c], cartella=c)
    return None


def _trova_app(nome):
    import comandi
    return comandi._find_app(nome)


def _app_predefinita(tipo):
    try:
        d = subprocess.run(["xdg-settings", "get", "default-url-scheme-handler", "mailto"] if tipo == "posta" else ["xdg-settings", "get", "default-web-browser"],
                           capture_output=True, text=True, timeout=4).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return d[:-8] if d.endswith(".desktop") else ""


def _cartelle_app():
    return [os.path.join(SHARE, "applications"), "/usr/share/applications", os.path.join(SHARE, "flatpak/exports/share/applications"),
            "/var/lib/flatpak/exports/share/applications"]


def _sinonimo(nome):
    """«word» -> il .desktop di LibreOffice Writer, se c'è."""
    s = SINONIMI.get(nome)
    if not s:
        return None
    nomi = s[1] or [_app_predefinita("posta" if nome in ("posta", "email") else "browser")]
    for n in nomi:
        if n and any(os.path.exists(os.path.join(d, n + ".desktop")) for d in _cartelle_app()):
            return n, s[0]
    return None


def _quando(t):
    """«tra 30 minuti», «tra un'ora e mezza», «alle 23:15» -> quando, oppure None."""
    import comandi
    if re.match(r"(tra|fra)\b", t):
        minuti = comandi.durata("per" + t[3:])
    else:
        t2 = re.sub(r"\s*(?:di (?:sera|notte|mattina)|in punto)$", "", t)
        minuti = comandi.durata("fino " + t2) if re.fullmatch(r"all[e']? ?(?:\d{1,2}|una)(?:[:.]\d{2}| e (?:mezza|un quarto))?", t2) else None
    return datetime.datetime.now() + datetime.timedelta(minutes=minuti) if minuti else None


def _misure():
    for p in (TOOLS, os.path.join(TOOLS, "tools")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import misure
    return misure


def conto(e):
    """«15% di 80», «12 x 8», «100 euro più 22%» -> «12». None se non è un conto."""
    e = e.strip(" ?=").lower()
    soldi = re.search(r"\beuro\b|€", e)
    e = re.sub(r"\s*(?:\beuro\b|€)", "", e)
    e = re.sub(r"\bil (?=\d)", "", e)
    for a, b in ((r"\bper ?cento\b", "%"), (r"\b(?:per|x)\b|×", "*"), (r"(?<=\d)x(?=\d)", "*"), (r"\bpiu\b", "+"), (r"\bmeno\b|−|–", "-"), (r"\bdiviso(?: per)?\b|÷|:", "/"),
                 (r"(?<=\d)\.(?=\d{3}\b)", ""), (r"(?<=\d),(?=\d)", ".")):
        e = re.sub(a, b, e)
    m = re.fullmatch(r"([\d.]+)\s*%\s*(?:di|del|su)\s*([\d.]+)", e)
    if m:
        e = "%s*%s/100" % m.groups()
    m = re.fullmatch(r"([\d.]+)\s*([+-])\s*([\d.]+)\s*%", e)
    if m:
        e = "%s*(1%s%s/100)" % m.groups()
    e = re.sub(r"([\d.]+)\s*%(?!\s*[\d(])", r"(\1/100)", e).replace("^", "**")
    if not re.fullmatch(r"[\d.+\-*/() ]+", e) or not re.search(r"\d\s*[)]*\s*[+\-*/]", e):
        return None
    m = _misure()
    try:
        return m.scrivi(m.calcola(e)) + (" €" if soldi else "")
    except ZeroDivisionError:
        return "Non si può dividere per zero."
    except (ValueError, SyntaxError, OverflowError, TypeError):
        return "Non si può dividere per zero." if re.search(r"/\s*0+(?:\.0+)?(?![.\d])", e) else None


def _converti(testo):
    c = _misure().converti(testo, chiesto=True, rete=False)
    return "%s = %s" % (c["da"], c["a"]) if c else None


# ------------------------------------------------------------------ eseguire
def _run(*cmd, timeout=8):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def _bg(*cmd):
    if not (os.path.isabs(cmd[0]) or shutil.which(cmd[0])):
        raise NonRiuscito("Su questo PC manca «%s»." % cmd[0])
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def _cartella_utente(nome):
    return _run("xdg-user-dir", nome)[1] or HOME


def _peso(n):
    for u in ("byte", "kB", "MB", "GB", "TB"):
        if n < 1000 or u == "TB":
            return ("%d %s" % (n, u) if u in ("byte", "kB") or n >= 100 else ("%.1f %s" % (n, u))).replace(".", ",")
        n /= 1000


def _data(d, anno=False):
    return "%s %d %s%s" % (GIORNI[d.weekday()], d.day, MESI[d.month - 1], " %d" % d.year if anno else "")


def _pasqua(a):
    g, c = a % 19, a // 100
    h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30
    i = h - h // 28 * (1 - 29 // (h + 1) * (21 - g) // 11)
    j = (a + a // 4 + i + 2 - c + c // 4) % 7
    p = i - j
    mese = 3 + (p + 40) // 44
    return datetime.date(a, mese, p + 28 - 31 * (mese // 4))


def quando_cade(nome, oggi=None):
    oggi = oggi or datetime.date.today()
    fissi = {"natale": (12, 25), "capodanno": (1, 1), "ferragosto": (8, 15), "epifania": (1, 6), "befana": (1, 6)}
    for a in range(oggi.year, oggi.year + 9):                       # fino a 8 anni avanti, per il 29 febbraio
        try:
            if nome == "pasqua":
                d = _pasqua(a)
            elif nome in fissi:
                d = datetime.date(a, *fissi[nome])
            else:
                g, m = nome.split()
                d = datetime.date(a, MESI.index(m) + 1, 1 if g == "primo" else int(g))
        except ValueError:
            continue
        if d >= oggi:
            return d
    return None


def cestino():
    """(quanti elementi, quanto pesano) nel Cestino della cartella personale."""
    d = os.path.join(SHARE, "Trash/files")
    voci = os.listdir(d) if os.path.isdir(d) else []
    peso = 0
    for v in voci:
        p = os.path.join(d, v)
        if os.path.isdir(p) and not os.path.islink(p):
            for r, _, ff in os.walk(p):
                for x in ff:
                    try:
                        peso += os.lstat(os.path.join(r, x)).st_size
                    except OSError:
                        pass
        else:
            try:
                peso += os.lstat(p).st_size
            except OSError:
                pass
    return len(voci), peso


def prepara(a, allegati=()):
    """-> (azione, None) se si può fare subito, oppure (None, {domanda, opzioni: [{testo, sotto, azione, danger}]}) se bisogna chiedere."""
    if a.get("kind") != "azione":
        return a, None
    if a["id"].startswith("file"):
        import file_pronti
        return file_pronti.prepara(a, allegati)
    if "conferma" not in a or a.get("confermato"):
        return a, None
    testo = a["conferma"]
    if a["id"] == "cestino":
        n, peso = cestino()
        if not n:
            return a, None
        testo = "Svuoto il Cestino? %s, %s in tutto. I file non si possono recuperare." % ("Un elemento" if n == 1 else "%d elementi" % n, _peso(peso))
    return None, {"domanda": testo, "opzioni": [{"testo": a["pulsante"], "sotto": "", "azione": dict(a, confermato=True), "danger": a["id"] in ("cestino", "svuota-appunti")}]}      # rosso solo dove si perde qualcosa


CIELO = [("storm", "temporali"), ("snow", "neve"), ("shower", "pioggia"), ("rain", "pioggia"), ("fog", "nebbia"), ("mist", "nebbia"),
         ("few-clouds", "poco nuvoloso"), ("clear", "sereno"), ("overcast", "coperto"), ("cloud", "nuvoloso")]


def _cielo(icona):
    return next((n for k, n in CIELO if k in icona), "tempo variabile")


def _meteo(giorno):
    code, out = _run(sys.executable, os.path.join(SHARE, "mochaglass-widgets/code/weather.py"), timeout=30)
    try:
        d = json.loads(out)
        vecchie = ""
        if d.get("stale"):      # senza rete valgono le ultime lette: si dice, e «adesso» non si può dire
            vecchie = " Sono le ultime previsioni lette, %s: ora non raggiungo Internet." % datetime.datetime.fromtimestamp(d["letto"]).strftime("il %d/%m alle %H:%M")
        if giorno == 0:
            g = d["days"][0]
            pioggia = [h["h"] for h in d.get("hours", []) if (h.get("rain") or 0) >= 50]
            if vecchie:
                return "%s, oggi: %s, tra %d° e %d°.%s" % (d["place"], _cielo(g["icon"]), g["min"], g["max"], vecchie)
            return "%s: adesso %s, %d°. Oggi tra %d° e %d°.%s" % (d["place"], d["text"].lower(), d["temp"], g["min"], g["max"],
                                                                 " Può piovere verso le %d." % int(pioggia[0]) if pioggia else "")
        g = d["days"][giorno]
        return "%s, %s: %s, tra %d° e %d°." % (d["place"], "domani" if giorno == 1 else "dopodomani", _cielo(g["icon"]), g["min"], g["max"]) + vecchie
    except (ValueError, KeyError, IndexError, TypeError):
        raise NonRiuscito("Non riesco a leggere le previsioni. Controlla di essere collegato a Internet e riprova.")


def _rete():
    code, conn = _run("nmcli", "networking", "connectivity", "check", timeout=10)
    _, attive = _run("nmcli", "-t", "-f", "TYPE,NAME", "connection", "show", "--active")
    con = ""
    for r in attive.splitlines():
        tipo, _, nome = r.partition(":")
        if tipo == "802-3-ethernet":
            con = "col cavo"
            break
        if tipo == "802-11-wireless" and not con:
            con = "col Wi-Fi «%s»" % nome.replace("\\:", ":")
    if conn == "full":
        return "Sì, Internet funziona%s." % (", sei collegato " + con if con else "")
    if conn == "portal":
        return "Sei collegato, ma questa rete vuole prima un accesso: apri il browser e segui la pagina che compare."
    if con:
        return "Sei collegato %s, ma Internet non risponde. Spegni e riaccendi il modem, poi riprova." % con
    return "No, il PC non è in rete. Accendi il Wi-Fi o collega il cavo."


def _stato_lento():
    """Che cosa pesa adesso, in una frase; i dettagli li mostra la finestra «Perché è lento?»."""
    nuclei = os.cpu_count() or 1
    carico = os.getloadavg()[0] / nuclei
    mem = _memoria()
    _, top = _run("ps", "-eo", "%cpu,comm", "--sort=-%cpu", "--no-headers")
    primo = next((r.split(None, 1) for r in top.splitlines() if r.split(None, 1)[1:] and r.split(None, 1)[1] not in ("ps", "python3")), None)
    if carico > 0.85:
        s = "Il processore è molto occupato"
    elif mem[0] / mem[1] > 0.88:
        s = "La memoria è quasi piena (%s su %s)" % (_peso(mem[0]), _peso(mem[1]))
    else:
        return "Adesso il PC non è sotto sforzo. Ti apro «Perché è lento?», così vedi che cosa consuma di più."
    return s + (": pesa soprattutto «%s»" % primo[1] if primo else "") + ". Ti apro «Perché è lento?», dove puoi metterlo in pausa o chiuderlo."


def _memoria():
    m = {}
    with open("/proc/meminfo") as fh:
        for r in fh:
            k, v = r.split(":", 1)
            m[k] = int(v.split()[0]) * 1024
    return m["MemTotal"] - m["MemAvailable"], m["MemTotal"]


def _chiudi(app, nome):
    """Come premere la X: ogni app può ancora chiedere se salvare."""
    for p in (TOOLS, os.path.join(TOOLS, "tools")):
        if p not in sys.path:
            sys.path.insert(0, p)
    from tools import sessions
    nostro = ("mochaglass-ai", "mocha-tools")
    aperte = [w["app"] for w in sessions.windows()]
    corto = app.split(".")[-1].lower()
    adatte = sorted({a for a in aperte if (a.lower() not in nostro if not app else a.lower() == app.lower() or a.lower() == corto or a.split(".")[-1].lower() == corto)})
    if not adatte:
        raise NonRiuscito("Non vedo finestre aperte di «%s»." % nome if app else "Non ci sono finestre da chiudere.")
    js = """const quali = %s; for (const w of workspace.windowList()) {
      if (w.normalWindow && w.closeable && (quali.includes(String(w.desktopFileName)) || quali.includes(String(w.resourceClass)))) w.closeWindow() }""" % json.dumps(adatte)
    if not sessions.kwin_script(js, "mochaglass-chiudi"):
        raise NonRiuscito("Non riesco a chiudere le finestre da qui.")
    sessions.kwin_unload("mochaglass-chiudi")
    return "Chiudo %s." % (nome if app else "tutte le finestre")


def fai(a):
    """Esegue l'azione e dice com'è andata. Se non riesce: NonRiuscito, con che cosa fare."""
    i = a["id"]
    if i.startswith("file"):
        import file_pronti
        return file_pronti.fai(a)
    if i == "detto":
        return a["testo"]
    if i == "mt":
        _bg(sys.executable, MT, *a["args"])
        return a["fatto"]
    if i == "avvia":
        # un attimo per far sparire Mocha AI o Hover dalla cattura
        cmd = ["sh", "-c", "sleep 0.4; exec \"$@\"", "_"] + a["cmd"] if a["cmd"][0] == "spectacle" else a["cmd"]
        if a["cmd"][0] == "spectacle" and not shutil.which("spectacle"):
            raise NonRiuscito("Su questo PC manca Spectacle, il programma delle catture. Lo trovi in Mocha Store.")
        _bg(*cmd)
        return a["fatto"]
    if i == "store":
        _bg(sys.executable, os.path.join(SHARE, "mochaglass-store/store.py"))
        return a["fatto"]
    if i == "sito":
        _bg("xdg-open", a["url"])
        return a["fatto"]
    if i == "annulla-spegni":
        if not os.path.exists(os.path.join(HOME, ".local/state/mochaglass-tools/spegnimento.json")) and not _spegnimento():
            return "Non c'è nessuno spegnimento programmato."
        _run(sys.executable, MT, "spegni", "annulla")
        return "Spegnimento annullato."
    if i == "spegni-poi":
        _bg(sys.executable, MT, "spegni", a["testo"])
        return a["label"] + ". Per fermarlo scrivi «annulla spegnimento»."
    if i == "musica":
        code, stato = _run("playerctl", "status")
        if code:
            raise NonRiuscito("Non c'è musica aperta. Apri un'app di musica o un video, poi riprova.")
        if _run("playerctl", a["cosa"])[0]:
            raise NonRiuscito("Il lettore non risponde. Prova dalla sua finestra.")
        return {"pause": "Musica in pausa.", "play": "Musica avviata.", "next": "Passo alla prossima.", "previous": "Torno alla canzone di prima."}[a["cosa"]]
    if i == "canzone":
        code, out = _run("playerctl", "metadata", "--format", "{{title}}\t{{artist}}")
        titolo, _, artista = out.partition("\t")
        if code or not titolo:
            return "Adesso non sta suonando niente."
        return "«%s»%s." % (titolo, " di " + artista if artista else "")
    if i == "microfono":
        if _run("wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0" if a["acceso"] else "1")[0]:
            raise NonRiuscito("Non trovo un microfono collegato.")
        return "Microfono %s." % ("acceso" if a["acceso"] else "spento: non ti sente nessuna app")
    if i == "schermo-spento":
        _bg("sh", "-c", "sleep 1.5; kscreen-doctor --dpms off")
        return "Spengo lo schermo. Muovi il mouse per riaccenderlo."
    if i == "scrivania":
        if _run("qdbus-qt6", "org.kde.KWin", "/KWin", "org.kde.KWin.showDesktop", "true")[0]:
            raise NonRiuscito("Non riesco a mostrare la scrivania. Prova con Windows+D.")
        return "Ecco la scrivania."
    if i == "testo-schermo":
        return _testo_schermo()
    if i in ("wifi", "bluetooth"):
        on = a["acceso"]
        if i == "wifi":
            _run("nmcli", "radio", "wifi", "on" if on else "off")
            vero = _run("nmcli", "radio", "wifi")[1] == "enabled"
        else:
            if on:
                _run("rfkill", "unblock", "bluetooth")
            _run("bluetoothctl", "power", "on" if on else "off")
            vero = bool(re.search(r"Powered: yes", _run("bluetoothctl", "show")[1]))
        nome = "Wi-Fi" if i == "wifi" else "Bluetooth"
        if vero != on:
            raise NonRiuscito("Il %s non si %s. Controlla nelle Impostazioni, alla voce Rete e Internet." % (nome, "accende" if on else "spegne"))
        return "%s %s." % (nome, "acceso" if on else "spento")
    if i == "rete":
        return _rete()
    if i == "ip":
        m = re.search(r"\bsrc (\S+)", _run("ip", "route", "get", "1.1.1.1")[1])
        return "Nella tua rete questo PC è %s." % m.group(1) if m else "Il PC non è in rete, quindi non ha un indirizzo."
    if i == "cestino":
        if not cestino()[0]:
            return "Il Cestino è già vuoto."
        if _run("ktrash6", "--empty", timeout=300)[0]:       # «gio» senza gvfs non sa svuotarlo: è la riserva
            _run("gio", "trash", "--empty", timeout=300)
        if cestino()[0]:
            raise NonRiuscito("Non sono riuscito a svuotarlo del tutto. Apri il Cestino e guarda che cosa resta.")
        return "Cestino svuotato."
    if i == "ultimo-scaricato":
        d = _cartella_utente("DOWNLOAD")
        ff = [p for p in glob.glob(os.path.join(glob.escape(d), "*")) if os.path.isfile(p) and not p.endswith((".part", ".crdownload"))]
        if not ff:
            return "La cartella Scaricati è vuota."
        p = max(ff, key=os.path.getmtime)
        _bg("dolphin", "--select", p)
        return "L'ultimo è «%s». Te lo mostro in Scaricati." % os.path.basename(p)
    if i == "cartella":
        _bg("xdg-open", _cartella_utente(a["cartella"]))
        return a["label"].replace("Apri", "Apro", 1) + "."
    if i == "spazio":
        u = shutil.disk_usage(HOME)
        pieno = u.used / max(1, u.used + u.free)
        return "Hai %s liberi su %s.%s" % (_peso(u.free), _peso(u.total), " Il disco è quasi pieno: scrivi «libera spazio»." if pieno > 0.9 else "")
    if i == "appunti":
        code, out = _run("wl-paste", "--no-newline", "--type", "text", timeout=3)
        return ("Hai copiato: " + (out if len(out) <= 400 else out[:400] + "…")) if out else "Non hai copiato nessun testo."
    if i == "svuota-appunti":
        if _run("qdbus-qt6", "org.kde.klipper", "/klipper", "org.kde.klipper.klipper.clearClipboardHistory")[0]:
            raise NonRiuscito("Non riesco a svuotare gli appunti da qui.")
        return "Appunti svuotati."
    if i == "promemoria-elenco":
        code, out = _run(sys.executable, MT, "ricordami", "elenco")
        righe = [r.split("\t", 1) for r in out.splitlines() if "\t" in r]
        if not righe:
            return "Nessun promemoria. Per crearne uno scrivi «ricordami domani alle 9 di…»."
        return "\n".join("- %s: %s" % (q, c) for q, c in righe[:12])
    if i in ("timer-elenco", "timer-annulla"):
        sys.path.insert(0, os.path.join(SHARE, "mochaglass-hover-extra"))
        import runner
        tt = runner.active_timers()
        if not tt:
            return "Nessun timer attivo."
        if i == "timer-elenco":
            return "\n".join("%s: mancano %s." % (d or "Timer", runner.human(round(s))) for _, d, s in tt)
        for u, _, _ in tt:
            runner.run("cancel:" + u)
        return "Timer annullato." if len(tt) == 1 else "%d timer annullati." % len(tt)
    if i == "ora":
        o = datetime.datetime.now()
        return ("È l'una" if o.hour in (1, 13) else "Sono le %d" % o.hour) + (" in punto." if o.minute == 0 else " e %d." % o.minute)
    if i == "giorno":
        d = datetime.date.today() + datetime.timedelta(days=a.get("scarto", 0))
        return {0: "Oggi è", 1: "Domani è", 2: "Dopodomani è", -1: "Ieri era"}[a.get("scarto", 0)] + " " + _data(d, True) + "."
    if i == "mancano":
        d = quando_cade(a["a"])
        if not d:
            raise NonRiuscito("Questa data non esiste.")
        n = (d - datetime.date.today()).days
        return "È oggi." if n == 0 else "Manca un giorno: è domani, %s." % _data(d) if n == 1 else "Mancano %d giorni: cade di %s." % (n, _data(d, d.year != datetime.date.today().year))
    if i == "lento":
        s = _stato_lento()
        _bg(sys.executable, MT, "lento")
        return s
    if i == "batteria":
        for b in sorted(glob.glob("/sys/class/power_supply/BAT*")):
            try:
                n = int(open(os.path.join(b, "capacity")).read())
                st = open(os.path.join(b, "status")).read().strip()
            except (OSError, ValueError):
                continue
            return "La batteria è al %d%%%s." % (n, ", in carica" if st == "Charging" else "")
        return "Questo PC non ha una batteria: va a corrente."
    if i == "memoria":
        u, t = _memoria()
        return "Stai usando %s di memoria su %s." % (_peso(u), _peso(t))
    if i == "temperatura":
        if TOOLS not in sys.path:
            sys.path.insert(0, TOOLS)
        import hw
        t = hw.temperature()
        if not t:
            raise NonRiuscito("Questo PC non dice le sue temperature.")
        return ", ".join("%s %d °C" % (k, round(v)) for k, v in t.items()) + "."
    if i == "acceso":
        s = int(float(open("/proc/uptime").read().split()[0]))
        g, o, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
        pezzi = ["%d giorn%s" % (g, "o" if g == 1 else "i")] * bool(g) + ["%d or%s" % (o, "a" if o == 1 else "e")] * bool(o) + ["%d minut%s" % (m, "o" if m == 1 else "i")] * (not g)
        return "Il PC è acceso da %s." % " e ".join(pezzi)
    if i == "versione":
        if TOOLS not in sys.path:
            sys.path.insert(0, TOOLS)
        import core
        return "Usi Mocha OS %s." % core.versione()
    if i == "profilo":
        import comandi
        comandi._modes().apply({"profile": a["profilo"]})
        return a["label"] + "."
    if i == "scorciatoie":
        _bg("gtk-launch", "mochaos-scorciatoie")
        return "Ecco le scorciatoie. Le riapri con Windows+/."
    if i == "meteo":
        return _meteo(a["giorno"])
    if i == "chiudi":
        return _chiudi(a["app"], a.get("nome", ""))
    raise NonRiuscito("Non so farlo.")


def _spegnimento():
    return _run("systemctl", "--user", "is-active", "mochaglass-spegni.timer")[1] == "active"


def _testo_schermo():
    import tempfile
    if not shutil.which("tesseract"):
        raise NonRiuscito("Per leggere il testo serve Tesseract. Lo trovi in Mocha Store.")
    for p in (TOOLS, os.path.join(TOOLS, "tools")):
        if p not in sys.path:
            sys.path.insert(0, p)
    from tools import island
    with tempfile.TemporaryDirectory(prefix="mocha-testo-") as d:
        f = os.path.join(d, "zona.png")
        _run("spectacle", "--region", "--background", "--nonotify", "--output", f, timeout=180)
        if not os.path.exists(f):
            return "Cattura annullata."
        testo = island.leggi_testo(f)
    if not testo:
        raise NonRiuscito("In quella zona non trovo testo. Prova a sceglierne una più grande.")
    subprocess.run(["wl-copy"], input=testo, text=True)
    return "Testo copiato:\n" + (testo if len(testo) <= 600 else testo[:600] + "…")


# ------------------------------------------------------------------ elenco e suggerimenti
def elenco(filtro=""):
    """I gruppi da mostrare. Con un filtro restano solo le voci che c'entrano."""
    if not filtro.strip():
        return [dict(g, voci=[list(v) for v in g["voci"]]) for g in GRUPPI]
    buone = {v[1] for v in simili(filtro, 12)}
    return [dict(g, voci=[list(v) for v in g["voci"] if v[1] in buone]) for g in GRUPPI if any(v[1] in buone for v in g["voci"])]


VUOTE = set("il lo la i gli le un uno una di a da in con su per tra fra e o ma che mi ti si ci al alla allo ai alle del della dello dei delle sul "
            "sulla nel nella l d un mio mia serve servirebbe bisogno sapere vedere dammi dimmi fammi puoi vorrei voglio come cosa quanto quanta quanti questo questa ho ha hai sono fare fai pc computer ".split())
UGUALI = {"carica": "batteria", "schermata": "screenshot", "computer": "pc"}      # parole che valgono proprio l'altra
AFFINI = {"wifi": "wi fi", "musica": "canzone", "brano": "canzone", "audio": "volume", "suono": "volume", "muto": "audio", "luce": "luminosita", "schermata": "screenshot",
          "foto": "screenshot", "programma": "app", "applicazione": "app", "software": "app", "sveglia": "timer", "memo": "nota", "appunto": "nota", "rete": "internet",
          "connessione": "internet", "cellulare": "telefono", "iphone": "telefono", "android": "telefono", "stampa": "stampante", "stampare": "stampante", "pulire": "spazio",
          "memoria": "spazio", "aggiornamenti": "aggiorna", "scaricare": "installa", "rallentato": "lento", "tasti": "scorciatoie", "previsioni": "tempo", "meteo": "tempo",
          "piove": "tempo", "schermate": "screenshot", "eliminare": "cestino", "cancellare": "cestino", "televisione": "tv", "monitor": "schermi", "tema": "sfondo", "documento": "file", "cartella": "file"}


def _parole(s):
    import comandi
    out = set()
    for w in re.findall(r"[a-z0-9%]+", comandi.norm(s).replace("wi-fi", "wifi")):
        w = UGUALI.get(w, w)
        if w not in VUOTE and len(w) > 1:
            out.add(w[:5])
            if w in AFFINI:
                out |= {x[:5] for x in AFFINI[w].split()}
    return out


def vicina(testo):
    """La sola voce dell'elenco che spiega tutte le parole dette («quanta carica ha la batteria»), oppure None.
    Non vale per le voci da completare."""
    q = _parole(testo)
    if not q or len(re.findall(r"\w+", testo)) < 3:           # una parola sola è troppo poco per agire: si mostrano i suggerimenti
        return None
    buone = [v for g in GRUPPI for v in g["voci"] if not v[1].endswith(" ") and all(x in _parole(v[0] + " " + v[1]) for x in q)]
    return buone[0][1] if len(buone) == 1 else None


def simili(testo, quanti=4, minimo=0):
    """Le voci dell'elenco più vicine a quello che è stato scritto; minimo = quanta parte delle parole deve tornare (da 0 a 1)."""
    q = _parole(testo)
    voti = []
    for g in GRUPPI:
        for v in g["voci"]:
            p = _parole(v[0] + " " + v[1])
            n = sum(1 for x in q if x in p or (len(x) >= 3 and any(y.startswith(x) for y in p)))
            if n and n >= minimo * len(q):
                voti.append((-n, len(voti), v))
    return [list(v) for _, _, v in sorted(voti)[:quanti]]
