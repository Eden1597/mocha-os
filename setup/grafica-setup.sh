#!/bin/bash
# Mocha OS: attiva la regolazione della memoria grafica nelle Impostazioni (una volta sola).
#   sudo bash ~/.local/share/mochaglass-fixes/grafica-setup.sh
# Installa /usr/local/sbin/mochaos-grafica (accetta solo «limite <GB>» e «predefinito») e una regola polkit:
# quando cambi il valore dalle Impostazioni compare la finestra della password di Mocha.
t() { python3 "$(dirname "$(readlink -f "$0")")/../mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }       # il testo nella lingua del PC
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "$(t "Lancialo con sudo.")"; exit 1; }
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
    <description xml:lang="es">Cambiar cuánta memoria puede usar la gráfica integrada</description>
    <description xml:lang="de">Ändern, wie viel Speicher die integrierte Grafik nutzen darf</description>
    <description xml:lang="fr">Modifier la mémoire que la carte graphique intégrée peut utiliser</description>
    <description xml:lang="pt_BR">Mudar quanta memória a placa de vídeo integrada pode usar</description>
    <message>Authentication is required to change the graphics memory</message>
    <message xml:lang="it">Le Impostazioni vogliono cambiare la memoria della grafica: serve la password</message>
    <message xml:lang="es">Ajustes quiere cambiar la memoria de la gráfica: hace falta la contraseña</message>
    <message xml:lang="de">Die Einstellungen möchten den Grafikspeicher ändern: Dafür ist das Passwort nötig</message>
    <message xml:lang="fr">Les Réglages veulent modifier la mémoire graphique : il faut le mot de passe</message>
    <message xml:lang="pt_BR">As Configurações querem mudar a memória da placa de vídeo: é preciso a senha</message>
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
echo "$(t "Fatto: la memoria grafica si regola da Impostazioni › Sistema.")"
