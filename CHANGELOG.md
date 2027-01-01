# Changelog

Every change to Mocha OS, newest first. Each day of work is a version. This is the full diary: the shorter notes of each release are in [CHANGELOG.en.md](CHANGELOG.en.md). Versione italiana: [CHANGELOG.it.md](CHANGELOG.it.md).

## 1.4.1 — 2 January 2027

### Windows

- **The desktop no longer closes** when you open or move a window with wallpapers that have a sun or a moon, such as Hills at sunset. The fault was in the window frame of 1.3 and 1.4.
- **Updates:** coming from 1.4, the bar and the dock stay the way you set them.

## 1.4 — 1 January 2027

### Mocha OS in six languages

- **Italian, English, Spanish, German, French and Brazilian Portuguese.** Mocha OS starts in the system language, or in English if that is not one of these six.
- **You choose the language** in the Welcome window or in Settings, System. Windows, island, menus and widgets change right away, without closing; the lock screen, sign-in, startup and KDE programs follow at the next sign-in.
- **Everything follows the chosen language:** windows, island, widgets, Hover, menus, notices, lock screen, sign-in screen, boot menu, startup and shutdown.
- **Hover and Mocha AI** understand commands written in any of the six languages. "Dictate anywhere" and the clock "in words" use them too.
- **Dates, times, decimals and units** are written the way the chosen country does.
- **The window title bar** speaks the same language, including the notices from "mocha-barra".

### Drivers

- **Three views:** the ones for your PC, the list of all drivers with filters, and the community alternatives, with what they are, why they exist and what to watch out for.

### Installation

- **One command:** if you already have Fedora KDE, you download and install Mocha OS from the terminal, in six languages. Your previous look is set aside. The same command updates an existing Mocha OS.
- **Requirements in the guide:** minimum and recommended, with measured memory.
- **The Welcome window** appears at the first sign-in, not from the second.

### Package

- **The full licenses** of KDE and Catppuccin are inside the package.
- **Guide, credits and diary** are available in English and Italian.

### Fixes

- **Island:** when a file has many conversions, the buttons go on their own row and no longer cut off the text.
- **Backup:** the button to get a file back is now called "Restore".
- **Tools:** the button at the top left opens My day in the other languages too.
- **Weather:** text and days follow the chosen language right away. Before, they could stay in the other one for up to half an hour.
- **Check-up:** on PCs with an AMD processor it no longer reports "mcelog", which is only for Intel.

## 1.3 — 30 December 2026

### Dock and bars

- **The dock and the top bars slide** towards the edge when an app is maximized, and come back the same way. Before, they vanished abruptly.
- **The dock retracts even if an app wants your attention.** Before, it stayed on top of the maximized app.

### Sign-in and users

- **The sign-in screen matches the lock screen.** After the password the clock moves towards the island, without the “Mocha OS” text.
- **Living ring:** user icons have the shape chosen for the app icons and a thread of light that grows with every letter of the password. If the password is wrong the thread turns red, goes back to the start and returns to its own color.
- **Without a photo you get initials** instead of the grey figure.
- **After a wrong password** the first Enter with the right one always works, even on a slow PC.
- **If the sign-in screen has a fault** the normal KDE one opens by itself. Before, you could be left with just the wallpaper.
- **Settings, System** says who created Mocha OS: Cristiano Fareri.

### One shape for everything

- **The tools open in a single window,** laid out like Settings. If you close it while one is working, it finishes and lets you know.
- **Menu, Hover, Quick settings, island, Store, Studio and Welcome** follow the same layout.
- **Hover has the shape of the menu** and opens without a flash. Result rows no longer overlap.
- **True light:** with wallpapers that contain a light, window shadows fall on the right side. It also works on PCs installed from the ISO, where it did not start before.
- **Continuous unlock:** the lock screen clock becomes the one in the island and the windows return to their places.
- **Removed from Studio** three settings that no longer did anything: the menu's power buttons, card opacity, Hover selection opacity.

### Mocha AI

- **Same shape as the rest:** on the left, the conversation and the ready-made actions grouped by topic, with search. You type at the bottom, from any page.
- **You can start over** with a new conversation, without closing the window.
- **Clearer settings:** at the top, which AI you use; below, one row each for choice, key and model. The key can now be removed and the model can go back to automatic.
- **If you change AI** while the window is open, it notices by itself.

### Mocha TV

- **The film you choose starts by itself again:** TMDB had changed its page and the search always opened instead. There is now a second source too.
- **Series pick up where you were:** the series page opens and “Resume” is pressed, never the first episode in the list.

### Less work for the PC

- **The living wallpaper uses about half as much, or less:** from 76% to 40% of a core with rain, from 88% to 29% with snow, from 25% to 15% with clouds. The graphics card also works much less.
- **One service fewer:** a single one now watches which apps are open, for Game mode and profiles together.
- **Mail and calendar** use less memory: four empty accounts that had never been set up are gone.
- **The island** loads the calendar only when you open it or when it shows the next event, and no longer freezes if the desktop is idle.
- **The Music widget** no longer gives errors when a song has no lyrics.
- **With the screens off it does almost nothing:** the lock screen clock stops, the island checks less often and Quick settings wait for you to come back.
- **The island and the automations** are three to four times lighter even while you use the PC: they no longer re-read every open program every few seconds.
- **The update check** is done once for all the tools that show it: before, each one repeated it, using 440 MB of memory every time. “Check now” always checks again.
- **KDE Connect** no longer keeps Bluetooth searching all the time: it uses Wi-Fi.
- **Quick settings** open more smoothly, like the menu.

### Clearer tools

- **“Quick text” is now called “Saved phrases”,** “App mixer” is “Audio mixer” and the shortcuts say “Windows” instead of “Meta”. The old names still work in search.
- **Settings:** “Live captions” is under Sound; “Cast to TV”, “Capture” and “Long capture” are under Screens.
- **Shorter menu:** technical entries such as Btrfs Assistant are gone from it. They are still installed.

- **Widgets:** the fainter secondary texts are now easier to read.

### Installation

- **The USB stick starts sooner:** it no longer repeats, at every start, a job that left the screen black for 22 seconds.
- **PCs with 3 GB of memory** can really be installed: before, the installer refused them while saying that was enough.
- **The installer has a single icon in the dock,** and the advice about drivers no longer appears while you install.
- **The sign-in screen** always follows your color: at times it stayed lilac, even right after installing Mocha OS.
- **Those who install Mocha OS and do not use the calendar** have about 120 MB more free memory: mail and reminders turn on by themselves the first time you open Merkuro.
- **If it does not start after a power cut,** the installation guide explains how to fix it: your files stay where they are.
- **Those updating from 1.0** get the retracting pills and no leftovers from the removed services.

## 0.11 — 29 December 2026

### The whole screen for your apps

- **The three pills retract** when an app is maximized, full screen or passes under them: the app uses the space at the top too. They peek out again when you move the mouse to the top edge, with a solid background like the island.
- **In full screen (games, films, remote desktop) the edge belongs to the app:** no pill comes back with the mouse. The island only shows volume, urgent notifications and new activities, for a few seconds.
- **To go back to how it was:** Mocha Studio › Panels and dock › Visibility › “Always visible”.

### Music widget

- **Spotify plays right away:** choose a song, an album or an artist from the search and it starts in the background, without opening the window. Before, it only showed its own search. If the song cannot be found, Spotify's search opens as before.
- **Search stays available while music is playing:** the large widget has a magnifying glass in the top right corner. Before, it disappeared as soon as the music started.
- **To find the song** the widget sends title and artist to ListenBrainz and, if needed, to Deezer, Spotify and MusicBrainz. You do not need to connect your account.

## 0.10 — 25 December 2026

### New tools

- **My day** takes the place of “Today”: events, notes, screen time and “Resume” in one place.
- **Health** brings together checks, drivers, restore points and backups. **“Why it won't open”** looks for the reason when an app does not start.
- **Capture** (Windows + Alt + C): photo, video, text, whole page and color. **Clipboard:** what you have copied and your saved phrases. **Screens** has its own window.
- **Dictate anywhere** (Windows + Alt + D): you speak and the text appears where you are typing.
- **Phone:** drag files onto it, send them from the right-click menu too, and use it as a webcam with a blurred background. The webcam driver is installed only if you want it.
- **Your Mocha in a file:** save your appearance and desktop, and restore them on another PC.
- **Shorter menu:** the other tools are inside these ones and can be found with Hover.

### Windows and desktop

- **Window title bar:** icon, app name and three round buttons, with the same glass as the rest. For the previous bar: `mocha-barra darkly`.
- **Opening and closing windows:** no flash and no window reappearing.
- **Everything can also be used from the keyboard** and texts follow the text size chosen in Settings.
- **Calendar:** Merkuro. **Reminders** that repeat.
- **Signing out, restarting and shutting down** take about 5 seconds less. If shutdown is slow, a sentence says what is happening.
- **With a full disk** you can still get in, and a warning arrives earlier.

### Fixes

- **The sign-in screen** no longer puts the space bar press that wakes it into the password. A password typed right after waking is not lost.
- **After the first sign-in** Alt+Space and the other shortcuts keep working.
- **Without the Internet** the weather no longer makes you wait.
- **Wallpapers with #, ? or % in the name** work.
- **The volume** no longer appears twice and **the Color picker** reads the right color.
- **Backup** also works on newly installed PCs.
- **When the screen locks** power saving turns on by itself only on battery.

## 0.9 — 24 December 2026

### Windows programs

- **A single window:** it shows the installed Windows programs, with Open, Open folder and Uninstall. Drag an .exe, an .msi or a .zip onto it to install it or use it right away. It is in the menu, in Hover and in Settings › Apps.
- **No terminal:** on a new PC the “Turn on” button downloads Wine and asks for the password.
- **Uninstall really works:** it checks that the program is gone and, if its folder is left behind, offers to move it to the Trash. It is also in the right-click menu in the app menu and the dock.
- **Program folder within reach:** “Windows programs” in Dolphin's sidebar and drive P: in the Windows Open and Save windows, next to “Your folders” (D:) with Downloads, Desktop and the others.
- **Allowed folders:** by default they see Desktop, Downloads, Documents, Pictures, Music and Videos. The rest of your home folder and the other disks do not exist for them. They can still use the Internet and see the windows of some older apps.
- **.iso, .zip and other files** stay with the Mocha OS apps: a Windows program can no longer take them over.
- **It asks the first time:** where the file comes from, who claims to have made it and, when there is one, the equivalent program for Linux.

### Hover

- **Windows programs from Hover too:** an .exe or .msi file opens with the “Windows programs” window and its warning, as it does from Dolphin. Before, it gave an error.
- **Right-click menu:** it closes together with Hover and is fully visible even with a single result. The click that closes it no longer opens the file underneath.
- **No distorted text** when the window changes size.

