#!/bin/bash
# Porta lo stile MochaGlass nella schermata di login (Plasma Login Manager).
# Va lanciato con sudo. Rilancialo quando cambi sfondo o accento.
#   sudo ~/.local/share/mochaglass-login/install.sh [immagine]
set -e
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }

U=cristiano
UH=/home/$U
SRC="${1:-$UH/Scaricati/zelda-ocarina-tv-3840x2160.png}"
WP=/usr/share/wallpapers/mochaglass-login
CONF=/etc/plasmalogin.conf
GH=$(getent passwd plasmalogin | cut -d: -f6)      # /var/lib/plasmalogin
GU=plasmalogin

[ -f "$SRC" ] || { echo "Immagine non trovata: $SRC"; exit 1; }
[ -d "$GH" ] || { echo "Home del greeter non trovata"; exit 1; }

echo "1/4  Copia di sicurezza"
[ -f "$CONF.bak-mochaglass" ] || cp "$CONF" "$CONF.bak-mochaglass"
[ -f "$GH/.mochaglass-backup.tar" ] || tar -C "$GH" -cf "$GH/.mochaglass-backup.tar" .config .local 2>/dev/null || true

echo "2/4  Sfondo"
mkdir -p "$WP"
install -m 644 "$SRC" "$WP/background.png"
sed -i "s|^Image=.*|Image=file://$WP/background.png|" "$CONF"

echo "3/4  Stile: colori + accento, tema Plasma, icone, cursore"
mkdir -p "$GH/.config" "$GH/.local/share/plasma/desktoptheme" "$GH/.local/share/icons" "$GH/.local/share/color-schemes"
cp "$UH/.config/kdeglobals" "$GH/.config/kdeglobals"
cp "$UH/.config/plasmarc"   "$GH/.config/plasmarc"
[ -f "$UH/.config/kcminputrc" ] && cp "$UH/.config/kcminputrc" "$GH/.config/kcminputrc"
cp "$UH"/.local/share/color-schemes/CatppuccinMochaGlass*.colors "$GH/.local/share/color-schemes/"
rm -rf "$GH/.local/share/plasma/desktoptheme/MochaGlass"
cp -rL "$UH/.local/share/plasma/desktoptheme/MochaGlass" "$GH/.local/share/plasma/desktoptheme/"
for t in MochaAccent Colloid-Dark catppuccin-mocha-lavender-cursors; do
  [ -d "$UH/.local/share/icons/$t" ] || continue
  rm -rf "$GH/.local/share/icons/$t"
  # alcuni temi hanno collegamenti rotti (es. kerry.svg in Colloid): li saltiamo
  cp -rL "$UH/.local/share/icons/$t" "$GH/.local/share/icons/" 2>/dev/null || true
done
# la cache del tema del greeter va rigenerata
rm -rf "$GH/.cache/plasma"* "$GH/.cache/icon-cache.kcache" 2>/dev/null || true

echo "4/4  Permessi"
chown -R "$GU:$GU" "$GH/.config" "$GH/.local"
[ -d "$GH/.cache" ] && chown -R "$GU:$GU" "$GH/.cache"
restorecon -RF "$GH" "$WP" 2>/dev/null || true

grep -n '^Image=' "$CONF"
echo "Fatto: lo vedrai al prossimo login o riavvio."
echo "Per tornare indietro: sudo cp $CONF.bak-mochaglass $CONF ; e in $GH c'è .mochaglass-backup.tar"
