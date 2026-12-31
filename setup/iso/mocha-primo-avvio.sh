#!/bin/bash
# Mocha OS, primo avvio del sistema installato (come root, una volta sola; se non finisce riprova al prossimo).
set -e
u=$(getent passwd | awk -F: '$3 >= 1000 && $3 < 60000 { print $1; exit }')
[ -n "$u" ] || exit 0

# punti di ripristino, solo per il sistema: la home resta fuori
if [ "$(findmnt -no FSTYPE /)" = btrfs ] && command -v snapper >/dev/null; then
    [ -f /etc/snapper/configs/root ] || snapper --no-dbus -c root create-config /
    snapper --no-dbus -c root set-config "ALLOW_GROUPS=wheel" "SYNC_ACL=yes" "NUMBER_CLEANUP=yes" "NUMBER_LIMIT=10" \
        "NUMBER_LIMIT_IMPORTANT=6" "NUMBER_MIN_AGE=1800" "TIMELINE_CREATE=no" "EMPTY_PRE_POST_CLEANUP=yes"
    mkdir -p /etc/dnf/libdnf5-plugins/actions.d
    cat > /etc/dnf/libdnf5-plugins/actions.d/snapper.actions <<'ACT'
# Mocha OS: snapshot "pre" e "post" attorno a ogni transazione dnf5 (esempio ufficiale di dnf5)
pre_transaction::::/usr/bin/sh -c echo\ "tmp.cmd=$(ps\ -o\ command\ --no-headers\ -p\ '${pid}')"
pre_transaction::::/usr/bin/sh -c echo\ "tmp.snapper_pre_number=$(snapper\ -c\ root\ create\ -t\ pre\ -c\ number\ -p\ -d\ '${tmp.cmd}')"
post_transaction::::/usr/bin/sh -c [\ -n\ "${tmp.snapper_pre_number}"\ ]\ &&\ snapper\ -c\ root\ create\ -t\ post\ -c\ number\ --pre-number\ "${tmp.snapper_pre_number}"\ -d\ "${tmp.cmd}"\ ;\ echo\ tmp.snapper_pre_number\ ;\ echo\ tmp.cmd
ACT
    [ -f /etc/dnf/libdnf5-plugins/actions.conf ] && sed -i 's/^enabled *=.*/enabled = 1/' /etc/dnf/libdnf5-plugins/actions.conf
    systemctl enable --now snapper-cleanup.timer
    # il nome del primo punto di ripristino nella lingua scelta nell'installatore
    case "$(sed -n 's/^LANG="\{0,1\}\([a-z]*\).*/\1/p' /etc/locale.conf 2>/dev/null)" in
        it) primo="Appena installato" ;; es) primo="Recién instalado" ;; de) primo="Frisch installiert" ;;
        fr) primo="Juste après l'installation" ;; pt) primo="Recém-instalado" ;; *) primo="Just installed" ;;
    esac
    snapper --no-dbus -c root create -c number -u important=yes -d "$primo"
fi

# schermata di accesso uguale a quella di blocco del primo utente
if [ -f /usr/lib/systemd/system/mochaos-login-sync@.path ]; then
    systemctl enable --now --no-block "mochaos-login-sync@$u.path" || true
    /usr/libexec/mochaos-login-sync "$u" || true      # subito: la prima schermata si vede già giusta
fi
mkdir -p /var/lib/mochaos && touch /var/lib/mochaos/primo-avvio-fatto
