#!/usr/bin/env python3
"""Mocha Tools — strumenti di Mocha OS.

  mt.py anteprima FILE...      anteprima veloce (frecce: file vicini, Spazio/Esc: chiudi)
  mt.py colore                 contagocce: colore dallo schermo negli appunti
  mt.py rinomina FILE...       rinomina intelligente con anteprima
  mt.py giochi                 Mocha Giochi (libreria Steam a tutto schermo)
  mt.py audio [prossima]       mixer (uscite e volume per app) / passa all'uscita successiva
  mt.py schermi                scelta rapida della disposizione degli schermi
  mt.py usb MOUNT              scheda della chiavetta appena collegata
  mt.py nota TESTO | note      aggiunge una nota / apre le note
  mt.py spegni FRASE           spegnimento programmato ("tra 30 min", "alle 23", "annulla")
  mt.py privacy                pillola privacy (microfono/webcam in uso)
  mt.py oggi (o giornata)      Giornata: riprendi da dove eri, impegni, note, musica; da lì Dove eravamo, Tempo d'uso, Il tuo Mocha, Acqua e pause
  mt.py riepilogo              riepilogo della settimana
  mt.py tempo                  tempo d'uso degli ultimi 7 giorni
  mt.py attivita [NOME]        scegli o avvia un'attivita' (lavoro, studio, serata)
  mt.py accento musica         accento dalla copertina del brano: acceso/spento
  mt.py impostazioni [PAGINA]  impostazioni di Mocha OS (rete, suono, schermi, aspetto, ...)
  mt.py benvenuto [primo]      guida di benvenuto (con "primo": solo se non ancora vista)
  mt.py ripristina [ripara|inizio]  rimette a posto Mocha OS, o torna all'aspetto iniziale
  mt.py chiedi [DOMANDA]       Mocha AI (assistente; --appunti riassumi/traduci/correggi)
  mt.py lens                   Mocha Lens: seleziona un pezzo di schermo e chiedi cosa c'è
  mt.py appunti                Appunti: forme di quello che hai copiato, copie recenti e frasi pronte
  mt.py incolla                incolla come… (forme diverse di quello che hai copiato)
  mt.py salute                 Salute: come sta il PC, cosa sistemare, e da lì Pulizia, Driver, Custodia e Ripristina
  mt.py perche                 perché l'ultima app non si è aperta
  mt.py domanda …              una domanda breve in una scheda (scegliere o scrivere): la usano i menu di Dolphin e i PDF
  mt.py calendario             apre l'app calendario, o dice che manca
  mt.py custodia [copia]       Custodia: copie cifrate dei file su un disco esterno
  mt.py telefono               Telefono: collega iPhone o Android, manda file, chi può comandare il PC
  mt.py sottotitoli            Sottotitoli dal vivo di quello che si sente dal PC (di nuovo per spegnere)
  mt.py detta                  Detta ovunque: parli e il testo compare dove stai scrivendo (di nuovo = ho finito)
  mt.py cattura [foto|testo|colore…]  Cattura: foto, video, testo, pagina intera, colore o una domanda sullo schermo
  mt.py cattura-lunga          Cattura lunga: la pagina scorre da sola e diventa una sola immagine o un PDF
  mt.py trasmetti              Trasmetti alla TV: lo schermo del PC su una TV vicina, senza cavo
  mt.py benessere              Acqua e pause: due promemoria gentili, spenti finché non li accendi
  mt.py windows [FILE]         Programmi Windows: elenco, Apri, Disinstalla, cartelle permesse; con un file chiede se aprirlo
  mt.py tv                     Mocha TV: giochi, streaming e video a tutto schermo, dal divano
  mt.py iltuomocha [ANNO]      Il tuo Mocha: l'anno in numeri, una scheda alla volta
  mt.py password               finestra della password di sistema (agente polkit, resta attivo)
  mt.py portale                permessi, «Apri con» e schermo condiviso chiesti dalle app (lo avvia D-Bus)
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TOOLS = {
    "anteprima": "quicklook", "colore": "colorpick", "rinomina": "rename", "giochi": "games",
    "audio": "audio", "schermi": "screens", "usb": "usb", "foto-iphone": "iphone", "nota": "notes", "note": "notes",
    "spegni": "shutdown", "privacy": "privacy", "oggi": "today", "giornata": "today", "riepilogo": "weekly",
    "tempo": "screentime", "attivita": "activities", "preparo": "preparo", "accento": "musicaccent", "isola": "island", "sessione": "sessions", "dove": "timeline", "testo": "snippets", "incolla": "incolla", "perche": "perche", "ponte": "ponte", "telefono": "ponte", "webcam-motore": "webcam", "custodia": "custodia", "promemoria": "reminders", "ricordami": "reminders", "pdf": "pdf", "pulizia": "cleanup", "lento": "slow", "impostazioni": "settings", "benvenuto": "welcome", "live": "live", "ripristina": "ripristino", "chiedi": "ai", "lens": "ai", "tv": "tv", "iltuomocha": "year", "anno": "year", "password": "polkit", "password-ui": "polkit", "portale": "portale", "portale-ui": "portale", "abbina": "abbina", "domanda": "domanda", "installa": "installa", "driver": "driver", "driver-ui": "driver", "sottotitoli": "sottotitoli", "cattura-lunga": "lunga", "cattura": "cattura", "detta": "detta", "appunti": "appunti", "trasmetti": "trasmetti", "benessere": "benessere", "cambio": "cambio", "windows": "windows", "salute": "salute", "calendario": "calendario",
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in TOOLS:
        print(__doc__)
        return 2
    mod = importlib.import_module("tools." + TOOLS[sys.argv[1]])
    return mod.main(sys.argv[1], sys.argv[2:]) or 0


if __name__ == "__main__":
    sys.exit(main())
