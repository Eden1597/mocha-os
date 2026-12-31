#!/bin/bash
# Mocha OS: la schermata di accesso, il menu di avvio e le schermate di accensione e spegnimento parlano la lingua scelta in Impostazioni.
#     sudo bash ~/.local/share/mochaglass-fixes/accesso-lingua.sh
# Per tornare indietro: sudo bash ~/.local/share/mochaglass-fixes/accesso-lingua.sh --indietro
# Aggiorna i componenti della schermata e il programma che la tiene allineata. Password, account e file non si toccano.
set -eu
R=${MOCHA_PROVA:-}                       # solo per le prove: una cartella al posto di /
[ -n "$R" ] || [ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
U=${SUDO_USER:-}
if [ -z "$U" ] || [ "$U" = root ]; then U=$(getent passwd | awk -F: '$3 >= 1000 && $3 < 60000 { print $3, $1 }' | sort -n | awk 'NR == 1 { print $2 }'); fi
QUI=$(dirname "$(readlink -f "$0")")
L=$(readlink -f "$QUI/../${MOCHA_LOGIN:-mochaglass-login}")
QML=/usr/share/mochaos/greeter-qml
C=$R/var/lib/mochaos/accesso-lingua
unita() { [ -n "$R" ] || systemctl "$@"; }

ricarica() {
    [ -n "$R" ] || restorecon -RF "$QML" /usr/local/libexec /usr/libexec/mochaos-login-sync /etc/systemd/system /etc/systemd/user 2>/dev/null || true
    unita daemon-reload
    [ -z "$P" ] || unita restart "$P"
}

# quale unità segue i cambi: quella messa a mano o quella del pacchetto
P=""
if [ -f "$R/etc/systemd/system/mochaos-login-sync.path" ]; then P=mochaos-login-sync.path
elif [ -f "$R/usr/lib/systemd/system/mochaos-login-sync@.path" ]; then P="mochaos-login-sync@$U.path"; fi

if [ "${1:-}" = "--indietro" ]; then
    [ -f "$C/fatto" ] || { echo "Nessuna copia da rimettere."; exit 1; }
    if [ -z "$R" ]; then for s in /usr/local/libexec/mochaos-login-sync /usr/libexec/mochaos-login-sync; do [ ! -x "$s" ] || { "$s" "$U" it || true; break; }; done; fi
    while IFS= read -r f; do rm -f "$R$f"; done < "$C/nuovi"
    # un file alla volta: le cartelle (/boot, /boot/efi) hanno permessi loro e non si toccano
    while IFS= read -r f; do cp -a "$C/prima/$f" "$R/$f" 2>/dev/null || cp "$C/prima/$f" "$R/$f"; done < <(cd "$C/prima" && find . -type f -printf '%P\n')
    ricarica
    rm -rf "${C:?}"
    echo "Schermata di accesso: tornata com'era. Si vede al prossimo riavvio."
    exit 0
fi

[ -d "$R$QML/org/kde/breeze/components" ] && [ -n "$P" ] || { echo "La schermata di accesso di Mocha OS non c'è: non cambio niente."; exit 1; }
grep -q '^def lingua' "$L/mochaos-login-sync" 2>/dev/null && [ -f "$L/greeter/org/kde/breeze/components/Lingua.js" ] ||
    { echo "Mancano i file nuovi in $L: non cambio niente."; exit 1; }

mkdir -p "$C/prima"; touch "$C/nuovi"
# metti ORIGINE DESTINAZIONE PERMESSI: tiene la copia di prima, una volta sola
metti() {
    cmp -s "$1" "$R$2" && return 0
    if [ -e "$R$2" ]; then
        if [ ! -e "$C/prima$2" ] && ! grep -qxF "$2" "$C/nuovi"; then mkdir -p "$C/prima$(dirname "$2")"; cp -a "$R$2" "$C/prima$2"; fi
    else grep -qxF "$2" "$C/nuovi" || echo "$2" >> "$C/nuovi"; fi
    mkdir -p "$R$(dirname "$2")"
    install -m "$3" "$1" "$R$2.nuovo"; mv -f "$R$2.nuovo" "$R$2"; N=$((N + 1))
}
# conserva FILE: copia di prima per i file che cambia un altro programma
conserva() {
    [ -f "$R$1" ] || return 0
    [ -e "$C/prima$1" ] || { mkdir -p "$C/prima$(dirname "$1")"; cp -a "$R$1" "$C/prima$1"; }
}
N=0; touch "$C/fatto"

echo "1/4  Componenti della schermata"
while IFS= read -r f; do
    case "$f" in                         # questi li scrive mochaos-login-sync con lo stile dell'utente
        */MochaStyleData.js|*/MochaIsola.js|*/MochaForma.js|*/MochaWeather.js|*/MochaSfondo.js) [ ! -e "$R$QML/$f" ] || continue;;
        lingua.env) [ ! -e "$R$QML/$f" ] || continue;;
    esac
    metti "$L/greeter/$f" "$QML/$f" 644
done < <(cd "$L/greeter" && find . -type f -printf '%P\n' | sort)

echo "2/4  Lingua scelta in Impostazioni"
T=$(mktemp); trap 'rm -f "$T"' EXIT
for s in /usr/local/libexec/mochaos-login-sync /usr/libexec/mochaos-login-sync; do
    [ ! -f "$R$s" ] || { metti "$L/mochaos-login-sync" "$s" 755; SYNC=$s; [ "$s" = /usr/libexec/mochaos-login-sync ] || break; }
done
[ -n "${SYNC:-}" ] || { echo "     Manca mochaos-login-sync: rimetto tutto com'era."; exec bash "$0" --indietro; }
printf '# Mocha OS: la lingua scelta in Impostazioni\n[Service]\nEnvironmentFile=-%s/lingua.env\n' "$QML" > "$T"
metti "$T" /etc/systemd/user/plasma-login.service.d/mocha-lingua.conf 644
printf '# Mocha OS: segue anche la lingua\n[Path]\nPathChanged=%s/.config/plasma-localerc\n' "$(getent passwd "$U" | cut -d: -f6)" > "$T"
metti "$T" "/etc/systemd/system/$P.d/lingua.conf" 644

echo "3/4  Allineo la schermata"
ricarica
[ -n "$R" ] || "$SYNC" "$U"

echo "4/4  Menu di avvio (fino a un minuto)"
B=/usr/local/libexec/mochaglass-boot-sync         # c'è solo dove l'avvio segue l'accento
if [ -f "$R$B" ] && [ -f "$QUI/boot/boot-sync.sh" ]; then
    metti "$QUI/boot/boot-sync.sh" "$B" 755
    for f in "$R"/boot/grub2/themes/mochaglass/{sfondo.png,theme.txt} "$R"/boot/efi/EFI/mochaos/*.png "$R"/boot/efi/EFI/mochaos/icone/*.png; do conserva "${f#"$R"}"; done
    [ -n "$R" ] || "$B" --menu || echo "     I menu restano com'erano; il resto è fatto."
else
    echo "     Lo aggiorna già il punto 3."
fi
sync
echo "Fatto: $N file aggiornati. Lingua dell'accesso: $(sed -n 's/^LANGUAGE=//p' "$R$QML/lingua.env" | grep . || echo "quella del sistema")."
echo "Si vede al prossimo riavvio. Per tornare indietro: sudo bash $QUI/accesso-lingua.sh --indietro"
