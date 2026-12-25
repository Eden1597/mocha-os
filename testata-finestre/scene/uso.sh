dolphin_; HOME=$T/casa kdialog --title "Elimina i file scelti" --yesno "Vuoi spostare 3 file nel Cestino?" & sleep 1.8
js 'for(const w of di(/dolphin/)) w.frameGeometry={x:690,y:300,width:880,height:640}; for(const w of di(/kdialog/)) w.frameGeometry={x:100,y:100,width:w.frameGeometry.width,height:w.frameGeometry.height}; workspace.activeWindow=di(/kdialog/)[0];'; foto dialogo
js 'workspace.activeWindow=di(/dolphin/)[0];' .4
M(){ python3 "$Q/mouse.py" "$@"; }; M sposta:1540,327 aspetta:0.4; foto sopra-chiudi
M clic:721,327 aspetta:0.6; foto menu; M tasto:1 aspetta:0.3
M clic:1500,327 aspetta:0.8; foto clic-massima
M clic:1530,27 aspetta:0.8; foto clic-ripristina
M clic:1540,327 aspetta:0.8; foto clic-chiudi