### Themes made by you

- **“Create a theme” in Mocha Studio > Themes:** choose name, wallpaper (one of ours or your own photo), wallpaper colors, accent, icon shape and sounds, and see day and night right away.
- **One photo is enough:** night (or day) is made from the same image. If you like, you can choose a second photo.
- **Your themes appear before the ready-made ones** and can be edited or deleted. The ready-made ones stay as they are.
- **“Back to how it was”** finds the previous wallpaper even if its copy is gone, as long as the original is still there.
- **“Save and apply” sets your wallpaper right away:** before, with a theme you had just created, the old one could stay. While a theme is being applied, Mocha Studio postpones preparing the others.

### As in the presentation

- **Bar and dock:** the three pills stay at the top (menu, island, notifications and icons). The dock has the proportions of the presentation in a smaller size. Sizes can be changed in Studio.
- **Bar icons always readable:** if the background is light they turn dark, if it is dark they turn light again. They follow the wallpaper, day and night, and the window passing under them. If you choose the color in Studio, that one stays.
- **Larger island with music, timers and downloads**, small when it only shows the time. It shrinks by itself only when there is a window underneath.
- **“Paste as…”** recognizes tables and pastes them as real ones, for example in Writer.
- **Searching in documents:** the phrase found is shown under the file. The button next to it opens its folder.
- **Game mode by itself:** when a game starts it turns on and says what it changed, then everything goes back to how it was.
- **Activities** shows the apps it is opening and **“Where was I”** also remembers where the windows were.
- **Mocha OS windows:** when you close them they move away into the background.
- **Boot menu:** more entries are visible and, when they do not all fit, a scroll bar appears.
- **Faster theme change:** about 5 seconds instead of 9 and a half.
- **Newly installed PCs:** “Curve of light” wallpaper and peach color, in the startup and the installer too. With another wallpaper, the wallpaper decides the color. Dock with the apps from the presentation, island with just the time and a single widget, the clock at the top left. Weather, music and the others can be added from Studio. On small screens the dock shrinks in proportion. On first start the sign-in screen no longer freezes, “Good morning” no longer covers Welcome, Alt+Space always opens Hover and the password window is always the Mocha OS one.

### Mocha AI even without an AI

- **Ready-made actions:** music, files, Wi-Fi, apps, PC status, weather and many others work without connecting an AI. The same ones work in Hover. Press F1 and Mocha AI shows the list.
- **It understands imprecise sentences too:** “copy the invoice to Downloads” finds the file by itself and, if there is more than one, asks which. You can drag files into the window.
- **No surprises:** anything that cannot be recovered asks for confirmation, a file with the same name is not replaced without asking, and “undo” puts the last copy back.

### Less KDE in sight

- **Permission windows in the Mocha style:** screen sharing, app permissions, Wi-Fi password and Bluetooth pairing. If our window does not start, the KDE one answers.
- **Studio and Store** use Mocha switches, menus and sliders. The questions of “Convert pictures”, “Share” and the PDF tools are in a Mocha card.
- **Right click in text fields:** Cut, Copy, Paste and Select all.
- **Dock, Dolphin menus and Kate in Italian.** Kate was half in English because the package does not include the translation: ours removes itself when the real one arrives.

### Harder to make mistakes

- **“Are you sure?” before deleting** to-do notes, saved texts, sessions, keys and connected phones. A double click is not enough to confirm.
- **Keyboard:** Tab, Enter and Esc work in all the tool windows.
- **Messages that say what to do:** without the Internet, with a protected PDF or with a folder you cannot write to. If a program is missing there is an “Install” button.
- **Accent color always readable:** a fixed color that is too dark is lightened.

### Updating without reinstalling

- **One file and one command:** those who already have Mocha OS 1.0, 1.1 or 1.2 move to 1.3 and keep documents, theme, wallpaper, dock and widgets. The new sizes of bar, dock and Hover arrive by themselves, except where you had changed them.

### Fixes

- **Windows programs:** full name and the right icon also for Notepad++ and others with special characters in the name.
- **The island** no longer freezes when the screens turn off.
- **The lock screen** uses less power: the animated wallpaper stops when the screen is off.
- **Widgets:** no more icons turning into solid blobs, more readable texts.
- **“Games”, “Today” and the other tools** have a useful screen even on a newly installed PC.
- **Newly installed PCs:** night light follows sunrise and sunset again, and restarting from the Store and widgets added from Studio work. A command that not every PC has was missing. Icons start in the shape of the Mocha theme.
- **Text from pictures and searchable PDFs:** the programs they need arrive together with Mocha OS.
- **“Do not disturb for an hour”**, asked of Mocha AI or Hover, turns itself off. It also works with minutes or “until 18:30”.

## 0.8 — 23 December 2026

### For those who install Mocha OS

- **Long capture and quick text** work right away: the package brings along the program that turns the wheel and pastes.
- **Updates:** the next ISO keeps the sources of Darkly (window style) and Panel Colorizer (bar glass) active. Before, those two packages no longer updated.
- **“Apps ready after sign-in” is already on.** Turn it off in Settings › Apps.
- **Water and breaks** stays off until you turn it on. So does Telegram hidden at sign-in, which for now can only be turned on from the terminal.

- **Video and photos in every format:** the codecs will not be in the ISO, because of patents. One click adds them in Welcome, on the Programs page, or in Drivers.
- **Fedora trademarks:** in the ISO recipe the packages with Fedora's name and logo are replaced with the neutral ones. The notice that Mocha OS is not provided or supported by the Fedora Project is in the installer, in Settings › System and on the project page.

### The iPhone screen on the PC

- **See it and control it:** in Phone press “Screen and control”, then “Screen Mirroring” on the iPhone. A click is a tap in the same spot, the wheel scrolls, a right click holds, the keyboard types.
- **Smooth:** with this PC's AMD graphics card it stays at 60 frames per second almost all the time.
- **It says when something is missing:** Bluetooth off or not suitable, codecs to install, clicks that do not arrive. With the iPhone in landscape a button swaps the sides.
- **It is now in the package,** for anyone who installs Mocha OS. Receiver, Bluetooth and firewall ports turn on only while the window is open.
- **What you need:** PC and iPhone on the same network. To control it, suitable Bluetooth and, in the iPhone's Accessibility settings, Zoom on and AssistiveTouch off. Protected films stay black.
- **Good to know:** while the window is open, anyone on the same network sees the PC among the available screens. Open it on a network you trust.

### Settings without changing window

- **48 pages** that used to open the KDE ones are now inside Settings, in the same style: network, Bluetooth, screens, power, windows, keyboard, mouse, printers and others.
- **Left to KDE** are those where a mistake is costly or that cannot be tested here: sign-in screen, password and other users, online accounts, color calibration, drawing tablets.

### Changing theme without stutters

- **First it prepares, then everything changes together.** “Preparing the theme…” appears and, when everything is ready, a blade of light reveals wallpaper, colors, icons and bar at the same moment, on every screen. This also goes for “Back to how it was”.
- **Faster:** about 8 seconds instead of more than 15; the first time for each theme may take a few seconds longer. For about 5 seconds the screen stays still and does not take clicks.
- **If something gets stuck** the loading screen goes away by itself.
- **Icons:** in a theme change they pass with the light; if you only change the shape, they morph in the dock as before.

### The wallpaper changes as in the video

- The new wallpaper comes in behind a **slanted blade of light** in the accent color. This applies when you choose a wallpaper or a theme, with rotation, and in the change between day and night, which is slower. “Living wallpapers” must be on.

### Easier to read

- **No text under 12 points** in the widgets, Mocha Store, Studio, the app menu and Quick settings.
- **One single switch** in all the tool windows: same size, and it can be used from the keyboard too.

### Still experimental

These new features were tested with fake data and devices, or only briefly:

- **iPhone screen and control:** really used with only one iPhone and one PC (AMD graphics card). Other iPhones, Intel and NVIDIA cards and the iPhone in landscape are still to be tested.
- **The rest of Phone:** files, remote control and Home icon not yet used with a real iPhone. Android never tested.
- **New Settings pages:** hotspot, new networks, printers and resolution changes are still to be really tested.
- **Boot menu with the mouse:** ready, but not active. It has only been tested in a virtual machine.
- **Themes, clock, animated notifications, water and breaks:** checked one by one in the tests, not yet in everyday use.
- **Installation:** the package installs, opens and uninstalls on a clean Fedora KDE in a virtual machine. Not yet on a second real PC.

### Phone

- **In place of “Quick bridge”:** a single window to connect a phone, send it files, open the ones you received and choose who can control the PC. Phones already connected stay connected.
- **Remote control for each phone:** each one has its own switch. “Disconnect” immediately stops whoever is controlling, who can resume only when you press “Allow” on the PC. Never with the screen locked, as before.
- **Simpler phone page:** Remote control at the top, photos, files and text right below. Files chosen on the PC appear by themselves.
- **iPhone:** keep the page as an icon on the Home Screen, without connecting the phone a second time.

### Ready-made themes

- **Seven themes** in Mocha Studio › Themes: Mocha, Coffee, Lake, Forest, Ocean, Cherry and Mosaic. Each one changes wallpaper, color, icon shape and sounds together. “Listen” plays a sound before you choose.
- **Day and night:** the image stays the same and only the colors change. The change follows “Follow the day”.
- **Going back:** “Back to how it was” restores the previous wallpapers, icons, sounds and transparency.
- **Colorways:** in Studio › Wallpapers every Mocha OS wallpaper has six colorways. It can follow day and night, or stay fixed.
- **Icon shapes:** ten, in Studio › Icons, the same for all apps. In the dock the icons morph from one shape to another. Known limit: Mocha tool windows open in the dock change shape without animation.
- **Sounds:** six new timbres, each with a softer version for the night.
- **Mocha Store** has a new icon, a line-drawn cup that takes the accent color.

### Opening apps

- **The dock responds right away:** the icon gives way as soon as you press it, makes a small jump and then breathes until the window arrives. If the app does not open, after 8 seconds it goes still again. With animations off only the pill under the icon stretches.
- **First opening after sign-in:** Mocha OS reads in advance the program files of the apps in the dock, at very low priority. It does not start the apps, open windows, go online or look at your data. The memory it uses is the spare kind, which Linux frees by itself.
- **What it records:** every 30 minutes it notes which program files are used by the dock apps open at that moment. Everything stays on the PC, in `~/.local/state/mochaglass-pronte.json`; no times, documents or contents. Turn it off in Settings › Apps › “Apps ready after sign-in”: the timer stops and the list is deleted.
- **Telegram already ready (off, your choice):** with `pronte.py telegram on` it starts hidden at sign-in. It stays connected and takes about 400 MB.
- **Mocha OS tests:** the virtual desktops no longer touch the app index of the real one. Before, as long as one was left open, Plasma kept almost a whole core busy.

