from lib import *; import random
k,n=int(sys.argv[1]),int(sys.argv[2]); T0=time.time(); LIM=float(sys.argv[3])
os.makedirs('/tmp/sk',exist_ok=True)
good=sorted(l.split()[0] for i in range(4) for l in open('/tmp/sw/log%d'%i) if '((9' in l)
todo=[(int(g[:2],16),int(g[2:],16)) for g in good][k::n]; random.Random(int(sys.argv[4])).shuffle(todo)
p=P(); st='/tmp/sk/st%d'%k; log=open('/tmp/sk/log%d'%k,'w'); R={}; ex=0
for a,m in todo:
    if time.time()-T0>LIM: break
    try:
        if not ready(p,a,m,'/tmp/f.st'): continue
        p.save(st)
        for i,x,y in npcs(p)[:14]:
            if time.time()-T0>LIM: break
            p.load(st); q=[v for v in npcs(p) if v[0]==i]
            if not q or not(talk(p,q[0][1],q[0][2],16)): continue
            p.run(8); f0=p.frame; p.run(4,'S'); on=p.skipping; t=0
            while p.skipping and t<1500: p.run(4); t+=4
            r=('timeout' if t>=1500 else 'nostart' if not on else 'end','talk%d'%p.talk); R[r]=R.get(r,0)+1
            if r not in(('end','talk0'),('end','talk5')) or (r==('end','talk5') and ex<3): ex+=1; f='%02x%02x_%d_%s%s'%(a,m,i,r[0],r[1]); p.pic().save('/tmp/sk/%s.png'%f); p.save('/tmp/sk/%s.st'%f); print(f,ui(p),p.ppeek(0x2e752,1)[0],p.ppeek(0x2e73d,1)[0],'%X'%L4(p.wpeek(0x2a46,4),0),file=log,flush=True)
    except RuntimeError as e: print('DIED %02x%02x'%(a,m),e,file=log,flush=True); p=P()
print(R,file=log,flush=True)
