MB=$B/pacchetto/mocha-barra; kitty_ prova & sleep 2
v(){ busctl --user call org.kde.KWin /KWin org.kde.KWin supportInformation | sed 's/\\n/\n/g' | grep -m1 '^Plugin: ' ; }
{ echo "avvio: $(v) scelta $(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)"; foto guardia-avvio
bash $MB controlla; sleep 1; echo "dopo controlla: $(v)"; foto guardia-dopo; ls $T/stato; bash $MB; bash $MB mocha; echo "esito $? $(v)"; bash $MB darkly; echo "$(v)"; } > $B/foto/guardia.txt 2>&1
