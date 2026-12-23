"""Prove della finestra «iPhone» senza schermo vero e senza iPhone: foto degli stati e giro del puntatore."""
import ctypes as C, importlib.util, os, socket, struct, subprocess, sys, tempfile, time
os.environ["SDL_VIDEODRIVER"]="offscreen"; os.environ["SDL_RENDER_DRIVER"]="software"
D=tempfile.mkdtemp(); os.environ["XDG_RUNTIME_DIR"]=D
sp=importlib.util.spec_from_file_location("iphone",sys.argv[1]); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
U=sys.argv[2]; FOTO=sys.argv[3]; os.makedirs(U,exist_ok=True)
m.Gst.init(None)
srv=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM); srv.bind(m.SOCK); srv.setblocking(False)
def stato(s): open(m.STATE,"w").write(s)
rp=m.fn(m.sdl,"SDL_RenderReadPixels",m.P,m.P,m.P); sb=m.fn(m.sdl,"SDL_SaveBMP",m.B,m.P,C.c_char_p)
presenta=m.SDL_RenderPresent
def foto(w,n):
    def p(r):
        sb(rp(r,None),f"{U}/{n}.bmp".encode()); return presenta(r)
    m.SDL_RenderPresent=p; w.sporco=True; w.draw(); m.SDL_RenderPresent=presenta
    subprocess.run(["magick","-size","%dx%d"%w.size,"gradient:#3b5a80-#c9b8a8","(",f"{U}/{n}.bmp",")","-composite",f"{U}/{n}.png"],check=True); os.unlink(f"{U}/{n}.bmp")
