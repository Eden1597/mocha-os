#!/bin/bash
# Mocha OS: attiva la regolazione della memoria grafica nelle Impostazioni (una volta sola).
#   sudo bash ~/.local/share/mochaglass-fixes/grafica-setup.sh
# Installa /usr/local/sbin/mochaos-grafica (accetta solo «limite <GB>» e «predefinito») e una regola polkit:
# quando cambi il valore dalle Impostazioni compare la finestra della password di Mocha.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo."; exit 1; }
U=${SUDO_USER:-$(logname)}
SRC="$(getent passwd "$U" | cut -d: -f6)/.local/share/mochaglass-fixes/grafica"
install -m 755 -o root -g root "$SRC/mochaos-grafica" /usr/local/sbin/mochaos-grafica
restorecon /usr/local/sbin/mochaos-grafica 2>/dev/null || true
cat > /usr/share/polkit-1/actions/org.mochaos.grafica.policy <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <vendor>Mocha OS</vendor>
  <action id="org.mochaos.grafica">
    <description>Change how much memory the integrated graphics can use</description>
    <description xml:lang="it">Cambiare quanta memoria può usare la grafica integrata</description>
    <message>Authentication is required to change the graphics memory</message>
    <message xml:lang="it">Le Impostazioni vogliono cambiare la memoria della grafica: serve la password</message>
    <icon_name>video-display</icon_name>
    <defaults>
      <allow_any>no</allow_any>
      <allow_inactive>no</allow_inactive>
      <allow_active>auth_admin_keep</allow_active>
    </defaults>
    <annotate key="org.freedesktop.policykit.exec.path">/usr/local/sbin/mochaos-grafica</annotate>
  </action>
</policyconfig>
X
echo "Fatto: la memoria grafica si regola da Impostazioni › Sistema."
