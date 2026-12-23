import sys,os,tempfile,importlib.util
os.environ["SDL_VIDEODRIVER"]="offscreen"; os.environ["XDG_RUNTIME_DIR"]=tempfile.mkdtemp()
sp=importlib.util.spec_from_file_location("i",sys.argv[1]); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
m.DECODIFICA=tempfile.mkdtemp()+"/v.env"; R=[]; m.subprocess.Popen=lambda a:R.append(a); on=[None]; m.indirizzo_iphone=lambda:on[0]
class W: streaming=False; senza_at=0.0; rifai=sporco=False
w=W(); f=lambda t:m.Window.ripiego(w,t)
f(1); f(20); assert not R; on[0]=1; f(21); f(28); assert not R; f(30); assert w.rifai and len(R)==1 and "decodebin" in open(m.DECODIFICA).read(); f(31); f(60); assert len(R)==1
os.remove(m.DECODIFICA); w.streaming=True; f(70); f(99); assert len(R)==1; print("ok: ripiego")