### Notifications with an animated icon

- **Every notification comes alive when it arrives,** only once and for less than a second: the tick draws itself, the battery drains down to its real level, the bell swings, the download arrow falls. Sixteen drawings in all.
- **Other apps keep their own logo:** the icon comes in whole, with a wave of its color.
- **Mocha OS and KDE notifications too** (battery, network, disk) now arrive in the island and no longer in the box at the top right. If the island stops, the boxes come back by themselves.
- **Urgent ones:** they stay until you touch them. If something else arrives, they come back right after. They also get through “Do not disturb”, as in KDE.
- **Replies:** if a notification arrives while you are typing, it waits for you to finish.
- With animations off the drawing appears already finished. In the history the icons are still.

### Water and breaks

- **Two gentle reminders:** drink a glass of water and get up for a moment. Each one is turned on separately, and they stay off until you do. They are in Quick settings (“Water and breaks” tile), in the menu and in Settings › Notifications.
- **Starting times:** water every 90 minutes from 9 to 21, a break every 60 minutes actually spent at the PC. “Why these times” shows the sources. Interval, hours, snooze and sound can be changed.
- **When they stay quiet:** films, games, full screen, presentations, “Do not disturb” and locked screen. If you get up on your own, the break counts all the same.
- **The old invitation to take a break** steps aside when you turn on the new one.

### Desktop clock: digital or analog

- **Twelve models:** six digital (Classic, Tower, Cards, Capsules, Line, Words) and six analog (Glass, Numbers, Ring, Petal, Dots, Square). Choose them from the previews in Mocha Studio › Desktop clock, or right-click the clock › Customize. Until you choose, the previous one stays.
- **Animated hour change:** only the digits that change move, for a quarter of a second; on the analog ones the hands jump. Seconds change without animation. It stops when system animations are off, or with “Animate the hour change”.
- **For themes:** the model is set with `clock.tipo`, `clock.digitale` and `clock.analogico`.

### Touch-ups before the ISO

- **Windows that fit:** Cleanup, Notes, “Why is it slow?” and Backup are as tall as what they show. On small laptops no window goes off the screen any more.
- **More readable texts:** in the tools the smallest ones go from 11 to 12 pixels.
- **Settings:** line icons in a single color; those of the Mocha OS apps stay in color. The ones on a colored background are now clearly visible.
- **Faster windows:** they open and close in about a fifth less time. The island is unchanged.
- **Reminders:** when one is due you hear a sound, except with “Do not disturb”.
- **Dock for those who install Mocha OS:** Writer is there; Terminal and Mocha Studio stay in the menu.
- **Xbox controllers:** turning on the driver source no longer blocks system updates.

### Mocha TV: typing and searching with the controller

- **On-screen keyboard:** it now also appears when you click a field with the pointer (right stick) and when the field opens late, like search magnifiers. If the selection is on a field, you read “A to type” at the bottom.
- **Sign-in pages:** on Netflix the arrows skipped the email field; now they go through it. The field you are typing in is no longer covered by the keyboard.
- **Passwords:** a third page of symbols (“<^€” key) for the missing ones, such as < > ^ € £.
- **Search for a film or series:** the arrows did not move between the results or the services. Now they do, with controller, keyboard and phone. The same goes for the list of added platforms.
- **Two-step sign-ins:** after the email and Enter, the keyboard opens again by itself on the password.
- **Leaving services:** with B, from the second service opened onwards, a blank page was left. Now you always go back to the main screen. If the site does not respond, just press B again.

### Mocha TV: typing from the phone

- **Search:** the phone always said “First choose a text field on the TV”. Now the field is recognized.
- **Live typing:** what you type on the phone appears on the TV right away, corrections included. The “Write” button is no longer needed.
- **Deleting:** the key on the phone's keyboard works, and there is a dedicated button that keeps going if you hold it. Passwords stay hidden.

### Mocha TV: platforms and search

- **Disney+ and Mediaset Infinity open from the film's page:** before, Mocha TV froze while copying the title.
- **The film starts by itself:** choose the service from the page and Mocha TV opens that very film and presses “Play”. If sign-in, profile or PIN are needed you enter them, then it carries on. Rentals and purchases always stop at the film's page.
- **Removing the platforms you added:** on the card press X (△ on PlayStation), Del or the right mouse button, twice. Or use “Add or remove platforms”. The built-in ones stay.

### Controlling the PC from the phone

- **Always within reach:** the page that opens on the phone has a “Remote control” button, even without Mocha TV. It moves the pointer, types, changes the volume, pauses and opens Mocha TV. If Mocha TV is in front, it switches to its controls by itself.
- **Off until you turn it on:** you turn it on in the Phone window, and KDE asks for confirmation. It works only for paired phones and on your home network.
- **Always visible:** while a phone controls the PC the island shows it, with “Disconnect”. It stops when the screen is locked.

### Volume

- **Volume keys:** after unplugging and reconnecting the USB speakers, the KDE component kept adjusting the internal output: the bar moved, the audio did not. It has been restarted. If it happens again, Mocha notices and restarts it by itself.

## 0.7 — 22 December 2026

### Live captions, long capture, cast to TV

- **Live captions:** a strip at the bottom writes what you hear from the PC. It recognizes the language by itself. The microphone is not listened to and nothing is saved. Turn it on and off from the menu, from Hover or from Island › Shortcuts.
- **Long capture:** three seconds to put the pointer on the page, then it scrolls by itself. You get a single image, or a PDF. Fixed bars are not repeated.
- **Cast to TV:** the PC's screen on a nearby TV, without a cable. It uses GNOME's “Network Displays” program.
- **Much faster dictation:** it now uses the graphics card. A sentence takes one or two seconds, before up to a minute. Where graphics do not work, the processor does it.

### iPhone photos, map of your space, who is using the network

- **iPhone photos:** plug in the cable and a card with the new photos appears. They go to Pictures › iPhone, one folder per month. The phone is only read from. If the cable comes out, it picks up where it was.
- **Cleanup › Map:** the bigger the box, the more space it takes. Click to go in, right-click to open the folder. “The whole PC” looks at the system too.
- **Why is it slow? › Network:** which program is downloading or sending, and how much. It also opens with a click on the Network widget. What cannot be attributed (some games, calls, certain videos) appears as “Other”.

### Backup

- **Copies of your files** on an external disk: Documents, Pictures, Desktop and the look of Mocha OS. They are encrypted and only save what is new.
- **By itself:** plug in the disk and, if the last copy is more than 20 hours old, it starts. The island shows how far along it is.
- **Going back:** choose the day, open the folders, press Restore. Or right-click a file › Previous versions… What you restore arrives next to the original and overwrites nothing.
- **Recovery sheet:** the key is in the PC's wallet and on a sheet to print. Without the key the copies cannot be opened.
- **Check-up** warns you if the last copy is more than 14 days old or if some files cannot be read.
- Where: menu › Backup, or Settings › System.

### Quick bridge and phone as a remote

- **Quick bridge** (menu, or Settings › Network and Internet): turn it on, scan the code with your phone and the page that opens sends photos, videos, files, links and text to the PC. No app. Arrivals appear in the island; files go to Downloads › From phone, text and links are already copied.
- **Take from the PC:** from the same page you get what you copied on the PC and the files in the island's shelf. Copied passwords are not sent.
- **The iPhone's Share menu:** the page explains how to set it up once with Shortcuts.
- **Mocha TV › Use the phone:** scan the code and the phone becomes a remote, touchpad and keyboard. When there is a text field on the TV, the phone notices and hides passwords. It lasts as long as Mocha TV is open.
- **Protection:** off until you turn it on. It answers only on the home network you chose and only to paired phones. The code works once, for two minutes. The page talks to the PC encrypted; the Share command does not, and uses a secret address.

### Two new tools

- **Paste as… (Meta+Shift+V):** next to the pointer appear the useful forms of what you copied: without formatting, on one line, list, uppercase, links without tracking, Markdown table, tidy JSON, text of an image. Choose with a number. It does not show passwords. It is also in the island, under Shortcuts.
- **Why it won't open:** if an app closes in the first few seconds, the island says why (missing library, full disk, driver, Flatpak base…). When possible there is “Repair”, which asks for the password. “Details” shows what the app wrote.
- **Quick text:** after pasting, files and images also return to the clipboard, and a password stays marked as such.

### Third round: island, widgets, startup

- **Startup animation:** rewritten. Before, if the graphics card came on halfway, the circle restarted after the signature and the startup stayed stuck. Now the order is fixed: circle, then the “Mocha OS” signature (needs a command).
- **Island, conversions:** MP4 did not work, now it does (with the graphics card, faster). New: PDF to images or text, SVG, several photos in a single PDF, “Smaller”. You see the progress and can cancel.
- **Island, measures:** copy “5 miles”, “72 °F”, “$49.99” or “3 PM EST” and the value in Italian units appears. In Controls you can type “20 dollars in euros” or “20 km in miles”. Exchange rates are the day's rates from the European Central Bank.
- **Island, text from the screen:** it now really reads the text in the chosen area and copies it. Before, it only took a screenshot.
- **Island, files:** drag a file onto the island and choose whether to convert it or keep it in the shelf.
- **Island, tabs:** sliders for volume and brightness, night light that can also be turned off, clickable days in the calendar, song bar, temperature bars, matching icons. The recording time now runs.
- **Screen time:** it also counted the hours when you were away with the PC on, and the advice said “you have been at the PC for 31 hours”. Now it stops after 3 minutes without mouse and keyboard, except with video, music or games.
- **Widgets:** Photo with the date in Italian and without screenshots, Batteries with short names, Focus no longer goes past the edge.
- **Mocha Studio › Theme and windows:** new “Hot corners” and “New windows can interrupt you”. Removed a Quick settings entry that did nothing.

### Review round before the ISO

