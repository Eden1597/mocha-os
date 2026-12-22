#!/bin/bash
# Scrive l'accento per GTK3/GTK4 (libadwaita) e si assicura che gtk.css lo importi.
HEX="$1"; [ -z "$HEX" ] && HEX=$(cat ~/.local/share/mochaglass-accent/current)
sleep 2   # kde-gtk-config riscrive gtk.css dopo il cambio colori: aspettiamo
for v in 3.0 4.0; do
  d=~/.config/gtk-$v; mkdir -p "$d"
  cat > "$d/mochaglass-accent.css" <<CSS
/* generato da mochaglass-accent: non modificare */
@define-color accent_color $HEX;
@define-color accent_bg_color $HEX;
@define-color accent_fg_color #11111b;
@define-color theme_selected_bg_color $HEX;
@define-color theme_selected_fg_color #11111b;
CSS
  # libadwaita 1.6+ legge le variabili CSS: senza queste alcune app GNOME restano blu
  [ "$v" = 4.0 ] && cat >> "$d/mochaglass-accent.css" <<CSS
:root { --accent-color: $HEX; --accent-bg-color: $HEX; --accent-fg-color: #11111b; }
CSS
  grep -q "mochaglass-accent.css" "$d/gtk.css" 2>/dev/null || printf "\n@import 'mochaglass-accent.css';\n" >> "$d/gtk.css"
done
