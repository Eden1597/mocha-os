import json,shutil,importlib.util,os,sys,urllib.request
c,m,q=json.load(urllib.request.urlopen("http://10.0.2.2:8098/usa.json"))
print("COMANDI"); [print(" ",k,"|",", ".join(v)[:130]) for k,v in sorted(c.items()) if not shutil.which(k)]
S=os.path.expanduser("~/.local/share"); nostri=set()
for r,d,f in os.walk(S):
    if "mochaglass" in r: nostri|={x[:-3] for x in f if x.endswith(".py")}|set(d)
print("MODULI")
import gi
for k,v in sorted(m.items()):
    if k.startswith("gi:"):
        try: 
            gi.require_version(k[3:],gi.Repository.get_default().enumerate_versions(k[3:])[-1])
        except Exception as e: print(" ",k,"|",", ".join(v)[:130])
    elif k not in nostri and k not in sys.stdlib_module_names and not importlib.util.find_spec(k): print(" ",k,"|",", ".join(v)[:130])
print("QML")
for k,v in sorted(q.items()):
    if not any(os.path.isdir(b+"/"+k.replace(".","/")) for b in("/usr/lib64/qt6/qml",S+"/mochaglass-tools/qml")): print(" ",k,"|",", ".join(v)[:100])
