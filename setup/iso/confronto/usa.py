import ast,os,re,shutil,sys,json
S=os.path.expanduser("~/.local/share")
dirs=[d for d in os.listdir(S) if d.startswith("mochaglass-") and d not in("mochaglass-archivio","mochaglass-fixes")]
cmds={};mods={};qml={}
def add(D,k,f): D.setdefault(k,set()).add(os.path.relpath(f,S))
bins=set()
for p in os.environ["PATH"].split(":"):
    if os.path.isdir(p): bins|=set(os.listdir(p))
for d in dirs+["plasma/plasmoids"]:
    for r,dd,ff in os.walk(os.path.join(S,d)):
        dd[:]=[x for x in dd if x not in("__pycache__","node_modules",".git","venv","lib")]
        for f in ff:
            p=os.path.join(r,f)
            if f.startswith("test_"): continue
            if f.endswith(".py"):
                try: t=ast.parse(open(p).read())
                except Exception: continue
                for n in ast.walk(t):
                    if isinstance(n,(ast.List,ast.Tuple)) and n.elts and isinstance(n.elts[0],ast.Constant) and isinstance(n.elts[0].value,str):
                        v=n.elts[0].value
                        if re.fullmatch(r"[a-z][\w.+-]+",v) and v in bins: add(cmds,v,p)
                    if isinstance(n,ast.Call):
                        nm=getattr(n.func,"attr",getattr(n.func,"id",""))
                        if n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str):
                            v=n.args[0].value
                            if nm in("which","_run","fai","run","Popen","corri","esegui","_fai") and re.fullmatch(r"[a-z][\w.+-]+",v): add(cmds,v,p)
                            if nm=="require_version": add(mods,"gi:"+v,p)
                    if isinstance(n,ast.Import):
                        for a in n.names: add(mods,a.name.split(".")[0],p)
                    if isinstance(n,ast.ImportFrom) and n.module and not n.level: 
                        if n.module=="gi.repository":
                            for a in n.names: add(mods,"gi:"+a.name,p)
                        else: add(mods,n.module.split(".")[0],p)
            elif f.endswith((".sh",".qml",".js")):
                s=open(p,errors="replace").read()
                if f.endswith(".qml"):
                    for m in re.findall(r"^import ([A-Za-z][\w.]+)",s,re.M): add(qml,m,p)
                    for m in re.findall(r"""["'`(;&| ]([a-z][\w.+-]{2,}) -""",s):
                        if m in bins: add(cmds,m,p)
                if f.endswith(".sh"):
                    s=re.sub(r"^\s*#.*$","",s,flags=re.M)
                    for m in re.findall(r"(?:^|[;&|(`]|\bthen|\bdo|\bif|command -v)\s*([a-z][\w.+-]{2,})\b",s,re.M):
                        if m in bins: add(cmds,m,p)
json.dump([{k:sorted(v) for k,v in D.items()} for D in(cmds,mods,qml)],open(os.path.expanduser("~/.cache/mocha-prove/serve/usa.json"),"w"))
print(len(cmds),len(mods),len(qml))
