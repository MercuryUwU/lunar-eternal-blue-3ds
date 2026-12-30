d=open(__import__('os').environ['ISO'],'rb').read()
F={}
def walk(lba,size,p=''):
    a=lba*2048; e=a+size
    while a<e:
        n=d[a]
        if n==0: a=(a//2048+1)*2048; continue
        l=int.from_bytes(d[a+2:a+6],'little'); s=int.from_bytes(d[a+10:a+14],'little'); nm=d[a+33:a+33+d[a+32]].split(b';')[0].decode('latin1')
        if d[a+25]&2:
            if d[a+33]>1: walk(l,s,p+nm+'/')
        else: F[p+nm]=(l,s)
        a+=n
walk(int.from_bytes(d[16*2048+156+2:16*2048+162],'little'),int.from_bytes(d[16*2048+166:16*2048+170],'little'))
def get(n): l,s=F[n]; return d[l*2048:l*2048+s]
