kitty_ "Una finestra con un titolo lunghissimo che non può starci per intero nella barra di questa app" & dolphin_; sleep 2.4
js 'for(const w of di(/dolphin/)) w.frameGeometry={x:1300,y:120,width:900,height:600}; for(const w of di(/kitty/)) w.frameGeometry={x:1700,y:500,width:420,height:380}; workspace.activeWindow=di(/kitty/)[0];'; foto due-cavallo
js 'for(const w of di(/dolphin/)) w.frameGeometry={x:1600,y:0,width:800,height:1000}; for(const w of di(/kitty/)) w.frameGeometry={x:2500,y:300,width:240,height:300};'; foto due-affiancata
js 'di(/dolphin/)[0].setMaximize(true,true);'; foto due-piena
