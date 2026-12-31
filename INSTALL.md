# Installare Mocha OS

## Con il pacchetto RPM

I pacchetti non sono ancora pubblicati: prima si [costruiscono](#costruire-i-pacchetti), poi si installano dalla cartella del repository.

```bash
sudo dnf install ./build/RPMS/noarch/mocha-os-1.3-1.fc45.noarch.rpm ./build/RPMS/noarch/mocha-os-login-1.3-1.fc45.noarch.rpm
```

Poi esci e rientra: al primo accesso `mochaos-aggiorna` copia Mocha OS nella tua home
(`~/.local/share/mochaglass-*`) e attiva i suoi servizi.

Se Plasma ha già un suo aspetto, resta quello. Per avere barra, widget e colori di Mocha OS (prima ne salva una copia):

```bash
mochaos-aggiorna --inizio
```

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

### Schermo dell'iPhone

Il ricevitore è [UxPlay](https://github.com/FDH2/UxPlay), che arriva da Fedora insieme al pacchetto. Si accende solo con la finestra aperta, e solo in quel momento si aprono le porte che gli servono (7000-7001 e 7100 TCP, 6000-6001 e 7011 UDP).

Per vedere il video serve un decodificatore H.264. Fedora KDE installa da sé quello di Cisco; se manca, la finestra lo dice e il Benvenuto propone quelli di RPM Fusion.

### Se non si avvia dopo uno spegnimento improvviso

Capita di rado: va via la corrente mentre un programma scrive, e all'accensione compare «emergency mode» con una riga
rossa «log replay failed». I file sono al loro posto: è un difetto del kernel nel recuperare gli ultimi secondi.
Vale per chi ha installato Mocha OS dalla chiavetta.

1. Avvia il PC dalla chiavetta di Mocha OS e apri il terminale con Ctrl+Alt+T.
2. Incolla queste righe. Se il disco è cifrato chiedono la sua password.

```bash
C=$(lsblk -rno PATH,FSTYPE | awk '$2=="crypto_LUKS"{print $1; exit}')
[ -n "$C" ] && sudo cryptsetup open "$C" mocha-disco
sudo btrfs rescue zero-log /dev/disk/by-label/mocha
```

3. Togli la chiavetta e riavvia. Si perde al massimo quello che era stato scritto negli ultimi 30 secondi circa.

Se la riga rossa è diversa non usare questo rimedio.

### Disinstallare

`sudo dnf remove mocha-os mocha-os-login` toglie la parte di sistema. I file nella home restano: sono dell'utente.

## Costruire i pacchetti

```bash
bash setup/pacchetto/costruisci-rpm.sh "$PWD"              # serve: sudo dnf install rpm-build systemd-rpm-macros
bash setup/pacchetto/costruisci-rpm.sh "$PWD" --container  # oppure dentro un container Fedora (podman)
```

La versione è l'ultima del CHANGELOG. I pacchetti finiscono in `build/RPMS/noarch/`. Il `.src.rpm` in `build/SRPMS/` è quello da caricare su [Copr](https://copr.fedorainfracloud.org) per distribuire gli aggiornamenti in automatico.

## Parti di sistema facoltative

Gli script in `setup/` (con `sudo`, da leggere prima) attivano le protezioni di «Sicurezza e rete» e altre regolazioni del sistema.

**Prestazioni** (già incluse nella ISO): `sudo bash ~/.local/share/mochaglass-fixes/sistema/installa-sistema.sh` attiva memoria compressa zram, scheduler dei dischi adatto, NTSYNC e GameMode, e lo scheduler veloce sched_ext usato dalla modalità Gioco.
