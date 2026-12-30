# Makes a state at a later point of the story for bot.py: python3 start.py FLAG AAMM X Y OUT.st   (all earlier flags set, standing at that place)
import sys; from lib import *
f,m,x,y=int(sys.argv[1],16),int(sys.argv[2],16),int(sys.argv[3]),int(sys.argv[4]); p=P(); p.load(sys.argv[6] if len(sys.argv)>6 else '/tmp/f.st'); p.run(5)
story(p,f)
import os,json
for q in os.environ.get('EXTRA','').split(): a=0x2eecc+(int(q,16)>>3); p.ppoke(a,bytes([p.ppeek(a,1)[0]|1<<(int(q,16)&7)]))
if os.path.exists('/tmp/comp.json'):                              # doors and the like that open together with a step
    b=bytearray(p.ppeek(0x2eecc,0xe0))
    for k,v in sorted(json.load(open('/tmp/comp.json')).items(),key=lambda q:int(q[0])):
        for g in v if int(k)<f else []: h=int(g.lstrip('-'),16); b[h>>3]=b[h>>3]&~(1<<(h&7)) if g[0]=='-' else b[h>>3]|1<<(h&7)
    p.ppoke(0x2eecc,bytes(b))
sys.path.append(os.path.dirname(os.path.abspath(__file__))+'/../guide'); from walls import walls
g=walls((m>>8,m&255))
if g:                                                             # a few steps beside the place, not on top of somebody
    H,W,c=g; z=min((i for i in range(H*W) if not c[i]),key=lambda i:abs(abs(i//W*8+8-y)+abs(i%W*8+8-x)-32),default=None)
    if z is not None: x,y=z%W*8+8,z//W*8+8
warp(p,m>>8,m&255,x,y,300); print(p.ppeek(0x2e6b8,2).hex(),pos(p)); p.save(sys.argv[5])
