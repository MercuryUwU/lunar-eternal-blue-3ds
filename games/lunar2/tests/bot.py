# Plays the game by following the guide: walks along the red dots, talks, skips, fights (with helped hit points). A state is kept
# at every story step in /tmp/bot. usage: python3 bot.py START.st SECONDS
import sys; sys.path.append(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../guide')
from walls import FREE
import ctypes,subprocess,random,time,os; from lib import *
R=os.path.dirname(os.path.abspath(__file__))+'/../../..'; G=R+'/games/lunar2'; OUT=os.environ.get('OUT','/tmp/bot'); os.makedirs(OUT,exist_ok=True)
open(''+OUT+'/bot.c','w').write('''#include <string.h>
#include "md.h"
#include "way.h"
ScdState C;
void prg(const uint8_t *p) { memcpy(C.prg, p, 0x80000); }
void part(unsigned a, const uint8_t *p, unsigned n) { memcpy(C.prg + a, p, n); }
void people(const uint8_t *p) { memcpy(C.word + 0x2E500, p, 0x1F00); }
int ask(const uint8_t *b, int rows, int cols, int x, int y, unsigned n, int *o) { const Way *w = way_now(b, rows, cols, x, y, n); int16_t t[4][2]; o[0] = w->how; o[1] = w->row; o[2] = w->col; o[3] = w->how ? guide_trail(SPOT(y), SPOT(x), 2, t, 3) : 0; o[4] = t[0][0]; o[5] = t[0][1]; return 0; }
const char *what(void) { static char s[99]; const Way *w = way_now(0, 0, 0, 0, 0, 0); strcpy(s, w->what); return s; }
''')
r=subprocess.run(['gcc','-shared','-fPIC','-O1','-w','-I'+R+'/runtime','-I'+R+'/musashi','-I'+G,''+OUT+'/bot.c',G+'/way.c',G+'/guide_data.c',R+'/runtime/guide.c','-o',''+OUT+'/bot.so'],capture_output=True,text=True); assert not r.returncode,r.stderr[:900]
lib=ctypes.CDLL(''+OUT+'/bot.so'); lib.what.restype=ctypes.c_char_p; o=(ctypes.c_int*6)(); random.seed(int(os.environ.get('SEED','1')))
p=P(); p.load(sys.argv[1]); T=time.time()+float(sys.argv[2]); last=None; fr=0; rev=0; oldw=None; stuck=0; lp=None; lastmap=None; since=0; prevw=None
def cells():
    (aw,ah,A),(bw,bh,B)=layers(p); own=p.ppeek(0x2e482,1)[0]&0x80; (w,h,c),(w2,h2,o)=((aw,ah,A),(bw,bh,B)) if own else ((bw,bh,B),(aw,ah,A)); br=p.ppeek(0x2e7c2,1)[0]; fly=p.ppeek(0x2eee1,1)[0]&2
    if not c or w*h>14336: return 0,0,b''
    k=(w,h,c,(br or fly) and o,fly)
    if k==KEY[0]: return KEY[1]
    q=bytearray(w*h*4)
    for y in range(h):
        for x in range(w):
            a=c[(y*w+x)*2]>>3
            if (br or fly) and o and x<w2 and y<h2 and (v:=o[(y*w2+x)*2]>>3)>=16 and (v<28 or fly): a=17 if v>=30 else 0
            f=FREE[a]
            for i in range(4): q[(y*2+(i>>1))*w*2+x*2+(i&1)]=f>>i&1
    W=w*2; KEY[:]=[k,(W,h*2,bytes(not(q[i] and i%W<W-1 and q[i+1]) for i in range(len(q))))]; return KEY[1]
KEY=[None,None]
def strong():                                                    # full HP and MP, hard hits
    for k in range(8):
        e=p.ppeek(0xb334+k*8,6); a=int.from_bytes(e[2:6],'big')
        if e[0]!=1 or not 0x82a3c<=a<=0x82a3c+7*0x154: continue
        s=bytearray(rd(p,a+0xd0,0x12)); 
        if not s[0] or s[0]>15: continue
        s[4:6]=b"\3\x84"; s[2:4]=s[4:6]; s[6:8]=s[8:10]; s[10:18]=bytes([90]*8); (p.wpoke if a>=0x80000 else p.ppoke)(a+0xd0-0x80000,bytes(s))
def weak():
    for k in range(5):
        a=0x31c80+k*0x126; b=p.ppeek(a,0xd4)
        if b[0]==1 and 1<(b[0xd0]<<8|b[0xd1])<0x8000: p.ppoke(a+0xd0,b'\0\1')
def battle():
    a=int.from_bytes(p.ppeek(0xb336,4),'big')
    return 0x80000<=a<0xc0000 and int.from_bytes(p.wpeek(a+0xa-0x80000,4),'big')>=0x40000 or any(p.ppeek(0x31c80+k*0x126,1)[0]==1 for k in range(5)) and pos(p)==(0,0)
n=0; barred=0; hist=[]; p.run(1)
while time.time()<T:
    n+=1
    lib.part(0x2e400,p.ppeek(0x2e400,0x1000),0x1000); lib.people(p.wpeek(0x2e500,0x1f00))
    m=p.ppeek(0x2e6b8,2).hex(); w=lib.what().decode(); fight=battle()
    if w!=last and last is not None and 'STOP' in os.environ: print('   DONE',last,'->',w,m); break
    if w!=last:
        print('%6d %s %s NEXT %s'%(n,m,pos(p),w),flush=True); last=w; since=n; p.save(OUT+'/%s.st'%w.replace(' ','_').replace("'",''))
    if n-since>int(os.environ.get('PATIENCE','2500')): print('   gave up on',w,m,pos(p),'talk',p.talk,list(o)); p.pic().save(OUT+'/stuck.png'); p.pic(1).save(OUT+'/stuck_ui.png'); p.save(OUT+'/stuck.st'); break
    if n%6==0: strong()
    if fight:
        weak(); p.tap('A',4,40); stuck=0; since+=1; nb=fr; fr+=1; continue
    if p.talk or p.ppeek(0x2e752,1)[0]==0xff or not p.ppeek(0x2e73d,1)[0]:
        if p.talk==4: p.tap('S',4,60)                            # a menu got opened
        elif p.talk==3: p.run(30)
        elif p.talk==5: p.tap(random.choice('AAAAADBB'),4,14)     # answers, menus, shops
        elif p.ppeek(0x2e76c,1)[0] and random.random()<.4: p.tap(random.choice('DDB'),4,8); p.tap('A',3,7)   # not always the first answer
        else: p.tap('A' if random.random()<.8 else 'S',3,7)
        continue
    if p.ppeek(0x2e7cf,1)[0]: p.run(20); lastmap=lastmap and 0; continue       # the next map is being loaded
    if m!=lastmap:                                               # and until it is on the screen
        for k in range(30):
            if not lastmap or p.ppeek(0x2e7cf,1)[0]: break
            p.run(5)
        for k in range(60):
            q=p.wpeek(0x2a080,128).hex(); r=p.cmd('cram')
            if p.ppeek(0x2e7cf,1)[0]==0 and sum(q[i:i+4].lower()!=r[i:i+4].lower() for i in range(0,256,4))<=8: break
            p.run(10)
        lastmap=m; p.run(20); hist.append(m)
        if len(hist)>3 and hist[-1]==hist[-3]:                    # in and out of the same door: the way passes too close to it
            for k in range(random.randint(1,4)): p.run(random.randint(10,60),random.choice('DDLR'))
        continue
    W,H,c=cells(); x,y=pos(p)
    if not c or not W: p.run(20); continue
    if c!=prevw: prevw=c; rev+=1
    lib.ask(c,H,W,x,y,rev,o)
    if (x,y)==lp: stuck+=1
    else: stuck=0
    lp=(x,y)
    if o[0] and not o[3]:
        barred+=1
        if barred>60:                                            # a door with a puzzle: the test does not solve it, it steps behind it
            far=[z for z in range(W*H) if not c[z]]; g=min(far,key=lambda z:abs(z//W-o[1])+abs(z%W-o[2])); print('       helped past a barrier',m,(x,y),'to',(g%W*8+8,g//W*8+8),flush=True); a=0x2a3c
            p.wpoke(a+0x4e,struct.pack('>H',g%W*8+8)); p.wpoke(a+0x52,struct.pack('>H',g//W*8+8)); p.run(60); barred=0; continue
        b=random.choice('UDLR'); p.run(random.randint(8,40),b); p.tap('A',3,7); continue
    if stuck>12 or not o[0]:
        b=random.choice('UDLR'); p.run(random.randint(8,40),b); p.tap('A',3,7); stuck=0 if o[0] else 0; continue
    if o[3]>0: tr,tc=o[4],o[5]
    elif o[3]<0 or o[0]==1: tr,tc=o[1],o[2]
    else: tr,tc=o[1],o[2]
    tx,ty=tc*8+12,tr*8+12; dx,dy=tx-x,ty-y; b=''
    if abs(dy)>=abs(dx) and dy: b='U' if dy<0 else 'D'
    elif dx: b='L' if dx<0 else 'R'
    if stuck>3: b=random.choice('UDLR')
    near=o[0]==1 and abs(o[1]*8+12-y)+abs(o[2]*8+12-x)<40
    if 'TRACE' in os.environ: print(m,(x,y),list(o),b,flush=True)
    if near and n%3==0: p.run(6,b); p.tap('A',3,7)
    else: p.run(8,b or '-')
print('end',m,pos(p),n,'frames',p.frame)
