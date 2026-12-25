#!/bin/bash
# Fa il pacchetto RPM nel contenitore Fedora (Containerfile): niente compilatori e niente password sul PC.
set -e; cd "$(dirname "$(readlink -f "$0")")/.."; V=$(sed -n 's/^Version: *//p' pacchetto/mocha-testata.spec); mkdir -p rpm
tar czf rpm/mocha-testata-$V.tar.gz --transform "s,^,mocha-testata-$V/," src pacchetto
podman run --rm --security-opt label=disable -v "$PWD:/p" localhost/mocha-costruisci sh -c "rpmbuild -bb --define '_sourcedir /p/rpm' --define '_rpmdir /tmp/r' /p/pacchetto/mocha-testata.spec >/p/rpm/costruzione.log 2>&1 && cp /tmp/r/*/*.rpm /p/rpm/" || { tail -30 rpm/costruzione.log; exit 1; }
ls rpm/*.rpm
