# Reads the event scripts (dialogue, story flags) of the game: M??.GRP, third part. Prints one map: evd.py AREA MAP (hex)
import struct,sys
sys.path[:0]=[__import__('os').path.dirname(__import__('os').path.abspath(__file__))+q for q in ('','/../tests')]
from iso import *
from maps import maps
S={}
def seg(a):
    if a not in S:
        b=get('M%02X.GRP'%a); o=struct.unpack('>4I',b[:16]); S[a]=b[o[2]:o[3]]
    return S[a]
def w(s,o): return s[o]<<8|s[o+1]
def sw(s,o): v=w(s,o); return v-65536 if v>32767 else v
def text(b):
    o=''; i=0
    while i<len(b):
        c=b[i]
        if 32<=c<127: o+=chr(c)
        else: o+='<%02X>'%c
        i+=1
    return o
OPS=['==','!=','<','>','<=','>=','?6','?7']
def v(x): return '%s[%X]'%('?bwl'[x>>14],0x2e63e+(x&0x3fff))
def dis(s,a,base):
    """yields (offset, kind, args, next)"""
    p=a; seen=set(); todo=[a]; out={}
    while todo:
        p=todo.pop()
        while p not in out and p+2<=len(s) and len(out)<4000:
            op=w(s,p); k=op>>12; q=p+2
            if k==1:
                if op&1: out[p]=('fi',); p=q; continue
                off=w(s,q)&0xfff; q+=2; out[p]=('ifnot',q+off); todo.append(q+off); p=q
            elif k==2:
                n=op&0xfff; out[p]=('say',text(s[q:q+n])); p=q+n
            elif k==4:
                j=''
                if op&0x800:
                    x=w(s,q); q+=2
                    if op&0x400:
                        if x>>14==3: y='%X'%struct.unpack('>I',s[q:q+4]); q+=4
                        else: y='%X'%w(s,q); q+=2
                    else: y=v(w(s,q)); q+=2
                    c='%s %s %s'%(v(x),OPS[op>>7&7],y)
                else: c='flag%s%X'%('' if op&1 else '!',w(s,q)); q+=2
                m=op&0x70
                if m==0x30: t=q+2+sw(s,q); q+=2; out[p]=('ifgo',c,t); todo.append(t)
                else: out[p]=('test',c,{0:'&',0x10:'^',0x20:'|'}.get(m,'?%X'%m))
                p=q
            elif k==5: out[p]=(['clr','set','tog','?'][op&3],w(s,q)); p=q+2
            elif k==6:
                x=w(s,q); q+=2
                if op&0x400:
                    if x>>14==3: y='%X'%struct.unpack('>I',s[q:q+4]); q+=4
                    else: y='%X'%w(s,q); q+=2
                else: y=v(w(s,q)); q+=2
                out[p]=('var',v(x),['=','+','-','*','/','?','?','?'][op>>7&7],y); p=q
            elif k==7:
                x=w(s,q); q+=2; m=x>>14; n=((op&15)+1)<<(m-1) if m else 0
                out[p]=('call',x&0x3fff,s[q:q+n].hex()); p=q+n
            elif k==8: t=q+2+sw(s,q); out[p]=('go',t); todo.append(t); break
            elif k==15: out[p]=('end',); break
            else: out[p]=('nop','%04X'%op); p=q
    return out
MM={}
def events(a,m):
    if a not in MM: MM[a]=maps(a)
    s=seg(a); L=MM[a][m]; l,b=L[0],L[1]; r=[]
    while l+4<=len(s) and len(r)<400:
        e=w(s,l)
        if e==0xffff: break
        r.append((e,b+w(s,l+2))); l+=4
    t=l+2-L[0]
    if l+4>len(s) or not 0<=b-L[0]-t<=2 or any(o>=len(s) for e,o in r): return []
    return r
if __name__=='__main__':
    a,m=int(sys.argv[1],16),int(sys.argv[2],16)
    for e,o in events(a,m):
        print('== %04X @%X'%(e,o)); D=dis(seg(a),o,0)
        for p in sorted(D): print('  %05X'%p,*[('%X'%x if type(x) is int else x) for x in D[p]])
