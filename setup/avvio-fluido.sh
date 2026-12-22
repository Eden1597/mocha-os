#!/bin/bash
# Mocha OS: avvio senza monitor che si spengono a metà e con l'animazione che arriva in fondo.
# Uso: sudo bash ~/.local/share/mochaglass-fixes/avvio-fluido.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Serve sudo"; exit 1; }

# 1) Driver della scheda video già nella prima fase dell'avvio.
#    Prima arrivava dopo 3-4 secondi: i monitor si spegnevano e riaccendevano
#    e la schermata di avvio ripartiva su un'altra scheda video.
#    Vale per la scheda che c'è davvero: AMD (amdgpu), Intel (i915 o xe), NVIDIA con driver libero (nouveau).
#    Con il driver ufficiale NVIDIA non si aggiunge nulla: lo gestisce già il suo pacchetto.
DRV=""
for d in /sys/class/drm/card[0-9]*/device/driver; do
    [ -e "$d" ] || continue
    n=$(basename "$(readlink -f "$d")")
    case "$n" in amdgpu|i915|xe|nouveau) case " $DRV " in *" $n "*) ;; *) DRV="$DRV $n" ;; esac ;; esac
done
rm -f /etc/dracut.conf.d/mochaos-amdgpu.conf          # versione vecchia, solo AMD
if [ -n "$DRV" ]; then
    printf '# Mocha OS: driver della scheda video subito, così la schermata di avvio non cambia scheda a metà\nadd_drivers+="%s "\n' "$DRV" \
        > /etc/dracut.conf.d/mochaos-grafica.conf
    echo "Scheda video:$DRV"
else
    rm -f /etc/dracut.conf.d/mochaos-grafica.conf
    echo "Driver ufficiale NVIDIA o scheda non riconosciuta: nessun driver da anticipare."
fi

# 2) Se la schermata di avvio resta aperta (difetto di Plymouth 26.134.222, work item 349), non deve bloccare l'accesso.
#    La firma "Mocha OS" e i suoi tempi li installa boot/boot-setup.sh.
mkdir -p /etc/systemd/system/plasmalogin.service.d
cat > /etc/systemd/system/plasmalogin.service.d/mochaglass-plymouth.conf <<'X'
[Service]
# Mocha OS: se plymouthd e' ancora vivo tiene la scheda video e l'accesso non compare: chiudilo
ExecStartPre=-/bin/sh -c 'pgrep -x plymouthd >/dev/null || exit 0; timeout 1 /usr/bin/plymouth quit; pkill -9 -x plymouthd; exit 0'
X
systemctl daemon-reload

echo "Rigenero l'avvio (circa un minuto)…"
dracut -f
for n in $DRV; do
    lsinitrd | grep -q "/$n.ko" && echo "OK: $n ora parte subito." || echo "ATTENZIONE: $n non risulta nell'avvio."
done
echo "Fatto. Al prossimo riavvio i monitor dovrebbero accendersi una volta sola durante la schermata Mocha OS."
