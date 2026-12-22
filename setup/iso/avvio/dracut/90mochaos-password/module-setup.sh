#!/usr/bin/bash
# Mocha OS: la password del disco cifrato si chiede in italiano (systemd scrive la domanda solo in inglese).
check() {
    require_binaries plymouth /usr/lib/systemd/systemd-reply-password || return 1
    return 255
}

depends() {
    echo systemd-ask-password plymouth
    return 0
}

install() {
    inst_simple "$moddir/mochaos-password" /usr/libexec/mochaos-password
    inst_multiple /usr/lib/systemd/systemd-reply-password sleep udevadm
    inst_simple "$moddir/mochaos.conf" "$systemdsystemunitdir/systemd-ask-password-plymouth.service.d/mochaos.conf"

    # la scritta sotto il riquadro: nell'avvio Plymouth ha solo il disegno semplice dei testi, che con i
    # temi a due fasi non la mostra. Con quello completo (pango) e Inter si vede come nel resto di Mocha.
    local p="${plymouthpluginsdir:-/usr/lib64/plymouth}"
    if [[ -e "$p/label-pango.so" ]]; then
        inst_library "$p/label-pango.so"
        local f
        for f in "$(fc-match -f '%{file}' 'Inter:style=Regular' 2>/dev/null)" \
                 "$(fc-match -f '%{file}' 'Inter:style=Light' 2>/dev/null)"; do
            [[ -f "$f" ]] && inst_simple "$f"
        done
        mkdir -p "$initdir/etc/fonts"
        printf '<?xml version="1.0"?>\n<fontconfig><dir>/usr/share/fonts</dir><cachedir>/run/fontconfig</cachedir></fontconfig>\n' \
            > "$initdir/etc/fonts/fonts.conf"
    fi
}
