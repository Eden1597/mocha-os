"""Giro completo senza iPhone: filmato finto sulla porta del ricevitore, finestra fuori schermo. Misura arrivo->disegno e la sveglia verso 127.0.0.1."""
import os,sys,tempfile,time,threading,importlib.util,socket,struct
os.environ["SDL_VIDEODRIVER"]="offscreen"; os.environ["XDG_RUNTIME_DIR"]=tempfile.mkdtemp()
sp=importlib.util.spec_from_file_location("iphone",sys.argv[1]); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
m.PORT=47993; m.Gst.init(None); m.indirizzo_iphone=lambda:(socket.AF_INET,("127.0.0.1",0)); m.subprocess.run=lambda *a,**k:None
p=m.Gst.parse_launch("videotestsrc is-live=true pattern=ball ! video/x-raw,format=I420,width=662,height=1440,framerate=60/1 ! gdppay ! tcpserversink host=127.0.0.1 port=47993 sync=false"); p.set_state(m.Gst.State.PLAYING); time.sleep(.5)
w=m.Window("prova"); vecchio=w.draw; dis=[0]
def draw(): dis[0]+=1; vecchio()
w.draw=draw
def ferma(): time.sleep(12); e=m.C.create_string_buffer(128); struct.pack_into("<I",e,0,m.EV_QUIT); m.SDL_PushEvent(e)
threading.Thread(target=ferma,daemon=True).start(); t=time.process_time(); w.run(); print("disegni",dis[0],"in 12 s; processore %.0f%%"%((time.process_time()-t)/12*100),"; risposta sveglia",len(w.sveglia.tempi)); w.sveglia.vivo=False
