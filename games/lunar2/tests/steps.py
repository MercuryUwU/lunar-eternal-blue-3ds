# For every step of the guide: puts the player at the goal with the story flags of that moment and looks whether the game then
# sets the flag that ends the step. usage: python3 steps.py K N
import sys; from lib import *
import importlib.util,os
H=os.path.dirname(os.path.abspath(__file__))+'/../guide/'
S=[]; sys.path.append(H)
from zon import zones
for l in open(H+'steps.txt'):
    if l[0]!='#' and l.strip():
        f,g,a,b=[x.strip() for x in l.split('|')]; S.append((int(f.rstrip('+'),16),g.split(),a))
k,n=int(sys.argv[1]),int(sys.argv[2]); p=P(); lo,hi=(int(x,16) for x in (sys.argv[3:5] or ('0','fff')))
def isset(f): return p.ppeek(0x2eecc+(f>>3),1)[0]>>(f&7)&1
def try_(f,g,dx,dy,b):
    m=int(g[:4],16); x,y=0x100,0x100; kind=g[5:6]
    p.load('/tmp/f.st'); p.run(5); story(p,f)
    if kind:
        z=[z for z in zones(m>>8,m&255) if z[0]==int(g[6:])][0]; x,y=(z[5],z[6]) if kind=='P' and (z[5] or z[6]) else ((z[1]+z[3])//2,(z[2]+z[4])//2)
        if kind=='P' and (z[3]-z[1]<64 and z[4]-z[2]<64): x,y=(z[1]+z[3])//2,(z[2]+z[4])//2; dx=dy=0
    warp(p,m>>8,m&255,x+dx,y+dy,150)
    if not kind:
        s=spot(p)
        if s and not isset(f): p.load('/tmp/f.st'); p.run(5); story(p,f); warp(p,m>>8,m&255,s[1]*16+8,s[2]*16+8,150)
    for i in range(130):
        if isset(f): return i
        if i%6==0 and p.ppeek(0x2e752,1)[0]!=0xff: p.run(8,b)
        p.tap('A',4,12)
    return -1
for f,gs,a in S[k::n]:
    if not lo<=f<=hi: continue
    r=-1
    for g in gs[:2]:
        for dx,dy,b in ((0,20,'U'),(0,-20,'D'),(20,0,'L')) if g[5:6]=='P' else ((0,0,'U'),(0,16,'U')) if g[4:] else ((0,0,'U'),):
            try: r=try_(f,g,dx,dy,b)
            except Exception as e: r=-2; p=P()
            if r>=0: break
        if r>=0: break
    print('%X'%f,'OK' if r>=0 else 'no',r,g,a,flush=True)
