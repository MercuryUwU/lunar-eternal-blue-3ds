from lib import *
k,n=int(sys.argv[1]),int(sys.argv[2]); T0=time.time()
os.makedirs('/tmp/mu',exist_ok=True)
good=sorted(l.split()[0] for i in range(4) for l in open('/tmp/sw/log%d'%i) if '((9' in l)
p=P(); log=open('/tmp/mu/log%d'%k,'w'); p.cmd('touch 200 220')
for g in good[k::n]:
    if time.time()-T0>55: print('TIME',file=log); break
    try:
        a,m=int(g[:2],16),int(g[2:],16)
        if not ready(p,a,m,'/tmp/f.st',430): continue
        u=p.pic(1); u.save('/tmp/mu/%s.png'%g); c=u.convert('RGB').crop((0,20,320,180)); print(g,'colors',len(c.getcolors(99999)),file=log,flush=True)
    except RuntimeError as e: print('DIED',g,e,file=log); p=P(); p.cmd('touch 200 220')
