#!/bin/bash
# Mocha OS: blocco pubblicità e siti dannosi per tutto il sistema + firewall più chiuso.
# Uso: sudo bash ~/.local/share/mochaglass-fixes/protezione-rete.sh
# Per togliere il blocco: sudo mochaos-adblock spegni
set -e
[ "$(id -u)" = 0 ] || { echo "Serve sudo"; exit 1; }

########## 1) Adblock per tutto il sistema (vale per ogni browser e ogni app)
mkdir -p /etc/mochaos-adblock
[ -f /etc/mochaos-adblock/hosts-base ] || cp /etc/hosts /etc/mochaos-adblock/hosts-base
[ -f /etc/mochaos-adblock/consentiti.txt ] || cat > /etc/mochaos-adblock/consentiti.txt <<'X'
# Mocha OS: un dominio per riga da NON bloccare (poi: sudo mochaos-adblock aggiorna)
X

cat > /usr/local/sbin/mochaos-adblock <<'X'
#!/bin/bash
# Mocha OS: elenchi StevenBlack (pubblicità + malware) e HaGeZi «popup ads» (pagine pubblicitarie che si
# aprono da sole), aggiornati ogni settimana.
set -e
D=/etc/mochaos-adblock
URL="https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts"
POPUP="https://raw.githubusercontent.com/hagezi/dns-blocklists/main/wildcard/popupads-onlydomains.txt"
case "${1:-aggiorna}" in
  spegni) cp $D/hosts-base /etc/hosts; touch $D/spento; echo "Blocco spento."; exit 0;;
  accendi) rm -f $D/spento;;
esac
[ -f $D/spento ] && { echo "Il blocco è spento (accendi con: sudo mochaos-adblock accendi)"; exit 0; }
tmp=$(mktemp)
if curl -fsSL --max-time 60 "$URL" -o "$tmp"; then
  # solo righe "0.0.0.0 dominio": niente altro dal file scaricato finisce in /etc/hosts
  grep -E '^0\.0\.0\.0 [A-Za-z0-9._-]+$' "$tmp" | grep -v -E ' (0\.0\.0\.0|localhost)$' > $D/lista.base
fi
if curl -fsSL --max-time 60 "$POPUP" -o "$tmp"; then
  # un dominio per riga -> "0.0.0.0 dominio"
  grep -E '^[A-Za-z0-9][A-Za-z0-9._-]*\.[A-Za-z]{2,}$' "$tmp" | grep -v -x localhost | sed 's/^/0.0.0.0 /' > $D/lista.popup
fi
rm -f "$tmp"
[ -s $D/lista.base ] && cat $D/lista.base $D/lista.popup 2>/dev/null | sort -u > $D/lista
n=$(wc -l < $D/lista 2>/dev/null || echo 0)
[ "$n" -gt 10000 ] || { echo "Elenco non valido o non scaricato: lascio tutto com'era."; exit 1; }
allow=$(grep -v -E '^\s*(#|$)' $D/consentiti.txt | sed 's/[.]/\\./g' | sed 's/.*/ &$/' | paste -sd'|' -)
{ cat $D/hosts-base; echo; echo "# --- Mocha OS adblock ($n domini, $(date +%F)) ---";
  if [ -n "$allow" ]; then grep -v -E "$allow" $D/lista; else cat $D/lista; fi; } > /etc/hosts.nuovo
mv /etc/hosts.nuovo /etc/hosts; chmod 644 /etc/hosts; restorecon /etc/hosts 2>/dev/null || true
resolvectl flush-caches 2>/dev/null || true
echo "Adblock attivo: $n domini bloccati."
X
chmod 755 /usr/local/sbin/mochaos-adblock

cat > /etc/systemd/system/mochaos-adblock.service <<'X'
[Unit]
Description=Mocha OS: aggiorna l'elenco del blocco pubblicità
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/mochaos-adblock aggiorna
X
cat > /etc/systemd/system/mochaos-adblock.timer <<'X'
[Unit]
Description=Mocha OS: blocco pubblicità aggiornato ogni settimana
[Timer]
OnBootSec=5min
OnUnitActiveSec=7d
Persistent=true
[Install]
WantedBy=timers.target
X
systemctl daemon-reload
/usr/local/sbin/mochaos-adblock accendi
systemctl enable --now mochaos-adblock.timer

# Firefox: niente "DNS sicuro" di Mozilla, che scavalcherebbe il blocco (si può riattivare dalle impostazioni)
mkdir -p /etc/firefox/policies
[ -f /etc/firefox/policies/policies.json ] || echo '{"policies":{"DNSOverHTTPS":{"Enabled":false,"Locked":false}}}' > /etc/firefox/policies/policies.json
# Firefox: uBlock Origin (blocca anche le finestre pubblicitarie aperte dagli script, che il blocco DNS non vede)
python3 - <<'PY'
import json
f = "/etc/firefox/policies/policies.json"
d = json.load(open(f))
ext = d.setdefault("policies", {}).setdefault("ExtensionSettings", {})
ext.setdefault("uBlock0@raymondhill.net", {"installation_mode": "normal_installed",
    "install_url": "https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi"})
d["policies"].setdefault("PopupBlocking", {"Default": True, "Locked": False})
json.dump(d, open(f, "w"), indent=1)
PY

########## 2) Firewall: chiudo le porte aperte "a tappeto"
Z=$(firewall-cmd --get-default-zone)
firewall-cmd --permanent --zone=$Z --remove-port=1025-65535/tcp || true
firewall-cmd --permanent --zone=$Z --remove-port=1025-65535/udp || true
firewall-cmd --permanent --zone=$Z --remove-service=ssh || true        # ssh non è nemmeno acceso
firewall-cmd --permanent --zone=$Z --add-service=kdeconnect || true    # telefono collegato
firewall-cmd --permanent --zone=$Z --add-service=mdns || true          # trovare TV/AirPlay in casa
firewall-cmd --permanent --zone=$Z --add-port=7000-7001/tcp --add-port=7100/tcp --add-port=6000-6001/udp --add-port=7011/udp || true  # AirPlay verso il PC
firewall-cmd --reload

########## 3) Il PC non risponde più ai nomi chiesti da altri sulla rete (LLMNR)
mkdir -p /etc/systemd/resolved.conf.d
printf '[Resolve]\nLLMNR=no\n' > /etc/systemd/resolved.conf.d/mochaos.conf
systemctl restart systemd-resolved

echo
echo "Fatto: pubblicità bloccate in tutto il sistema, firewall chiuso tranne telefono e AirPlay."
echo "Un sito non funziona? Aggiungilo in /etc/mochaos-adblock/consentiti.txt e lancia: sudo mochaos-adblock aggiorna"
