mkdir -p $T/stato/mochaglass-luce; D=$HOME/.local/share/mochaglass-accent/span/tema/lago/giorno; W=$(ls $D/*-1.jpg)
XDG_STATE_HOME=$T/stato python3 -c "import sys,glob;sys.path.insert(0,'$HOME/.local/share/mochaglass-accent');import luce;p=luce.trova([dict(x=0,y=0,w=1600,h=1000,file=glob.glob('$D/*-1.jpg')[0]),dict(x=1600,y=0,w=1600,h=1000,file=glob.glob('$D/*-0.jpg')[0])]);print('testata luce',p);luce.scrivi(p)"
dolphin_; dolphin_; sleep 2.2
js 'const l=di(/dolphin/); l[0].frameGeometry={x:500,y:200,width:640,height:460}; l[1].frameGeometry={x:2500,y:420,width:560,height:400};' 1; foto luce2
echo '{"schermi":[]}' > $T/stato/mochaglass-luce/n; mv $T/stato/mochaglass-luce/n $T/stato/mochaglass-luce/luce.json; sleep .8; foto luce2-spenta
