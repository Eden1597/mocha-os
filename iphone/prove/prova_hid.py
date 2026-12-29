"""Rilettura dei servizi: BlueZ finto, niente Bluetooth vero."""
import importlib.util,sys,types
sp=importlib.util.spec_from_file_location("hid",sys.argv[1]); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
chiusi=[]; stato={"le":True}
class I:
    def __init__(s,o,n): s.n=n
    def GetManagedObjects(s,timeout=0): return {"/t":{"org.bluez.Device1":{"Modalias":"bluetooth:v004Cp0001d0001","Paired":True},"org.bluez.Bearer.LE1":{"Connected":stato["le"]}},"/android":{"org.bluez.Device1":{"Icon":"phone","Paired":True},"org.bluez.Bearer.LE1":{"Connected":True}}}
    def Disconnect(s,reply_handler,error_handler): chiusi.append(s.n)
m.dbus.Interface=I; N=types.SimpleNamespace
h=m.Hid.__new__(m.Hid); h.bus=N(get_object=lambda *a:a); mand=[]; h.tocco=N(notifying=False,send=mand.append); h.riletture=h.attesa_le=h.lontano=0; h.chiamo=False
radio=[True]; ann=[]; st=[]; h.radio=N(Get=lambda *a,**k:radio[0]); h.acceso=True; h.annuncia=lambda:ann.append(1); m.state=st.append
def giri(n): [h.fai_rileggere() for _ in range(n)]; return len(chiusi)
assert giri(2)==0; assert giri(1)==1; assert giri(24)==1; assert giri(1)==2; assert giri(40)==3; assert giri(200)==3
stato["le"]=False; giri(5); stato["le"]=True; assert giri(50)==3; stato["le"]=False; giri(31); stato["le"]=True; assert giri(3)==4
assert all(c[1]=="/t" if isinstance(c,tuple) else True for c in chiusi); print("ok: rilettura")
h.tocco.notifying=True; radio[0]=False; giri(3); assert st==["errore"] and not ann,(st,ann); radio[0]=True; giri(3); assert st[-1]=="connesso" and len(ann)==1; h.tocco.notifying=False; print("ok: Bluetooth del PC spento e riacceso")
import time
from gi.repository import GLib
h.dito=False; h.ultimo=(0,0); h.attesa=None; h.quando=0.0; h.sent=0
loop=GLib.MainLoop(); n=[0]
def passo():
    n[0]+=1
    h.tocca(n[0]<100,100,n[0]*10)
    if n[0]>=100: GLib.timeout_add(60,loop.quit); return False
    return True
GLib.timeout_add(3,passo); t=time.time(); loop.run()
import struct
v=[(r[0],struct.unpack("<HH",r[2:6]),r[-1]) for r in mand]
assert v[0]==(1,(100,10),1) and v[-2]==(0,(100,1000),1) and v[-1]==(0,(100,1000),0) and v[-3]==(1,(100,1000),1),v[-4:]
assert len(v)<45; print("ok: 100 movimenti accorpati in",len(v),"report, l'ultimo punto è esatto")
# il tocco apre da solo il collegamento LE, uno alla volta, solo verso un iPhone abbinato anche in LE
aperti=[]; o={"/t":{"org.bluez.Device1":{"Modalias":"bluetooth:v004Cp0001d0001","Paired":True},"org.bluez.Bearer.LE1":{"Connected":False,"Bonded":True}},"/android":{"org.bluez.Device1":{"Paired":True},"org.bluez.Bearer.LE1":{"Connected":False,"Bonded":True}}}
I.GetManagedObjects=lambda s,timeout=0:o; I.Connect=lambda s,reply_handler,error_handler,timeout:aperti.append((s,error_handler))
h.lontano=h.riletture=h.attesa_le=0; giri(2); assert not aperti; giri(1); assert len(aperti)==1; giri(30); assert len(aperti)==1
aperti[0][1](Exception("x")); giri(10); assert len(aperti)==2; aperti[1][1](Exception("x"))
del o["/t"]["org.bluez.Bearer.LE1"]; giri(30); assert len(aperti)==2; print("ok: apre il collegamento del tocco")
