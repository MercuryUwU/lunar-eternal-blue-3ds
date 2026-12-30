# Exits, people and triggers of a map with what their scripts do: zon.py AAMM
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../tests']
from scr import *
from maps import maps
import pickle
TB={}; CM=[None]
def T(a):
    if a not in TB: TB[a]=tabs(a)
    return TB[a]
def zones(a,m):
    CM[0]=m
    b=raw(a); o=struct.unpack('>4I',b[:16]); s=b[o[1]:o[2]]
    x,y=L(s,29*4-4*2),0
    i=0
    # pointers: 11 longs, pairs type 2, 3, table of zones
    x,y=L(s,15*4),L(s,16*4)
    if x>=len(s): return []
    q=y+w(s,x+2*m)
    if q+4>len(s): return []
    p=y+0
    gw,gh=s[q],s[q+1]
    if not 0<gw<64 or not 0<gh<64: return []
    r=y+w(s,q+2); R=[]
    n=set()
    for k in range(gw*gh):
        v=w(s,q+4+2*k)
        if v&0x8000: continue
        z=y+v
        while z+2<=len(s) and not s[z]&0x80:
            n.add(w(s,z)); z+=2
            if len(n)>300: return []
    for k in sorted(n):
        e=r+k*16
        if e+16>len(s): return []
        R.append((k,)+struct.unpack('>4H2H H BB',s[e:e+16]))
    return R
def walk(a,sid,zone,limit=6000):
    """follow a script: returns set of warps (map,x,y,conds), events, flags set, other scripts named"""
    W=set(); EV=set(); FS=set(); SC=set(); seen=set(); todo=[(sid,None,None,None,(),(),{} )]
    st=[]
    def loc(s):
        t,n=s>>12&7,s&0xfff
        if t not in T(a) or n>=count(T(a)[t]): return None
        b,p=script(T(a)[t],n); return t,p+2
    def key(t,p,d7,d6,cs,con,v): return t,p,d7,d6,cs,con,tuple(sorted(v.items()))
    l=loc(sid)
    if not l: return W,EV,FS,SC
    todo=[(l[0],l[1],None,None,(),frozenset(),())]; steps=0
    while todo and steps<limit:
        t,p,d7,d6,cs,con,v=todo.pop()
        while steps<limit:
            k=(t,p,d7,d6,cs,con,v)
            if k in seen: break
            seen.add(k); steps+=1; b=T(a)[t][0]
            if p>=len(b)-2: break
            n,op,x,g=ins(b,p); q=p+2*n
            if n==0: p+=2; continue
            ws=[g[i]<<8|g[i+1] for i in range(0,len(g)-1,2)]
            if op==4:
                if x==1: d7=ws[0]
                elif x==4: d6=ws[0]
                elif x==0x70: d6=d7
                elif x==0x71: d7=d6
                elif x==0x60: d7=d7+ws[0] if type(d7) is int else None
                elif x==0x63: d6=d6-ws[0] if type(d6) is int else None
                elif x==0: d7=ws[0]
                elif x==0x26: d7=d7&ws[0] if type(d7) is int else None
                elif x==0x0a: d7=d7+ws[0] if type(d7) is int else None
                elif x==0x0b: d6=d6+ws[0] if type(d6) is int else None
                else: d7=None
            elif op==9:
                if x==0x12: d7=('f',ws[0])
                elif x in(1,0) and ws[0]==0x90: d7=zone
                elif x==0xc and ws==[0x19,0xd]: d7=CM[0]
                elif x in(4,3) and ws[0]==0x90: d6=zone
                elif x in(3,4): d6=None
                else: d7=None
            elif op==0xc and x in(0,1):
                # list; pieces follow until 0C:07
                Ls=[]; pp=p
                while True:
                    n2,op2,x2,g2=ins(b,pp)
                    if op2==0xc and x2 in(0,1): Ls+=list(g2) if x2==0 else [g2[i]<<8|g2[i+1] for i in range(0,len(g2)-1,2)]; pp+=2*n2
                    else: break
                if op2==0xc and x2==7:
                    p=pp+2*n2
                    if type(d7) is int and 0<=d7<len(Ls): d7=Ls[d7]; 
                    else:
                        for e in Ls:
                            if x==1 and 0x4000<=e<0xf000: EV.add((e,con,'?'))
                        d7=('L',)+tuple(sorted(set(Ls))) if len(set(Ls))<12 else None
                    continue
                p=pp; continue
            elif op==0xa:
                if x in(0x1d,): FS.add((ws[0],con))
                elif x==0x1c: FS.add((-ws[0],con))
                elif x==1 and ws[0]==0xd0 and type(d7) is int: EV.add((d7,con,'person'))
                elif x in(0x13,0x19) :
                    val=ws[-1]
                    if x==0x19 and ws[0] in(0xa,0xc) and ws[1]&0xff==7: v=tuple(sorted(dict(v,**{'%x'%ws[0]:val}).items()))
                    elif x==0x13 and ws[0]==0xd0: EV.add((val,con,'person'))
                    elif 0x4000<=val<0x7000 or 0x8000<=val<0xa000:
                        EV.add((val,con,'set'))
                    if 0x3000<=val<0x4000: SC.add((val,con))
                elif x==0x1a: pass
            elif op==0xf:
                if x==0: 
                    l=loc(ws[0])
                    if l and len(cs)<12: cs=cs+((t,q),); t,p=l; continue
                d7=None
            elif op==0x17 and x==7:
                if type(d7) is int: d7=(d7&ws[0])+ws[1]
                elif type(d7) is tuple and d7[0]=='L': d7=('L',)+tuple(sorted({(e&ws[0])+ws[1] for e in d7[1:]}))
                else: d7=None
            elif op==0xd:
                if x==1:
                    if not cs: break
                    (t,q),cs=cs[-1],cs[:-1]; p=q; continue
                if x==0:
                    l=loc(ws[0])
                    if not l: break
                    t,p=l; continue
            elif op==0xb: 
                if x==0: break
            elif op==5:
                if x==0xc6:
                    l=loc(ws[0]); 
                    if not l: break
                    t,p=l; continue
                if x==0xc7:
                    if type(d7) is tuple and d7[0]=='L':
                        for e in d7[1:]:
                            l=loc(e)
                            if l: todo.append((l[0],l[1],e,d6,cs,con,v))
                        break
                    if type(d7) is not int: break
                    l=loc(d7)
                    if not l: break
                    t,p=l; continue
                l=loc(ws[-1])
                if type(d7) is tuple and d7[0]=='f' and x in(0,1,6,7) and l:
                    f=d7[1]; val=0 if x in(0,1) else 1
                    if ('f',f,1-val) not in con: todo.append((l[0],l[1],d7,d6,cs,con|{('f',f,val)},v))
                    if ('f',f,val) in con: break
                    con=con|{('f',f,1-val)}
                elif l: todo.append((l[0],l[1],d7,d6,cs,con,v))
            elif op==6:
                if x==0xc7 or x==0xc8 or x==0xc9: pass
                else:
                    r=g[-1]; r=r-256 if r>127 else r; tg=q+2*r
                    if x==0xc6: p=tg; continue
                    if x==0xca: pass
                    elif type(d7) is tuple and d7[0]=='f' and x in(0,1,6,7):
                        f=d7[1]; val=0 if x in(0,1) else 1
                        if ('f',f,1-val) not in con: todo.append((t,tg,d7,d6,cs,con|{('f',f,val)},v))
                        if ('f',f,val) in con: break
                        con=con|{('f',f,1-val)}
                    else: todo.append((t,tg,d7,d6,cs,con,v))
            elif op==0x10:
                if ws and ws[-1]==0x1b:
                    n2,op2,x2,g2=ins(b,q)
                    if op2==0xc: 
                        dst=g2[-2]<<8|g2[-1]; V=dict(v); W.add((dst,V.get('a'),V.get('c'),con)); break
                elif ws and ws[-1] in (0x1c,0x86,0x7c): pass
                d7=None if ws and ws[-1] not in(0x7c,) else d7
            elif op==0x14 and x==0 and ws: SC.add((ws[0],con))
            # event started from D7
            if op==4 and x==1 and type(d7) is int and (0x4000<=d7<0xa000): EV.add((d7,con,'D7'))
            p=q
    return W,EV,FS,SC
