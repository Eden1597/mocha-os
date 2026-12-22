---
name: design-mocha
description: Use when creating, changing, restyling or reviewing anything the user sees in Mocha OS - a tool window, desktop widget, island card, menu, popup, icon, animation or interface text in QML under ~/.local/share/mochaglass-* or the org.cristiano.* plasmoids - and before telling Cristiano that such a change is ready.
---

# Design Mocha

Mocha OS è vetro scuro, un solo accento preso dallo sfondo, angoli ampi, frasi brevi. Ogni finestra deve sembrare fatta dalla stessa mano. Niente è «pronto» finché non l'hai **guardato** in una cattura.

## Procedura

1. **Leggi** [references/guida.md](references/guida.md): misure, colori, tempi, testi. Vince sulle finestre esistenti, che hanno ancora incoerenze.
2. **Parti dai componenti** in `~/.local/share/mochaglass-tools/qml/Mocha/` (strumenti: `Glass Txt Btn Ico Chiudi Theme`) o `~/.local/share/mochaglass-widgets/common/` (widget: `Card Txt Glyph Press Hint Accent`). Modello di finestra: `Ponte.qml`. Modello di scheda che compare da sola: `Usb.qml`.
3. **Scrivi tutti gli stati:** attesa, vuoto, normale, lavoro in corso, riuscito, errore, conferma.
4. **Controllo automatico:** `python3 scripts/controlla.py FILE.qml`. Correggi ogni «DA CORREGGERE»; per ogni «da guardare» decidi e di' perché.
5. **Controllo visivo** (sotto).
6. **Riferisci** con la scheda finale.

## Controllo visivo

`foto.sh` apre la finestra in un desktop virtuale separato, con dati finti, in circa 15 secondi. Non tocca la sessione di Cristiano.

```bash
bash scripts/foto.sh FINESTRA.qml dati.py CARTELLA_USCITA
```

`dati.py` contiene il finto `api`. Non usare mai quello vero: legge file personali e può agire sul PC.

```python
from PySide6.QtCore import QObject, QTimer, Signal, Slot
class Api(QObject):
    dischi = Signal("QVariantList")
    @Slot()
    def leggi(self):   # nome lungo apposta: mostra i testi tagliati
        QTimer.singleShot(400, lambda: self.dischi.emit([{"id": "a", "nome": "Un nome davvero molto lungo", "usati": 41e9, "totali": 64e9}]))
# LAYER = True        per le finestre layer-shell (Usb, Island, Mixer)
# PROPS = {"x": 1}    per altre proprietà di contesto
```

Apri `foglio.png` e guardalo: in alto lo stesso stato su sfondo scuro e chiaro con due accenti, sotto l'apertura fotogramma per fotogramma. Poi ripeti per ogni stato che la modifica tocca, cambiando i dati finti. Cerca:

- testo tagliato, sovrapposto o troppo tenue sullo sfondo chiaro;
- margini diversi tra i lati, elementi non allineati, spazi vuoti senza motivo;
- più di un pulsante pieno d'accento nella stessa vista;
- ombre o angoli tagliati, icone mancanti o di stile diverso;
- nell'apertura: scatti, lampi, contenuto che appare prima del vetro;
- `errori.txt` non vuoto.

Correggi e rifai la foto finché non trovi più niente. Per un passaggio che non sia l'apertura (una conferma, un pannello), fallo partire dal finto `api` nei primi 1,8 secondi: finisce nei fotogrammi.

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