- **Privacy:** Mocha TV ended up in the package with the sites' cookies. Removed from project and package; the check before the ISO now looks at binary files too.
- **Lighter desktop:** the living wallpaper redrew itself 240 times per second. Now 30, and it stops if a window covers the screen. When idle, Plasma drops from about 67% to 12% of a core, KWin from 27% to 12%.
- **Quick settings:** when closed they only read what is visible in the bar (before, about 40 commands every 8 seconds). On opening they no longer wait for the phone.
- **Memory:** with the PC idle Plasma grew by about 3 MB per minute, because of Quick settings. Now it stays almost still.
- **Mocha TV, controller:** on-screen keyboard (opens with A on a text field, on websites too), pointer with the right stick, Y for full-screen video, holding the D-pad repeats.
- **Mocha TV, websites:** in cookie notices you start from the reject button. Fixed Mediaset Infinity and Twitch.
- **Mocha TV, Netflix and similar:** if Widevine is missing it can be installed from there with a yes. If the PC cannot play a video, it says so.
- **Music widget:** it chooses the installed app by itself. From the search, Deezer opens the song and Spotify its own search already filled in; the other apps go through YouTube Music in the browser.
- **Mocha Studio:** menu divided into Appearance, Desktop and System, with all different icons. The “Theme and windows” preview now really follows your choices.
- **Cut texts:** full names in Quick settings (“Do not disturb”, “Night light”), in the menu and in Mocha Studio.
- **Settings:** titles and buttons aligned to the edges again; a wrong address opens the home, not an empty page.
- **Tools:** same X to close everywhere, animations with the same durations, descriptions and keywords to find them from the menu. Removed the duplicate “Week in review” (it is in “Screen time”). At night “Today” says “Good night”.
- **Animation speed:** Mocha Studio's animation slowness setting now also applies to tools, Store, widgets, menu and Quick settings. At zero, opening and hover animations turn off (waiting spinners stay). An app that is already open follows it from the next time.
- **Living wallpaper:** at times it uncovered a dark strip on the right edge. Now the margin is always enough.
- **Mixer and Rename:** text at the bottom no longer cut off; the number counter has the Mocha style.
- **Startup:** when the splash screen gets stuck, it closes in 7 seconds instead of 22 (needs the morning command).
- **Next ISO:** video decoding for AMD and Intel cards already included.

---

## 0.6 — 21 December 2026

### ISO trial in a virtual machine

The trial ISO was installed on a fake disk, from start to finish. The fixes below apply from the next ISO.

- **Installer:** the “Install” button now really opens the installer. Btrfs disk as planned, boot created correctly, summary in Italian, lighter copy.
- **Encrypted disk:** the installation stopped right away; the cause was the sector size.
- **During the trial** the screen no longer locks and the PC does not suspend.
- **Boot:** Mocha OS menu and logo in the ISO too. Fixed the frame of the selected entry and the icon colors.
- **Sign-in screen:** Mocha wallpaper and colors from the first start. The clock adapts to small screens, where it used to disappear.
- **Icons:** half of the theme was missing from the package, so apps had their original icons.
- **Programs:** removed from the ISO mail, games and duplicates that came from Fedora KDE. About 900 MB less to download.
- **First sign-in:** an error message is gone; the loading logo has the same color as the startup.
- **Weather:** if the network is not ready yet it retries after 20 seconds, not after 10 minutes.
- **Living wallpapers:** without graphics acceleration they stay still, so the PC does not slow down.
- **Italian keyboard** in the text console too.
- **First sign-in:** at times bar and dock came up square and the desktop black. A check now puts back what is missing.
- **Old PCs with BIOS:** the installer prepared the disk in the wrong format for booting.
- **Boot menu:** the name “Mocha OS (Linux …)” stays even after kernel updates.
- **Several users:** the sign-in screen clock is also visible with two or three people.
- **Encrypted disk:** at startup the password is asked in Italian.
- **Installer:** corrected a wrong Italian sentence in the partition summary.
- **Updates:** at first sign-in the notice appears only once, in the island.
- **Mocha updates:** if they arrive while you are signed in, the home folder is updated only once the installation is finished.

### Right click, new Welcome, live trial and installer

- **Right click:** “Wallpaper and look…”, “Customize…” on widgets, dock and panels, and the entries that led to KDE settings now open Mocha Studio or Mocha OS Settings, already in the right place. The KDE pages are still under “All KDE settings”.
- **“Set as wallpaper”** in Dolphin no longer turns off living wallpapers.
- **Welcome:** full window in the accent color, with animations. With two screens it already suggests extended wallpapers.
- **Features:** living wallpapers, Mocha TV, island, color from music, day and night and Game mode can be turned on or off from there. Mocha AI and Windows programs can be set up.
- **Programs:** 40 suggestions in seven categories, none already ticked. Then a search in Mocha Store with “Install” next to each app.
- **ISO, live session:** it opens with “Try it” or “Install”; the installer stays in the dock.
- **ISO, installer:** Mocha OS colors, wallpapers scrolling during the copy, Italy already selected, a single password.
- **iPhone and AirPlay:** the PC's name is that of the person using it, no longer fixed.
- **Version:** the first release is Mocha OS 1.0. You can read it in Settings, in the terminal and in the installer.
- **Trial in a virtual machine:** ready are the command for the trial ISO and the virtual machine with a fake disk. The ISO has not been created yet.
- **Creating the ISO:** found the package sources that stayed off, more space for the image, no files written on the PC. If an attempt is interrupted, the next one starts clean. Also solved the error about the administrator user and a wrong final check.
- Videos in this folder: “Intro” and “Live and installation”.

### Everything ready for the ISO (which has not been created yet)

- **First start decided together:** “Moonlit night” wallpaper, bar at the top, dock at the bottom and three widgets (clock, weather, music). It adapts by itself to any screen.
- **Welcome redone.** The logo draws itself and can be skipped.
- **New “Restore Mocha OS”** in the menu, with three levels:
  - “Repair”: puts Mocha OS files back in place and leaves your choices.
  - “Back to the start”: appearance and desktop as on first start, with a copy of what you had.
  - “Go back”: undoes the latest system updates.
  - On this PC the first two are off, because Mocha OS is developed here.
- **In the ISO:** the 12 new wallpapers and the essential programs. Steam, Telegram and the others are chosen in Welcome.
- **Fixed the pieces that would have been missing:** some tools, the icons, the sounds and part of the services did not end up in the ISO.
- **Meta+/ and Hover** now work on other PCs too: before, they used a number valid only on this one.
- **None of your data in the ISO.** An automatic check (`controlla-iso.py`) verifies it every time, together with missing files, services and packages.
- **Mocha Studio:** Focus mode uses the balanced power profile again.
- **Credits:** authors and licenses of icons, cursors, dock and bar listed.

## 0.5 — 18 December 2026

### Mocha TV: search for a film or series

- New card **“Search for a film or series”** in the “Watch” row: type a title and see posters, plot and rating.
- Choose a title and Mocha TV tells you **where to watch it in Italy** (subscription, free, rental, purchase). Enter on the service opens it already on the right search (Netflix, Prime Video, RaiPlay, YouTube). For Disney+ and Mediaset the title is copied: just paste it.
- It uses TMDB's catalog, legal services only. The first time it asks for a free TMDB key, which stays only on the PC.
- Everything can be used with keyboard or controller.

### Mocha TV: add a platform with a link

- New card **“Add a platform”**: paste a link (e.g. crunchyroll.com, hbomax.com, or 192.168.1.20:8096 for a home server such as Jellyfin) and Mocha TV finds its name, color and image by itself.
- The platform appears in the “Watch” row and opens inside Mocha TV. If a film is available there, the search suggests it.
- From the same screen you can rename or remove them.

