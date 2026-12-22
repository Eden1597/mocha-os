#!/usr/bin/env python3
"""Avvisa i programmi KDE (plasmashell, KWin, app) che i colori in kdeglobals sono cambiati,
con lo stesso segnale che manda Impostazioni di sistema (org.kde.kconfig.notify.ConfigChanged).
plasma-apply-colorscheme --accent-color manda solo KGlobalSettings.notifyChange, e alcune
parti di Plasma (i widget del pannello) restano col colore vecchio finche' non ripartono."""
from gi.repository import Gio, GLib

GROUPS = ["Colors:Button", "Colors:Complementary", "Colors:Header", "Colors:Header][Inactive",
          "Colors:Selection", "Colors:Tooltip", "Colors:View", "Colors:Window", "General", "WM"]
KEYS = ["BackgroundAlternate", "BackgroundNormal", "DecorationFocus", "DecorationHover",
        "ForegroundActive", "ForegroundInactive", "ForegroundLink", "ForegroundNormal",
        "AccentColor", "ColorScheme", "activeBackground", "activeForeground"]


def main():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    changes = {g: [k.encode() for k in KEYS] for g in GROUPS}
    bus.emit_signal(None, "/kdeglobals", "org.kde.kconfig.notify", "ConfigChanged",
                    GLib.Variant("(a{saay})", (changes,)))
    bus.flush_sync(None)


if __name__ == "__main__":
    main()
