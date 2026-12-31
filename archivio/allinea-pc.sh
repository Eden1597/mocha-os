#!/bin/bash
# Porta sul PC i file dell'archivio cambiati su GitHub.
# Uso, dopo «git pull»: bash archivio/allinea-pc.sh
# Prima di sostituire un file ne tiene una copia. Se sul PC era stato cambiato a mano si ferma senza toccare niente.
set -euo pipefail
R=$(dirname "$(dirname "$(readlink -f "$0")")"); cd "$R"
A="$HOME/Documenti/Mocha Glass/Archivio GitHub"
S="$HOME/.local/share"
COPIE="$HOME/.local/state/mochaos/allinea-$(date +%Y%m%d-%H%M%S)"
DA=(archivio/salva.sh archivio/pubblica-versione.sh docs/sorgente/esporta-repo.py setup/pacchetto/mocha-os.spec)
VERSO=("$A/salva.sh" "$A/pubblica-versione.sh" "$S/mochaglass-docs/esporta-repo.py" "$S/mochaglass-fixes/pacchetto/mocha-os.spec")
# un file del PC si può sostituire solo se è uguale a una versione già salvata (a parte il segnaposto della home)
conosciuto() {
  local h v; h=$(sed "s#$HOME#@MOCHAOS_HOME@#g" "$1" | git hash-object --stdin)
  for v in $(git log --format=%H -- "$2"); do [ "$(git rev-parse -q --verify "$v:$2" || true)" != "$h" ] || return 0; done
  return 1
}
for i in "${!DA[@]}"; do
  [ -f "${VERSO[i]}" ] || { echo "Non trovo ${VERSO[i]}: non ho cambiato niente."; exit 1; }
  conosciuto "${VERSO[i]}" "${DA[i]}" || { echo "${VERSO[i]} ha modifiche non salvate: non ho cambiato niente."; exit 1; }
done
mkdir -p "$COPIE"
for i in "${!DA[@]}"; do
  cp "${VERSO[i]}" "$COPIE/"
  cat "${DA[i]}" >"${VERSO[i]}"
done
cp archivio/{aggiorna-note.sh,note_due_lingue.py,allinea-pc.sh} "$A/"
cp archivio/versioni/*.md "$A/versioni/"
echo "Script allineati. Copie di prima in $COPIE"
bash "$A/aggiorna-note.sh"
