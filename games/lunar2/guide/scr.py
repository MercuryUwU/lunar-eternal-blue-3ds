# Reads the scripts of exits, people and scenes. Needs /tmp/tw_prg: the 512 KB program memory of the sub CPU while the field runs (tests/lib.py dump)
import struct,sys
sys.path[:0]=[__import__('os').path.dirname(__import__('os').path.abspath(__file__))+q for q in ('','/../tests')]
from evd import *
PRG=open('/tmp/tw_prg','rb').read()
def L(b,o): return int.from_bytes(b[o:o+4],'big')
GL={0:(0x35ec4,0x361c6),1:(0x394d2,0x39566)}
RAW={}
def raw(a):
    if a not in RAW: RAW[a]=get('M%02X.GRP'%a)
    return RAW[a]
def tabs(a):
    """type -> (bytes, table offset, data offset)"""
    r={t:(PRG,x,y) for t,(x,y) in GL.items()}
    b=raw(a); o=struct.unpack('>4I',b[:16]); s0,s1=b[o[0]:o[1]],b[o[1]:o[2]]
    def pair(s,i): return L(s,i*4),L(s,i*4+4)
    for t,s,i in((4,s0,0),(7,s0,2),(6,s0,15),(2,s1,11),(3,s1,13),(5,s1,28)):
        x,y=pair(s,i)
        if x<len(s): r[t]=(s,x,y)
    return r
def count(T): b,x,y=T; return (y-x)//2
def script(T,n):
    b,x,y=T; o=w(b,x+n*2); return b,y+o
def ins(b,p):
    k=b[p]; n=k>>5; return n,k&31,b[p+1],b[p+2:p+2*n]
def dump_script(T,n):
    b,p=script(T,n); head=w(b,p); p+=2; out=[]
    while p<len(b)-1:
        l,op,a,arg=ins(b,p)
        if l==0: break
        out.append((p,op,a,arg)); p+=2*l
    return head,out
if __name__=='__main__':
    a=int(sys.argv[1],16); t=int(sys.argv[2],16); T=tabs(a)[t]
    print({k:count(v) for k,v in tabs(a).items()})
    for n in range(count(T)):
        h,o=dump_script(T,n); print('%X%03X %04X'%(t,n,h),' '.join('%02X:%02X%s'%(op,x,':'+g.hex() if g else '') for _,op,x,g in o))
