mkdir -p $T/stato/mochaglass-luce $T/run; chmod 700 $T/run; W=${SFONDO:-$HOME/.local/share/mochaglass-accent/span/tema/bosco/notte/span-696c26b10ea1-0.jpg}
accendi(){ XDG_STATE_HOME=$T/stato python3 -c "import sys;sys.path.insert(0,'$B');import luce;p=luce.trova([dict(x=0,y=0,w=1600,h=1000,file='$W')]);luce.scrivi(p)"; }; accendi
cat > $T/perche.py <<'P'
import sys; sys.path.insert(0, __import__("os").environ["TOOLS"])
from PySide6.QtCore import QObject, Signal, Slot
import core
class Api(QObject):
    esito = Signal(bool, str)
    @Slot(result="QVariantMap")
    def dati(self): return dict(nome="Fotoritocco", motivo="Manca una libreria", icona="gimp", tecnico="", registro=["prova"], ripara="", quandoTesto="10:00", pulsante="", comando="", cosa="", consiglio="")
core.run("Perche", Api())
P
strum(){ env HOME=$T/casa XDG_DATA_HOME=$T/casa/.local/share XDG_RUNTIME_DIR=$T/run WAYLAND_DISPLAY=/run/user/$UID/$S "$@" & }
if [ -z "$SENZA" ]; then id=$(busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript ss ${SCRIPT:-$HOME/.local/share/kwin/scripts/mochaglass-luce}/contents/code/main.js mochaluce | awk '{print $2}'); busctl --user call org.kde.KWin /Scripting/Script$id org.kde.kwin.Script run; fi
strum python3 $HOME/.local/share/mochaglass-tools/mt.py benessere; strum TOOLS=$HOME/.local/share/mochaglass-tools python3 $T/perche.py $B; sleep 5
foto strumenti-aperti
js 'const s=di(/mochaglass/).sort((a,b)=>b.width-a.width); if(s[0]) s[0].frameGeometry={x:20,y:330,width:s[0].width,height:s[0].height}; if(s[1]) s[1].frameGeometry={x:1080,y:420,width:s[1].width,height:s[1].height};' 1.2; foto strumenti-basso
P=$KW; A=$(busctl --user list | grep -o "Vetri.p[0-9]*" | tr -dc "0-9\n" | while read p; do tr "\0" " " </proc/$p/cmdline | grep -q benessere && echo $p; done); echo "testata pid $A"; c(){ awk '{print $14+$15}' /proc/$1/stat; }
a0=$(c $A); k0=$(c $P); sleep 5; a1=$(c $A); k1=$(c $P)
js 'const d=di(/mochaglass/).sort((a,b)=>b.width-a.width)[0]; const w=d.width,h=d.height; for(let i=0;i<2000;i++) d.frameGeometry={x:(i*7)%900,y:(i*3)%500,width:w,height:h};' 6; a2=$(c $A); k2=$(c $P)
echo "testata strumenti fermi: finestra $((a1-a0)) kwin $((k1-k0)) in 5 s; 2000 spostamenti: finestra $((a2-a1)) kwin $((k2-k1))"
echo '{"schermi":[]}' > $T/stato/mochaglass-luce/n; mv $T/stato/mochaglass-luce/n $T/stato/mochaglass-luce/luce.json; sleep 1; foto strumenti-spenta
