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
  # app GNOME (libadwaita): fondo, barre e riquadri con i colori di Mocha invece del grigio di serie
  [ "$v" = 4.0 ] && cat >> "$d/mochaglass-accent.css" <<'CSS'
@define-color window_bg_color @theme_bg_color_breeze;
@define-color window_fg_color @theme_fg_color_breeze;
@define-color view_bg_color @theme_base_color_breeze;
@define-color view_fg_color @theme_text_color_breeze;
@define-color headerbar_bg_color @theme_bg_color_breeze;
@define-color headerbar_fg_color @theme_fg_color_breeze;
@define-color headerbar_backdrop_color @theme_bg_color_breeze;
@define-color sidebar_bg_color @theme_base_color_breeze;
@define-color sidebar_fg_color @theme_fg_color_breeze;
@define-color sidebar_backdrop_color @theme_base_color_breeze;
@define-color secondary_sidebar_bg_color @theme_base_color_breeze;
@define-color secondary_sidebar_fg_color @theme_fg_color_breeze;
@define-color card_bg_color alpha(@theme_fg_color_breeze, 0.06);
@define-color card_fg_color @theme_fg_color_breeze;
@define-color dialog_bg_color @theme_base_color_breeze;
@define-color dialog_fg_color @theme_fg_color_breeze;
@define-color popover_bg_color @theme_base_color_breeze;
@define-color popover_fg_color @theme_fg_color_breeze;
CSS
  # app GTK 3: angoli da 10 come nei dialoghi di KDE (Darkly), pulsante principale col nostro accento
  [ "$v" = 3.0 ] && cat >> "$d/mochaglass-accent.css" <<'CSS'
button.text-button, button.image-button, entry, spinbutton, combobox button { border-radius: 10px; }
.linked > button, .linked > entry, .linked > combobox button, spinbutton button, headerbar button.titlebutton { border-radius: 0; }
.linked:not(.vertical) > button:first-child, .linked:not(.vertical) > entry:first-child { border-radius: 10px 0 0 10px; }
.linked:not(.vertical) > button:last-child, .linked:not(.vertical) > entry:last-child { border-radius: 0 10px 10px 0; }
.linked.vertical > button:first-child, .linked.vertical > entry:first-child { border-radius: 10px 10px 0 0; }
.linked.vertical > button:last-child, .linked.vertical > entry:last-child { border-radius: 0 0 10px 10px; }
.linked > button:only-child, .linked > entry:only-child, messagedialog .linked:not(.vertical) > button:nth-child(n) { border-radius: 10px; }
button.suggested-action { background-color: @accent_bg_color; background-image: none; color: @accent_fg_color; }
button.suggested-action:disabled { opacity: 0.45; }
messagedialog.csd > decoration { border-radius: 16px; }
messagedialog.csd { border-radius: 0 0 16px 16px; }
messagedialog.csd .titlebar { border-radius: 16px 16px 0 0; background: @theme_bg_color_breeze; border: none; box-shadow: none; }
messagedialog.csd .dialog-vbox { border-radius: 0 0 16px 16px; }
CSS
  grep -q "mochaglass-accent.css" "$d/gtk.css" 2>/dev/null || printf "\n@import 'mochaglass-accent.css';\n" >> "$d/gtk.css"
done
