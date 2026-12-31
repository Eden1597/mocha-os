#!/bin/bash
# Mocha OS: allo spegnimento, se il colore d'accento e' cambiato, ridisegna avvio e menu di avvio
# con l'accento nuovo e rifa' l'immagine di avvio (initramfs). Se e' cambiata solo la lingua ridisegna
# soltanto i menu: li' alcune scritte stanno nelle immagini. "boot-sync.sh --menu" fa solo questa parte.
# boot-setup.sh lo COPIA in /usr/local/libexec/mochaglass-boot-sync (di root) e lo fa partire
# dal servizio mochaglass-boot-sync.service quando il sistema si spegne o si riavvia.
# Sicurezza: il generatore (file dell'utente) gira COME UTENTE; root copia solo immagini PNG
# controllate e font del menu, e scrive da se' le impostazioni.
# Per provarlo senza toccare il sistema: MG_TEST=1 MG_CASA=... PLY_DIR=... GRUB_DIR=... MOUSE_DIR=... LINGUA_ENV=... SEGNO=... boot-sync.sh
set -u
U=cristiano
TEST=${MG_TEST:-0}
UH=/home/$U
[ "$TEST" != 1 ] || UH=${MG_CASA:-$UH}
GEN=$UH/.local/share/mochaglass-fixes/boot/make-boot-theme.py
BUILD=$UH/.local/share/mochaglass-fixes/boot/build
PLY_DIR=${PLY_DIR:-/usr/share/plymouth/themes/mochaglass}
GRUB_DIR=${GRUB_DIR:-/boot/grub2/themes/mochaglass}
MOUSE_DIR=${MOUSE_DIR:-/boot/efi/EFI/mochaos}
LINGUA_ENV=${LINGUA_ENV:-/usr/share/mochaos/greeter-qml/lingua.env}   # la scrive mochaos-login-sync, di root
SEGNO=${SEGNO:-/var/lib/mochaos/lingua-menu}
log() { echo "mochaglass-boot-sync: $*"; }

asuser() {
    if [ "$(id -u)" = 0 ] && [ "$TEST" != 1 ]; then
        setpriv --reuid="$U" --regid="$U" --init-groups --reset-env -- env HOME="$UH" "$@"
    else
        "$@"
    fi
}

[ -d "$PLY_DIR" ] || { log "tema di avvio Mocha OS non installato: niente da fare"; exit 0; }
ACC=$(asuser cat "$UH/.local/share/mochaglass-accent/current" 2>/dev/null | head -c 16 | tr -d '[:space:]')
[[ "$ACC" =~ ^#[0-9a-fA-F]{6}$ ]] || { log "accento non leggibile: lascio l'avvio com'e'"; exit 0; }
INST=$(cat "$PLY_DIR/.accent" 2>/dev/null | tr -d '[:space:]')
LINGUA=$(cat /etc/locale.conf "$LINGUA_ENV" 2>/dev/null | sed -n -E "s/^(LANG|LANGUAGE)=[\"']?([a-z]{2}).*/\2/p" | tail -n 1)

# copia sicura: legge come utente, accetta solo PNG veri (o font .pf2 del menu)
copy_in() {   # copy_in SORGENTE DESTINAZIONE
    local tmp="$2.tmp.$$"
    asuser cat "$1" > "$tmp" 2>/dev/null || { rm -f "$tmp"; return 1; }
    case "$2" in
        *.png) [ "$(head -c 8 "$tmp" | od -An -tx1 | tr -d ' \n')" = "89504e470d0a1a0a" ] || { rm -f "$tmp"; return 1; } ;;
        *.pf2) [ "$(head -c 4 "$tmp")" = "FILE" ] || { rm -f "$tmp"; return 1; } ;;
        *) rm -f "$tmp"; return 1 ;;
    esac
    chmod 644 "$tmp"; mv "$tmp" "$2"
}

refind_nuovo() {   # menu a icone (rEFInd), se c'e'
    [ -f "$MOUSE_DIR/.mochaos-menu" ] || return 0
    local f
    for f in $(asuser ls "$BUILD/refind" 2>/dev/null) $(asuser ls "$BUILD/refind/icone" 2>/dev/null | sed 's|^|icone/|'); do
        [[ "$f" =~ ^(icone/)?[a-z_-]+\.png$ ]] || continue
        copy_in "$BUILD/refind/$f" "$MOUSE_DIR/$f" || true
    done
}

# prima "Scegli cosa avviare" e i tasti erano dentro lo sfondo di GRUB: ora sono scritte del tema, che
# mochaos-login-sync mette nella lingua scelta. Qui si aggiungono a un tema che non le ha.
scritte_grub() {
    [ -f "$GRUB_DIR/theme.txt" ] && ! grep -q 'top = 93%' "$GRUB_DIR/theme.txt" || return 0
    cat >> "$GRUB_DIR/theme.txt" <<'EOF'

+ label {
    left = 0
    top = 27%
    width = 100%
    align = "center"
    font = "Inter Regular 24"
    color = "#a6adc8"
    text = "Scegli cosa avviare"
}

+ label {
    left = 0
    top = 93%
    width = 100%
    align = "center"
    font = "Inter Regular 20"
    color = "#6c7086"
    text = "↑ ↓  scegli    ·    Invio  avvia    ·    E  modifica    ·    C  console"
}
EOF
    [ "$TEST" = 1 ] || [ ! -x /usr/local/libexec/mochaos-login-sync ] || /usr/local/libexec/mochaos-login-sync "$U" || true
}