def person(a,sid,zone):
    """event of a person that is placed with a list for several zones"""
    t,n=sid>>12&7,sid&0xfff; h,o=dump_script(T(a)[t],n); base=None; lst=[]; last=None
    for i,(p,op,x,g) in enumerate(o):
        if op==9 and x==4 and g==b'\0\x90': 
            if i+1<len(o) and o[i+1][1]==4 and o[i+1][2]==0x63: base=g2w(o[i+1][3])
            elif i+1<len(o): base=0
        if op==0xc and x==1:
            if o[i-1][1]!=0xc: lst=[]
            lst+=[g[j]<<8|g[j+1] for j in range(0,len(g)-1,2)]
        if op==0xa and x==1 and g==b'\0\xd0' and base is not None and lst:
            return lst[zone-base] if 0<=zone-base<len(lst) else None
        if op==0xa and x==0x13 and g[:2]==b'\0\xd0': return g[2]<<8|g[3]
    return None
def g2w(g): return g[0]<<8|g[1]
if __name__=='__main__':
    a,m=int(sys.argv[1][:2],16),int(sys.argv[1][2:],16)
    for z in zones(a,m):
        W,EV,FS,SC=walk(a,z[7],z[0]); print(z[0],'%X'%(person(a,z[7],z[0]) or 0),z[1:7],'%X'%z[7],z[8:],[('%04X'%d,x,y,[('' if c[2] else '!')+'%X'%c[1] for c in con]) for d,x,y,con in W],['%X'%e[0]+(e[2][0]) for e in EV],['%X'%f[0] for f in FS],['%X'%s[0] for s in SC])
