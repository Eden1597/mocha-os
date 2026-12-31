#!/bin/bash
# Porta sul PC gli script dell'archivio cambiati su GitHub, poi aggiorna le note delle versioni.
# Uso, dopo «git pull»: bash archivio/allinea-pc.sh
set -euo pipefail
R=$(dirname "$(dirname "$(readlink -f "$0")")")
A="$HOME/Documenti/Mocha Glass/Archivio GitHub"
E="$HOME/.local/share/mochaglass-docs/esporta-repo.py"
[ -f "$A/salva.sh" ] && [ -f "$E" ] || { echo "Non trovo gli script dell'archivio sul PC."; exit 1; }
cp "$R"/archivio/{pubblica-versione.sh,aggiorna-note.sh,note_due_lingue.py,allinea-pc.sh} "$A/"
cp "$R"/archivio/versioni/*.en.md "$A/versioni/"
sed -i --follow-symlinks -E 's/README\.md (README\.(en|it)\.md )?LICENSE/README.md README.it.md LICENSE/' "$A/salva.sh"
sed -i --follow-symlinks -E 's/"README\.md", ("README\.(en|it)\.md", )?"LICENSE"/"README.md", "README.it.md", "LICENSE"/' "$E"
grep -q 'README.it.md' "$A/salva.sh" && grep -q 'README.it.md' "$E" || { echo "Non sono riuscito ad aggiornare salva.sh o esporta-repo.py."; exit 1; }
bash "$A/aggiorna-note.sh"
