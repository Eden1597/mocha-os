---
name: design-mocha
description: Use when creating, changing, restyling or reviewing anything the user sees in Mocha OS - a tool window, desktop widget, island card, menu, popup, icon, animation or interface text in QML under ~/.local/share/mochaglass-* or the org.cristiano.* plasmoids - and before telling Cristiano that such a change is ready.
---

# Design Mocha

Mocha OS è vetro scuro, un solo accento preso dallo sfondo, angoli ampi, frasi brevi. Ogni finestra deve sembrare fatta dalla stessa mano. Niente è «pronto» finché non l'hai **guardato** in una cattura.

## Procedura

1. **Leggi** [references/guida.md](references/guida.md): misure, colori, tempi, testi. Vince sulle finestre esistenti, che hanno ancora incoerenze. Se lo «Stato» in cima alla guida dice «proposta», usala per le cose nuove e non correggere quelle esistenti senza il sì di Cristiano.
2. **Parti dai componenti** in `~/.local/share/mochaglass-tools/qml/Mocha/` (strumenti: `Glass Txt Btn Ico Chiudi Theme`) o `~/.local/share/mochaglass-widgets/common/` (widget: `Card Txt Glyph Press Hint Accent`). Per la struttura guarda `Ponte.qml` (finestra) e `Usb.qml` (scheda che compare da sola), ma prendi le misure dalla guida: anche loro ne hanno di vecchie.
3. **Scrivi tutti gli stati:** attesa, vuoto, normale, lavoro in corso, riuscito, errore, conferma.
4. **Controllo automatico:** `python3 scripts/controlla.py FILE.qml`. Correggi ogni «DA CORREGGERE»; per ogni «da guardare» decidi e di' perché. Non vede impaginazione, stati mancanti o doppi pulsanti principali: pulito non vuol dire pronto.
5. **Controllo visivo** (sotto).
6. **Riferisci** con la scheda finale.

## Altre skill

Per QML, animazioni, KDE e web ce ne sono di esterne: [references/skill-esterne.md](references/skill-esterne.md) dice quale usare per cosa. **La guida di Mocha OS ha sempre la precedenza**: dalle altre prendi il metodo, non colori, misure, tempi o tono.

## Controllo visivo

`foto.sh` apre la finestra in un desktop virtuale separato, con dati finti. Non tocca i dati né le finestre di Cristiano, ma **accendere un desktop virtuale blocca per un attimo tutto il suo PC, mouse compreso** (misurato il 22/12/2026: 60-110 ms all'accensione, fino a 376 ms durante le foto). Circa 20 secondi per stato.

**Regole, sempre:**

- **Una sola finestra alla volta.** Mai due `foto.sh`, o altri desktop virtuali, in parallelo.
- **Niente foto in serie mentre Cristiano usa il PC.** Un giro su molte finestre si fa solo quando lui dice che può andare, o quando non lo sta usando. Nel dubbio, una foto sola: quella della finestra cambiata.
- **Meno desktop virtuali possibile.** Tutti gli stati in una sola chiamata (ne accende uno solo). Prima di fotografare finisci le correzioni che si vedono dal codice.
- **Non deve restare niente aperto.** `foto.sh` chiude da solo i processi della sua prova e avvisa con «RIMASTI APERTI». Uno script scritto a mano che usa `dbus-run-session` o `kwin_wayland --virtual` deve fare lo stesso: `kill` di KWin non basta, i servizi avviati dal suo D-Bus (`knighttimed`, portali, `ksecretd`) restano. Mai chiuderli per nome: si fermerebbero anche quelli veri.

```bash
bash scripts/foto.sh FINESTRA.qml CARTELLA_USCITA attesa.py vuoto.py normale.py errore.py conferma.py
```

Un file per stato. Contiene il finto `api`: non usare mai quello vero, perché legge file personali e può agire sul PC.

```python
from PySide6.QtCore import QObject, QTimer, Signal, Slot
class Api(QObject):
    dischi = Signal("QVariantList")
    @Slot()
    def leggi(self):   # nome lungo apposta: mostra i testi tagliati
        QTimer.singleShot(400, lambda: self.dischi.emit([{"id": "a", "nome": "Un nome davvero molto lungo", "usati": 41e9, "totali": 64e9}]))
AZIONI = [(900, "clic", 640, 200), (1500, "tasto", "Tab")]   # per arrivare agli stati che si aprono con un clic: ms, coordinate nella finestra
# LAYER = True        per le finestre layer-shell (Usb, Island, Mixer)
# PROPS = {"x": 1}    per altre proprietà di contesto
```

Guarda `riassunto.png` (ogni stato su sfondo scuro e chiaro, con due accenti), poi il `foglio.png` degli stati che si animano: sotto ha i primi 1,8 secondi, fotogramma per fotogramma. La foto grande è a circa 4 secondi: un messaggio che dura meno non c'è.

Prima di tutto verifica che ogni foto mostri **lo stato che volevi**: se la conferma sembra l'elenco, il clic finto è andato a vuoto. Poi cerca:

- testo tagliato, spezzato in un punto brutto, o troppo tenue sullo sfondo chiaro;
- margini diversi tra i lati, elementi non allineati, spazi vuoti senza motivo;
- più di un pulsante pieno d'accento nella stessa vista;
- dati che ingannano (una barra vuota quando il valore non si conosce);
- ombre o angoli tagliati, icone mancanti o di stile diverso;
- nei fotogrammi: scatti, lampi, contenuto che appare prima del vetro.

Correggi e rifai la foto finché non trovi più niente.

**Widget:** `foto.sh` non li apre, perché hanno bisogno di Plasma. Usa `plasmawindowed ID` dentro lo stesso tipo di sessione virtuale, oppure di' che il widget non è stato visto.

## Scheda finale

Chiudi sempre con queste righe, in italiano:

- **Visto in cattura:** quali stati, su quali sfondi, con l'immagine allegata.
- **Provato davvero:** cosa è stato usato sul PC vero. Se niente, scrivi «niente».
- **Solo simulato:** cosa girava con dati finti.
- **Resta da provare:** cosa deve fare Cristiano, o cosa manca.

## Limiti

- L'animazione di avvio (cerchio, giro completo, firma «Mocha OS») è una firma: non si toglie e non si accorcia.
- I file in `fx/` e `common/` sono copiati dentro i widget: si cambia l'originale, mai la copia.
- Se serve una misura che la guida non ha, usa la più vicina e proponi l'aggiunta: non inventarne una nuova in silenzio.
