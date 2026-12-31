#!/bin/bash
# «Telefono come webcam»: il driver della fotocamera virtuale e i pezzi per ricevere e sfocare il video.
# Uso:  sudo bash fotocamera.sh            installa (circa 97 MB da scaricare, 420 MB su disco)
#       sudo bash fotocamera.sh --annulla  toglie driver e impostazioni
# Si può rilanciare. Non riavvia niente e non chiude la sessione.
t() { python3 "$(dirname "$(readlink -f "$0")")/../mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }       # il testo nella lingua del PC
{   # bash legge tutto il blocco prima di cominciare: se il file cambia mentre gira, non succede niente
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "$(t "Serve la password: sudo bash {0}" "$0")"; exit 1; }
CHI=${SUDO_USER:-}; [ -z "${PKEXEC_UID:-}" ] || CHI=$(id -nu "$PKEXEC_UID")          # dal terminale o dalla finestra «Telefono»
[ -n "$CHI" ] && [ "$CHI" != root ] || { echo "$(t "Lancialo dal tuo utente, con sudo davanti.")"; exit 1; }
CASA=$(getent passwd "$CHI" | cut -d: -f6)
MODELLO="$CASA/.local/share/mochaglass-fotocamera/persona.onnx"
if [ "${1:-}" = --annulla ]; then
  modprobe -r v4l2loopback 2>/dev/null || echo "$(t "La fotocamera è in uso: sparisce al prossimo riavvio.")"
  rm -f /etc/modprobe.d/mocha-fotocamera.conf /etc/modules-load.d/mocha-fotocamera.conf "$MODELLO"
  dnf remove -y v4l2loopback akmod-v4l2loopback libnice-gstreamer1 python3-onnxruntime
  echo "$(t "Tolto.")"; exit 0
fi

# 1. Pacchetti: driver da RPM Fusion (Terra ne ha una copia: non vanno mescolate), il resto da Fedora.
dnf install -y --from-repo=rpmfusion-free,rpmfusion-free-updates,fedora,updates \
  v4l2loopback akmod-v4l2loopback libnice-gstreamer1 python3-onnxruntime

# 2. Il modello che riconosce la persona (MediaPipe, Apache-2.0, 462 KB): versione fissa, controllata con l'impronta.
SOMMA=7a0adcfdb1715d3b0ff0f61486d8a181c33f4a208343a5abfccbc6540e872d24
if ! echo "$SOMMA  $MODELLO" | sha256sum -c --status 2>/dev/null; then
  T=$(mktemp); trap 'rm -f "$T"' EXIT
  curl -fsSL -o "$T" https://huggingface.co/onnx-community/mediapipe_selfie_segmentation_landscape/resolve/2497d5bec26c626c7b3c4edc6e1fefc21b64f6c3/onnx/model.onnx
  echo "$SOMMA  $T" | sha256sum -c --status || { echo "$(t "Il modello scaricato non è quello atteso: mi fermo.")"; exit 1; }
  install -d -o "$CHI" -g "$(id -gn "$CHI")" "$(dirname "$MODELLO")"
  install -o "$CHI" -g "$(id -gn "$CHI")" -m 644 "$T" "$MODELLO"
fi

# 3. Una sola fotocamera virtuale, con un nome chiaro, pronta a ogni accensione.
echo 'options v4l2loopback devices=1 video_nr=42 card_label="Fotocamera di Mocha" exclusive_caps=1' > /etc/modprobe.d/mocha-fotocamera.conf
echo v4l2loopback > /etc/modules-load.d/mocha-fotocamera.conf

# 4. Il driver va costruito per il kernel in uso; dopo gli aggiornamenti ci pensa akmods da solo.
modinfo v4l2loopback >/dev/null 2>&1 || akmods --force --kernels "$(uname -r)" || true
depmod -a
if ! modinfo v4l2loopback >/dev/null 2>&1; then
  echo "$(t "Il driver non si è costruito. Ecco che cosa è successo:")"; tail -n 20 /var/cache/akmods/v4l2loopback/*.log 2>/dev/null || true; exit 1
fi
if mokutil --sb-state 2>/dev/null | grep -qi enabled && ! mokutil --test-key /etc/pki/akmods/certs/public_key.der 2>/dev/null | grep -qi 'already enrolled'; then
  [ -t 0 ] || { echo "$(t "Il driver c'è, ma con l'avvio protetto va firmato: lancia nel terminale sudo bash {0}" "$0")"; exit 1; }
  echo; echo "$(t "L'avvio protetto è attivo: scegli una password da usare una volta sola.")"
  mokutil --import /etc/pki/akmods/certs/public_key.der
  echo "$(t "Riavvia. Nella schermata blu: Enroll MOK › Continue › Yes, poi quella password.")"; exit 0
fi
for _ in 1 2 3 4 5; do modprobe -r v4l2loopback 2>/dev/null && break; sleep 1; done      # se era già partito senza il nostro nome
modprobe v4l2loopback
udevadm settle || true
[ -e /dev/video42 ] && echo "$(t "Pronto: la fotocamera virtuale c'è. Non serve riavviare.")" || { echo "$(t "Il driver è installato ma la fotocamera non compare ancora: dopo il riavvio ci sarà.")"; exit 1; }
exit 0
}
