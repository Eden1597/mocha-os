#!/bin/bash
# Mocha OS: costruisce i pacchetti RPM dal repository (non installa e non pubblica nulla).
#
#   bash setup/pacchetto/costruisci-rpm.sh [REPOSITORY] [--container]
#
# Senza --container serve rpmbuild sul sistema:  sudo dnf install rpm-build systemd-rpm-macros
# Con --container costruisce dentro un container Fedora (podman, nessuna password).
# Risultato: REPOSITORY/build/RPMS/noarch/*.rpm e REPOSITORY/build/SRPMS/*.src.rpm
# (l'SRPM è quello da caricare su Copr per avere gli aggiornamenti automatici).
set -euo pipefail

REPO="$HOME/Progetti/mocha-os"; CONTAINER=0
for a in "$@"; do
    case "$a" in
        --container) CONTAINER=1 ;;
        -h|--help) sed -n 2,9p "$0"; exit 0 ;;
        *) REPO="$a" ;;
    esac
done
REPO=$(cd "$REPO" && pwd)
P="$REPO/setup/pacchetto"
[ -f "$P/mappa.json" ] || { echo "Manca $P/mappa.json: rigenera il repository con esporta-repo.py"; exit 1; }

# versione = la più recente di CHANGELOG.it.md («## 0.4 — 17 dicembre 2026»)
VER=$(grep -m1 -oE '^## v?[0-9]+(\.[0-9]+)+' "$REPO/CHANGELOG.it.md" | grep -oE '[0-9]+(\.[0-9]+)+')
[ -n "$VER" ] || { echo "Versione non trovata in CHANGELOG.it.md"; exit 1; }
DATA=$(LC_ALL=C date +"%a %b %d %Y")

B="$REPO/build"
rm -rf "$B"; mkdir -p "$B"/{SOURCES,SPECS,RPMS,SRPMS,BUILD}
sed -e "s/@VERSIONE@/$VER/g" -e "s/@DATA_RPM@/$DATA/" "$P/mocha-os.spec" > "$B/SPECS/mocha-os.spec"
tar --exclude=./build --exclude=./.git --exclude=./PRIVACY-CHECK.md \
    --transform "s,^\.,mocha-os-$VER," -czf "$B/SOURCES/mocha-os-$VER.tar.gz" -C "$REPO" .
echo "Mocha OS $VER: sorgenti pronti ($(du -h "$B/SOURCES/mocha-os-$VER.tar.gz" | cut -f1))"

if [ "$CONTAINER" = 1 ]; then
    REL=$(rpm -E %fedora)
    podman run --rm -v "$B:/build:Z" "registry.fedoraproject.org/fedora:$REL" bash -c \
        "dnf -y -q install rpm-build systemd-rpm-macros python3 >/dev/null && rpmbuild -ba --define '_topdir /build' --define '_buildhost mocha-os' /build/SPECS/mocha-os.spec"
elif command -v rpmbuild >/dev/null; then
    rpmbuild -ba --define "_topdir $B" --define '_buildhost mocha-os' "$B/SPECS/mocha-os.spec"
else
    echo "rpmbuild non c'è. Installa:  sudo dnf install rpm-build systemd-rpm-macros"
    echo "oppure costruisci in un container:  bash $0 $REPO --container"
    exit 2
fi
echo; echo "Pacchetti:"; find "$B/RPMS" "$B/SRPMS" -name '*.rpm' -printf '  %p (%k KB)\n'
