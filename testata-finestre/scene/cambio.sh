kitty_ prova & sleep 1.8; js 'di(/kitty/)[0].frameGeometry={x:300,y:200,width:800,height:500};'
K(){ kwriteconfig6 --file $T/cfg/kwinrc --group org.kde.kdecoration2 --key library "$1"; kwriteconfig6 --file $T/cfg/kwinrc --group org.kde.kdecoration2 --key theme "$2"; busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure; sleep 1; }
K org.kde.darkly Darkly; foto cambio-darkly; K org.mochaos.testata "Mocha OS"; foto cambio-mocha; K org.mochaos.inesistente x; foto cambio-inesistente
M(){ python3 "$Q/mouse.py" "$@"; }; K org.mochaos.testata "Mocha OS"
M doppio:600,227 aspetta:0.8; foto doppio
