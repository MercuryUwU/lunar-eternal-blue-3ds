# Helpers for driving the PC build of Lunar: Eternal Blue: jump to any map, find and talk to people, start battles.
# usage: python3 sweep.py K N   (part K of N); needs /tmp/host, /tmp/f.st (a state with the player in control) and the disc in DISC
import sys, os, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../../../tools')
from play import *
CUE=os.environ.get('CUE','Lunar - Eternal Blue (US).cue')
def P(*o,host='/tmp/host'): return Play(host,CUE,*o)
def dump(p,pre='/tmp/d_'):
    open(pre+'main','wb').write(p.peek(0xFF0000,0x10000)); open(pre+'prg','wb').write(p.ppeek(0,0x80000)); open(pre+'word','wb').write(p.wpeek(0,0x40000))
def sstack(p,n=0x120,lo=0x6000,hi=0x90000):
    r=p.sregs(); sp=r[15]; s=p.ppeek(sp,min(n,0x80000-sp)); o=[]
    for a in range(0,len(s)-3,2):
        t=int.from_bytes(s[a:a+4],'big')
        if lo<=t<hi and not t&1: o.append('%X'%t)
    return '%X sp%X '%(r[16],sp)+' '.join(o)
def rd(p,a,n): return p.wpeek(a-0x80000,n) if 0x80000<=a<0xc0000 else p.ppeek(a,n)
def L4(b,o): return int.from_bytes(b[o:o+4],'big')
def objs(p):
    b=p.ppeek(0x2e994,0x140); o=[]
    for i in range(80):
        e=b[i*4:i*4+4]
        if e==b'\0\0\0\0': break
        o.append(e.hex())
    r=[]
    for li,base in enumerate((0xb32c,0xb72c,0xbb2c,0xbf2c,0xc32c,0xc72c)):
        t=p.ppeek(base,0x400)
        for k in range(128):
            if t[k*8]: r.append((li+1,k,L4(t,k*8+2)))
    return o,r
def show(p):
    o,r=objs(p); print('order',o)
    for l,k,a in r:
        b=rd(p,a,0x140); print('L%d#%d %X st %02X scr %X t%d x%d y%d condA %X=%X idx%04X condB %X&%X idx%04X flags b0 %02X cf %02X d0 %02X'%(l,k,a,b[0],L4(b,0xa),b[0xe]<<8|b[0xf],b[0x4e]<<8|b[0x4f],b[0x52]<<8|b[0x53],L4(b,0x5a),L4(b,0x5e),b[0x6e]<<8|b[0x6f],L4(b,0x62),L4(b,0x66),b[0x70]<<8|b[0x71],b[0xb0],b[0xcf],b[0xd0]))
TT=None
def allobj(p):
    global TT
    if TT is None: TT=p.ppeek(0x1ef4a,0x100)
    b=p.ppeek(0x2e994,0x140); r=[]
    for i in range(80):
        e=b[i*4:i*4+4]
        if e==b'\0\0\0\0': break
        t=e[3]&0xf; n=e[1]&0x3f; base=L4(TT,t*16); sz=TT[t*16+4]<<8|TT[t*16+5]
        r.append((e.hex(),base+n*sz,rd(p,base+n*sz,min(sz,0x140))))
    return r
def line(e,a,b):
    g=lambda o:(b[o]<<8|b[o+1]) if o+1<len(b) else -1
    return '%s@%X scr %X w%d c%d s:%04X/%04X A %X=%X B %X&%X'%(e,a,L4(b,0xa),g(0xe),b[7],g(0x6e),g(0x70),L4(b,0x5a),L4(b,0x5e),L4(b,0x62),L4(b,0x66))
