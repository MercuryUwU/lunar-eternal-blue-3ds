# Makes ../guide_data.c (numbers and our own texts only) from the disc, steps.txt and /tmp/cells (tests/cells.py): python3 make.py
# It also walks from step to step through the table and prints every step that cannot be reached.
import sys,os,struct,heapq; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../tests']
from evd import seg,events,dis
from maps import maps
from walls import walls
from zon import zones,walk,person,CM
WORLD=[(0,0),(0xC,0),(0x14,0),(0x22,0),(0x22,1),(0x22,2),(0x34,0),(0x35,0),(0x3F,0),(0x3E,0)]   # where the ship flies
SHIP=(0xF,0); BOARD,HELM,FLY=0x7001,0x7002,0xA9                                                  # conditions that are not only a flag
MAPS=[(a,m) for a in range(0x50) for m in range(len(maps(a))) if events(a,m)]
def warps_and_people():
    G={}
    for a,m in MAPS:
        r=[]; zz=zones(a,m); CM[0]=m
        for z in zz:
            W,EV,FS,SC=walk(a,z[7],z[0]); r.append(dict(k=z[0],box=z[1:5],obj=z[5:7],W=[(d,x,y,tuple(sorted(c[1]|(0 if c[2] else 0x8000) for c in con))) for d,x,y,con in W]))
        G[a,m]=r
    return G
G=warps_and_people()
AIR=0x100                                                        # (area + AIR, map) is a world map as the flying ship sees it
def parts_of(k):
    """the pieces of a map one can walk (or fly) in"""
    g=walls((k[0]&255,k[1]),k[0]>=AIR)
    if not g: return None
    h,w,c=g; lab=[-1]*(w*h); sz=[]
    for s in range(w*h):
        if lab[s]>=0 or c[s]: continue
        lab[s]=len(sz); st=[s]; z=0
        while st:
            p=st.pop(); z+=1; x=p%w
            for q in ((p-1) if x else -1,(p+1) if x<w-1 else -1,p-w,p+w):
                if 0<=q<w*h and lab[q]<0 and not c[q]: lab[q]=len(sz); st.append(q)
        sz.append(z)
    return w,h,lab,sz
PT={k:parts_of(k) for k in G}; PT.update({(a+AIR,m):parts_of((a+AIR,m)) for a,m in WORLD})
def near(k,x0,y0,x1,y1):
    if not PT.get(k): return {0}
    w,h,lab,sz=PT[k]
    if k[0]>=AIR: return {sz.index(max(sz))}                    # the sky is one piece, the rest are gaps in the mountains
    small=set()
    for r in range(5):
        s={lab[y*w+x] for y in range(y0-r,y1+r+1) for x in range(x0-r,x1+r+1) if 0<=x<w and 0<=y<h and lab[y*w+x]>=0}
        big={q for q in s if sz[q]>20}
        if r<2: small|={q for q in s if sz[q]>=4}
        if big: return small if small and r>2 else big               # a door in a corner of its own: the next big part is not where it is
    if small: return small
    return {max(range(len(sz)),key=lambda i:sz[i])} if sz else {0}
def spot(v): return max(0,(v-8)>>3)
def cells(b): return (spot(b[0]),spot(b[1]),spot(max(b[0],b[2]-1)),spot(max(b[1],b[3]-1))) if b[2]>16 or b[3]>16 else (0,0,0,0)
def exit_cells(z):
    c=cells(z['box']); x,y=z['obj']
    if c!=(0,0,0,0): return c
    return None if x<=16 and y<=16 else (spot(x)-1,spot(y)-1,spot(x)+1,spot(y)+1)   # switched off, or a thing on the floor that stands elsewhere
node={}; NL=[]
def nid(k,p):
    if (k,p) not in node: node[k,p]=len(NL); NL.append((k,p))
    return node[k,p]
E=[]                                                             # from, to, cells, conditions
for k,zs in G.items():
    for z in zs:
        if not z['W']: continue
        c=exit_cells(z)
        if not c: continue
        for up in (0,AIR) if k in WORLD else (0,):               # on foot, and with the ship
            at=(k[0]+up,k[1]); fr=near(at,*c)
            for t,x,y,con in z['W']:
                kk=(t>>8,t&255)
                if kk not in G or (not up and FLY in con): continue   # what only opens on foot is flown to all the same: one lands beside it
                if up and kk in WORLD: kk=(kk[0]+AIR,kk[1])
                to=near(kk,spot(x),spot(y),spot(x),spot(y)) if x is not None and y is not None else near(kk,0,0,-1,-1)
                E+=[(nid(at,f),nid(kk,g),c,tuple(q for q in con if q&0x7fff!=FLY)) for f in fr for g in to]
for k,p in list(node):
    if k in WORLD: E.append((node[k,p],nid(SHIP,0),(0,0,0,0),(BOARD,)))
    if k[0]>=AIR: E.append((nid(SHIP,0),node[k,p],cells((104,384,152,408)),(HELM,)))
