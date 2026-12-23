"""La frase della schermata d'attesa deve occupare lo stesso spazio (in punti) a ogni scala, e stare nella finestra."""
import sys,os,tempfile,importlib.util,cairo
os.environ["SDL_VIDEODRIVER"]="offscreen"; os.environ["XDG_RUNTIME_DIR"]=tempfile.mkdtemp()
sp=importlib.util.spec_from_file_location("i",sys.argv[1]); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
w=m.Window("iPhone di Prova"); no=0
for stato in ("connesso","in attesa"):
    base=None
    for s in (1,1.25,1.5,2,2.5,3):
        w.state,w.scale,w.size,w.video=stato,s,(414,910),None; W,H=round(414*s),round(910*s)
        img=w.cornice(W,H); d=bytes(img.get_data()); st=img.get_stride(); f=d[int(H*.62)*st+int(W*.1)*4:][:3]
        righe=[y for y in range(int(H*.62),int(H*.985)) if any(max(d[y*st+x*4:y*st+x*4+3])>90 for x in range(int(W*.12),int(W*.88)))]
        a,b=righe[0]/s,righe[-1]/s; base=base or b-a; ok=abs(b-a-base)<3 and b<910-12-8; no+=not ok
        print("ok " if ok else "NO ",stato,"scala",s,"frase da %.0f a %.0f, alta %.0f"%(a,b,b-a))
        if len(sys.argv)>2 and stato=="connesso" and s==2.5: img.write_to_png(sys.argv[2])
print("falliti:",no); sys.exit(no>0)
