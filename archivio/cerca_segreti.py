"""Cerca segreti e dati personali in una cartella. Stampa tipo, file e riga, mai il valore.
Esce con 1 se trova qualcosa che non deve lasciare questo PC. Uso: cerca_segreti.py CARTELLA"""
import os, re, sys, json, subprocess, tarfile, io, collections
R=sys.argv[1]; H=os.path.expanduser("~")
val={}
def agg(n,v):
    if isinstance(v,str) and len(v)>=8: val[v.encode()]=n
def giu(o,n):
    if isinstance(o,dict): [giu(x,n) for x in o.values()]
    elif isinstance(o,list): [giu(x,n) for x in o]
    else: agg(n,o)
C=H+"/.config/mochaglass/"
giu(json.load(open(C+"ai.json")).get("keys",{}),"chiave IA vera"); agg("chiave TMDB vera",open(C+"tmdb.key").read().strip())
giu(json.load(open(C+"wallpaper-keys.json")),"chiave sfondi vera")
def sh(*a):
    try: return subprocess.run(a,capture_output=True,text=True,timeout=10).stdout
    except Exception: return ""
for l in sh("nmcli","-t","-f","NAME,TYPE","connection").splitlines():
    n,_,t=l.rpartition(":")
    if "wireless" in t: agg("nome del Wi-Fi",n)
for m in re.findall(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}",sh("ip","link")):
    if m not in("00:00:00:00:00:00","ff:ff:ff:ff:ff:ff"): agg("indirizzo di rete del PC",m)
for l in sh("bluetoothctl","devices").splitlines():
    p=l.split(" ",2); agg("dispositivo Bluetooth",p[1]) if len(p)>2 else None
try: agg("id macchina",open("/etc/machine-id").read().strip())
except OSError: pass
agg("cartella home",H)
for x in re.findall(r"[\w.+-]+@[\w-]+\.[a-z.]+",sh("sh","-c","cat ~/.config/emaildefaults ~/.gitconfig 2>/dev/null")): agg("email",x)
rx={"chiave privata":rb"-----BEGIN [A-Z ]*PRIVATE KEY","token":rb"\b(gh[opsu]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|sk-[A-Za-z0-9_-]{20,}|AIza[\w-]{30,}|AQ\.[\w-]{30,}|xox[bp]-[\w-]{10,}|eyJ[\w-]{15,}\.[\w-]{15,})",
"parola assegnata":rb"(?i)\b(password|passwd|api_?key|secret|token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s{}$%<]{10,}[\"']","coordinate":rb"(?i)\b(lat|latitude)\b[\"']?\s*[:=]\s*-?\d{2}\.\d{3,}",
"cookie Netflix":rb"(?:Secure)?Netflix[I]d\b","IP di casa":rb"\b192\.168\.\d{1,3}\.\d{1,3}\b"}
rx={k:re.compile(v) for k,v in rx.items()}
# le voci dei cataloghi delle lingue che traducono la parola «Password»: visti e innocui
tradotte={x.encode() for x in ('Password": "Contraseña"','password": "Passwortfeld"')}
t=collections.defaultdict(list); n=0
def guarda(d,nome):
    if d[:15]==b"SQLite format 3": t["archivio SQLite"].append(nome)
    for v,k in val.items():
        i=d.find(v)
        if i>=0: t[k].append("%s:%d"%(nome,d.count(b"\n",0,i)+1))
    for k,r in rx.items():
        for m in [m for m in r.finditer(d) if m.group(0) not in tradotte][:3]: t[k].append("%s:%d"%(nome,d.count(b"\n",0,m.start())+1))
for d,ds,fs in os.walk(R):
    ds[:]=[x for x in ds if x!=".git"]
    for f in fs:
        p=os.path.join(d,f); n+=1; b=open(p,"rb").read(); q=os.path.relpath(p,R); guarda(b,q)
        if re.search(r"(?i)cookie|login data|\.key$|\.pem$|\.kdbx|history|\.sqlite",f): t["nome sospetto"].append(q)
        if ".tar" in f:
            with tarfile.open(p) as a:
                for m in a:
                    if m.isfile(): guarda(a.extractfile(m).read(),q+"!"+m.name)
print("file:",n,"| valori veri cercati:",len(val))
# gettone finto del test di Mocha TV e indirizzi di esempio: visti e innocui
t["token"]=[x for x in t["token"] if not x.startswith("tools/test_catalogo.py:")]
avvisi={"IP di casa"}
gravi=[k for k in t if t[k] and k not in avvisi]
for k in sorted(x for x in t if t[x]): print("\n##",k,len(t[k])); [print("  ",x) for x in t[k][:15]]

sys.exit(1 if gravi else 0)
