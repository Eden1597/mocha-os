#!/bin/bash
# Riscrive le novità delle versioni già pubblicate, in italiano e in inglese.
# Uso: aggiorna-note.sh [VERSIONE...]   (senza versioni: tutte quelle con le due lingue)
# Cambia solo il testo: titolo, file e versione più recente restano quelli.
set -euo pipefail
QUI=$(dirname "$(readlink -f "$0")"); REPO=Eden1597/mocha-os
if [ $# -eq 0 ]; then
  for f in "$QUI"/versioni/*.en.md; do set -- "$@" "$(basename "$f" .en.md)"; done
fi
ULTIMA=$(gh api "repos/$REPO/releases/latest" --jq .tag_name 2>/dev/null) || ULTIMA="nessuna"      # solo versioni di prova
NOTE=$(mktemp); trap 'rm -f "$NOTE"' EXIT
for V in "$@"; do
  python3 "$QUI/note_due_lingue.py" "$QUI/versioni/$V.md" "$QUI/versioni/$V.en.md" >"$NOTE"
  ID=$(gh api "repos/$REPO/releases/tags/v$V" --jq .id 2>/dev/null) || { echo "Nascosta o non pubblicata: $V"; continue; }
  M=false; [ "v$V" != "$ULTIMA" ] || M=true
  gh api -X PATCH "repos/$REPO/releases/$ID" -F body=@"$NOTE" -f make_latest="$M" --jq '"Aggiornata: " + .name'
done