- **Mocha TV: sign-ins are no longer lost**. With the change of name from “Mocha Glass” to “Mocha OS” the web engine saved to a new, empty folder. Now sign-ins are in a fixed folder (`~/.local/share/mochaglass-tv/web`) that does not depend on the name; the old sign-ins and those made after the change have been merged.
- **Mocha TV**: advertising pages from other sites that try to open (even with any click) are ignored; you stay on the site you are watching. Google, Disney, Apple, Amazon and Microsoft sign-ins are still allowed.
- **Ad blocking**: the `adblock-popup.sh` script (to be run with sudo) adds HaGeZi's list of pop-up advertising pages and installs uBlock Origin in Firefox, for ad windows opened by scripts.
- **Meta+/** (shortcuts panel): on the Italian keyboard the slash is Shift+7, so the combination never arrived. Now **Meta+Shift+7** works too.
- **Living wallpaper**: the image's zoom and drift run on the graphics thread. Before, they stopped for a moment every time Plasma was busy with something else (the small half-second stutters); now they are also smoother.
- **Island › Convert copied**: besides numbers, measures and colors it also converts **copied files**: images (PNG, JPG, WEBP, PDF), audio (MP3, WAV, FLAC, OGG), video (MP4, WEBM, GIF, MP3 audio only) and documents (PDF, DOCX, ODT, XLSX, PPTX…). The new file is created next to the original, with Open and Show buttons.
- **Clock**: the preview in Studio no longer disappears after a few changes. The shadow is drawn so that it recreates itself; same fix in the desktop widget, which could disappear when turning the screen off and on.
- **Music widget**: when Flow was closed the chosen song often did not start (the request arrived before Flow was ready). Now it retries until the music really starts. Flow starts completely hidden: you no longer even see the minimize animation.
- **Top left menu**: it opens in 10-30 ms instead of 150-400 ms. Its window covered the whole screen (2560×1440) and had to be prepared at every opening; now it only covers the menu area. Only the first opening after startup is still slower.

## 0.4 — 17 December 2026

### Evening: Mocha OS has a license (GPL-3.0)

- **The GNU GPL version 3 or later was chosen**, the same family as KDE and almost everything Mocha is based on.
  - In practice: anyone can use, study, modify and redistribute Mocha OS, but whoever distributes a modified version must leave it free in the same way and publish its code.
- The repository now has the `LICENSE` file with the full text, and the README explains the license in a few lines.
- The RPM package (0.4) and all Mocha widgets carry the new license. Pieces taken from others keep theirs: sign-in derived from Breeze (LGPL) and Catppuccin colors (MIT).
- **Nothing has been published on GitHub yet:** we will do it together when you want.

### Afternoon: graphics memory can be adjusted, suggestions in all the widgets and two new widgets

- **Graphics memory in Settings** (System). Now you do not just see it: you decide how much RAM the integrated graphics can take.
  - Three choices: “Automatic” (half of the RAM, as before), “More graphics” (for heavy games), “Maximum” (for AI and 3D graphics). The exact value, GB by GB, is under “Advanced options”.
  - At least 4 GB always stay with the programs, and graphics take the memory only when they need it.
  - It applies from the next restart. The first time it must be enabled with the password (`grafica-setup.sh`), then Mocha's password window is enough.
  - The small part reserved by the BIOS (0.5 GB) can only be changed from the BIOS: the card explains where.
- **Smart suggestions in Clock and Music too**, so all the desktop widgets have them:
  - Clock: scheduled shutdown (with “Cancel”), daylight saving change, Relax mode if it gets late;
  - Music: volume too high (especially with headphones), color that follows the cover.
- **Two new widgets, to be tried** (they can be removed from Mocha Studio › Desktop widgets):
  - **Network**: download and upload speed in real time, with a graph of the last minute. It tells you if you are offline or if the Wi-Fi is weak;
  - **Countdown**: how many days to Christmas, Easter and your own dates. With “+” you add one by typing “12/03 Anna's birthday”.
- Accelerated video for the AMD card is installed with a command (see report) or from Drivers.

### Morning: Mocha OS for every PC (Intel, NVIDIA) and the new Drivers tool

- **New tool: Drivers** (menu, or “drivers” in Hover).
  - It shows the connected devices, divided by type, with the status “Works” or “No driver” and the recommended drivers.
  - You can also **describe a device** (“8BitDo Ultimate”, “Epson printer”, “G29 wheel”): it searches the sources and divides the results into official Fedora drivers, RPM Fusion, firmware updates, community drivers (marked as unverified, with an extra confirmation) and configuration apps.
  - It installs with one click, through Mocha's password window. If needed, it turns on the right source by itself (for example RPM Fusion).
  - For **NVIDIA** cards it chooses the right driver version (recent, or the branches for 2012-2018 cards). If secure boot is on, it gives you the code to type in the blue screen at restart.
- **Notice at sign-in.** A few minutes after sign-in Mocha checks the devices and tells you just once if something important is missing: NVIDIA driver, Broadcom Wi-Fi, accelerated video. On this PC it suggests full accelerated video for the AMD card (H.264/H.265 decoding).
- **Mocha no longer depends on AMD.** Before, on Intel and NVIDIA some things did not work:
  - “Why is it slow?” always showed graphics at 0%: now it reads NVIDIA, and where the driver does not say, it writes “n/a”;
  - Mocha AI only read AMD temperatures;
  - Settings only cleaned up the name of AMD cards properly (now PCs with two cards too);
  - the smooth startup script forced the AMD driver: now it uses the one for the card that is there.
- **The ISO is ready for every PC.** It already contains the RPM Fusion sources, only configured and without non-free drivers preinstalled, plus the tools for firmware, secure boot and controllers.
- **Video memory, a clarification.** Integrated graphics keep only 0.5 GB for themselves. The rest, up to 7.5 GB, they use only when needed, then give back. With a separate graphics card nothing is taken from the RAM.

### Morning: Spotlight becomes Hover, with the right click

- **New name: Hover.** The search that opens with Alt+Space is now called Hover throughout Mocha OS: Studio (“Menu and Hover” section), welcome, settings, Mocha AI suggestions, notes, reminders, notifications and documentation. The internal names have changed too (widget, KWin effect, notes folder, emoji and timer). The shortcut is still Alt+Space and your settings are as they were.
- **Go where the file is.** Right-click a file or folder in the results:
  - **Open** (Enter);
  - **Show in folder** (Ctrl+Enter): Dolphin opens in the folder that contains it, with the file already selected;
  - **Copy path**: the full path goes to the clipboard.
- **RPM package built.** With rpm-build installed, the `mocha-os` and `mocha-os-login` packages were born, plus the source to upload to Copr. They are in `~/Progetti/mocha-os/build/`. Also fixed the link to the sign-in screen's library, which pointed to the wrong folder in the package.

### Morning: Mocha OS becomes an installable package

- **RPM package ready to build.** Mocha OS can be installed and updated like any Fedora program, with two packages:
  - `mocha-os`: the whole system;
  - `mocha-os-login`: the sign-in screen, optional.
- **Updates that respect your changes.** At every sign-in the new `mochaos-aggiorna` program brings the new version into your home folder. The preferences and presets you changed stay yours. If you edited a code file by hand, it is replaced but the old copy is kept. If an update arrives while you are at the computer, a notice appears.
- **This PC is not touched.** The “development” version is here (the `~/.config/mochaos/sviluppo` file), so even installing the package `mochaos-aggiorna` will change nothing.
- **To build it** you need `rpm-build`: `sudo dnf install rpm-build systemd-rpm-macros`, then `bash ~/Progetti/mocha-os/setup/pacchetto/costruisci-rpm.sh`. Alternatively, without a password, it can be built in a Fedora container with the `--container` option.
- **A more complete and cleaner repository.** The export for GitHub mistakenly left out the shortcuts tool, the Keys widget and the Steam themes. Now it includes them, while it leaves out images and personal state files (current color, wallpaper crops). The path of your home folder in the files is replaced with a placeholder, and the CHANGELOG keeps nested lists.

### Morning: the menu opens instantly

- **No more freeze when opening the menu.** At every opening the menu rebuilt from scratch the list of all installed apps, and for about two tenths of a second the bar stayed still before the animation started. Now the list updates itself when you install or remove an app, with the menu closed. The animation starts in about 10 thousandths of a second instead of over 200.
- **No stutters halfway through the animation.** The “Resume” section was rebuilt at every opening just as the menu was widening; now it updates only if something has changed. The “photo” of the capsule is also no longer taken during the animation (this goes for the toggles too).
- **A quieter KWin.** The window effect reported thousands of errors per hour while you moved the mouse, and the frosted glass might not notice the window under the pointer. Fixed.

### Night: features page, changelog and preparation for GitHub

- **New page “Mocha OS - Funzioni e novità.html”** (in this folder). It has three tabs:
  - **Features**: all 69 features divided into 10 areas, with search, filters and shortcuts;
  - **What's new**: this log, day by day, with a version number for each day (today v0.4);
  - **To activate**: the commands still to be run, with a “Copy” button.
  It is regenerated with `python3 ~/.local/share/mochaglass-docs/genera.py`, and every new entry in this file ends up there by itself.
- **Lighter system password.** The always-on agent now takes 32 MB instead of 223. The window loads only when needed and stays ready for two minutes.
- **Cleaner menu.** 21 duplicate or technical entries hidden: Wine, debugging tools, the live disk installer and similar. The apps are still installed. To bring them back: `bash ~/.local/share/mochaglass-fixes/app-nascoste.sh --ripristina`. The morning script also offers to really remove the four most useless ones; it asks for confirmation first.
- **Repository for GitHub ready in `~/Progetti/mocha-os`.** It contains only Mocha's code and themes: no personal data, cache, videos or keys, nor other authors' widgets. There are also a README, installation instructions, CHANGELOG and the features page. **It has not been published or committed.** Before publishing it, `PRIVACY-CHECK.md` and the license to choose must be looked at. It is updated with `python3 ~/.local/share/mochaglass-docs/esporta-repo.py ~/Progetti/mocha-os`.

### Night: menu and toggles open sooner

- **Immediate start.** On opening, the menu and the toggles waited for a “photo” of the pill, up to a tenth of a second: now they keep one ready and start right away. The photo renews itself after every closing.
- **No double fade.** KWin added its own fade on top of our expansion, and the panel seemed to start late. Now the Mocha windows that animate themselves (menu, toggles, system password, activities) no longer get it.
- **Lighter shortcut.** With Alt+F1 Plasma secretly created its standard box before opening ours: now the widget handles the shortcut directly and that box is gone.

### Night: farewell to the last KDE windows

- **System password window in the Mocha style.** When a program asks for permission (to install, to change settings) a glass card now appears in the center, with your photo, the pill-shaped field and “Authorize”. If you get it wrong it shakes and tells you; Esc cancels; “Details” shows which program is asking for what. The password is always checked by the system: the window just passes it on. If one day it should not start, the KDE one comes back by itself.
- **The KDE wallet no longer asks for anything.** It opens by itself at sign-in and stays open until shutdown.
- **Sign-in screen identical to the lock screen.** Same large Mocha clock (with the Studio settings), same password field, glass buttons. It aligns itself when you change the lock screen's clock, colors or wallpaper. It is activated with a single command (password): `sudo bash ~/.local/share/mochaglass-fixes/mattina.sh`, which also activates the “Security and network” switches. If something goes wrong, the standard screen comes back by itself; to go back by hand: the same command with `--ripristina-accesso`.

### Night: icons for the Mocha tools

**Every Mocha OS tool has its own icon**, in the same style as the Settings “M” and the Mocha AI “✦”: dark tile, border and symbol in the accent color. When you change accent, they change too. They are 23 original drawings, for example:
- Studio: brush;
- Color picker: dropper with a drop;
- Cleanup: broom;
- Why is it slow?: speedometer;
- Screen time: hourglass;
- Today: calendar;
- Screens: two monitors;
- Mixer: sliders;
- Games: controller;
- Your Mocha: trophy;
- Mocha TV, Mocha Lens, Notes, Quick text and the others.

They are visible in the menu, in Spotlight, in the dock, in Mocha Settings and on the Studio window.

### Night: Security and network in Studio

**New “Security and network” page in Mocha Studio.** All the protections in one place, with switches instead of terminal commands:
- **Ad and harmful site blocking**: on or off, how many sites it blocks and how old the list is, “Update now”, and the **allowed sites** to write in a box (if a site does not work because of the blocking);
- **Firewall**: on or off, and what to let in: phone (KDE Connect) and AirPlay;
- **Remote access (SSH)**: on or off;
- under **Advanced options**: automatic security updates (security fixes only, never restarts on its own) and **backup of your files** with Déjà Dup (external disk or Google Drive).

Every change asks for the password in the system window, then does not ask for it again for 5 minutes. To activate the page `sicurezza-setup.sh` is needed once (password). The status can already be seen before that.

### Night: sixth round

**Record the screen, only the area you choose.** You can start it from three places:
- the **Record** button in the toggles at the top right;
- the island's Shortcuts tab;
- the **Meta+Shift+R** keys.

Draw the area with the mouse and, as soon as you let go, the recording starts. While it records, the island shows a red stopwatch with **Stop**, and in the toggles the button becomes “Stop”. The video goes to Videos › Screencasts and opens in Spectacle, ready to cut or share.

**Menu and toggles open like the island.** The panel's capsule becomes the panel: it starts from the pill as it is, with its icons, widens over the bar without overlaps and on closing becomes a capsule again.

**Smarter widgets.** Every widget can now give you a suggestion at the right moment: a glass capsule that rises from the bottom of the widget, with a button, and disappears after 20 seconds.

| Widget | The suggestion |
|---|---|
| Calendar | “In 12 min: meeting”; in the evening, what time tomorrow starts |
| System | memory almost full (and which app uses it), full disk with “Free up space”, hot processor |
| Screen time | “You have been at the PC for 1 h 30: get up for 5 minutes”; how much less than yesterday; a limit of hours if you want it |
| Batteries | “iPhone at 15%: charge it” |
| Photo | “A year ago today: 4 photos”, with “Watch” |
| Focus | if the morning is still free, it suggests a session |
| Games | if you have not played for a few days, in the evening it suggests picking up again |
| Notes | if a note has a date (“call Marco tomorrow at 9”), it suggests the reminder |
| Reminders | overdue ones move to tomorrow at 9 with one click |

In Studio › Desktop widgets every widget now has its own section: the suggestions switch and one or two settings (when to warn, how often to change photo, which photo folder, how long a session lasts…). The rest is under “Advanced options”.

### Night: fifth round

**Music widget, real search.** The two texts under “Nothing playing” are gone. The magnifying glass opens a search window that queries the music catalog by itself (the same one as Flow). The results are divided into Songs, Albums, Playlists and Artists, with covers. One click and the song starts in Flow, which stays in the background, minimized, even if it was closed. The magnifying glass is also there while another song is playing.

**Mocha OS wallpapers, redone from scratch.** They are now generated by the graphics card: drawn at twice the resolution and then reduced to 4K (3840×2160), sharp and without banding. There are seven styles, each with and without the logo:
- Silk: satin drape;
- Dunes: desert at sunset;
- Glass: glossy iridescent shapes;
- Peaks: mountains at night with the moon;
- Marble: inks with golden veins;
- Trail: long-exposure threads of light;
- Nebula.

The old ones are in the archive.

**Lock screen.** At rest the clock is exactly where you put it. When the sign-in appears and the clock would cover avatar and password, it slides above them and shrinks just enough. When it goes back to rest, it returns to its place.

**“Moments” menu (top left).** It greets you according to the time and contains:
- **Resume**: the last file, the last Steam game and the last song, one click away;
- **For the evening / the night…**: the apps you use most at that time of day, learned from how you use the PC;
- **Pinned**;
- the **search at the bottom**: just type, Tab opens all the apps.

**Opens like the island.** The menu and the toggles no longer use the Plasma box. The shape is born from the button's capsule and widens like the island, in width and height; on closing it becomes a capsule again. The top panels now have the same look as the island: dark glass, accent border, equal heights. It can be adjusted in Studio › Panels and dock.

**Nicer apps in place of the old ones** (script to be run with the password, `app-nuove.sh`):

| Before | Now |
|---|---|
| KWrite | Kate |
| Dragon | Haruna |
| KCalc | Kalk |
| KOrganizer and KAddressBook | Merkuro, which uses the same data: the Google calendar stays |

KFind and the Help Center are gone too. Gwenview, Okular, Spectacle, Ark and Dolphin stay: they are already the best.

## 0.3 — 16 December 2026

### Night: fourth round

**Startup.** The screens turned off and on halfway through startup because the graphics card driver arrived late: the startup screen began on a temporary image and then changed. The animation, instead, was cut short: closing the screen got stuck and after 6 seconds it was forcibly stopped. The `avvio-fluido.sh` script (to be run with the password) loads the driver right away and gives the animation time to finish.

**Memory.** With the system idle, the Mocha OS and Plasma processes take about 1.1 GB. The rest of the “3 GB” is graphics card memory taken from the RAM (about 0.5–1 GB), plus the system cache, which frees itself. What changed:
- Mocha Store and Mocha Studio open only once: if they are already open, they come back to the front. Before, every click opened another copy of the Store of about 500 MB.
- Plasma and KWin waste less memory through fragmentation over time.

**Ad blocking for the whole system.** The `protezione-rete.sh` script (to be run with the password) blocks about 80,000 advertising and malware domains for every browser and app. The list updates itself every week. A site does not work? Add it to `/etc/mochaos-adblock/consentiti.txt`.

**Security.** The same script closes the firewall: before, all ports from 1025 up were open. Now only the phone (KDE Connect) and AirPlay stay open. It also removes SSH, which you were not using, and the answer to names asked for by other PCs on the network.

**Terminal: Kitty in place of Ghostty.** Kitty comes from Fedora's official archive, so it is stable. It has an animated cursor: it glides when you type, delete or start a new line, and blinks with a fade. It has the same colors, the same transparency and the same accent. It is installed with `terminale-kitty.sh` (password).

**Few options, the rest under “Advanced options”.** In every Mocha Studio group only 2–5 essential settings stay visible. The others are closed under “Advanced options” and open with a click: this goes for all sections. The number next to it also says how many you have changed. Search still finds everything. The desktop clock now has 10 visible options instead of 25, and finally has a preview.

**Music widget.** When nothing is playing:
- ▶ starts the chosen music app in the background, minimized (Flow for you);
- 🔍 searches for a song: Spotify searches directly; Flow does not accept searches from other apps, so it opens with the text already copied, ready to paste;
- the last button opens the app.

The app is chosen in Studio › Desktop widgets › Music.

**Weather widget.** A click shows an animated piece of advice based on the weather, the time and the season: “Take an umbrella”, “Great for a walk!”, etc. The animations are rain, snow, lightning, a pulsing sun, stars or swaying clouds. Another click shows the next days.

**Mocha OS wallpapers.** Six wallpapers made on purpose, each with and without the logo: Aurora, Glass, Waves, Mocha, Night, Lines (3840×2160). You find them in Studio › Wallpapers, in the new “Mocha OS” group. The button to take an image from the PC is now really there: “From your PC…” at the top and “Choose from the PC…” on each screen.

### Night: Ghostty did not open

The terminal worked, but from the menu, from the dock and with Ctrl+Alt+T no window appeared. The system refused to start it, because of an incompatibility between this version of Ghostty and the new version of systemd. A rule was added that starts it the classic way. Ctrl+Alt+T, which was registered without keys, was fixed too. Now it opens from all three places.

### Night: third round

**Karere no longer starts at startup.** You open it when you want. Autostart was removed both from the desktop and from the app's internal setting.

**App icons redone.** This applies to apps without an icon made on purpose, such as Flow. The logo's main color now becomes the whole shape (squircle, circle or the shape you chose) and the symbol sits on it, as in the qBittorrent example. If the logo has no clear main color, the symbol goes on a light tile. No app has a colored border any more: either all or none, and now it is none.

**Widget style: few choices with a preview.** In Studio → “Desktop widgets” there are now:
- **Which widgets**: all 12, with a switch each. On adds it in a free spot, off removes it.
- **Style**: Dark glass, Light glass, Color (accent tint), Solid, Bare (only the content, without the box).
- **Transparency**, **Corners** and **Shadow**.
- **One widget different from the others**: if you like, you can give a single widget a style of its own.

On the right is the preview on your wallpaper, which changes as you adjust. The old scattered options have been removed.

**A much faster Studio.**
- Opening: from about 2.3 seconds to about half a second.
- Changing tab: from up to 6 seconds to less than half a second.
- The reason: at every change, Studio copied from Python the whole list of about 500 settings, and every row created all the types of control (slider, switch, menu, color…) even though it showed only one. Now the list is read only once and every row creates only the control it needs.

**The name is now “Mocha OS”.** “Mocha Glass Studio” becomes “Mocha Studio”, and “Mocha Glass” becomes “Mocha OS” everywhere it is visible: app menu, notifications, widgets, Alt+Tab, sounds, editor theme, default Studio profile. Glass remains one of the available styles.
- The internal folders (`mochaglass-…`) stay as they were, so as not to break anything.
- The startup theme (the password is needed to change it) and this documents folder keep the old name.
- Copy of the files as they were before the change: `mochaglass-archivio/nome-mocha-glass-*.tar.gz`.

### Night: second round of reports

**Commands without AI.** Spotlight and Mocha AI understand actions on the system by themselves, without asking the AI:
- brightness and volume, even said vaguely: “lower the brightness” = −15%, “lower it a lot” = −40%, “a little” = −8%; “volume to 30”, “mute”;
- restart, turn off, sign out (with 30 seconds to cancel), suspend, lock the screen;
- find a file or a folder, open a path (e.g. `~/Documenti`);
- notes, timers, reminders, Do not disturb, night light, modes, focus, opening an app;
- several actions together: “remind me to go to the dentist tomorrow at 9 and lower the brightness to 40%”.

In Spotlight it appears as the first result (“Reminder tomorrow at 09:00… · Brightness to 40%”): Enter and it does it. Mocha AI answers in an instant. The AI is needed only for the rest.

**Island with tabs.** Opening the island you find the tabs **Calendar**, **Weather** (hours and next days), **Media**, **Shortcuts** (copy, paste, cut, clipboard, convert the copied text, text from the screen, capture, record, Mocha Lens, saved phrases, emoji, notes) and **Controls** (Do not disturb, night light, mute, lock, brightness and volume ±, timer, suspend, Mocha AI, plus a field to type a command). In Mocha Studio › Island you choose which tabs you want.

**Widgets: all in Studio.** In Mocha Studio › Desktop widgets there are all 12 Mocha widgets: turn one on or off and only that one is added (in a free spot) or removed, the others stay where they are. You can also adjust the look of all of them (opacity, accent color, corners, shadow, border) or of just one. Right-click a widget › **Customize this widget…** opens Studio in the right place.

**Icons: only those without an icon made on purpose are adapted.** Steam, the Store and the theme's icons stay as they are. Now only Flow (the red rectangular logo), Gemini and ArtCraft are put on a tile. In Studio › Icons you can always choose “All apps”.

**Terminal: Ghostty.** Ghostty is a modern, fast terminal, with the same blurred glass and the same colors as Mocha (it follows the accent). It is installed with `sudo bash ~/.local/share/mochaglass-fixes/terminale-ghostty.sh`, which also removes Konsole, Ptyxis (“Terminal”) and Kitty, puts it in the dock in place of Konsole and gives it Ctrl+Alt+T. Dolphin stays: there is nothing better for Mocha.

**Memory.** The system alone, without open apps, now uses about 1.1 GB for programs (before ~1.5 GB); with the kernel's and graphics card's share it comes to around 2 GB. Removed: KRunner (the old search, 385 MB: Spotlight does not use it), three services of the panel colorizer that Mocha does not use, ~190 MB of the island's video memory, Gemini's autostart. Karere (WhatsApp, ~800 MB) still starts at startup so as not to miss messages.

### Evening: fixes and customizations (your reports)

**Restart getting stuck.** The logs say what was happening: after a restart the loading screen did not close and kept the graphics card busy, so the sign-in screen never arrived. Besides, at restart Mocha redrew the startup screen (1-2 minutes with the screen still). The fix must be run once: `sudo bash ~/.local/share/mochaglass-fixes/riavvio-sicuro.sh`. After that, if the loading screen jams it is closed by itself, and redrawing the startup is done in the background, no longer at shutdown.

**Disappearing wallpaper.** It was not the restart: the automatic tidying of “Downloads” moved the wallpaper image to Downloads/Pictures. Now it no longer moves the files you use as wallpaper or lock screen, and the living wallpaper retries by itself if the image does not open. The wallpaper has been put back.

**Less memory.** The living wallpaper kept two photos and a huge canvas per screen in memory even when they were not needed; the profile picture in the menu was loaded at full size; Mocha's services now give free memory back. Plasma went down from about 560 to about 410-440 MB, the island from 150 to 130 MB. But the largest part of the 4 GB at startup is not Mocha's: Karere (WhatsApp) ≈ 830 MB, Gemini ≈ 420 MB, Claude ≈ 1 GB.

**Replying from the island.** “Reply” now opens a text field inside the island: type and press Enter.
- Apps with quick reply (Telegram, KDE Connect, Thunderbird…): the reply really reaches the app, without opening it.
- Karere and the other WhatsApp apps: the island opens the chat of the message and writes the reply for you.

**Choose what the island shows** (Mocha Studio › **Island**): notifications, music, timers, downloads, microphone/webcam, volume, copied text, scheduled shutdown; at rest only the time, time and day, time and date or a dot, plus seconds, weather, next event and active mode; opacity, border and opening on mouse hover.

**Customizable desktop clock** (Mocha Studio › **Desktop clock**), like the one on the lock screen: font, weight, size, 12/24 hours, seconds, hours and minutes one above the other, colors of hours and minutes (in the accent color too), date above or below with format and capitals, alignment, shadow, glow, glass background. Changes are visible in two seconds.

**Icons all in the same style** (Mocha Studio › **Icons**): squircle, rounded square (with the rounding you want, up to a circle), circle or original shape; for all apps or only for those without a suitable icon. Icons without a background end up on a dark tile, in the accent color, light or in their own color; apps without any icon get a tile with the initial. They apply in dock, menu and Spotlight and update themselves when you install an app or change accent. The squircle is now active.

**Mocha Store › GitHub.** Next to each project you see the systems it publishes files for (Linux, Windows, macOS, Android). “Install” is there only if a file that can be installed on this PC really exists; otherwise there is the reason (“Windows only”, “No version to download”…). The **Installable only** box hides the others.

**Mocha Windows** (Windows programs): double click on an `.exe` or `.msi`. Since 24 December 2026 there is the “Windows programs” window, see above.

---

## 0.2 — 14 December 2026

### Afternoon: the OS as in the video, more AIs and GitHub in the Store

**Mocha AI with the AI you prefer.** Besides Claude you can now use **ChatGPT (OpenAI), Gemini, Mistral, DeepSeek, Grok, Groq, OpenRouter**, an AI **on the PC** (Ollama or LM Studio, without a key and without the Internet) or a compatible service of your choice. In Settings › **Mocha AI** you choose the provider, paste the key (it stays only on the PC) and choose the model. The tools (Do not disturb, brightness, modes, apps…) work with all of them; in the chat they appear as labels, e.g. “Do not disturb · on”.

**Mocha Store searches GitHub too.** When you search for something, under the apps from Fedora, Flathub, COPR etc. appear GitHub projects with stars and description: **Install** chooses by itself the right file for Fedora (.rpm package, then Flatpak, AppImage or command-line program in ~/.local/bin) and **Remove** takes it away. It can be turned off in Sources. Without a GitHub account you can do about 10 searches per minute. If few apps are found, the GitHub results move up right below.

**Notifications: “Reply”.** For apps that offer quick reply (e.g. Telegram, KDE Connect messages, ZapZap/WhatsApp, Thunderbird) the island shows **Reply**, which opens the right chat. Writing the reply inside the island is not possible: Plasma does not allow other programs to deliver replies.

**As in the video:**
- **Large clock on the desktop** (time + “Monday 14 December”) above weather and music.
- **Spotlight** answers with Mocha AI right in the window: type “?” and the question, Enter; a second Enter continues in Mocha AI.
- Files found “inside” documents show where: “contains “invoice” · Documents › Home”.
- **Accent color** in Settings › Appearance: “A” = automatic from the wallpaper, or one of the six colors.
- **Dock**: Dolphin, Konsole, KWrite, Mocha Store, Firefox, Settings and Mocha AI; Settings and Mocha AI have new icons in the accent color.
- **Cleanup**: “1 chosen” now uses the right Italian singular (before, “1 scelti”). “Why is it slow?”: fixed the status colors that did not appear.

**Presentation video v3** (1 min 52 s): new scenes **Mocha Store** (search, result from GitHub, installation) and **Maintenance** (Cleanup and “Why is it slow?”), texts identical to the real ones, “Your AI” in “And much more”.

### Morning: Island and Mocha TV as in the presentation

**Mocha Island** is now identical to the video: black pill with a border in the accent color, time and day in Italian, cover and bars for music, spinning ring for the timer, soft transitions between one state and another.
- **Notifications arrive in the island**, with the app's icon, the text and their buttons (e.g. *Reply*, *Later*). Touching them opens the app. They stay longer if they are urgent and do not disappear while you keep the mouse over them. While it is active, Plasma's popups for those apps are turned off; go back to how it was from Settings › Notifications › **Notifications in the island**.
- With **Do not disturb** on, notifications stay silent in the island too.
- The island **no longer disappears** when a screen goes to standby or is disconnected: it moves by itself to the main screen and goes back to its place.

**Mocha TV** redone as in the presentation: large title of the selected item, background fading from the game's image, scrolling rows of covers.
- **Recent** row at the top with the last things opened.
- **Your videos** are watched inside Mocha TV, with previews; Enter pauses, ← → to go back or forward, ↑↓ volume, Home to leave. If a format does not open, the default player starts.
- **Controller** usable even without Steam: D-pad or stick to move, A opens, B goes back, the Guide button returns to Mocha TV.
- Netflix, Prime Video, Disney+ and Mediaset Infinity open in the **TV window**; when you close it (Alt+F4 or Guide button) you are back in Mocha TV.
- To watch them **inside** Mocha TV you need Google's Widevine module: `python3 ~/.local/share/mochaglass-tools/mt.py tv widevine` downloads it from the official channel (the same as Firefox), checks its signature and installs it.

### Night: the big round

**The island has become the clock.** At the top center there is now always a pill with the time: click it and the month opens, with dots on days with events, the day's appointments and the reminders. When there is an activity (music, timer, download, recording…) the island shows that and the time moves to the right. The old KDE clock in the panel has been removed.

**No more flicker** when opening the calendar or the top menus: popups now only fade in and the glass behind the windows no longer turns on and off when a popup takes the focus.

**Mocha AI** (Windows + X): the system's assistant, made with Claude. It answers in Italian and does things for you: modes, Do not disturb, brightness, volume, night light, reminders, focus sessions, opening apps and settings, finding files, saying why the PC is slow. You also find it:
- in Spotlight: type **“?”** and the question;
- in the island: copy a long text and **Summarize / Translate / Correct** appear;
- in Dolphin: right-click a document, a PDF or an image › **Ask Mocha AI**;
- in the Control Center: **Summarize** the notifications.
It uses your **Claude subscription** through Claude Code: no API key and no extra cost (it counts towards the subscription's usage limits). It can use the computer only through Mocha's tools: any other command is refused. If one day it stops answering, open Claude and sign in again. In Settings › **Mocha AI** you can switch to an API key, should you ever need it.

**Mocha Lens** (Windows + Shift + X): select a piece of the screen and ask what it is, translate it or extract its text.

**Control Center**: it now has the **recent notifications** (open, close, delete, summarize) and the buttons for Mocha AI and the new Settings.

**Mocha TV**: from the menu, full screen, to use from the sofa with arrows and Enter (or with the controller through Steam): games with covers, streaming sites, your videos, Steam Big Picture, Game mode, music, shutdown.

**Living wallpapers** (Settings › Appearance): the wallpaper moves slowly and follows the real weather: cloud shadows, rain, snow, fog, lightning in storms, stars on clear nights, a blade of light on sunny days. To see an effect right away: `python3 ~/.local/share/mochaglass-accent/vivi.py prova neve` (neve is snow; also pioggia, temporale, nebbia, nuvole, stelle, sole). It stops by itself in Game and Presentation mode. Rotation, Studio and accent color work as before.

**Mocha sounds 2**: every mode has its own chord, the end of focus has its own melody, Mocha AI and Lens have a light touch. From 21 to 7 the softer **night** theme starts by itself.

**App profiles** (Settings › Apps): OBS turns on Presentation, Zoom/Teams Focus, Kodi/Stremio Relax; when the app closes everything goes back to how it was. If you turned on a mode yourself, yours stays.

**Search inside files**: in Spotlight type **“inside …”** and find the documents that contain that word (Downloads and Desktop are now indexed too). Dolphin has the places **Wallpapers** and **Screenshots**.

**Your Mocha**: from the menu, the year in numbers, one card at a time: hours at the PC, favorite apps, music, games, focus, reminders, wallpapers.

**Presentation video**: “Mocha OS - presentazione.mp4” in this folder (80 seconds, 1080p, original music).

**Mocha OS ISO (in preparation)**: the scripts are ready in `~/.local/share/mochaglass-fixes/iso/`. The ISO contains Mocha OS cleaned of personal data; graphical installation with Calamares in the Mocha style and Welcome on first start. Only building it is missing (downloads ~3-4 GB, asks for the password).

**The island on the right screen**: it is now on the main screen (the right-hand one). To move it to the other one: **right-click the island**, and it remembers.

**Mocha TV, streaming inside the app**: YouTube (TV version, controlled with the arrows), RaiPlay and Twitch are watched inside Mocha TV; sign-ins stay saved. To go back to the rows: **Home** key or the “← Mocha TV” button that appears when you move the mouse. Netflix, Prime Video, Disney+ and Mediaset Infinity use a protection (Widevine) that Mocha TV's web engine does not have: they open in **Firefox's TV window**, full screen and without bars, with a separate profile. The first time Firefox downloads the component for protected content by itself. Close it with Alt+F4.

Also fixed: Settings no longer stay stuck for 15 seconds when the scheduler manager (scx_loader) does not respond.

### Widgets that adapt to the space

Enlarge a widget (in edit mode, dragging the edge) and it shows more things instead of just getting bigger.
On the desktop grid: **6×3** is the usual shape, **6×6** the large one, **12×6** the wide one.
- **Music**: large = big cover, title, album and controls. Taller (6×9) or wider (12×6) = also the **lyrics scrolling with the song** (click a line to jump there).
- **Weather**: large = feels like, humidity, wind, **sunrise and sunset**, **12 hours with the chance of rain** and **7 days**.
- **System**: large = **trend of the last 2 minutes** (processor, memory, network) and the **programs using the most right now**.
- **Screen time**: large = big ring, **the day hour by hour** and **all the apps** with their bar.
- **Calendar**: taller = more events; wide = the month on the left and the next days' **agenda** on the right.

### Mocha OS everywhere

- **System information** (Settings) now says **Mocha OS**, with the logo in the accent color.
- **Summary in the terminal** (`fastfetch`): Mocha OS logo and accent colors (before, it had the colors of another theme).
- **Startup**: removed the "Mocha Glass" text at the bottom. ⚠️ You need to run it once: `sudo bash ~/.local/share/mochaglass-fixes/avvio-senza-scritta.sh`
- **Boot menu (GRUB)**: the entries are called **Mocha OS (Linux X.Y.Z)** and **Mocha OS (recovery)**, even after kernel updates. ⚠️ To be run once: `sudo bash ~/.local/share/mochaglass-fixes/avvio-mocha-os.sh` (with `annulla` at the end you go back to Fedora's names).

### New Settings, in the Mocha OS style

**Windows + I** (or “Settings” in the menu) opens Mocha OS Settings: sidebar with 11 categories (Network and Internet, Sound, Screens, Appearance, Notifications, Power, Keyboard and mouse, Apps, Account and privacy, System, Accessibility) and a search that understands words without accents too.
- On every page, first the **quick controls** (Wi-Fi, Bluetooth, volume, microphone, brightness, night light, do not disturb, performance, modes…), then the **full pages** (↗ opens the KDE page, › opens a Mocha tool).
- **System** shows the PC's card: processor, graphics, memory, disk, how long it has been on.
- The original KDE settings are still one click away: “All KDE settings” at the bottom of the sidebar. To go back to the previous ones, delete `~/.local/share/applications/systemsettings.desktop`.

### Five new widgets (search “Mocha OS” in “Add widgets”)

- **Reminders**: the things to remember with a tick; type “tomorrow at 9 call…” right in the widget. They are the same as “remind me” in Spotlight.
- **Recent games**: Steam covers, one click and the game starts. Large: the last game in the spotlight with “Play”.
- **Photo**: the photos in Pictures (without screenshots) one after another with a fade; wheel = next, click = open. Until there are photos it shows the wallpapers.
- **Batteries**: Bluetooth mouse, headphones and controllers, phone with KDE Connect.
- **Focus**: 25, 50 or 90-minute timer; it turns on Focus mode (notifications silenced) and turns it off at the end of the session, with a notice. It counts the minutes done today.

### Welcome to Mocha OS

A five-page guide: shortcuts, Mocha OS apps (they open with a click), widgets. It appears by itself at the next sign-in, once; then you find it in the menu as “Welcome to Mocha OS”.

---

### 14 December 2026 — Presentation video v2

- New video `Mocha OS - presentazione.mp4` (92 s, 1080p 60 fps, ~84 MB): pages simulated live (Island, Spotlight, Mocha AI, Settings, Mocha TV), animated camera, original music.
- Frame-by-frame quality check: no black edges in the zooms, backgrounds without color steps, high-quality encoding (SSIM 0.99 compared with the lossless original).
- Sources in `~/.local/share/mochaglass-promo/v2/` (can be regenerated with `finale.sh`).

### 14 December 2026 – Evening

- **New boot menu (GRUB)**: Mocha OS logo, glass panel with an icon for each entry, countdown, entries in Italian (UEFI firmware settings, Restart, Turn off). Undo it with `sudo bash ~/.local/share/mochaglass-fixes/boot/menu-avvio.sh --ripristina`.
- **Voice dictation** in Mocha AI and in Spotlight (microphone or Ctrl+D), all on the PC. Turn it on from Settings › Mocha AI › Voice dictation › Turn on (downloads engine and Italian model, ~500 MB).
- **Mocha TV**: Widevine installed (Netflix, Prime Video, Disney+ inside Mocha TV).
- **Island**: a real soft shadow in place of the stepped dark halo; “Text copied” has the copy icon instead of the “ⓘ”.
- **Settings**: sidebar icons all in the same monochrome style; Mocha AI with the ✦ icon; “Voice dictation” row.
- **Screen time / Your week**: no more “PolicyKit authentication agent” or odd entries (“15”); Mocha windows are grouped under “Mocha tools”.
- **Today**: song cover in the Music card; while checking for updates it no longer says that the system is fine.
- **Mocha windows**: the content comes in with a short rise and fade; same close button everywhere (Notes, Week, USB, Preview, Rename).
- Welcome: removed the word “glass”.
- **Spotlight**: results come in with a short fade, one after another.
- **Quick panel**: Mocha AI and “Summarize” with the ✦ icon in place of the “ⓘ”.
- **Mocha TV**: games without a vertical cover show the game's large image instead of an empty box.
- **Icons**: “KDE debug settings” and “journald browser” now have an icon in the theme's style; removed from the menu the installer entry (“Install the system”), which is only needed in the ISO.
- **Mocha TV, streaming sites with keyboard and controller**: in Netflix, Prime Video, Disney+ and the others the arrows (or D-pad/stick) move an accent frame between titles, Enter/A opens, Esc/B closes the preview or goes back to the previous page (and leaves only at the end); Home/Guide returns to Mocha TV. While the video goes full screen the arrows belong to the site (forward/back, volume). Backspace no longer closes the site, so you can type in the search.
- **Mocha TV**: previews that start by themselves (trailer at the top, video in the title's page) no longer block the arrows; only the real player keeps the arrows. No more mini previews opened by the selection.
- **Mocha TV**: opening a title, the selection goes straight to “Resume”/“Play”: a second Enter (or A) is enough to start the video.
- **Mocha TV, player buttons**: during a video, arrow down (or up) shows the bar at the bottom and selects Pause; left/right between the buttons (−10, +10, Episodes, Subtitles…), Enter presses them, Esc/B goes back to the video. The bar stays visible as long as you use it.
- **Mocha TV**: fixed the Netflix player: the bar's buttons are looked for in the whole player (before, only in the video box, where they are not). Mocha TV really moves the pointer to keep the bar visible.
- **Mocha TV**: in the Netflix player the screen-sized container no longer “covers” the buttons: now Pause, −10, +10, Next, Episodes, Subtitles can be selected.
- **Mocha TV**: a group containing several buttons (the Netflix player's bar) is no longer selected in place of the buttons; navigation also enters “encapsulated” players such as Disney+'s.
- **Mocha TV**: in the player the page no longer scrolls when you move between the buttons (before, the video “ran away” past the page); on other pages it scrolls only if the chosen title is off screen.
- **Where was I / Sessions**: “Reopen this moment” and saved sessions start the real apps (before, they opened error pages in Firefox); no more system windows among the moment's apps; apps already open are not duplicated.
- **Important fix**: apps opened by Mocha's tools (images from “Where was I”, files, links, apps from “Reopen this moment”, from the island…) no longer inherit the settings of Mocha's panels: before, for example, Gwenview opened without borders and stuck to the whole screen.
- **Mocha TV and controller**: the controller works even with Steam open (before, it was ignored); on the Nintendo Pro Controller A confirms and B goes back, as on the Switch. **Mocha TV opens by itself** when you connect or turn on a controller (not if it is already open, if you are playing or if the screen is locked). To turn this off: `python3 ~/.local/share/mochaglass-tools/mt.py tv controller spento` (turn it back on with `acceso`).

## 0.1 — 13 December 2026

### Appearance

- **Desktop startup** with the Mocha Glass screen in the accent color.
- **Goodbye**: at shutdown or restart the logo puts itself back together in reverse.
- **"Ambient" lock screen**: when the PC is locked and idle it shows the weather and the song playing.
- **Windows**: they open growing from the point of the click, with a flash of light; those behind become frosted (Meta+Alt+F to turn it off/on).
- **Shake a window** and the others are minimized; shake it again and they come back.
- **The accent "breathes"**: it warms towards pink when the processor is working hard (`mt accento respira off` to turn it off).
- **Accent from music**: if you like, the color follows the song's cover.
- **Notifications** that bounce in, with an **edge of light** in the color of the app that sends them.
- **Same colors everywhere**: terminal, Konsole, VS Code, Firefox (the new tab page too), Telegram, ZapZap, Okular, the KDE text editor, MangoHud.
- **Steam and Big Picture** with the Mocha Glass theme (Millennium) and the glow of the covers.
- **System tray** cleaned of useless icons.

### Mocha Island (the pill at the top center)

- It shows music, timers, downloads, microphone/camera in use, screen recording, scheduled shutdown.
- It replaces the volume indicator.
- **A clipboard that understands**: if you copy an email, an IBAN, a color, a phone number, an address, a tracking code or a sum, it suggests the right action.
- **Shelf**: a tab on the right edge where you can park files by dragging them in and out.

### New tools (with shortcuts)

| What | How to open it |
|---|---|
| Today (greeting, weather, events, reminders, to do) | Meta+Alt+O, and by itself at the first sign-in of the morning |
| Where was I (the day on a timeline) | Meta+Z |
| Quick text (phrases and details you type often) | Meta+Alt+T, or `;codice` in Spotlight (the phrase's code after the semicolon) |
| Why is it slow? (who uses processor, memory, disk) | Meta+Esc (the KDE System Monitor is now Ctrl+Shift+Esc) |
| Quick notes | Meta+Alt+N |
| Color picker | Meta+Shift+C |
| Mocha Games | Meta+Shift+G |
| Screens | Meta+Shift+P |
| Audio mixer / next audio output | Meta+Alt+M / Meta+Alt+A |
| Activities (Work, Study, Evening) | Meta+Alt+W |
| Window always on top | Meta+Shift+T |
| Cleanup (what takes up space) | Spotlight: “cleanup” |
| Screen time and week in review | Spotlight or widget |
| Shortcut guide | Meta+/ |

### Spotlight (Alt+Space): things it now understands

- “remind me tomorrow at 9 to call Luca” → reminder in the calendar, in Today and with a notice at the right time.
- “note …”, “timer 10 minutes”, “turn off in 1 hour” / “cancel shutdown”.
- “save session Work” and “sessions” to reopen windows and files as they were.
- “work”, “study”, “evening”, “games”, “screens”, “accent music”, “where was I”.
- Recent clipboard items, emoji with `:`, text from a screenshot, screen recording.

### Files and documents (right click in Dolphin)

- **Pictures**: set as wallpaper, convert, reduce size, copy the text in the picture.
- **PDF**: merge, split, extract pages, rotate, reduce size, make searchable, sign with your signature. The original is never touched.
- **Share** with KDE Connect or LocalSend.
- **Downloads** sorted by type by themselves (never deletes anything).

### Automations (they work by themselves)

- **Automatic Game mode** when you start a Steam game, with the fast scheduler.
- **Power saving** with the screen locked, and when you come back the previous profile returns (even after a restart).
- **Times**: Focus Mon-Fri 9-13, Relax 22-6.
- **Bluetooth headphones**: audio switches to them when you connect them.
- **Gentle breaks** after a long time at the PC.
- **Notices**: USB sticks, Sunday evening summary, reminders.
- **Update guardian**: after every update it puts themes and Steam back in order.

### Widgets on the desktop

- Screen time, notes, updates, weather: all in glass and with the accent of the moment.

### System performance and security

- **More efficient compressed memory** (zram zstd) and memory management suited to 16 GB.
- **Fast scheduler for games** (turns on only in Game mode).
- **Faster startup**: the boot menu is hidden (hold Shift to see it).
- **Monthly disk integrity check**, with the result in the check-up.
- **Backup** of the system before every important change.
- **System cleanup**: useless services and apps removed (error reporting, etc.).
- **Power profile** different for each mode.

### To do by hand (optional)

- **BIOS**: turn on **Fast Boot** and, if you want more video memory, **UMA at 4 GB**.

### Not yet seen live

- Frosting and opening of windows, "shake", island on the real screen: if something is not convincing, tell me.
