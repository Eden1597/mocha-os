# Mocha Store — design

Date: 2026-12-12 · Status: approved by the user ("Ok, go ahead then")

## Why
Discover can only be recolored, not redesigned, and it has been a source of freezes
(UI stuck for minutes when the network changes during an update). The user wants
a store that is **consistent with the Mocha Glass style** (Catppuccin glass, accent from
the wallpapers, like Mocha Glass Studio) and that offers **more choice**: the most common
sources for Fedora today, in a single search.

## Goals
- New app "Mocha Store" (PySide6 + QML/Kirigami, like Studio), launched from the menu.
- A single search over all the sources; every app appears **once**, with pills
  for each source; the user chooses where to install from, the store suggests the best one.
- Sections: Home, Explore (categories), Customize (KDE Store), Installed,
  Updates, Sources.
- The UI **never freezes**: every operation is an asynchronous job with progress,
  cancellable; a network change produces a notice and a "try again" option, not a
  freeze.
- Sources can be turned on with a switch, with a one-line description and an
  "unofficial" badge where needed. Adding a repository always asks for confirmation.

## Non-goals
- Snap Store (excluded: poorly integrated on Fedora, duplicates Flathub).
- Replacing/uninstalling Discover (it stays as a fallback).
- Firmware updates (fwupd) and offline system updates: v1 updates
  packages and Flatpaks "live"; for system updates that PackageKit
  prepares offline it shows the status and refers to the restart.
- Reviews/ratings (ODRS): out of v1.

## Anti-goals (it would be a failure even if it works)
- A window that freezes while downloading or reading the catalog.
- Installing, downloading or adding repositories without an explicit click from the user.
- Asking for or handling the password: authorizations go through KDE's polkit
  dialog.
- A style different from the rest of the system (Breeze colors, square corners, no glass).

## Constraints
- Fedora 45, Plasma 6.8, Wayland, PySide6 6.11, Python 3; no new package
  to install for the app itself (everything already present: AppStream-1.0, Flatpak-1.0,
  PackageKitGlib-1.0 via gi, pkcon, flatpak, dnf5, kpackagetool6).
- Accent read from `~/.local/share/mochaglass-accent/current` (today #80d7f0),
  Mocha palette (#11111b base, #181825 mantle, #cdd6f4 text, #cba6f7 lilac).
- Downloads (AppImage/KDE Store catalogs, repositories, packages) only on the user's
  action in the app.
- Code in `~/.local/share/mochaglass-store/` (git), launcher
  `~/.local/share/applications/mochaglass-store.desktop`.

## Approaches considered
1. **Recoloring Discover** (color scheme + Kirigami theme): minimal cost, but
   layout, glass and effects do not change and the freezes remain. Rejected.
2. **Fork/patch of Discover (C++)**: full control but a heavy build, breaks
   at every Plasma update. Rejected.
3. **New PySide6 + QML app on top of the system libraries** (AppStream for the
   catalog, `flatpak`/`pkcon`/`dnf5` CLIs in QProcess for the operations): same
   technology as Studio, identical style, no compilation. **Chosen.**

## Architecture
```
mochastore/
  store.py            # startup: QGuiApplication, QQmlApplicationEngine, backend
  catalog.py          # AppStream Pool -> unified apps (merge by normalized id)
  sources.py          # source definitions, state (dnf5 repolist / flatpak remotes)
  jobs.py             # asynchronous job queue (QProcess), progress, cancel, network
  backends/
    flatpak.py        # install/remove/update --system, progress parsing
    rpm.py            # pkcon install/remove/update, percentage parsing
    appimage.py       # AppImageHub feed, download to ~/Applications, .desktop
    kdestore.py       # store.kde.org OCS API, install via kpackagetool6/extraction
  network.py          # NetworkManager D-Bus: connection change -> notice to the jobs
qml/  Main.qml, Sidebar, AppCard, AppPage, SourcePills, JobsDrawer, ...
tests/                # unittest on catalog merge, progress parsing, sources
```
- **Catalog**: `AppStream.Pool` loads Fedora (`swcatalog`, including RPM Fusion/
  Terra if their appstream packages are installed) and Flathub. Merge by normalized
  id (lowercase, without `.desktop`). Loaded in a thread; the UI shows
  skeletons until it is ready. COPR has no AppStream: COPR apps appear as
  "Packages" results from `dnf5 repoquery` when searching.
- **Choosing the suggested source**: graphical desktop app → Flathub if available,
  otherwise Fedora/RPM Fusion/Terra; already installed from a source → that one.
- **Jobs**: one job per operation, run one at a time per backend; status
  (queued/in progress %/done/error) in a slide-out panel. Network timeouts:
  no job blocks the UI; if NetworkManager reports a connection change
  during a job, banner "The connection has changed — Try again / Cancel".
- **Permissions**: system operations via polkit (flatpak --system, pkcon, pkexec
  dnf5 to add repos). No password in the app.

## Sources (Sources page)
| Source | Type | Activation | Notes |
|---|---|---|---|
| Fedora + Updates | RPM | always | official |
| Flathub | Flatpak | already on | official for desktop apps |
| RPM Fusion Free/Nonfree | RPM | `pkexec dnf5 install rpmfusion-{free,nonfree}-release` (+ appstream-data) | codecs, VLC, OBS, Discord… |
| Terra (Fyra Labs) | RPM | `pkexec dnf5 install --nogpgcheck --repofrompath 'terra,https://repos.fyralabs.com/terra$releasever' terra-release` | unofficial, recent apps |
| COPR | RPM | list of active COPRs; add by name `owner/project` | unofficial, badge |
| AppImage (AppImageHub) | file | switch; downloads the feed only when turned on | no sandbox, badge |
| KDE Store | themes/widgets | Customize section | community content |

## Interface
- Dark window #11111b, sidebar #181825 with pill entries (accent at 22% on the
  active entry, like Studio), glass cards `rgba(255,255,255,0.05)` with border
  `rgba(255,255,255,0.08)`, 14–18 px corners, hover that lightens/lifts.
- **Home**: banner with 3–5 featured apps (chosen from a curated list, background
  fading accent→lilac), then horizontal rows by category.
- **Search** always at the top (Ctrl+F), results in a grid of cards: icon, name,
  summary, colored source pills (Flathub light blue, Fedora blue, RPM Fusion
  peach, Terra green, COPR yellow, AppImage lilac).
- **App page**: screenshot carousel, description, for each source version/
  size/license, Install/Open/Remove button with inline progress.
- **Updates**: a single RPM + Flatpak list, "Update all", network notices.
- **Customize**: grids for Widgets, Global themes, Icons, Colors, Cursors from the
  KDE Store, with preview and Install.

## Left to the builder
Layout details, animations, list of featured apps, parsing heuristics
for the CLIs' progress, cache of remote icons.