E=sorted(set(E))
def steps():
    for l in open(H+'/steps.txt'):
        if l[0]=='#' or not l.strip(): continue
        f,g,a,b=[x.strip() for x in l.split('|')]; yield int(f.rstrip('+'),16),'+' in f,g.split(),a,b
def who(k,n):
    """number of a person's talk: the game's list of people is searched for it, because some stand elsewhere in another scene"""
    z=[z for z in zones(*k) if z[0]==n][0]
    try: w=person(k[0],z[7],n)
    except Exception: w=0
    if not w: CM[0]=k[1]; e={e[0] for e in walk(k[0],z[7],n)[1] if e[2]=='person' and 0x4000<=e[0]<0x8000}; w=e.pop() if len(e)==1 else 0
    return w if w and w<0x8000 else 0
def goal(g):
    g,_,talk=g.partition('='); k=(int(g[:2],16),int(g[2:4],16))          # P20=5008: person of zone 20, talk 5008
    if g[4:]:
        z=[z for z in G[k] if z['k']==int(g[6:])][0]; b=z['box']; o=z['obj']; p=o if g[5]=='P' and any(o) else ((b[0]+b[2])//2,(b[1]+b[3])//2)
        r,c=spot(p[1]),spot(p[0]); return k,(r,c,int(talk,16) if talk else who(k,z['k'])),near(k,c,r,c,r)
    return k,(-1,-1,0),{p for q,p in node if q==k}
S=[(f,grp,[goal(g) for g in gs],a,b) for f,grp,gs,a,b in steps()]
def allowed(con,done):
    fly=0x85 in done and (0x92 not in done or 0x9C in done) and (0xA6 not in done or 0xA8 in done) and (0xBB not in done or 0xC1 in done)
    for c in con:
        if c==BOARD: r=0x83 in done and (0x92 not in done or 0x9C in done)
        elif c==HELM: r=fly
        elif not 5<=c&0x7fff<0xd4: r=True
        else: r=(c&0x7fff in done)==(c<0x8000)
        if not r: return False
    return True
def check():
    out={}; pm={}
    for i,e in enumerate(E): out.setdefault(e[0],[]).append(i)
    for (k,p),n in node.items(): pm.setdefault(k,[]).append(n)
    src=None; top=4; bad=0
    for f,grp,gs,a,b in S:
        dst={nid(k,p) for k,_,ps in gs for p in ps}; done=set(range(5,top+1))
        if src:
            q=[(0,s) for s in src]; seen=set(); hit=None
            while q:
                d,n=heapq.heappop(q)
                if n in seen: continue
                seen.add(n)
                if n in dst: hit=d; break
                for i in out.get(n,[]):
                    if allowed(E[i][3],done): heapq.heappush(q,(d+1,E[i][1]))
                for m in pm[NL[n][0]]: heapq.heappush(q,(d+30,m))
            if hit is None: bad+=1; print('step %X "%s" cannot be reached on foot from the one before (a scene must do it)'%(f,a))
        maps_={k for k,_,_ in gs}; src=[n for (k,p),n in node.items() if k in maps_] or src; top=max(top,f if f<0xE0 else 0)
    print(len(S),'steps,',bad,'not reached;',len(NL),'parts of',len(G),'maps,',len(E),'exits')
def write():
    AM=list(G)+[(a+AIR,m) for a,m in WORLD]; MI={k:i for i,k in enumerate(AM)}; pool=[]; pi={}
    def cond(c):
        if c not in pi: pi[c]=len(pool); pool.extend(c)
        return pi[c]
    o=['// made by guide/make.py from guide/steps.txt: exits (numbers) and our own short texts, nothing copied from the game','#include "guide_data.h"']
    def arr(t,n,v,w=16): o.append('const %s %s[] = {\n%s\n};'%(t,n,'\n'.join('  '+','.join(v[i:i+w])+',' for i in range(0,len(v),w))))
    arr('uint16_t','eb_map',['0x%04X'%((a&255)<<8|m) for a,m in AM])
    arr('uint16_t','eb_node',[str(MI[k]) for k,p in NL],24)
    e=['{%d,%d,%d,%d,%d,%d,%d,%d}'%(a,b,c[1],c[0],c[3],c[2],cond(con),len(con)) for a,b,c,con in E]
    arr('EbExit','eb_exit',e,6); arr('uint16_t','eb_cond',['0x%X'%x for x in pool])
    gl=[]; st=[]
    for f,grp,gs,a,b in S:
        g0=len(gl)
        for k,rc,ps in gs: gl+=['{%d,%d,%d,%d,%d}'%(nid(k,p),MI[k],*rc) for p in sorted(ps)]
        assert len(a)<=30 and len(b)<=36,(a,b); st.append('{0x%X,%d,%d,%d,"%s","%s"}'%(f,grp,g0,len(gl)-g0,a,b))
    arr('EbGoal','eb_goal',gl,8); arr('EbStep','eb_step',st,1)
    o.append('const int eb_maps = %d, eb_air = %d, eb_nodes = %d, eb_exits = %d, eb_steps = %d;'%(len(AM),len(G),len(NL),len(E),len(S)))
    open(H+'/../guide_data.c','w').write('\n'.join(o)+'\n')
check(); write()
