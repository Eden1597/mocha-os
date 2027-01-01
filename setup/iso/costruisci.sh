#!/bin/bash
# Costruisce la ISO di Mocha OS. Da lanciare con:  sudo bash costruisci.sh
# Scarica gli strumenti e i pacchetti di Fedora 45 KDE (~3-4 GB); serve spazio libero per circa 30 GB.
set -euo pipefail
QUI="$(cd "$(dirname "$0")" && pwd)"
UTENTE="${SUDO_USER:?lancia con sudo dal tuo utente}"
CASA="$(getent passwd "$UTENTE" | cut -d: -f6)"
OUT="${MOCHA_OUT:-$CASA/Documenti/Mocha Glass}"
NOME="${MOCHA_NOME:-Mocha-OS-1.4.1}"
REPO="$CASA/Progetti/mocha-os"
WORK=/var/tmp/mocha-iso

# SELinux va in modo permissivo solo durante la costruzione: torna com'era anche se qualcosa va storto
SELINUX="$(getenforce)"
GUARDIA=
stacca() {
    local m
    for m in /mnt/sysroot /mnt/sysimage; do
        while mountpoint -q "$m"; do umount -R "$m" 2>/dev/null || umount -Rl "$m" || break; done
    done
}
# Anaconda ignora Ctrl+C: resterebbe acceso di nascosto e impedirebbe a quello dopo di partire.
# Tiene il segnaposto in /run/user/0, dove lorax non guarda, e lì resta anche se viene chiuso di forza.
# Va chiuso lui e non solo «unshare»: con SELinux cambia dominio e non segue più la fine di chi l'ha avviato.
ANACONDA='(^unshare .*|/)anaconda --kickstart .*mocha-os\.ks'
chiudi_anaconda() {
    local i
    pkill -KILL -f "$ANACONDA" 2>/dev/null || true
    for i in {1..20}; do
        pgrep -f "$ANACONDA" >/dev/null || break
        sleep 0.5
    done
    if pgrep -f '/anaconda --kickstart' >/dev/null; then echo "C'è un Anaconda ancora acceso: riavvia il PC e rilancia."; return 1; fi
    rm -f /run/user/0/anaconda.pid /run/anaconda.pid
    rm -rf /run/anaconda
}
ripristina() {
    [ -z "$GUARDIA" ] || kill "$GUARDIA" 2>/dev/null || true
    chiudi_anaconda || true
    [ "$SELINUX" != Enforcing ] || setenforce 1
    stacca
}
trap ripristina EXIT

echo "== 1/4 Strumenti"
rpm -q lorax lorax-lmc-novirt anaconda-tui pykickstart createrepo_c rpm-build >/dev/null \
    || dnf install -y lorax lorax-lmc-novirt anaconda-tui pykickstart createrepo_c rpm-build
echo "== 2/4 Controlli e pacchetto di Mocha OS"
sudo -u "$UTENTE" python3 "$QUI/controlla-iso.py" --rifai
chiudi_anaconda
stacca      # un tentativo interrotto può aver lasciato montata l'immagine
rm -rf "$WORK" && mkdir -p "$WORK/repo"
# della barra delle finestre solo la versione più nuova
TESTATA="$(ls -v "$CASA"/Progetti/mocha-testata/rpm/mocha-testata-[0-9]*.x86_64.rpm 2>/dev/null | tail -n 1)"
[ -n "$TESTATA" ] || { echo "Manca il pacchetto mocha-testata."; exit 1; }
cp "$TESTATA" "$WORK/repo/"
cp "$REPO"/build/RPMS/noarch/*.rpm "$WORK/repo/" && createrepo_c -q "$WORK/repo"
cp "$QUI/mocha-primo-avvio.sh" "$QUI/mocha-live.sh" "$QUI/mocha-installa.sh" "$QUI/../app-nascoste.sh" "$WORK/" && cp -r "$QUI/calamares" "$QUI/avvio" "$QUI/fonti" "$WORK/"
python3 "$QUI/risolvi.py" "$WORK/repo" || { echo "Anaconda si fermerebbe qui: la ISO non parte."; exit 1; }
# menu di avvio della ISO: i modelli di lorax con i nostri due file al posto dei suoi
cp -r /usr/share/lorax/templates.d/99-generic "$WORK/lorax"
cp "$QUI"/grub/grub2-*.cfg "$WORK/lorax/live/config_files/x86/"
# e l'aspetto Mocha: il tema del menu finisce in /boot/grub2/mocha della ISO
cp -r "$QUI/avvio/grub/mochaglass" "$WORK/lorax/live/config_files/x86/mocha"
python3 "$QUI/grub/genera.py" --temi "$WORK/lorax/live/config_files/x86/mocha"      # un tema per lingua
sed -i '/^install ${configdir}\/grub2-bios.cfg/a mkdir ${GRUB2DIR}/mocha/icons\ninstall ${configdir}/mocha/*.* ${GRUB2DIR}/mocha/\ninstall ${configdir}/mocha/icons/*.png ${GRUB2DIR}/mocha/icons/' "$WORK/lorax/live/x86.tmpl"
grep -q 'mocha/icons/' "$WORK/lorax/live/x86.tmpl" || { echo "Il modello di lorax è cambiato: il menu della chiavetta resterebbe senza aspetto."; exit 1; }
echo "== 3/4 Immagine (20-60 minuti)"
# se Anaconda va in errore resta ad aspettare una risposta: meglio chiudere e dirlo
( while sleep 5; do
    if grep -q "exception report" "$WORK/lmc.log" 2>/dev/null; then
        sleep 3; pkill -KILL -f "$ANACONDA"; break
    fi
done ) &
GUARDIA=$!
[ "$SELINUX" != Enforcing ] || setenforce 0
livemedia-creator --make-iso --no-virt --ks "$QUI/mocha-os.ks" --lorax-templates "$WORK/lorax" --project "Mocha OS" --releasever 1.4.1 \
    --volid "Mocha-OS-1.4.1" --iso-only --iso-name Mocha-OS-1.4.1.iso --resultdir "$WORK/out" --logfile "$WORK/lmc.log"
echo "== 4/4 Consegna"
cp "$WORK/out/Mocha-OS-1.4.1.iso" "$OUT/$NOME.iso" && chown "$UTENTE": "$OUT/$NOME.iso"
( cd "$OUT" && sha256sum "$NOME.iso" > "$NOME.iso.sha256" && chown "$UTENTE": "$NOME.iso.sha256" )
echo "Fatto: $OUT/$NOME.iso"
