#!/bin/bash
# Riprende una versione passata di Mocha OS, accanto a quella di oggi: non sovrascrive niente.
# Uso: riprendi.sh                      elenca le versioni salvate
#      riprendi.sh VERSIONE [PERCORSO]  la copia in Scaricati (tutta, o solo un percorso come tools/qml/Ponte.qml)
set -euo pipefail
cd "$HOME/Progetti/mocha-os"
if [ $# = 0 ]; then git log --format='%h  %ad  %s' --date=format:'%d/%m/%Y %H:%M'; exit; fi
git rev-parse --verify -q "$1^{commit}" >/dev/null || { echo "Non trovo la versione «$1»."; exit 1; }
O="${USCITA:-$HOME/Scaricati}/Mocha OS $(git rev-parse --short "$1")"
[ -e "$O" ] && { echo "C'è già: $O"; exit 1; }
mkdir -p "$O"
git archive "$1" ${2:+"$2"} | tar -x -C "$O"
# i file esclusi usano il segnaposto nel loro codice
{ grep -rlIF --exclude={controlla-iso.py,mochaos-aggiorna,esporta-repo.py,salva.sh,riprendi.sh} '@MOCHAOS_HOME@' "$O" || true; } | while IFS= read -r f; do sed -i "s#@MOCHAOS_HOME@#$HOME#g" "$f"; done
echo "Ripresa in: $O"
