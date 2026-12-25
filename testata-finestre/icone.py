import re,sys
f=sys.argv[1];s=open(f).read()
for t,c in dict(kernel=0xf17c,de=0xf108,wm=0xf2d0,shell=0xf120,terminal=0xf489,cpu=0xf2db,memory=0xefc5).items():
    s=re.sub(r'("type": "%s",\s*"key": ")[^"]*"'%t,lambda m:m.group(1)+chr(c)+' "',s)
s=re.sub(r'"type": "shell"','"type": "custom", "format": "bash 5.3.15"',s);s=re.sub(r'"type": "terminal"','"type": "custom", "format": "kitty 0.48.2"',s)
open(f,'w').write(s)
