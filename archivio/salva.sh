#!/bin/bash
# Salva Mocha OS nell'archivio su GitHub, che è pubblico.
# Uso: salva.sh ["cosa è cambiato"]
# Con SOLO_PROVA=1 dice soltanto che cosa cambierebbe.
# Esporta solo codice e temi, cerca segreti e dati personali, e carica soltanto se non ne trova.
set -euo pipefail
trap 'echo "Interrotto alla riga $LINENO: non ho caricato niente."' ERR
QUI=$(dirname "$(readlink -f "$0")")
REPO="${MOCHA_REPO:-$HOME/Progetti/mocha-os}"       # un'altra copia dell'archivio, per preparare senza pubblicare
SH="$HOME/.local/share"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
for f in README.md README.it.md LICENSE .gitignore INSTALL.md INSTALL.it.md CREDITS.md CREDITS.it.md CHANGELOG.md installa.sh LICENSES; do [ -e "$REPO/$f" ] || continue; cp -r "$REPO/$f" "$T/"; done
echo "Raccolgo i file…"
python3 "$SH/mochaglass-docs/esporta-repo.py" "$T" >"$T.log" 2>&1 || { tail -5 "$T.log"; exit 1; }
rm -f "$T.log"
# quello che il pacchetto lascia fuori ma l'archivio deve avere
mkdir -p "$T/avvio-sorgenti"
for f in make-boot-theme.py mochaglass.script boot-setup.sh boot-sync.sh menu-avvio.sh menu-mouse.sh refind.conf 99-mochaos.install; do
  cp "$SH/mochaglass-fixes/boot/$f" "$T/avvio-sorgenti/"
done
cp -r "$QUI" "$T/archivio"
mkdir -p "$T/docs"; cp -r "$REPO/docs/immagini" "$T/docs/"      # schermate della pagina iniziale
# la barra delle finestre (componente di KWin): solo i sorgenti, non foto, registri e pacchetti costruiti
rsync -a --exclude=/build --exclude=/foto --exclude=/rpm --exclude=/prova --exclude=/rotto --exclude='*.log' "$HOME/Progetti/mocha-testata/" "$T/testata-finestre/"
# file interni, che restano solo sul PC: controllo privacy e script usati una volta
for f in PRIVACY-CHECK.md setup/{mattina-2212,notte-3012,cleanup-system,cleanup-system-2,giro-prestazioni-utility}.sh; do rm -f "$T/$f"; done
# lavori ancora a metà: LASCIA_FUORI="percorso percorso" (relativi all'archivio)
for f in ${LASCIA_FUORI:-}; do rm -rf "${T:?}/$f"; done
find "$T" -name __pycache__ -type d -prune -exec rm -rf {} +
{ grep -rlIF "$HOME" "$T" || true; } | while IFS= read -r f; do sed -i "s#$HOME#@MOCHAOS_HOME@#g" "$f"; done
echo "Cerco segreti e dati personali…"
if ! python3 "$QUI/cerca_segreti.py" "$T"; then
  echo "Non ho caricato niente: prima vanno tolte le voci qui sopra."; exit 1
fi
python3 "$QUI/archivi_uguali.py" "$T" "$REPO"
if [ -n "${SOLO_PROVA:-}" ]; then diff -rq --exclude=.git --exclude=build "$REPO" "$T" | sed "s#$T#NUOVO#g;s#$REPO#ARCHIVIO#g" || true; exit 0; fi
rsync -a --delete --exclude=/.git --exclude=/build "$T/" "$REPO/"
cd "$REPO"
git add -A
[ -z "${SENZA_PUBBLICARE:-}" ] || { echo "Preparato in $REPO, senza salvare né pubblicare."; exit 0; }
if git diff --cached --quiet; then echo "Niente di nuovo da salvare."; else
  git commit -q -m "${1:-Salvataggio del $(date '+%d/%m/%Y, %H:%M')}"
fi
if git remote get-url origin >/dev/null 2>&1; then
  git push -q -u origin main && echo "Salvato su GitHub: $(git log -1 --format='%h %s')"
else
  echo "Salvato sul PC. Manca ancora l'archivio su GitHub."
fi
