# Walks through every exit of the guide's table and looks where the game goes. usage: python3 exits.py K N (part K of N)
import sys,re,os; from lib import *; sys.path.append(os.path.dirname(os.path.abspath(__file__))+'/../guide'); from walls import walls
H=os.path.dirname(os.path.abspath(__file__))+'/../guide_data.c'; T=open(H).read()
def tab(n): return re.search(r' %s\[\] = \{\n(.*?)\n\};'%n,T,re.S).group(1)
MAP=[int(x,16) for x in tab('eb_map').replace('\n','').split(',') if x.strip()]; NODE=[int(x) for x in tab('eb_node').replace('\n','').split(',') if x.strip()]
COND=[int(x,16) for x in tab('eb_cond').replace('\n','').split(',') if x.strip()]; EX=[tuple(map(int,x.split(','))) for x in re.findall(r'\{([-\d,]+)\}',tab('eb_exit'))]
TALK=int(os.environ.get('TALK','0'))   # first visits open with a picture or a talk: press A so many times
STORY=int(os.environ.get('STORY','0'),16)
B={}
for f,t,r0,c0,r1,c1,c,n in EX:
    con=COND[c:c+n]
    if any(x in(0x7001,0x7002) for x in con): continue
    B.setdefault((MAP[NODE[f]],r0,c0,r1,c1),{}).setdefault(tuple(con),set()).add(MAP[NODE[t]])
ONLY=open(os.environ['ONLY']).read() if 'ONLY' in os.environ else ''; k,n=int(sys.argv[1]),int(sys.argv[2]); p=P(); cnt={}
def setf(con):
    b=bytearray(p.ppeek(0x2eecc,0xe0))
    for x in con:
        f=x&0x7fff
        if f<0x700: b[f>>3]=b[f>>3]&~(1<<(f&7)) if x&0x8000 else b[f>>3]|1<<(f&7)
    p.ppoke(0x2eecc,bytes(b))
def grid(m): g=walls((m>>8,m&255)); return g and (g[1],g[0],g[2])
def cur(): return struct.unpack('>H',p.ppeek(0x2e6b8,2))[0]
for (m,r0,c0,r1,c1),v in [q for q in sorted(B.items()) if not ONLY or '%04X (%d,%d,%d,%d)'%q[0] in ONLY][k::n]:
    con,to=sorted(v.items(),key=lambda q:len(q[0]))[0]; to=set().union(*[t for c,t in v.items() if c==con]); g=grid(m); res='?'
    if not g: continue
    w,h,c=g; free=lambda y,x:0<=y<h and 0<=x<w and not c[y*w+x]
    q=[(y,x) for y in range(r0,r1+1) for x in range(c0,c1+1) if free(y,x)] or [(y,x) for y in range(r0-1,r1+2) for x in range(c0-1,c1+2) if free(y,x)]
    to_={z:None for z in q}; far=[]                               # start a few steps outside and walk the way the guide shows
    for z in q:
        d=0; y=z
        while to_[y]: y=to_[y]; d+=1
        if 5<=d<=12: far.append((d,z))
        if d<12:
            for dy,dx in((1,0),(-1,0),(0,1),(0,-1)):
                n_=(z[0]+dy,z[1]+dx)
                if n_ not in to_ and free(*n_): to_[n_]=z; q.append(n_)
    far=[z for d,z in sorted(far,reverse=True)]; st=[(z[0],z[1],'W') for z in far[:1]+far[len(far)//2:len(far)//2+1]+far[-1:]]+[((r0+r1)//2,(c0+c1)//2,b) for b in 'UDLR']
    got=None
    for y,x,b in st:
        try:
            p.load('/tmp/f.st'); p.run(5); STORY and story(p,STORY); setf(con); warp(p,m>>8,m&255,x*8+8,y*8+8,150)
            for i in range(TALK): p.tap('A',4,16)
            if cur()!=m: p.run(200); got=cur(); res='early'; 
            else:
                for i in range(60 if b=='W' else 12):
                    u=b
                    if b=='W':
                        X,Y=pos(p); z=((Y-8)>>3,(X-8)>>3); t=to_.get(z) or ((r0+r1)//2,(c0+c1)//2); u=''
                        tx,ty=t[1]*8+12,t[0]*8+12
                        if t[0]!=z[0]: u='U' if ty<Y else 'D'
                        elif t[1]!=z[1]: u='L' if tx<X else 'R'
                        else: u='UDLR'[i%4]
                    p.run(4,u); b=='W' and p.run(6)             # let the step end, or he swings past narrow doors
                    if cur()!=m: break
                if cur()!=m: p.run(200)
                got=cur(); res='walk' if got!=m else 'stay'
        except Exception as e:
            res='crash'; p=P(); continue
        if got in to: break
    ok=got in to; cnt[(ok,res)]=cnt.get((ok,res),0)+1
    if not ok: print('%04X (%d,%d,%d,%d)'%(m,r0,c0,r1,c1),['%X'%x for x in con],'to',['%04X'%t for t in to],res,'%04X'%(got or 0),flush=True)
print('DONE',cnt)
