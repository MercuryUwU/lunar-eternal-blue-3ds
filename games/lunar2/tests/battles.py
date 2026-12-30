from PIL import Image
from lib import *; import random
k,n=int(sys.argv[1]),int(sys.argv[2]); T0=time.time(); LIM=float(sys.argv[3]); random.seed(int(sys.argv[4])+k)
os.makedirs('/tmp/bw',exist_ok=True)
good=sorted(l.split()[0] for i in range(4) for l in open('/tmp/sw/log%d'%i) if '((9' in l)
todo=[(int(g[:2],16),int(g[2:],16)) for g in good][k::n]; random.shuffle(todo)
log=open('/tmp/bw/log%d'%k,'w'); p=P('-vcheck'); nb=won=0
def win(p): return any(0x29000<=int(s,16)<0x2e000 for i,s in ui(p))
def strong(p): p.wpoke(0x2a3c+0xd0+2,struct.pack('>4H',900,900,300,300)+bytes([90]*8))
for a,m in todo:
    if time.time()-T0>LIM: break
    try:
        p.load('/tmp/f.st'); p.run(5); warp(p,a,m,0x100,0x100,150); (w,h,A),B=layers(p)
        if not A: continue
        cells=[(x,y) for y in range(2,h-2) for x in range(2,w-2) if A[(y*w+x)*2]<8 and (A[(y*w+x)*2]<<8|A[(y*w+x)*2+1])&0x7fc]
        random.shuffle(cells); hit=0
        for x,y in cells[:3]:
            p.load('/tmp/f.st'); p.run(5); warp(p,a,m,x*16+8,y*16+8,250); strong(p); q=pos(p)
            for i in range(24):
                p.run(30,random.choice('UDLR'))
                if win(p): hit=1; break
                if i==5 and pos(p)==q: break
            if hit: break
        if not hit: continue
        nb+=1; f='%02x%02x'%(a,m); p.run(200); pp=p.ppeek(0xb334,16)
        print(f,'party',pp.hex(' ',4),'scr %X'%L4(rd(p,L4(pp,2)+10,4),0),'31D00 %X'%L4(p.ppeek(0x31d00,4),0),file=log,flush=True)
        p.cmd('touch 40 220'); u=p.pic(1); g=p.pic(); 
        im=Image.new('RGB',(640,240)); im.paste(g.convert('RGB'),(0,0)); im.paste(u.convert('RGB'),(320,0)); im.save('/tmp/bw/%s.png'%f)
        t=0
        while L4(p.ppeek(0x31d00,4),0) and t<9000: p.tap('A',4,56); t+=60
        p.run(150); print(f,'end' if t<9000 else 'TIMEOUT',t,p.ppeek(0xb334,16).hex(' ',4),file=log,flush=True); won+=t<9000; p.pic().save('/tmp/bw/%s_e.png'%f)
    except RuntimeError as e: print('DIED %02x%02x'%(a,m),e,file=log,flush=True); p=P('-vcheck')
print('battles',nb,'ended',won,'bad',p.cmd('bad'),file=log,flush=True)
