import struct,sys
sys.path.insert(0,'/tmp')
from iso import *
def maps(a):
    b=get('M%02X.GRP'%a); o=struct.unpack('>4I',b[:16]); s=b[o[2]:o[3]]
    n=0; lo=struct.unpack('>I',s[:4])[0]; i=4; L=[]
    lo=len(s)
    while i+20<=lo:
        e=struct.unpack('>5I',s[i:i+20])
        lo=min([lo]+[x for x in e[:3] if x<len(s)]); 
        if i+20>lo: break
        L.append(e); i+=20
    return L
if __name__=='__main__':
    t=0
    for a in range(0x50):
        try: L=maps(a); t+=len(L); print('%02X:%d'%(a,len(L)),end=' ')
        except Exception as e: print('%02X!%s'%(a,e),end=' ')
    print(t)
