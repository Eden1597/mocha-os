# menu del tasto destro su un'immagine, con e senza voci nascoste (kservicemenurc)
mkdir -p $T/casa/Immagini $T/casa/.local/share/kio; cp -r ~/.local/share/kio/servicemenus $T/casa/.local/share/kio/; magick -size 640x400 gradient:'#f2b48c'-'#181825' $T/casa/Immagini/Colline.jpg
M(){ python3 "$Q/mouse.py" "$@"; }
for giro in prima dopo; do
  [ $giro = dopo ] && for v in wallpaperfileitemaction kdeconnectfileitemaction; do kwriteconfig6 --file "$T/cfg/kservicemenurc" --group Show --key $v --type bool false; done
  HOME=$T/casa dolphin --new-window --select $T/casa/Immagini/Colline.jpg & sleep 2.6
  js 'for(const w of di(/dolphin/)) w.frameGeometry={x:100,y:40,width:900,height:600}; workspace.activeWindow=di(/dolphin/)[0];' .6
  foto destro-f-$giro; M sposta:${PX:-400},${PY:-190} aspetta:0.3 destro:${PX:-400},${PY:-190} aspetta:1.2; foto destro-$giro; M tasto:1 aspetta:0.2 tasto:1; js 'for(const w of di(/dolphin/)) w.closeWindow();' 1
done
