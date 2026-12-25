#!/bin/bash
# Costruisce il componente in un contenitore Fedora 45: niente compilatori sul PC, niente password.
cd "$(dirname "$(readlink -f "$0")")"
podman run --rm --security-opt label=disable -v "$PWD:/p" localhost/mocha-costruisci sh -c 'cmake -S /p/src -B /p/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF >/p/cmake.log 2>&1 || { tail -30 /p/cmake.log; exit 1; }; cmake --build /p/build 2>&1 | grep -E "error|warning|Linking|FAILED|note:" | head -60'
mkdir -p prova/org.kde.kdecoration3 && find build -name "org.mochaos.testata.so" -exec cp {} prova/org.kde.kdecoration3/ \; && ls -la prova/org.kde.kdecoration3
