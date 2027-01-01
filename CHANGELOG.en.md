# What's new

The release notes of every version, newest first. The full diary of the work, day by day, is in [CHANGELOG.md](CHANGELOG.md).

## 1.4.1

Mocha OS in six languages, with a fix for a fault that could close the desktop. It replaces **1.4** and **1.3**: if you use one of them, please update. It installs over every version from **1.0** on.

### How to install

The easiest way, on Fedora 45 KDE or on a PC that already has Mocha OS: open the terminal with Ctrl+Alt+T, paste this command and press Enter.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Eden1597/mocha-os/main/installa.sh)
```

Restart the PC when it finishes. The requirements are in the [guide](https://github.com/Eden1597/mocha-os/blob/main/INSTALL.md).

**On a PC without Fedora**, or to try it without installing: [download the ISO](https://sourceforge.net/projects/mocha-os/files/1.4.1/Mocha-OS-1.4.1.iso/download) from SourceForge (3.8 GB). [How to use it](https://github.com/Eden1597/mocha-os/blob/main/INSTALL.md#from-the-usb-stick-with-the-iso).

#### With the downloaded file, if you already have Mocha OS

1. Save `Mocha-OS-1.4.1.zip` in your Downloads folder, without opening or renaming it.
2. Open the terminal with Ctrl+Alt+T, paste this command and press Enter:

```bash
cd "$(xdg-user-dir DOWNLOAD)" && unzip -oq Mocha-OS-1.4.1.zip && { sudo dnf install -y merkuro kdepim-runtime; sudo dnf install -y --disablerepo='*' ./Mocha-OS-1.4.1/*.rpm; }
```

3. When the last "Complete!" appears, restart the PC.

The first part downloads the calendar from Fedora and needs the Internet. Without a connection it gives an error, but Mocha OS still updates.

Mocha OS starts in the system language. To change it: Settings › System. Mocha OS changes right away; for the rest of the system, log out and back in.

To go back to 1.0, use the file and the command from [version 1.0](https://github.com/Eden1597/mocha-os/releases/tag/v1.0).

### Added

- **Six languages:** Italian, English, Spanish, German, French and Brazilian Portuguese. You choose one in the Welcome window or in Settings › System, and open windows change right away. Mocha Store and Mocha Studio change when you reopen them.
- **Everything in the chosen language:** windows, island, widgets, Hover, menus, notices, lock screen, sign-in screen, boot menu, startup and shutdown.
- **Hover and Mocha AI** understand commands written in any of the six languages.
- **Dictate anywhere** and the clock "in words" work in the six languages.
- **Drivers, three views:** the ones for your PC, the list of all drivers with filters, and the community alternatives, with what they are, why they exist and what to watch out for.
- **One command** to install Mocha OS on a Fedora you already use.
- **Dates, times, decimals and units** written the way the chosen country does.
- **Guide, credits and change diary** in English too, and the full license texts in the package.

If you come from a version before 1.3, you also get everything [new in 1.3](https://github.com/Eden1597/mocha-os/blob/main/CHANGELOG.en.md).

### Removed

- Nothing.

### Fixed

- **Desktop closing by itself:** with wallpapers that have a sun or a moon, such as Hills at sunset, 1.3 and 1.4 could close the desktop when a window was opened or moved.
- **Island:** when a file has many conversions, the buttons go on their own row and no longer cut off the text.
- **Backup:** the button to get a file back is now called "Restore".
- **Welcome:** it appears at the first sign-in.
- **Weather:** text and days follow the chosen language right away. Before, they could stay in the other one for up to half an hour.
- **Check-up:** on PCs with an AMD processor it no longer reports "mcelog", which is only for Intel.

### Files

- `Mocha-OS-1.4.1.zip`: packages, source code, guide and command.
- `Mocha-OS-1.4.1.iso`, its checksum and the source code: on [SourceForge](https://sourceforge.net/projects/mocha-os/files/1.4.1/), because GitHub accepts files under 2 GB.

### Testing

**In a virtual machine, with this same file:** update from 1.4, and the single command on a clean Fedora 45 KDE, up to the first sign-in. With the four wallpapers that have a sun or a moon, windows opened, moved and resized in hundreds of positions: the desktop no longer closes.

**ISO 1.4.1:** installed in a virtual machine, in Italian, up to the first sign-in, with the same wallpaper test. On a real PC only the previous ISO, 1.4, has been started from a USB stick, without installing it.

**In a virtual machine, with 1.4 or with builds from the days before:** update from 1.0, from 1.1 without Internet, from 1.2 and from 1.3; the other five languages; language change with open windows; Drivers, with LACT installed; Backup, with a simulated USB disk.

**On a real PC:** sign-in, lock screen, island and shutdown in Italian; language change with open windows, weather included; the Drivers window. Installing this file has not been tested yet. Still to be tested: Backup with a real disk, iPhone, phone as webcam, multiple screens and the boot menu with Windows. The translations have not been reviewed by native speakers yet.

## 1.4

Mocha OS in six languages. It installs over **1.0**, **1.1**, **1.2** and **1.3** and contains everything that has changed since 1.0.

### How to install

The easiest way, on Fedora 45 KDE or on a PC that already has Mocha OS: open the terminal with Ctrl+Alt+T, paste this command and press Enter.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Eden1597/mocha-os/main/installa.sh)
```

Restart the PC when it finishes. The requirements are in the [guide](https://github.com/Eden1597/mocha-os/blob/main/INSTALL.md).

**On a PC without Fedora**, or to try it without installing: [download the ISO](https://sourceforge.net/projects/mocha-os/files/1.4/Mocha-OS-1.4.iso/download) from SourceForge (3.8 GB). [How to use it](https://github.com/Eden1597/mocha-os/blob/main/INSTALL.md#from-the-usb-stick-with-the-iso).

#### With the downloaded file, if you already have Mocha OS

1. Save `Mocha-OS-1.4.zip` in your Downloads folder, without opening or renaming it.
2. Open the terminal with Ctrl+Alt+T, paste this command and press Enter:

```bash
cd "$(xdg-user-dir DOWNLOAD)" && unzip -oq Mocha-OS-1.4.zip && { sudo dnf install -y merkuro kdepim-runtime; sudo dnf install -y --disablerepo='*' ./Mocha-OS-1.4/*.rpm; }
```

3. When the last "Complete!" appears, restart the PC.

The first part downloads the calendar from Fedora and needs the Internet. Without a connection it gives an error, but Mocha OS still updates.

Mocha OS starts in the system language. To change it: Settings › System. Mocha OS changes right away; for the rest of the system, log out and back in.

To go back to 1.0, use the file and the command from [version 1.0](https://github.com/Eden1597/mocha-os/releases/tag/v1.0).

### Added

- **Six languages:** Italian, English, Spanish, German, French and Brazilian Portuguese. You choose one in the Welcome window or in Settings › System, and open windows change right away. Mocha Store and Mocha Studio change when you reopen them.
- **Everything in the chosen language:** windows, island, widgets, Hover, menus, notices, lock screen, sign-in screen, boot menu, startup and shutdown.
- **Hover and Mocha AI** understand commands written in any of the six languages.
- **Dictate anywhere** and the clock "in words" work in the six languages.
- **Drivers, three views:** the ones for your PC, the list of all drivers with filters, and the community alternatives, with what they are, why they exist and what to watch out for.
- **One command** to install Mocha OS on a Fedora you already use.
- **Dates, times, decimals and units** written the way the chosen country does.
- **Guide, credits and change diary** in English too, and the full license texts in the package.

If you come from a version before 1.3, you also get everything [new in 1.3](https://github.com/Eden1597/mocha-os/releases/tag/v1.3).

### Removed

- Nothing.

### Fixed

- **Island:** when a file has many conversions, the buttons go on their own row and no longer cut off the text.
- **Backup:** the button to get a file back is now called "Restore".
- **Welcome:** it appears at the first sign-in.
- **Weather:** text and days follow the chosen language right away. Before, they could stay in the other one for up to half an hour.
- **Check-up:** on PCs with an AMD processor it no longer reports "mcelog", which is only for Intel.

### Files

- `Mocha-OS-1.4.zip`: packages, source code, guide and command.
- `Mocha-OS-1.4.iso`, its checksum and the source code: on [SourceForge](https://sourceforge.net/projects/mocha-os/files/1.4/), because GitHub accepts files under 2 GB.

### Testing

**In a virtual machine, with this same file, downloaded from here:** the single command on a clean Fedora 45 KDE, restart and first sign-in.

**In a virtual machine, with a build from a few hours earlier** (the weather and how the other widgets follow the language changed afterwards): language change from the Welcome window and new sign-in in the chosen language.

**In a virtual machine, with builds from the same day** (live language change, Drivers, Welcome and Check-up changed afterwards):

- from 1.0, from 1.1 without Internet, from 1.2 and from 1.3 to 1.4;
- sign-in, desktop, Settings, Hover and lock screen in English, Spanish, German, French and Brazilian Portuguese;
- language change with open windows, from Italian to German and French;
- Drivers, with LACT installed, and Backup, with a simulated USB disk.

**ISO:** started from a USB stick on one real PC, without installing it. Installed in a virtual machine, in Italian and English, up to the first sign-in.

**On a real PC:** sign-in, lock screen, island and shutdown in Italian; language change with open windows, weather included; the Drivers window. Installing this file has not been tested yet. Still to be tested: Backup with a real disk, iPhone, phone as webcam, multiple screens and the boot menu with Windows. The translations have not been reviewed by native speakers yet.

## 1.3

A single update dated 31 December 2026. It installs over **1.0**, **1.1** and **1.2** and contains everything that has changed since 1.0.

The interface is in Italian, so the names of tools and buttons are given as they appear on screen.

### How to install

1. Save `Mocha-OS-1.3.zip` in your Downloads folder, without opening or renaming it.
2. Open the terminal with Ctrl+Alt+T, paste this command and press Enter:

```bash
cd "$(xdg-user-dir DOWNLOAD)" && unzip -oq Mocha-OS-1.3.zip && { sudo dnf install -y merkuro kdepim-runtime; sudo dnf install -y --disablerepo='*' ./Mocha-OS-1.3/*.rpm; }
```

3. When the last «Completato!» (Complete!) appears, restart the PC.

The first part downloads the calendar from Fedora and needs the Internet. Without a connection it gives an error, but Mocha OS still updates.

To go back to the previous window title bar:

```bash
mocha-barra darkly
```

To go back to 1.0, use the file and the command from [version 1.0](https://github.com/Eden1597/mocha-os/releases/tag/v1.0).

### Added

**Appearance**
- The tools open in a single window, laid out like Settings, Store, Studio, the menu and Hover.
- Window title bar in the Mocha style: icon, app name and three round buttons.
- The pills at the top retract in front of maximised or full-screen apps. They return when you move the mouse to the edge.
- The dock and the top bars slide towards the edge instead of vanishing abruptly.
- «Luce vera» (True light): window shadows and borders follow the light in the wallpaper, in the Mocha OS tools too.
- «Sblocco continuo» (Continuous unlock): the lock screen clock becomes the one in the island.
- The login screen matches the lock screen. After the password you see the wallpaper, without the «Mocha OS» text.
- «Anello vivo» (Living ring): users without a photo get their initials, with the shape of the icons and a ring that moves while the password is checked.
- Bar icons turn dark or light depending on what is behind them.
- «Crea un tema» (Create a theme) in Mocha Studio, also from one of your photos.

**Tools**
- Programmi Windows (Windows programs): one window to install, open and uninstall them, and to choose which folders they can see.
- Mocha AI redesigned: actions grouped by topic, a button to start over, a clearer choice of AI.
- Giornata (Day), Salute (Health), «Perché non si apre» (Why it won't open), Cattura (Capture), Appunti (Clipboard) and Schermi (Displays).
- Detta ovunque (Dictate anywhere): you speak and the text appears where you are typing.
- Il tuo Mocha in un file (Your Mocha in a file): save your appearance and desktop, and restore them on another PC.
- Telefono (Phone): drag files, «Manda al telefono» (Send to phone) from the right-click menu, and the phone as a webcam. The webcam driver is optional.
- Music widget: with Spotify, the track you search for starts in the background. You choose the app from the widget.
- Merkuro calendar and repeating reminders.

**System**
- The name of the creator of Mocha OS, Cristiano Fareri, in Impostazioni › Sistema (Settings › System) and in the package details.
- Updating with one file and one command, without reinstalling.
- Boot menu with more entries and a scroll bar.
- A sentence explains what is happening if shutdown is slow.
- Everything can also be used from the keyboard and follows the text size.

### Changed

- Bar, island, dock and Hover are smaller. The new sizes arrive by themselves, except where you had changed them.
- «Testo rapido» is now called «Frasi pronte» (Ready phrases), and «Mixer delle app» is now «Mixer audio» (Audio mixer).
- The live wallpaper uses about half the resources. The island and the automations are three to four times lighter.
- Changing theme takes about 5 seconds. Logging out and shutting down take about 5 seconds less.
- When the screen locks, power saving turns on by itself only on battery.

### Removed

- «Oggi» (Today), replaced by «Giornata», and the old «Mocha Windows» entry.
- About 15 menu entries: the small tools are inside the larger ones and can be found with Hover.
- Technical entries such as Btrfs Assistant: they are still installed, but not in the menu.
- Three Studio settings that no longer did anything.
- Windows programs' access to the whole home folder and to .iso and .zip files.
- A duplicate update notice and two duplicate entries in the right-click menu for files.
- KDE Connect's Bluetooth link, which searched for devices non-stop: Wi-Fi remains.
- Two system services that were not needed (rsyslog and atd).

### Fixed

- **Hover:** it opens without a flash, closes with its own animation, and rows do not overlap.
- **Hover:** the right-click menu always closes, and .exe files open.
- **Windows on screen:** no flash when opening, and no window reappearing when closing.
- **Login:** the space bar press that wakes the screen no longer ends up in the password.
- **Login:** the colour is always the one you chose, and you can log in even with a full disk.
- **Login:** if the Mocha OS screen does not load, the standard KDE one opens and you can still log in.
- **Login:** after a wrong password, the first Enter with the right one always works.
- **Shortcuts:** Alt+Space and the others also work after the first login.
- **Dock:** it retracts in front of a maximised app even if another app wants attention.
- **Mocha Store:** a successful update is no longer reported as an error when the kernel changes.
- **iPhone:** screen control reopens the Bluetooth connection by itself.
- **Mocha TV:** a film chosen from the search starts by itself instead of opening the service's search.
- **Mocha TV:** series pick up where you were, using the service's own resume button.
- **Themes:** «Salva e applica» (Save and apply) sets the new wallpaper straight away.
- **Music widget:** the search stays available while music is playing.
- **Without the Internet** the weather no longer makes you wait.
- **Volume, Contagocce (Colour picker) and Custodia (Encrypted backups):** fixed the faults on newly installed PCs.

### Files

- `Mocha-OS-1.3.zip`: packages, source code, guide and command.

### Testing

**In a virtual machine, with this same file:**

- from 1.0, from 1.1 without the Internet, and from 1.2 to 1.3, with the command above;
- restart, wrong password, then the right one;
- login screen broken on purpose: the KDE one opens and you can log in;
- a second, newly created user, at first login;
- return to 1.0 and login. After going back, the system name still reads «Mocha OS 1.3».

**On a real PC:** installing this file has not been tested yet. The iPhone, the phone as a webcam, several screens and the boot menu with Windows also remain to be tested.

## 1.2

**Do not distribute:** there is still a flash when apps open and close. The fix comes with the next version.

Update from 1.0 and 1.1, dated 24 December 2026. If you come from 1.0 you also get what was new in 1.1.

The interface is in Italian, so the names of tools and buttons are given as they appear on screen.

### Added

- It installs over both 1.0 and 1.1, with the same command.

### Removed

- Nothing.

### Fixed

- **Hover:** .exe and .msi files open with «Programmi Windows» (Windows programs). Before, they gave an error.
- **Hover:** the right-click menu closes together with the window and is fully visible even with a single result.
- **Hover:** the click that closes the menu no longer opens the file underneath.
- **Hover:** text is not distorted when the window changes size.
- **Themes:** «Salva e applica» (Save and apply) sets the new theme's wallpaper straight away. Before, the old one could remain.

### Files

- `Mocha-OS-1.2.zip`: packages, source code, guide and command. It is the same file prepared on 24 December.

### Testing

In a virtual machine: from 1.0 to 1.2, from 1.1 to 1.2, and back to 1.0. Not checked: Hover's text while the window changes size. On a real PC: no test reported yet.

## 1.1

**Superseded.** Update from 1.0, dated 24 December 2026.

The interface is in Italian, so the names of tools and buttons are given as they appear on screen.

### Added

- **Programmi Windows (Windows programs):** one window to install, open and uninstall them. The «Attiva» (Turn on) button downloads Wine without using the terminal. The first time, it asks where the file comes from.
- **Allowed folders:** you choose which folders Windows programs can see.
- **«Crea un tema» (Create a theme)** in Mocha Studio: your own wallpaper or photo, day and night, accent, icon shape and sounds.
- **Bar icons** that turn dark or light depending on what is behind them.
- **Boot menu** with more entries and a scroll bar.
- **Updating with one file and one command,** without reinstalling.

### Changed

- Bar, island, dock and Hover are more compact. The new sizes arrive by themselves, except where you had changed them.
- New PCs start with the «Curva di luce» wallpaper and the peach colour.
- The updates icon is always visible in the bar again.
- Changing theme takes about 5 seconds.

### Removed

- The old «Mocha Windows» entry, which opened the Wine settings: «Programmi Windows» takes its place.
- Windows programs no longer see the whole home folder and the other disks.
- Windows programs can no longer take over opening .iso, .zip and other file types.

### Fixed

- Uninstalling a Windows program now checks that it is really gone.
- Full name and correct icon for Notepad++ and similar programs too.
- «Torna a com'era» (Back to how it was) finds the previous wallpaper even if its copy no longer exists.

### Files

- `Mocha-OS-1.1.zip`: packages and source code. **Rebuilt on 25 December from the same code** (6366d3f), because the original file is no longer on the PC. The checksum is therefore different.

### Testing

The original file had been tested in a virtual machine. This rebuilt one has not been installed: it has only been compared with 1.2.

## 1.0

The first installable version of Mocha OS, dated 24 December 2026. There is no earlier version: the differences below are relative to the test builds made from 13 to 23 December.

The interface is in Italian, so the names of tools and buttons are given as they appear on screen.

### Added

- **The desktop:** top bar, island in the centre, dock, app menu, quick settings, and lock and login screens in the Mocha style.
- **Hover** (Alt+Space): finds apps, files and phrases inside documents.
- **Mocha Studio:** appearance, ready-made themes, sounds, icon shapes, widgets and 12 clock designs.
- **Mocha Store, Mocha TV and Driver.**
- **Telefono (Phone):** one window for files, messages and remote control, with the iPhone screen on the PC (experimental).
- **Mocha AI:** ready-made actions, even without connecting an AI.
- **Impostazioni (Settings):** 48 pages redone in the Mocha style.
- **Tools:** live subtitles, long screenshots, Custodia (encrypted backups), disk space map, «Incolla come…» (Paste as…), water and breaks, «Dove eravamo» (Where we left off).
- **Game mode** that turns on by itself when a game starts.
- **Permission windows** in the Mocha style: screen, Wi-Fi, Bluetooth and app permissions.
- **«Sicuro?» (Are you sure?)** before deleting notes, saved texts, sessions, keys and phones.
- **Installer and Welcome** for new PCs.

### Removed

- Fedora names and logos, replaced with neutral ones.
- Mail, games and duplicate programs that came from Fedora KDE.
- «Ponte rapido» (Quick bridge), replaced by «Telefono».
- «Riepilogo della settimana» (Weekly summary), which duplicated «Tempo d'uso» (Screen time).

### Fixed

- The island no longer freezes when the screens turn off.
- The lock screen uses less power while the screen is off.
- On first start the login screen no longer freezes, and the «Buongiorno» (Good morning) greeting no longer covers the Welcome window.
- Alt+Space always opens Hover, and the password window is always the Mocha OS one.
- Widget icons no longer turn into solid blobs.
- Night light follows sunrise and sunset again on newly installed PCs.
- «Non disturbare per un'ora» (Do not disturb for an hour) turns itself off.
- Changing theme takes about 6 and a half seconds instead of 9 and a half.

### Files

- `Mocha-OS-1.0.zip`: the 1.0 packages and the source code. You need it to go back to 1.0 from a later version, with the command in `Comando-per-tornare-alla-1.0.txt`.
- `Leggimi.Provare.Mocha.OS.pdf`: the guide to trying the ISO (in Italian).
- **The ISO is not here:** it is 3.8 GB and GitHub accepts files under 2 GB. It stays on Cristiano's PC. Its checksum is in `Mocha-OS-1.0.iso.sha256`.

### Testing

ISO, installation and return to 1.0: tested in a virtual machine. On a real PC: no test reported yet.