def ow(p,o): return p.ppeek(o,2)
def layers(p):
    h=p.wpeek(0x29f04,8); aw,ah,bw,bh=struct.unpack('>4H',h)
    A=p.wpeek(0x18004,aw*ah) if aw*ah<0x7000 else b''; B=p.wpeek(0x1f104,bw*bh) if bw*bh<0x7000 else b''
    return (aw//2,ah,A),(bw//2,bh,B)
def pos(p): b=p.wpeek(0x2a3c,0x60); return b[0x4e]<<8|b[0x4f],b[0x52]<<8|b[0x53]
def safe(p):
    for i in range(400):
        g=p.cmd('gate'); w=int(g[6:8],16)
        r=p.sregs(); s=p.ppeek(r[15],0x9304-r[15]) if 0x9200<r[15]<0x9304 else b''
        bad=any(0x1d658<=int.from_bytes(s[a:a+4],'big')<=0x1d6b8 for a in range(0,max(0,len(s)-3),2)) or 0x1d658<=r[16]<0x1d6ba
        if w&3==2 and len(s) and not bad and (0x6000<=r[16]<0x2e000): return True
        p.run(1)
    return False
def warp(p,area,m,x=0x100,y=0x100,run=60):
    if not safe(p): return False
    cx=max(0,x-160)&~15; cy=max(0,y-112)&~15
    p.ppoke(0x2e426,struct.pack('>HH',x,y)); p.ppoke(0x2e728,struct.pack('>4H',cx,cy,cx,cy)); p.ppoke(0x2e425,b'\2')
    p.cmd('sjump 1cd26 %x'%(area<<8|m)); p.run(run); return True
def spot(p):
    (w,h,A),(bw,bh,B)=layers(p)
    if not A or not w or not h: return None
    def c(x,y):
        if not(0<=x<w and 0<=y<h): return 0xffff
        return A[(y*w+x)*2]<<8|A[(y*w+x)*2+1]
    def b(x,y):
        if x>=bw or y>=bh or not B: return 0
        return B[(y*bw+x)*2]<<8|B[(y*bw+x)*2+1]
    best=None
    for y in range(2,h-2):
        for x in range(2,w-2):
            s=sum((c(x+i,y+j)&0xf800)==0 and ((c(x+i,y+j)|b(x+i,y+j))&0x7fc)!=0 for i in(-1,0,1) for j in(-1,0,1))
            if best is None or (s,-abs(x-w//2)-abs(y-h//2))>best[0]: best=((s,-abs(x-w//2)-abs(y-h//2)),x,y)
    return best
import pickle,time,os
SCR=0x2c480
def ui(p):
    b=p.wpeek(SCR,0xd0*32); return tuple(((i,'%X'%L4(b,i*0xd0+10)) for i in range(2,32) if b[i*0xd0]))
def npcs(p):
    b=p.wpeek(0x2e500,0xf8*24); r=[]
    for i in range(24):
        o=b[i*0xf8:i*0xf8+0xf8]
        if o[0]==1: r.append((i,o[0x4e]<<8|o[0x4f],o[0x52]<<8|o[0x53]))
    return r
def talk(p,x,y,dy):
    p.wpoke(0x2a3c+0x4e,struct.pack('>H',x&0xffff)); p.wpoke(0x2a3c+0x52,struct.pack('>H',(y+dy)&0xffff)); p.run(3); p.run(10,'U'); p.tap('A',6,14)
    return p.ppeek(0x2e752,1)[0]==0xff
def ready(p,area,m,st,wait=500):
    """map loaded, opening messages gone"""
    p.load(st); p.run(5)
    warp(p,area,m,0x100,0x100,150); s=spot(p)
    if not s or s[0][0]<4: return False
    p.load(st); p.run(5); warp(p,area,m,s[1]*16+8,s[2]*16+8,wait)
    return True
def story(p,upto):
    """set the story flags as if everything before this one had happened (hex number of the flag)"""
    b=bytearray(p.ppeek(0x2eecc,0xe0))
    for f in range(5,0xd4):
        if f==0xa9: continue
        if f<upto: b[f>>3]|=1<<(f&7)
        else: b[f>>3]&=~(1<<(f&7))
    p.ppoke(0x2eecc,bytes(b))
