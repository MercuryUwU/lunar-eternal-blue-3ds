# Follows the guide through the whole story without the game: at every step it asks way.c where to go and goes there, map by map.
# usage: python3 follow.py [first step (hex) [last]]   needs /tmp/cells (tests/cells.py)
import sys,os,ctypes,subprocess; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]
from make import *
R=H+'/../../..'; open('/tmp/follow.c','w').write('''#include "md.h"
#include "way.h"
#include "guide_data.h"
ScdState C;
void set8(unsigned a, unsigned v) { C.prg[a] = (uint8_t)v; }
int ask(const uint8_t *b, int rows, int cols, int x, int y, unsigned n, int *o) { const Way *w = way_now(b, rows, cols, x, y, n); o[0] = w->how; o[1] = w->row; o[2] = w->col; o[4] = w->sure; o[3] = w->where[0] == 'B' && w->where[6] == 't' && w->where[10] == 'D'; return (int)(w->what[0] != 0); }
''')
r=subprocess.run(['gcc','-shared','-fPIC','-O1','-DWAY_NO_PEOPLE','-w','-I'+R+'/runtime','-I'+R+'/musashi','-I'+H+'/..','/tmp/follow.c',H+'/../way.c',H+'/../guide_data.c',R+'/runtime/guide.c','-o','/tmp/follow.so'],capture_output=True,text=True)
if r.returncode: print(r.stderr[:1500]); sys.exit(1)
lib=ctypes.CDLL('/tmp/follow.so'); FL=set(); n=0; ship=[(0,0),0,0]
def flags():
    b=bytearray(0xE0)
    for f in FL: b[f>>3]|=1<<(f&7)
    for i,v in enumerate(b): lib.set8(0x2eecc+i,v)
def put(a,*w):
    for i,v in enumerate(w): lib.set8(a+2*i,v>>8); lib.set8(a+2*i+1,v&255)
def grid(k): h,w,b=walls(k,0xA9 in FL); return w,h,b
def ask(k,x,y):
    global n; n+=1; flags(); put(0x2e6b8,k[0]<<8|k[1]); put(0x2f01c,ship[0][0]<<8|ship[0][1],ship[1],ship[2]); w,h,b=grid(k); o=(ctypes.c_int*5)(); lib.ask(b,h,w,x,y,n,o); return list(o)
def middle(k):
    w,h,b=grid(k); z=[i for i in range(w*h) if not b[i]]; i=z[len(z)//2]; return i%w*8+8,i//w*8+8
lo=int(sys.argv[1],16) if len(sys.argv)>1 else 0; hi=int(sys.argv[2],16) if len(sys.argv)>2 else 0xfff
cur=None; top=0; HOME=[]; LOST=[]
for f,grp,gs,a,b in S:
    FL={q for q in range(5,top+1)}|{q for q in FL if q==0xA9 or q>=0xE0} if top else set()
    FL.discard(0xA9)
    if 0x82 in FL: FL.add(0x83)
    if top>=0x82 and not ship[0][0]: ship=[(0x14,0),0x228,0x360]
    if cur is None: cur=((0xD,1),512,112)
    if ship[0][0]==0x22 or ship[0][0]==0x3E: ship=[(0x3E,0) if 0xC2 in FL else (0x22,2) if 0x91 in FL else (0x22,1) if 0x89 in FL else (0x22,0)]+ship[1:]
    HOME.append((f,k:=cur[0],cur[1],cur[2],top+1 if f>=0xE0 else f,[q for q in FL if q>=0xE0])); k,x,y=cur; trace=[]; res='too long'; seen={}
    for hop in range(70):
        gk=[g for g in gs if g[0]==k]
        if gk and gk[0][1][0]<0: res='ok'; break
        how,r,c,sh,sure=ask(k,x,y); fly=0xA9 in FL
        if how and not sure: LOST.append(('%X'%f,'%02X%02X'%k,x,y,how,c*8+8,r*8+8))
        if how==1:
            res='ok'; x,y=c*8+8,r*8+8; break
        if how!=2: res='no way'; break
        if k in WORLD and sh: k,x,y=SHIP,128,336; trace.append('ship'); continue
        if k==SHIP and 47<=r<=49 and 0x85 in FL:
            FL.add(0xA9); k=ship[0]; x,y=ship[1],ship[2]; trace.append('fly'); continue
        w=[(t,X,Y,con) for z in G[k] if z['W'] for q in [exit_cells(z)] if q and q[0]<=c<=q[2] and q[1]<=r<=q[3] for t,X,Y,con in z['W'] if all((q_&0x7fff in FL)==(q_<0x8000) or q_&0x7fff==0xA9 and fly and q_>0x8000 or q_&0x7fff==0 for q_ in con)]
        if not w: res='exit %d,%d of %02X%02X does not open'%(r,c,*k); break
        t,X,Y,con=sorted(w,key=lambda q:0xA9 not in q[3])[0]; nk=(t>>8,t&255)
        if fly and 0xA9 not in con: FL.discard(0xA9); ship=[k,c*8+8,r*8+8]
        k=nk; x,y=(X,Y) if X is not None and Y is not None else middle(k); trace.append('%02X%02X'%k)
        if (k,x,y,0xA9 in FL) in seen and seen[k,x,y,0xA9 in FL]>1: res='circle'; break
        seen[k,x,y,0xA9 in FL]=seen.get((k,x,y,0xA9 in FL),0)+1
    if lo<=f<=hi and (res!='ok' or len(sys.argv)>1): print('%X'%f,a,'|',res,len(trace),' '.join(trace[:24]))
    if res!='ok':                                                 # a scene brings the player there
        g=gs[0]; k=g[0]; x,y=(g[1][1]*8+8,g[1][0]*8+8) if g[1][0]>=0 else middle(k) if PT.get(k) else (0,0)
    if not PT.get(k): k,x,y=(0xA,0),648,1200
    cur=(k,x,y); top=max(top,f if f<0xE0 else 0); FL.update([f] if f>=0xE0 else [])
print('done; no walk found (words only):'); [print('  ',*l) for l in LOST]
import json; json.dump([(f,k[0]<<8|k[1],x,y,u,e) for f,k,x,y,u,e in HOME],open('/tmp/homes.json','w'))
