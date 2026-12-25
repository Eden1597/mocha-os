kitty_; dolphin_; sleep 1.8
js 'for(const w of di(/kitty/)) w.frameGeometry={x:30,y:60,width:800,height:520}; for(const w of di(/dolphin/)) w.frameGeometry={x:690,y:300,width:880,height:640}; workspace.activeWindow=di(/kitty/)[0];'; foto base-kitty
js 'workspace.activeWindow=di(/dolphin/)[0];'; foto base-dolphin
js 'di(/kitty/)[0].frameGeometry={x:30,y:60,width:230,height:300}; di(/dolphin/)[0].frameGeometry={x:300,y:60,width:420,height:400};'; foto stretta
js 'workspace.slotWindowQuickTileLeft && (workspace.activeWindow=di(/kitty/)[0], workspace.slotWindowQuickTileLeft());' 1; foto affiancata
js 'di(/kitty/)[0].setMaximize(true,true);' 1; foto massima
