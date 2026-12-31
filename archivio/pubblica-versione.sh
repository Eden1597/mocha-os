#!/bin/bash
# Mette una versione, con le sue novità, tra le Release dell'archivio PRIVATO.
# Uso: pubblica-versione.sh VERSIONE COMMIT "Titolo" [--prova] FILE...
# Prima scrivi le novità nelle due lingue:
#   versioni/VERSIONE.md     con le sezioni Aggiunte, Rimozioni e Correzioni
#   versioni/VERSIONE.en.md  con le sezioni Added, Removed e Fixed
# Nella pagina della versione l'inglese è il testo principale e l'italiano sta in alto, in un riquadro da aprire.
# --prova: segna la versione come non definitiva (superata o da non distribuire).
set -euo pipefail
QUI=$(dirname "$(readlink -f "$0")"); REPO=Eden1597/mocha-os
V=${1:?versione}; C=${2:?commit}; T=${3:?titolo}; shift 3
ALTRO=(); [ "${1:-}" != --prova ] || { ALTRO=(--prerelease); shift; }
N="$QUI/versioni/$V.md"; E="$QUI/versioni/$V.en.md"
for f in "$N" "$E"; do [ -f "$f" ] || { echo "Manca $f."; exit 1; }; done
for s in Aggiunte Rimozioni Correzioni; do grep -q "^## $s$" "$N" || { echo "In $N manca la sezione «$s»."; exit 1; }; done
for s in Added Removed Fixed; do grep -q "^## $s$" "$E" || { echo "In $E manca la sezione «$s»."; exit 1; }; done
[ $# -gt 0 ] || { echo "Manca il file da caricare."; exit 1; }
for f in "$@"; do [ "$(stat -c %s "$f")" -lt 2147483648 ] || { echo "$f supera i 2 GB di GitHub."; exit 1; }; done
[ "$(gh repo view "$REPO" --json visibility --jq .visibility)" = PRIVATE ] || { echo "L'archivio non è privato: non carico."; exit 1; }
C=$(gh api "repos/$REPO/commits/$C" --jq .sha)
NOTE=$(mktemp); trap 'rm -f "$NOTE"' EXIT
python3 "$QUI/note_due_lingue.py" "$N" "$E" >"$NOTE"
gh release create "v$V" "$@" -R "$REPO" --target "$C" --title "$T" --notes-file "$NOTE" ${ALTRO[@]+"${ALTRO[@]}"}
