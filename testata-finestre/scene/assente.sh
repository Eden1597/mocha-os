python3 -c "
import sys,os; sys.path.insert(0,os.path.expanduser('~/.local/share/mochaglass-auto'))
from idle import IdleWatcher; import time
w=IdleWatcher(1500,lambda i:print('ASSENTE',i,flush=True),inibitori=True); w.start(); time.sleep(6); print('ASSENTE fine',w.ok,w.input_only,getattr(w,'error',''))" & P=$!
sleep 3.5; python3 "$Q/mouse.py" sposta:300,300 aspetta:0.2 sposta:340,340; wait $P
