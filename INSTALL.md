# Installare Mocha OS

## Con il pacchetto RPM (consigliato)

```bash
sudo dnf install ./mocha-os-0.4-1.fc45.noarch.rpm ./mocha-os-login-0.4-1.fc45.noarch.rpm
```

Poi esci e rientra: al primo accesso `mochaos-aggiorna` copia Mocha OS nella tua home
(`~/.local/share/mochaglass-*`) e attiva i suoi servizi.

- **`mocha-os`**: tutto Mocha OS. Il codice resta nella home perché i componenti scrivono lì colori, temi e preset generati. Il pacchetto ne tiene una copia di riferimento in `/usr/share/mochaos/payload`.
- **`mocha-os-login`** (facoltativo): la schermata di accesso uguale a quella di blocco. Si allinea da sola alla lockscreen del primo utente.

### Aggiornamenti

Con un pacchetto nuovo (`sudo dnf upgrade`, oppure dallo Store e dal widget degli aggiornamenti se arriva da un repository Copr), `mochaos-aggiorna` porta la versione nuova nella home:

| Il file nella home… | Cosa succede |
|---|---|
| manca | viene copiato |
| è quello della versione precedente | viene sostituito |
| è codice modificato a mano | viene sostituito; la copia vecchia va in `~/.local/state/mochaos/copie-precedenti/` |
| è un dato modificato (preset, preferenze) | resta quello dell'utente |
| non è più nel pacchetto e non è stato toccato | viene tolto |

Comandi utili:

```bash
mochaos-aggiorna --stato     # versione nel sistema e nella home
mochaos-aggiorna --prova     # cosa farebbe, senza toccare nulla
```

Chi sviluppa Mocha direttamente nella home crea `~/.config/mochaos/sviluppo`: `mochaos-aggiorna` allora non tocca nulla.

### Disinstallare

`sudo dnf remove mocha-os mocha-os-login` toglie la parte di sistema. I file nella home restano: sono dell'utente.

## Costruire i pacchetti

```bash
bash setup/pacchetto/costruisci-rpm.sh              # serve: sudo dnf install rpm-build systemd-rpm-macros
bash setup/pacchetto/costruisci-rpm.sh --container  # oppure dentro un container Fedora (podman)
```

La versione è l'ultima del CHANGELOG. I pacchetti finiscono in `build/RPMS/noarch/`. Il `.src.rpm` in `build/SRPMS/` è quello da caricare su [Copr](https://copr.fedorainfracloud.org) per distribuire gli aggiornamenti in automatico.

## Parti di sistema facoltative

Gli script in `setup/` (con `sudo`, da leggere prima) attivano le protezioni di «Sicurezza e rete» e altre regolazioni del sistema.

**Prestazioni** (già incluse nella ISO): `sudo bash ~/.local/share/mochaglass-fixes/sistema/installa-sistema.sh` attiva memoria compressa zram, scheduler dei dischi adatto, NTSYNC e GameMode, e lo scheduler veloce sched_ext usato dalla modalità Gioco.
