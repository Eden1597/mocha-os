# Testata di Mocha OS (barra in alto delle app)
Decorazione KWin in C++ (KDecoration3), id `org.mochaos.testata`. Scelta da Cristiano il 25/12/2026.

- **Costruire:** una volta `podman build -t mocha-costruisci -f Containerfile .`, poi `bash pacchetto/costruisci.sh` → `rpm/mocha-testata-*.rpm`. Niente compilatori né password sul PC.
- **Provare:** `bash banco.sh base uso tema cambio guardia` (KWin virtuale, una scena alla volta è meglio; `SCHERMI=2 … due`). `SFONDO='#f4f1ea'` per il chiaro.
- **Installare / tornare indietro:** `sudo dnf install rpm/…rpm && mocha-barra mocha`; `mocha-barra darkly` (anche da Ctrl+Alt+F3). Prima di togliere il pacchetto: `mocha-barra darkly`.
- **Aggiornamenti di KDE:** il componente è legato a libkdecorations (soname .so.6 di oggi) e all'architettura x86_64. Il pacchetto non lo dichiara come dipendenza, così non blocca gli aggiornamenti. Se non si carica più, KWin usa Breeze e all'accesso `mocha-barra controlla` rimette Darkly e avvisa; quando il pacchetto viene rifatto, la testata torna da sola. A ogni nuova versione minore di Plasma (6.9…) va rifatto e riprovato il pacchetto.
- **Per mocha-os:** pacchetto a parte (mocha-os è noarch), da mettere in `Requires:`/Copr; in `predefiniti.py` (due punti) `library=org.mochaos.testata`, `theme=Mocha OS`. Va fatto solo quando il pacchetto è pubblicato, altrimenti chi installa vede Breeze fino al primo controllo.
