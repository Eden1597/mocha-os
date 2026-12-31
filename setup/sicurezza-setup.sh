#!/bin/bash
# Mocha OS: attiva i comandi della sezione «Sicurezza e rete» di Mocha Studio (una volta sola).
#   sudo bash ~/.local/share/mochaglass-fixes/sicurezza-setup.sh
#
# Cosa fa:
#   1. installa /usr/local/sbin/mochaos-sicurezza: accetta solo poche operazioni precise
#      (blocco pubblicità, siti consentiti, firewall, telefono, AirPlay, SSH, aggiornamenti automatici);
#   2. una regola polkit: quando cambi qualcosa dallo Studio compare la finestra della password di sistema,
#      e per 5 minuti non la richiede di nuovo;
#   3. installa Déjà Dup (backup dei tuoi file, dall'archivio ufficiale di Fedora) e il modulo degli
#      aggiornamenti automatici di dnf5 (resta spento finché non lo accendi dallo Studio).
t() { python3 "$(dirname "$(readlink -f "$0")")/../mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }       # il testo nella lingua del PC
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "$(t "Lancialo con sudo.")"; exit 1; }
U=${SUDO_USER:-$(logname)}
SRC="$(getent passwd "$U" | cut -d: -f6)/.local/share/mochaglass-fixes/sicurezza"

install -m 755 -o root -g root "$SRC/mochaos-sicurezza" /usr/local/sbin/mochaos-sicurezza
restorecon /usr/local/sbin/mochaos-sicurezza 2>/dev/null || true

cat > /usr/share/polkit-1/actions/org.mochaos.sicurezza.policy <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <vendor>Mocha OS</vendor>
  <action id="org.mochaos.sicurezza">
    <description>Change the security and network settings of Mocha OS</description>
    <description xml:lang="it">Cambiare le impostazioni di sicurezza e rete di Mocha OS</description>
    <description xml:lang="es">Cambiar los ajustes de seguridad y red de Mocha OS</description>
    <description xml:lang="de">Sicherheits- und Netzwerkeinstellungen von Mocha OS ändern</description>
    <description xml:lang="fr">Modifier les réglages de sécurité et de réseau de Mocha OS</description>
    <description xml:lang="pt_BR">Mudar as configurações de segurança e rede do Mocha OS</description>
    <message>Authentication is required to change security and network settings</message>
    <message xml:lang="it">Mocha Studio vuole cambiare un'impostazione di sicurezza: serve la password</message>
    <message xml:lang="es">Mocha Studio quiere cambiar un ajuste de seguridad: hace falta la contraseña</message>
    <message xml:lang="de">Mocha Studio möchte eine Sicherheitseinstellung ändern: Dafür ist das Passwort nötig</message>
    <message xml:lang="fr">Mocha Studio veut modifier un réglage de sécurité : il faut le mot de passe</message>
    <message xml:lang="pt_BR">O Mocha Studio quer mudar uma configuração de segurança: é preciso a senha</message>
    <icon_name>security-high</icon_name>
    <defaults>
      <allow_any>no</allow_any>
      <allow_inactive>no</allow_inactive>
      <allow_active>auth_admin_keep</allow_active>
    </defaults>
    <annotate key="org.freedesktop.policykit.exec.path">/usr/local/sbin/mochaos-sicurezza</annotate>
  </action>
</policyconfig>
X

dnf5 install -y deja-dup dnf5-plugin-automatic

echo
echo "$(t "Fatto: ora la sezione «Sicurezza e rete» di Mocha Studio può cambiare le impostazioni.")"
