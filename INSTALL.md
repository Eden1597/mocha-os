# Installing Mocha OS

*[Italiano](INSTALL.it.md)*

You need **Fedora 45** and **KDE Plasma 6.8**. There is no ISO to download yet.

If you already have Mocha OS you update with one file and one command, without reinstalling: both are on the page of each [version](https://github.com/Eden1597/mocha-os/releases).

## With the RPM package

The packages are not published yet: first you [build](#building-the-packages) them, then you install them from the repository folder.

```bash
sudo dnf install ./build/RPMS/noarch/mocha-os-1.3-1.fc45.noarch.rpm ./build/RPMS/noarch/mocha-os-login-1.3-1.fc45.noarch.rpm
```

Then log out and back in: at the first sign-in `mochaos-aggiorna` copies Mocha OS into your home folder
(`~/.local/share/mochaglass-*`) and turns on its services.

If Plasma already has a look of its own, it stays. To get Mocha OS's bar, widgets and colors (it saves a copy of yours first):

```bash
mochaos-aggiorna --inizio
```

- **`mocha-os`**: all of Mocha OS. The code lives in the home folder because its parts write the colors, themes and presets they generate there. The package keeps a reference copy in `/usr/share/mochaos/payload`.
- **`mocha-os-login`** (optional): the sign-in screen that looks like the lock screen. It follows the first user's lock screen by itself.

### Language

Mocha OS speaks Italian, English, Spanish, German, French and Brazilian Portuguese. It starts in the system language, or in English if that is not one of the six. You choose it in the Welcome window or in Settings › System; it applies from the next sign-in.

### Updates

With a new package (`sudo dnf upgrade`, or from the Store and the updates widget if it comes from a Copr repository), `mochaos-aggiorna` brings the new version into the home folder:

| The file in the home folder… | What happens |
|---|---|
| is missing | it is copied |
| is the previous version's | it is replaced |
| is code changed by hand | it is replaced; the old copy goes to `~/.local/state/mochaos/copie-precedenti/` |
| is changed data (presets, preferences) | the user's stays |
| is no longer in the package and was not touched | it is removed |

Useful commands:

```bash
mochaos-aggiorna --stato     # version in the system and in the home folder
mochaos-aggiorna --prova     # what it would do, without touching anything
```

If you develop Mocha directly in your home folder, create `~/.config/mochaos/sviluppo`: `mochaos-aggiorna` then leaves everything alone.

### iPhone screen

The receiver is [UxPlay](https://github.com/FDH2/UxPlay), which comes from Fedora together with the package. It only runs while its window is open, and only then are the ports it needs opened (7000-7001 and 7100 TCP, 6000-6001 and 7011 UDP).

Seeing the video takes an H.264 decoder. Fedora KDE installs Cisco's by itself; if it is missing, the window says so and the Welcome window offers the ones from RPM Fusion.

### If it doesn't start after a sudden power cut

It is rare: the power goes while a program is writing, and at the next start "emergency mode" appears with a red line
saying "log replay failed". Your files are still there: it is a kernel fault in recovering the last few seconds.
This applies if you installed Mocha OS from the USB stick.

1. Start the PC from the Mocha OS USB stick and open the terminal with Ctrl+Alt+T.
2. Paste these lines. If the disk is encrypted they ask for its password.

```bash
C=$(lsblk -rno PATH,FSTYPE | awk '$2=="crypto_LUKS"{print $1; exit}')
[ -n "$C" ] && sudo cryptsetup open "$C" mocha-disco
sudo btrfs rescue zero-log /dev/disk/by-label/mocha
```

3. Remove the USB stick and restart. At most you lose what was written in the last 30 seconds or so.

If the red line is different, do not use this fix.

### Uninstalling

`sudo dnf remove mocha-os mocha-os-login` removes the system part. The files in the home folder stay: they belong to the user.

## Building the packages

```bash
bash setup/pacchetto/costruisci-rpm.sh "$PWD"              # needs: sudo dnf install rpm-build systemd-rpm-macros
bash setup/pacchetto/costruisci-rpm.sh "$PWD" --container  # or inside a Fedora container (podman)
```

The version is the latest one in CHANGELOG.it.md. The packages end up in `build/RPMS/noarch/`. The `.src.rpm` in `build/SRPMS/` is the one to upload to [Copr](https://copr.fedorainfracloud.org) to distribute updates automatically.

## Optional system parts

The scripts in `setup/` (with `sudo`, to be read first) turn on the protections in "Security and network" and other system settings.

**Performance** (already included in the ISO): `sudo bash ~/.local/share/mochaglass-fixes/sistema/installa-sistema.sh` turns on zram compressed memory, a suitable disk scheduler, NTSYNC and GameMode, and the fast sched_ext scheduler used by Game mode.

## What is still experimental

- **Backup**: not tried yet with a real external disk.
- **iPhone screen and control**: used with a real iPhone, but on a single PC with an AMD graphics card. Without a suitable Bluetooth adapter you only see the screen.
- **Phone**, for files, remote control and webcam, and **iPhone photos**: not tried yet with a real phone.
- **Cast to TV**: not tried yet with a TV.
- **Films and series** in Mocha TV: starting them directly has been tried, but not on every service.
- **Windows programs**: many different installers are still to be tried. The separate space limits the folders they see; it is not complete protection.
- **Real light, Continuous unlock and the sign-in screen**: almost only tests behind them, not everyday use.
- **Languages other than Italian**: checked automatically and in simulation, not yet read by native speakers.
- **Updates from one version to the next**: tried in a virtual machine. Other PCs, several screens and a PC that also has Windows are still missing.
