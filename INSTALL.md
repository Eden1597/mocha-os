# Installing Mocha OS

*[Italiano](INSTALL.it.md)*

There are two ways: [the ISO](#from-the-usb-stick-with-the-iso), for a PC without Fedora, or [one command](#on-a-fedora-you-already-use), if you already have Fedora KDE. The same command updates an existing Mocha OS.

## Version 1.4: withdrawn

It has a fault in the window frame: with some wallpapers the desktop can close while you are working. Download and installation are paused until the corrected version is ready.

If you already installed it, run this command and carry on as usual. It turns off only the effect that causes the fault:

```bash
python3 ~/.local/share/mochaglass-accent/luce.py no
```

## What PC you need

| | Minimum | Recommended |
|---|---|---|
| **System** | 64-bit Fedora 45 KDE (x86_64), Plasma 6.8 | the same, up to date |
| **Processor** | 2 cores, 2 GHz | 4 cores, 2 GHz |
| **Memory** | 4 GB | 8 GB |
| **Disk** | 5 GB free to add Mocha OS to Fedora, 20 GB to install everything from the ISO | 40 GB, to leave room for apps and files |
| **Intel graphics** | 5th generation Core (Broadwell, 2014) | same as the minimum |
| **AMD graphics** | Radeon HD 7750 (GCN, 2012) | same as the minimum |
| **NVIDIA graphics** | GeForce GTX 745 or 750 (Maxwell, 2014) | GeForce GTX 1650 or RTX 2060 and later (Turing) |
| **Windows games** | Vulkan 1.4, with Mesa 25.1 or NVIDIA 575.51.02 | same as the minimum |
| **Screen** | 1024 × 768 | 1920 × 1080 |

Computers with an ARM processor (Apple M1 and later, Snapdragon) are not supported.

### Measured memory

Mocha OS 1.4 in a virtual machine with 4 cores. "In use" means Firefox with five pages, the file manager, a text editor, Settings and the music player open together.

| PC memory | Used at rest | Used in use | Moved to swap, in use | Apps closed for lack of memory |
|---|---|---|---|---|
| 8 GB | 1832 MB | 3114 MB | 0 MB | none |
| 4 GB | 1829 MB | 3027 MB | 10 MB | none |
| 3 GB | 1803 MB | 2334 MB | 1013 MB | none |
| 2 GB | 1409 MB | 1713 MB | 1699 MB | none |

With 3 GB or less the system starts, but it keeps moving data out of memory: that is why the minimum is 4 GB. With 2 cores and 4 GB the memory used is the same (3041 MB in use).

Fedora with KDE and Mocha OS take 7.4 GB on disk after the first sign-ins. Mocha OS alone adds 0.5.

### Where these numbers come from

- **Measured in a virtual machine:** memory and disk space.
- **From the official Fedora 45 requirements:** processor and minimum screen. The recommended screen is the first common size where every Mocha OS window opens at full size (the largest is 1320 × 880).
- **From the list of cards the drivers support** (Mesa, NVIDIA and DXVK): graphics and Vulkan.
- **Our choice:** the recommended 40 GB.
- **Tested on a real PC:** just one, with a Ryzen 7 8745HS, a Radeon 780M and 16 GB. We have not tested the older cards in the table yet.

## From the USB stick, with the ISO

For a PC without Fedora, or to try Mocha OS without installing it. **It is a test version:** on a real PC it has only been started from the stick, and installing it has only been tested in a virtual machine. Back up your files first.

1. Download the ISO and its checksum: they will be back on [SourceForge](https://sourceforge.net/projects/mocha-os/) with the corrected version.
2. Check the download. Open the terminal in that folder and run this command: it must say `OK`.

```bash
sha256sum -c Mocha-OS-1.4.iso.sha256
```

3. Write the ISO to a USB stick of at least 8 GB with [Fedora Media Writer](https://fedoraproject.org/workstation/download) ("Select .iso file"). **Everything on the stick is erased.**
4. Start the PC from the stick, choose the language, then "Try it": the disk is not touched. "Install" opens the installer.

If Secure Boot is on, the stick's menu is text only: that is normal.

## On a Fedora you already use

You need **Fedora 45 with KDE Plasma**. Open the terminal, paste this command and press Enter:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Eden1597/mocha-os/main/installa.sh)
```

Before changing anything it says what it will do and asks you to confirm. Then it downloads Mocha OS, checks that the file is the right one and asks for your password. When it is done, restart the PC.

- **Your files and apps stay.**
- **The desktop gets the Mocha OS look** from the first sign-in. A copy of the previous one stays in `~/.local/state/mochaos/aspetto-precedente/prima-di-mocha`.
- **Your keyboard shortcuts stay**, except the ones Mocha OS needs.
- **Two software sources are added** from outside Fedora, on Copr: Darkly, the window style, and Panel Colorizer, the glass of the bars.

To keep the look you have, add `--keep-look` at the end of the command. You can switch to the Mocha OS one later with `mochaos-aggiorna --inizio`.

If you want to read the script before running it, here it is: [installa.sh](installa.sh).

### Language

Mocha OS speaks Italian, English, Spanish, German, French and Brazilian Portuguese. It starts in the system language, or in English if that is not one of the six. You choose it in the Welcome window or in Settings › System: Mocha OS changes right away, the rest of the system at the next sign-in.

### Updates

To move to a new version, run the installation command again. Then, at the first sign-in, `mochaos-aggiorna` brings the new version into the home folder:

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

`sudo dnf remove mocha-os mocha-os-login mocha-testata` removes the system part. The files in the home folder stay: they belong to the user.

## Building the packages

```bash
bash setup/pacchetto/costruisci-rpm.sh "$PWD"              # needs: sudo dnf install rpm-build systemd-rpm-macros
bash setup/pacchetto/costruisci-rpm.sh "$PWD" --container  # or inside a Fedora container (podman)
```

The version is the latest one in CHANGELOG.it.md. The packages end up in `build/RPMS/noarch/`. The `.src.rpm` in `build/SRPMS/` is the one to upload to [Copr](https://copr.fedorainfracloud.org) to distribute updates automatically.

## Optional system parts

The scripts in `setup/` (with `sudo`, to be read first) turn on the protections in "Security and network" and other system settings.

**Performance**: `sudo bash ~/.local/share/mochaglass-fixes/giro-prestazioni-utility.sh` tunes the compressed memory and installs the fast sched_ext scheduler used by Game mode.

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
