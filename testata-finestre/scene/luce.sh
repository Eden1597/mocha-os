mkdir -p $T/stato/mochaglass-luce; W=${SFONDO:-$HOME/.local/share/mochaglass-accent/span/tema/bosco/notte/span-696c26b10ea1-0.jpg}
XDG_STATE_HOME=$T/stato python3 -c "import sys;sys.path.insert(0,'$HOME/.local/share/mochaglass-accent');import luce;p=luce.trova([dict(x=0,y=0,w=1600,h=1000,file='$W')]);print('testata luce',p);luce.scrivi(p)"
kitty_; dolphin_; sleep 1.8
js 'di(/kitty/)[0].frameGeometry={x:60,y:560,width:560,height:380}; di(/dolphin/)[0].frameGeometry={x:960,y:520,width:580,height:400}; workspace.activeWindow=di(/dolphin/)[0];'; foto luce-basso
js 'di(/kitty/)[0].frameGeometry={x:40,y:60,width:420,height:380}; di(/dolphin/)[0].frameGeometry={x:560,y:110,width:640,height:460};'; foto luce-sopra
P=$KW; t0=$(awk '{print $14+$15}' /proc/$P/stat); sleep 5; t1=$(awk '{print $14+$15}' /proc/$P/stat)
js 'let i=0; const d=di(/dolphin/)[0]; for(i=0;i<2000;i++) d.frameGeometry={x:(i*7)%900,y:(i*3)%500,width:640,height:460};' 6; t2=$(awk '{print $14+$15}' /proc/$P/stat)
echo "testata consumo fermo $((t1-t0)) centesimi in 5 s; 2000 spostamenti $((t2-t1)) centesimi"
