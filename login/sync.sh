#!/bin/bash
# Mocha OS: allinea la schermata di accesso (Plasma Login) a sfondo e accento attuali.
# Viene installato in /usr/local/libexec/mochaglass-login-sync (di root) da install-sync.sh
# e parte da solo quando cambia ~/.local/share/mochaglass-accent/current.
# Sicurezza: tutto ciò che viene dalla home dell'utente si legge COME UTENTE (runuser),
# così un collegamento simbolico non può far copiare a root file che l'utente non può leggere.
set -u
U=cristiano
UH=/home/$U
WP=/usr/share/wallpapers/mochaglass-login
GH=$(getent passwd plasmalogin | cut -d: -f6)
GU=plasmalogin
[ -d "$GH" ] || exit 0
asuser() { runuser -u "$U" -- "$@"; }

# 1. sfondo: quello della schermata di blocco (= monitor principale)
IMG=$(asuser cat "$UH/.config/kscreenlockerrc" 2>/dev/null \
      | awk '/^\[Greeter\]\[Wallpaper\]\[org.kde.image\]\[General\]/{f=1;next} /^\[/{f=0} f&&/^Image=/{sub(/^Image=(file:\/\/)?/,"");print;exit}')
if [ -n "$IMG" ]; then
  mkdir -p "$WP"
  if asuser magick "$IMG[0]" -resize '3840x2160>' png:- > "$WP/background.png.tmp" 2>/dev/null \
     && [ -s "$WP/background.png.tmp" ]; then
    chmod 644 "$WP/background.png.tmp"
    mv "$WP/background.png.tmp" "$WP/background.png"
  else
    rm -f "$WP/background.png.tmp"
  fi
fi

# 2. colori (accento) e cursore
mkdir -p "$GH/.config" "$GH/.local/share/icons"
# (il nome dello schema diventa uno che non esiste: con quello di uno installato varrebbero i suoi colori, non l'accento)
asuser cat "$UH/.config/kdeglobals" 2>/dev/null | sed 's/^ColorScheme=.*/ColorScheme=MochaAccesso/' > "$GH/.config/kdeglobals.tmp" && [ -s "$GH/.config/kdeglobals.tmp" ] \
  && mv "$GH/.config/kdeglobals.tmp" "$GH/.config/kdeglobals" || rm -f "$GH/.config/kdeglobals.tmp"
asuser cat "$UH/.config/kcminputrc" > "$GH/.config/kcminputrc.tmp" 2>/dev/null && [ -s "$GH/.config/kcminputrc.tmp" ] \
  && mv "$GH/.config/kcminputrc.tmp" "$GH/.config/kcminputrc" || rm -f "$GH/.config/kcminputrc.tmp"

# 3. icone delle cartelle e cursori color accento
for t in MochaAccent MochaAccent-cursors; do
  [ -d "$UH/.local/share/icons/$t" ] || continue
  TMP=$(mktemp -d "$GH/.local/share/icons/.sync-XXXXXX")
  if asuser tar -C "$UH/.local/share/icons" --hard-dereference -chf - "$t" 2>/dev/null | tar -C "$TMP" --no-same-owner -xf - 2>/dev/null \
     && [ -d "$TMP/$t" ]; then
    rm -rf "$GH/.local/share/icons/$t"
    mv "$TMP/$t" "$GH/.local/share/icons/$t"
  fi
  rm -rf "$TMP"
done

# 4. permessi e cache del greeter
chown -R "$GU:$GU" "$GH/.config" "$GH/.local"
rm -rf "$GH/.cache/plasma"* "$GH/.cache/icon-cache.kcache" 2>/dev/null || true
restorecon -RF "$GH" "$WP" >/dev/null 2>&1 || true
echo "schermata di accesso aggiornata: $(basename "${IMG:-nessuno sfondo}")"
