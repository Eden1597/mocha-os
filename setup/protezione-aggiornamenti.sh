#!/bin/bash
# Mocha OS — da lanciare una volta con:  sudo bash ~/.local/share/mochaglass-fixes/protezione-aggiornamenti.sh
#  1. installa MangoHud (indicatore prestazioni nei giochi, colori Mocha gia' pronti)
#  2. aggancia a dnf5 un segnale "aggiornamento finito": il guardiano di Mocha OS (servizio utente)
#     controlla e rimette a posto le personalizzazioni subito dopo ogni aggiornamento di Fedora.
set -e
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }

echo "== MangoHud"
dnf5 -y install mangohud

echo "== Segnale dopo ogni aggiornamento (dnf5 actions)"
install -d -m 755 /var/lib/mochaglass /usr/local/libexec
cat > /usr/local/libexec/mochaglass-dnf-hook <<'HOOK'
#!/bin/sh
# Mocha OS: segna la fine di una transazione dnf (lo legge il guardiano nella sessione dell'utente)
date +%s > /var/lib/mochaglass/aggiornato
chmod 644 /var/lib/mochaglass/aggiornato
HOOK
chmod 755 /usr/local/libexec/mochaglass-dnf-hook
restorecon -R /usr/local/libexec/mochaglass-dnf-hook /var/lib/mochaglass 2>/dev/null || true
cat > /etc/dnf/libdnf5-plugins/actions.d/mochaglass.actions <<'ACT'
# Mocha OS: dopo ogni transazione (aggiornamenti, installazioni, system-upgrade) avvisa il guardiano.
post_transaction::::/usr/local/libexec/mochaglass-dnf-hook
ACT
/usr/local/libexec/mochaglass-dnf-hook
echo
echo "Fatto. MangoHud: $(rpm -q mangohud)"
echo "Da ora, dopo ogni aggiornamento di Fedora, Mocha OS si controlla e si ripara da solo."