segna_lingua() { mkdir -p "${SEGNO%/*}" && echo "$LINGUA" > "$SEGNO"; }

if [ "${ACC,,}" = "${INST,,}" ] || [ "${1:-}" = --menu ]; then
    if [ "${1:-}" != --menu ] && [ "$LINGUA" = "$(cat "$SEGNO" 2>/dev/null)" ]; then
        log "accento ($ACC) e lingua ($LINGUA) invariati: niente da rifare"
        exit 0
    fi
    # il resto dell'avvio ha ancora l'accento installato: i menu restano uguali a lui
    [[ "$INST" =~ ^#[0-9a-fA-F]{6}$ ]] || INST=$ACC
    if ! asuser timeout 90 python3 -I "$GEN" "$INST" --menu >/dev/null 2>&1; then
        log "disegno dei menu non riuscito: restano com'erano"
        [ "${1:-}" != --menu ] || exit 1
        exit 0
    fi
    if [ -d "$GRUB_DIR" ] && copy_in "$BUILD/grub/mochaglass/sfondo.png" "$GRUB_DIR/sfondo.png"; then scritte_grub; fi
    refind_nuovo
    segna_lingua
    log "menu di avvio nella lingua scelta ($LINGUA)"
    exit 0
fi
log "accento cambiato ($INST -> $ACC): ridisegno l'avvio"

# 1. disegno, come utente
if ! asuser timeout 180 python3 -I "$GEN" "$ACC" >/dev/null 2>&1; then
    log "disegno non riuscito: lascio l'avvio com'e'"
    exit 0
fi

# 2. schermata di caricamento: si prepara in una cartella nuova e si scambia in un colpo
NEW=$(mktemp -d "${PLY_DIR%/*}/.mochaglass-new-XXXXXX")
ok=1
for f in $(asuser ls "$BUILD/plymouth/mochaglass" 2>/dev/null); do
    [[ "$f" =~ ^[a-z]+(-[0-9]{4})?\.png$ ]] || continue
    copy_in "$BUILD/plymouth/mochaglass/$f" "$NEW/$f" || ok=0
done
ls "$NEW"/throbber-0001.png "$NEW"/animation-0001.png >/dev/null 2>&1 || ok=0
if [ "$ok" != 1 ]; then
    rm -rf "$NEW"; log "immagini incomplete: lascio l'avvio com'e'"; exit 0
fi
# testo e disposizione non dipendono dall'accento: restano quelli installati (di root)
cp "$PLY_DIR/mochaglass.plymouth" "$NEW/" && { [ ! -f "$PLY_DIR/mochaglass.script" ] || cp "$PLY_DIR/mochaglass.script" "$NEW/"; } || {
    rm -rf "$NEW"; log "tema installato incompleto: lascio l'avvio com'e'"; exit 0; }
echo "$ACC" > "$NEW/.accent"
chmod 755 "$NEW"; chmod 644 "$NEW"/*
[ "$TEST" = 1 ] || chown -R root:root "$NEW"
OLD="$PLY_DIR.old.$$"
mv "$PLY_DIR" "$OLD" && mv "$NEW" "$PLY_DIR" && rm -rf "$OLD"
[ "$TEST" = 1 ] || restorecon -R "$PLY_DIR" 2>/dev/null || true

# 3. menu di avvio: stesse immagini col nuovo accento (il percorso del tema non cambia)
if [ -d "$GRUB_DIR" ]; then
    for f in $(asuser ls "$BUILD/grub/mochaglass" 2>/dev/null); do
        [[ "$f" =~ ^[A-Za-z0-9_.-]+\.(png|pf2)$ ]] || continue
        copy_in "$BUILD/grub/mochaglass/$f" "$GRUB_DIR/$f" || true
    done
    if [ -d "$GRUB_DIR/icons" ]; then    # icone delle voci (quella di Mocha OS ha il colore d'accento)
        for f in $(asuser ls "$BUILD/grub/mochaglass/icons" 2>/dev/null); do
            [[ "$f" =~ ^[A-Za-z0-9_.-]+\.png$ ]] || continue
            copy_in "$BUILD/grub/mochaglass/icons/$f" "$GRUB_DIR/icons/$f" || true
        done
    fi
    # theme.txt: l'accento compare solo come colore (la scritta del conto alla rovescia)
    if [[ "$INST" =~ ^#[0-9a-fA-F]{6}$ ]]; then
        sed -i -E "s/(color *= *\")${INST}\"/\1${ACC}\"/I" "$GRUB_DIR/theme.txt" 2>/dev/null || true
    fi
    scritte_grub
fi

# 3b. menu a icone: stesse immagini col nuovo accento
refind_nuovo
segna_lingua

# 4. immagine di avvio: per il kernel in uso e per quello che partira' al prossimo avvio
if [ "$TEST" = 1 ]; then
    log "prova: salto dracut"
else
    KS=$(uname -r)
    DEF=$(grubby --default-kernel 2>/dev/null | sed 's|^/boot/vmlinuz-||')
    [ -n "$DEF" ] && [ "$DEF" != "$KS" ] && [ -d "/lib/modules/$DEF" ] && KS="$KS $DEF"
    for k in $KS; do
        dracut -f --kver "$k" >/dev/null 2>&1 && log "immagine di avvio rifatta per $k" || log "dracut non riuscito per $k"
    done
fi
log "fatto: avvio ridisegnato con $ACC"
exit 0