class Info: pass
def quadro(l,h,r=0):
    d=subprocess.run(["ffmpeg","-v","error","-i",FOTO,"-vf",("transpose=1," if r else "")+f"scale={l}:{h}","-f","rawvideo","-pix_fmt","yuv420p","-"],capture_output=True).stdout
    i=Info(); i.width,i.height=l,h; i.stride=[l,l//2,l//2]; i.offset=[0,l*h,l*h*5//4]; return i,d
def ev(t,x=0,y=0,b=1):
    e=bytearray(128); struct.pack_into("<I",e,0,t)
    if t==m.EV_MOTION: struct.pack_into("<ff",e,28,x,y)
    else: e[24]=b; struct.pack_into("<ff",e,28,x,y)
    return bytes(e)
def letti():
    v=[]
    while True:
        try: d=srv.recv(64)
        except BlockingIOError: return v
        v.append(struct.unpack("<BHH",d[1:]) if d[:1]==b"T" else d)
def vero(c,t): print(("ok  " if c else "NO  ")+t); vero.no+=not c
vero.no=0
w=m.Window("iPhone di Prova con un nome davvero lunghissimo"); w.read_state(); vero(w.state=="in attesa","appena aperta: niente falso allarme sul Bluetooth"); w.nato=-99; w.read_state(); foto(w,"1-spento")
stato("in attesa"); w.read_state(); foto(w,"2-attesa"); w.nome="iPhone di Prova"; stato("connesso"); w.read_state(); foto(w,"3-collegato")
w.new_frame(*quadro(662,1440)); w.streaming=True; w.inizio=0; foto(w,"4-schermo")
vx,vy,vw,vh=w.video
vero(abs(vw/vh-662/1440)<.005,"proporzioni giuste"); vero(vx==12 and abs(vx+vw+12-w.size[0])<=1,"cornice stretta %s"%(w.size,))
def giu(x,y,b=1): w.handle(ev(m.EV_BTN_DOWN,x,y,b))
def su(x,y,b=1): w.handle(ev(m.EV_BTN_UP,x,y,b))
def muovi(x,y): w.handle(ev(m.EV_MOTION,x,y))
letti(); muovi(vx+50,vy+50); vero(letti()==[],"passando sopra non tocca niente")
giu(vx+vw/2,vy+vh/4); foto(w,"5-tocco"); su(vx+vw/2,vy+vh/4); r=letti()
vero(r[0]==(1,5000,2500) and r[-1]==(0,5000,2500),"clic nel punto esatto %s"%r)
giu(vx+10,vy+vh-5); muovi(vx+10,vy+vh/2); muovi(vx+10,vy-80); su(vx+10,vy-80); r=letti(); vero(r[-1][0]==0 and r[-1][2]==0 and r[0][0]==1,"trascinando fuori si ferma al bordo e si stacca")
giu(vx+40,vy+40,3); w.anima(time.monotonic()); a=len(letti()); w.anima(time.monotonic()+1); vero(a==1 and letti()[0][0]==0,"clic destro: pressione lunga")
giu(vx+40,vy+40,2); su(vx+40,vy+40,2); vero(letti()[0][:4]==b"K\x08\x00\x0b","clic centrale: Home")
e=bytearray(128); struct.pack_into("<I",e,0,m.EV_WHEEL); struct.pack_into("<ffIff",e,24,0,-2,0,vx+vw/2,vy+vh/2); w.handle(bytes(e))
t=time.monotonic(); 
while w.dito and time.monotonic()-t<2: w.anima(time.monotonic()); time.sleep(.004)
r=letti(); vero(r[0]==(1,5000,5000) and r[-1][0]==0 and abs((5000-r[-1][2])/10000*vh-180)<3 and all(a[2]>=b[2] for a,b in zip(r,r[1:])),"rotella: striscia di 180 punti in su, %d passi, %.0f ms"%(len(r),(time.monotonic()-t)*1e3))
k=bytearray(128); struct.pack_into("<I",k,0,m.EV_KEY_DOWN); struct.pack_into("<I",k,24,4); k[36]=1
w.handle(bytes(k)); vero(letti()==[],"finestra non attiva: i tasti restano al PC"); w.handle(ev(m.EV_FOCUS)); w.handle(bytes(k)); vero(letti()[0][3]==4,"finestra attiva: scrive sull'iPhone")
giu(vx+50,vy+50); letti(); w.handle(ev(m.EV_FOCUS_LOST)); r=letti(); vero(r[0][0]==0 and r[1]==b"K"+bytes(8),"cambio finestra: dito e tasti rilasciati")
w.handle(ev(m.EV_FOCUS)); giu(vx+50,vy+50); w.new_frame(*quadro(1440,662,1)); w.misura(); w.draw(); r=letti(); vero(r[-1][0]==0 and w.dito is None,"iPhone che ruota: dito staccato")
foto(w,"6-orizzontale"); vx,vy,vw,vh=w.video; giu(vx+vw/4,vy+vh/10); su(vx+vw/4,vy+vh/10); r=letti()[0]; vero(abs(r[1]-9000)<40 and abs(r[2]-2500)<40,"orizzontale: coordinate girate %s"%(r,))
gx,gy=w.size[0]-66,27; w.handle(ev(m.EV_MOTION,gx,gy)); foto(w,"6b-lati"); giu(gx,gy); w.handle(ev(m.EV_MOTION,vx+9,vy+9)); vx,vy,vw,vh=w.video; giu(vx+vw/4,vy+vh/10); su(vx+vw/4,vy+vh/10); r=letti()[0]; vero(abs(r[1]-1000)<40 and abs(r[2]-7500)<40,"lati scambiati: %s"%(r,)); giu(gx,gy); letti()
w.streaming=False; w.sporco=True; foto(w,"7-attesa-bassa"); w.streaming=True
stato("in attesa"); w.read_state(); foto(w,"8-aspetta"); stato("errore"); w.read_state(); w.new_frame(*quadro(662,1440)); w.misura(); w.draw(); foto(w,"9-guasto")
giu(w.video[0]+50,w.video[1]+50); vero(letti()==[],"scollegato: non manda niente")
stato("in attesa"); w.read_state(); w.cerca_at-=60; w.sporco=True; w.cerchio_at=0; foto(w,"10-non-si-collega"); stato("connesso"); w.read_state(); w.muti=3; w.sporco=True; foto(w,"11-clic-muti"); w.muti=0
w.streaming=False; w.rifai=True; foto(w,"12-rifai"); w.rifai=False; w.streaming=True; w.draw()
vx,vy,vw,vh=w.video; e=bytearray(128); struct.pack_into("<I",e,0,m.EV_WHEEL); struct.pack_into("<ffIff",e,24,0,-1,0,vx+4,vy+vh-4); w.handle(bytes(e)); t=time.monotonic()
while w.dito and time.monotonic()-t<2: w.anima(time.monotonic()); time.sleep(.004)
r=letti(); vero(r[0][2]==8500 and abs((r[0][2]-r[-1][2])/10000*vh-90)<3,"rotella dal bordo: striscia intera, lontana dal bordo")
h=w.size; m.SDL_SetWindowSize(w.win,h[0]-60,h[1]); w.misura(); w.draw(); tw,th=w.tex_size; kw=(w.size[0]-24)/tw; kh=(w.size[1]-66)/th; w.adatta(tw,th,max(240,(kw if abs(kw-w.k)>abs(kh-w.k) else kh)*th)); w.misura(); vero(abs(w.size[0]-(h[0]-60))<=1,"tirando un lato solo si ridimensiona %s"%(w.size,))
vero(w.handle(ev(m.EV_BTN_DOWN,w.size[0]-28,27)) is False,"la × chiude")
print("falliti:",vero.no); sys.exit(vero.no>0)
