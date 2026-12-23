#!/bin/bash
# Mocha OS: fonte pubblica degli aggiornamenti (Copr).
#
#   pubblica-copr.sh              controlla e dice cosa farebbe. Non pubblica niente
#   pubblica-copr.sh --pubblica   pubblica davvero: TUTTI potranno scaricare il pacchetto e il codice che contiene
#
# Prima serve, una volta sola: un account su https://accounts.fedoraproject.org, «sudo dnf install copr-cli»
# e il codice di https://copr.fedorainfracloud.org/api/ salvato in ~/.config/copr.
# Dopo la pubblicazione scrive la fonte in iso/fonti: la ISO successiva la contiene e riceve gli aggiornamenti.
set -euo pipefail
QUI=$(dirname "$(readlink -f "$0")")
REPO="${MOCHA_REPO:-$HOME/Progetti/mocha-os}"
CERCA="$HOME/Documenti/Mocha Glass/Archivio GitHub/cerca_segreti.py"
FED="${MOCHA_FEDORA:-$(rpm -E %fedora)}"
DAVVERO=0; [ "${1:-}" != --pubblica ] || DAVVERO=1

mapfile -t S < <(ls "$REPO"/build/SRPMS/mocha-os-*.src.rpm 2>/dev/null)
[ "${#S[@]}" = 1 ] || { echo "Serve un solo pacchetto sorgente in $REPO/build/SRPMS: rifallo con controlla-iso.py --rifai"; exit 1; }
echo "Pacchetto: $(basename "${S[0]}") ($(du -h "${S[0]}" | cut -f1))"

# quello che si pubblica è il pacchetto sorgente: si controlla lui, non la cartella da cui nasce
T=$(mktemp -d /var/tmp/mocha-copr-XXXXXX); trap 'rm -rf "$T"' EXIT
( cd "$T" && rpm2cpio "${S[0]}" | cpio -idm --quiet && mkdir dentro && tar -xzf mocha-os-*.tar.gz -C dentro )
echo "Cerco segreti e dati personali in quello che diventerebbe pubblico…"
python3 "$CERCA" "$T"/dentro/mocha-os-* >"$T.esito" 2>&1 || { cat "$T.esito"; rm -f "$T.esito"; echo "Non pubblico: prima vanno tolte le voci qui sopra."; exit 1; }
rm -f "$T.esito"; echo "Niente segreti."

if [ "$DAVVERO" = 0 ]; then
    echo "Prova finita: non ho pubblicato niente."
    echo "Con --pubblica creerei il progetto Copr «mocha-os» per Fedora $FED e caricherei il pacchetto, visibile a tutti."
    exit 0
fi
command -v copr-cli >/dev/null || { echo "Manca copr-cli:  sudo dnf install copr-cli"; exit 1; }
CHI=$(copr-cli whoami)
if ! copr-cli list "$CHI" | grep -q '^Name: mocha-os$'; then
    copr-cli create mocha-os --chroot "fedora-$FED-x86_64" --description "Mocha OS: desktop di vetro per Fedora KDE Plasma"
fi
copr-cli build mocha-os "${S[0]}"
sed "s/@UTENTE_COPR@/$CHI/g" "$QUI/mocha-os.repo.modello" > "$QUI/../iso/fonti/_copr:copr.fedorainfracloud.org:$CHI:mocha-os.repo"
echo "Pubblicato: https://copr.fedorainfracloud.org/coprs/$CHI/mocha-os/"
echo "La prossima ISO avrà questa fonte. Sui PC già installati:  sudo dnf copr enable $CHI/mocha-os"
