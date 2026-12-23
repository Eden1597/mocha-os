#!/bin/bash
# Mocha OS — tutto ciò che serve la password, in un solo passaggio:
#     sudo bash ~/.local/share/mochaglass-fixes/mattina.sh
# 1) Sicurezza e rete: gli interruttori della pagina nello Studio diventano attivi
# 2) Schermata di accesso (dopo il riavvio) con lo stile Mocha della lockscreen,
#    che poi si aggiorna da sola quando cambi orologio, colori o sfondo della lockscreen.
# Per tornare alla schermata di accesso standard:
#     sudo bash ~/.local/share/mochaglass-fixes/mattina.sh --ripristina-accesso
set -u
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
U=${SUDO_USER:-cristiano}
UH=$(getent passwd "$U" | cut -d: -f6)
F="$UH/.local/share/mochaglass-fixes"
L="$UH/.local/share/mochaglass-login"
QML=/usr/share/mochaos/greeter-qml
DROP=/etc/systemd/user/plasma-login.service.d/mochaos.conf
SYNC=/usr/local/libexec/mochaos-login-sync

if [ "${1:-}" = "--ripristina-accesso" ]; then
    systemctl disable --now mochaos-login-sync.path 2>/dev/null
    rm -f "$DROP" /etc/systemd/system/mochaos-login-sync.service /etc/systemd/system/mochaos-login-sync.path "$SYNC"
    rm -rf "$QML"
    systemctl daemon-reload
    echo "Schermata di accesso standard ripristinata (si vede al prossimo riavvio)."
    exit 0
fi

echo "== 1/3  Sicurezza e rete"
if bash "$F/sicurezza-setup.sh"; then echo "   ok"; else echo "   (qualcosa non è andato: il resto prosegue)"; fi

echo "== 2/3  Schermata di accesso"
# tema, icone e cursore del greeter (script già esistente), con lo sfondo della lockscreen
IMG=$(grep -A4 '^\[Greeter\]\[Wallpaper\]\[org.kde.image\]\[General\]' "$UH/.config/kscreenlockerrc" 2>/dev/null \
      | sed -n 's|^Image=file://||p' | head -1)
if [ -n "$IMG" ] && [ -f "$IMG" ]; then bash "$L/install.sh" "$IMG"; else bash "$L/install.sh"; fi \
    || echo "   (tema del greeter: qualcosa non è andato, il resto prosegue)"

# componenti grafici Mocha (orologio, campo password, pulsanti)
rm -rf "$QML"
mkdir -p "$(dirname "$QML")"
cp -a "$L/greeter" "$QML"
chown -R root:root "$QML"
chmod -R u+rwX,go+rX,go-w "$QML"

# sincronizzazione automatica con la lockscreen (legge solo dati dalla cartella dell'utente)
install -m 755 -o root -g root "$L/mochaos-login-sync" "$SYNC"
cat > /etc/systemd/system/mochaos-login-sync.service <<EOF
[Unit]
Description=Mocha OS - schermata di accesso allineata alla lockscreen
# molti salvataggi insieme (un cambio di tema): aspetta che finiscano, senza mai smettere di seguirli
StartLimitIntervalSec=0

[Service]
Type=oneshot
ExecStartPre=/usr/bin/sleep 2
ExecStart=$SYNC $U
EOF
cat > /etc/systemd/system/mochaos-login-sync.path <<EOF
[Unit]
Description=Mocha OS - segue i cambi di stile della lockscreen

[Path]
PathChanged=$UH/.local/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/MochaStyleData.js
PathChanged=$UH/.config/kscreenlockerrc
PathChanged=$UH/.config/kdeglobals

[Install]
WantedBy=multi-user.target
EOF

# il greeter carica i componenti Mocha; se non parte, riparte da solo quello standard
mkdir -p "$(dirname "$DROP")"
cat > "$DROP" <<'EOF'
[Service]
ExecStart=
ExecStart=/bin/sh -c 'QML_IMPORT_PATH=/usr/share/mochaos/greeter-qml /usr/libexec/plasma-login-greeter; rc=$$?; if [ $$rc -ne 0 ] && [ $$rc -lt 128 ]; then exec /usr/libexec/plasma-login-greeter; fi; exit $$rc'
EOF

restorecon -RF "$QML" "$SYNC" /etc/systemd/system/mochaos-login-sync.* "$(dirname "$DROP")" 2>/dev/null || true
systemctl daemon-reload
systemctl enable --now mochaos-login-sync.path
"$SYNC" "$U"

echo "== 3/3  App inutili (facoltativo)"
# l'installatore del disco live e strumenti da sviluppatore che Mocha non usa (sono già nascosti dal menu)
VIA="calamares kdebugsettings kjournald kcharselect"
DA_TOGLIERE=""
for p in $VIA; do rpm -q "$p" >/dev/null 2>&1 && DA_TOGLIERE="$DA_TOGLIERE $p"; done
if [ -n "$DA_TOGLIERE" ]; then
    ANTE=$(dnf5 remove --assumeno $DA_TOGLIERE 2>&1 || true)
    # sicurezza: se toglierle si porterebbe via pezzi di Plasma, non si fa nulla
    if echo "$ANTE" | grep -q -E "^ (plasma-|kf6-|kwin|sddm|plasma-login)"; then
        echo "   salto: toglierle porterebbe via parti del desktop"
    else
        echo "   Da togliere:$DA_TOGLIERE"
        read -r -p "   Le tolgo? [s/N] " r
        case "$r" in s|S|si|sì|Sì) dnf5 remove -y $DA_TOGLIERE && echo "   tolte";; *) echo "   lasciate";; esac
    fi
else
    echo "   niente da togliere"
fi

echo
echo "Fatto. La nuova schermata di accesso si vede al prossimo riavvio."
echo "Per tornare a quella standard: sudo bash $F/mattina.sh --ripristina-accesso"
